"""Unified multi-strategy hybrid search, deduplication, ranking, and diagnostics."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol
from uuid import UUID

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.discovery.geo import haversine_km
from app.discovery.normalization import (
    NormalizedQuery,
    indian_phonetic_key,
    normalize_query,
    phonetic_prefix_similarity,
)
from app.models.catalogue import Experience
from app.models.enums import PublicationStatus, VerificationStatus


class SemanticSearchProvider(Protocol):
    """Extensible semantic embedding search interface (disabled when AI_ENABLED=false)."""

    def score_candidates(
        self,
        query: str,
        candidates: list[Experience],
    ) -> dict[UUID, float]: ...


class DisabledSemanticProvider:
    """Default deterministic no-op semantic provider when AI_ENABLED=false."""

    def score_candidates(self, query: str, candidates: list[Experience]) -> dict[UUID, float]:
        return {}


@dataclass
class HybridCandidate:
    """Merged, deduplicated candidate retrieved across lexical, FTS, trigram, phonetic, and geo."""

    experience: Experience
    final_score: float
    match_tier: (
        str  # EXACT_NAME | ALIAS | PARTIAL_NAME | TOKEN | FTS | PHONETIC_FUZZY | GEO_COMPLEMENT
    )
    strategies_hit: list[str] = field(default_factory=list)
    matched_field: str = ""
    matched_term: str = ""
    explanation: str = ""
    distance_km: float | None = None
    fts_rank: float = 0.0
    trgm_sim: float = 0.0
    phonetic_sim: float = 0.0


@dataclass
class HybridSearchResult:
    """Complete hybrid search output including internal-only unpublished supply diagnostics."""

    normalized_query: NormalizedQuery
    candidates: list[HybridCandidate]
    unpublished_match_count: int = 0
    unpublished_reasons: list[str] = field(default_factory=list)
    strategy_counts: dict[str, int] = field(default_factory=dict)


def _pg_fts_and_trgm_scores(
    db: Session,
    nq: NormalizedQuery,
    *,
    published_only: bool,
) -> tuple[dict[UUID, float], dict[UUID, float]]:
    """Query PostgreSQL GIN-indexed FTS (search_tsv) and pg_trgm word_similarity."""
    if not nq.cleaned or len(nq.cleaned) < 2:
        return {}, {}

    fts_scores: dict[UUID, float] = {}
    trgm_scores: dict[UUID, float] = {}

    # Length-calibrated trigram threshold (stricter to prevent false-positive substring matches).
    trgm_threshold = 0.55 if len(nq.cleaned) <= 5 else 0.48

    from sqlalchemy import and_, or_

    from app.discovery.eligibility import is_dev_approval_runtime_allowed

    ver_cond = and_(
        Experience.verification_status == VerificationStatus.VERIFIED.value,
        Experience.last_verified_at.is_not(None),
    )
    if is_dev_approval_runtime_allowed():
        ver_cond = or_(
            ver_cond,
            and_(
                Experience.is_dev_approved.is_(True),
                Experience.dev_approved_at.is_not(None),
            ),
        )

    where_pub = (
        Experience.publication_status == PublicationStatus.PUBLISHED.value,
        ver_cond,
        Experience.is_suspended.is_(False),
    )

    try:
        # 1. Weighted FTS via search_tsv GIN index ('simple' for proper nouns / Indian names)
        tsq_simple = func.plainto_tsquery("simple", nq.cleaned)
        fts_stmt = select(
            Experience.id,
            func.ts_rank_cd(Experience.search_tsv, tsq_simple).label("rk"),
        ).where(Experience.search_tsv.op("@@")(tsq_simple))
        if published_only:
            fts_stmt = fts_stmt.where(*where_pub)
        fts_stmt = fts_stmt.order_by(text("rk DESC")).limit(30)
        for row in db.execute(fts_stmt).all():
            fts_scores[row.id] = float(row.rk or 0.0)

        # 2. Fuzzy pg_trgm word_similarity on title & search_document_text
        sim_expr = func.greatest(
            func.word_similarity(nq.cleaned, Experience.title),
            func.word_similarity(nq.cleaned, Experience.location_name),
        )
        trgm_stmt = select(Experience.id, sim_expr.label("sim")).where(sim_expr >= trgm_threshold)
        if published_only:
            trgm_stmt = trgm_stmt.where(*where_pub)
        trgm_stmt = trgm_stmt.order_by(text("sim DESC")).limit(30)
        for row in db.execute(trgm_stmt).all():
            trgm_scores[row.id] = float(row.sim or 0.0)
    except Exception:
        # Safe deterministic fallback if SQLite or pg_trgm unavailable in isolated test
        return {}, {}

    return fts_scores, trgm_scores


def run_hybrid_retrieval(
    db: Session,
    raw_query: str,
    pool: list[Experience],
    *,
    published_only: bool = True,
    semantic_provider: SemanticSearchProvider | None = None,
    check_unpublished_supply: bool = True,
) -> HybridSearchResult:
    """Retrieve, score, merge, and deduplicate candidates across all search strategies."""
    nq = normalize_query(raw_query)
    if not nq.cleaned:
        return HybridSearchResult(normalized_query=nq, candidates=[])

    fts_scores, trgm_scores = _pg_fts_and_trgm_scores(db, nq, published_only=published_only)
    sem_scores = (semantic_provider or DisabledSemanticProvider()).score_candidates(raw_query, pool)

    merged: dict[UUID, HybridCandidate] = {}
    strategy_counts: dict[str, int] = {
        "exact_name": 0,
        "alias": 0,
        "partial_name": 0,
        "token": 0,
        "fts": 0,
        "pg_trgm": 0,
        "phonetic": 0,
        "geo_complement": 0,
    }

    q_phrase = " ".join(nq.meaningful_tokens) if nq.meaningful_tokens else nq.cleaned
    q_tokens = nq.meaningful_tokens or nq.tokens

    for exp in pool:
        title_norm = normalize_query(exp.title).cleaned
        loc_norm = normalize_query(exp.location_name or "").cleaned
        slug_norm = exp.slug.replace("-", " ").lower()
        locality_norm = normalize_query(exp.locality or "").cleaned
        aliases_norm = [normalize_query(a).cleaned for a in (exp.search_aliases or []) if a]
        tags_norm = [normalize_query(t).cleaned for t in (exp.interest_tags or []) if t]
        themes_norm = [normalize_query(t).cleaned for t in (exp.themes or []) if t]
        attr_norm = normalize_query(exp.attraction_type or "").cleaned

        strategies: list[str] = []
        best_score = 0.0
        best_tier = ""
        matched_field = ""
        matched_term = ""

        # 1. Exact destination / title match
        if q_phrase and q_phrase in (title_norm, loc_norm, slug_norm):
            strategies.append("exact_name")
            strategy_counts["exact_name"] += 1
            best_score = 1.0
            best_tier = "EXACT_NAME"
            matched_field = "title"
            matched_term = exp.title
        elif any(q_phrase == a for a in aliases_norm):
            strategies.append("alias")
            strategy_counts["alias"] += 1
            best_score = 0.96
            best_tier = "ALIAS"
            matched_field = "search_aliases"
            matched_term = q_phrase

        # 2. Strong partial-name / multi-word token / prefix match in title or location
        title_tokens = title_norm.split()
        loc_tokens = loc_norm.split()
        name_tokens = list(dict.fromkeys([*title_tokens, *loc_tokens, *aliases_norm]))

        if q_tokens:
            all_tokens_in_name = all(
                any(
                    qt == nt or (len(qt) >= 4 and nt.startswith(qt))
                    for nt in [*title_tokens, *loc_tokens]
                )
                for qt in q_tokens
            )
            any_token_in_name = any(
                qt == nt or (len(qt) >= 4 and nt.startswith(qt))
                for qt in q_tokens
                for nt in [*title_tokens, *loc_tokens]
            )
            if all_tokens_in_name and not best_tier:
                strategies.append("partial_name")
                strategy_counts["partial_name"] += 1
                # Title start ranks highest, then title token match, then location_name match
                if title_norm.startswith(q_phrase):
                    best_score = 0.92
                elif all(
                    any(qt == tt or (len(qt) >= 4 and tt.startswith(qt)) for tt in title_tokens)
                    for qt in q_tokens
                ):
                    best_score = 0.89
                else:
                    best_score = 0.86
                best_tier = "PARTIAL_NAME"
                matched_field = "title"
                matched_term = exp.title
            elif any_token_in_name and not best_tier and len(q_tokens) == 1:
                strategies.append("partial_name")
                strategy_counts["partial_name"] += 1
                best_score = 0.85
                best_tier = "PARTIAL_NAME"
                matched_field = "title"
                matched_term = q_tokens[0]
            elif not best_tier and any(
                qt == at or (len(qt) >= 4 and at.startswith(qt))
                for qt in q_tokens
                for a in aliases_norm
                for at in a.split()
            ):
                strategies.append("alias")
                strategy_counts["alias"] += 1
                best_score = 0.89
                best_tier = "ALIAS"
                matched_field = "search_aliases"
                matched_term = q_phrase
            elif any(
                qt in tags_norm or qt in themes_norm or qt in (attr_norm, locality_norm)
                for qt in nq.expanded_terms
            ):
                strategies.append("token")
                strategy_counts["token"] += 1
                if best_score < 0.78:
                    best_score = 0.78
                    best_tier = "TOKEN"
                    matched_field = "interest_tags"
                    matched_term = q_phrase

        # 3. Phonetic & transliteration-aware match on destination / title / alias tokens
        best_phon = 0.0
        best_phon_term = ""
        name_phon_pairs = [(nt, indian_phonetic_key(nt)) for nt in name_tokens if len(nt) >= 3]
        for qp in nq.phonetic_tokens:
            for orig_tok, np in name_phon_pairs:
                ps = phonetic_prefix_similarity(qp, np)
                if ps >= 0.80 and ps > best_phon:
                    best_phon = ps
                    best_phon_term = orig_tok
        if best_phon >= 0.80:
            strategies.append("phonetic")
            strategy_counts["phonetic"] += 1
            phon_weighted = 0.74 + (best_phon - 0.80) * 0.45
            if phon_weighted > best_score:
                best_score = phon_weighted
                if not best_tier:
                    best_tier = "PHONETIC_FUZZY"
                    matched_field = "title_phonetic"
                    matched_term = best_phon_term

        # 4. PostgreSQL FTS rank
        fts_rk = fts_scores.get(exp.id, 0.0)
        if fts_rk > 0.0:
            strategies.append("fts")
            strategy_counts["fts"] += 1
            fts_weighted = min(0.84, 0.58 + fts_rk * 0.25)
            if fts_weighted > best_score:
                best_score = fts_weighted
                if not best_tier:
                    best_tier = "FTS"
                    matched_field = "search_tsv"
                    matched_term = q_phrase

        # 5. PostgreSQL pg_trgm fuzzy spelling similarity
        trgm_sim = trgm_scores.get(exp.id, 0.0)
        if trgm_sim > 0.0:
            strategies.append("pg_trgm")
            strategy_counts["pg_trgm"] += 1
            trgm_weighted = min(0.80, 0.50 + trgm_sim * 0.30)
            if trgm_weighted > best_score:
                best_score = trgm_weighted
                if not best_tier:
                    best_tier = "PHONETIC_FUZZY"
                    matched_field = "title_trigram"
                    matched_term = exp.title

        # 6. Optional semantic embedding score (0.0 when disabled)
        sem = sem_scores.get(exp.id, 0.0)
        if sem > 0.0:
            best_score = max(best_score, min(0.85, sem))

        if strategies:
            explanation = _format_match_explanation(best_tier, matched_term)
            merged[exp.id] = HybridCandidate(
                experience=exp,
                final_score=round(best_score, 4),
                match_tier=best_tier,
                strategies_hit=strategies,
                matched_field=matched_field,
                matched_term=matched_term,
                explanation=explanation,
                fts_rank=fts_rk,
                trgm_sim=trgm_sim,
                phonetic_sim=best_phon,
            )

    # 7. Geographic complement signal (derived from actual coordinates, never hardcoded)
    anchors = [
        c
        for c in merged.values()
        if c.match_tier in {"EXACT_NAME", "ALIAS", "PARTIAL_NAME"}
        and c.experience.latitude is not None
        and c.experience.longitude is not None
    ]
    if anchors:
        top_anchor = max(anchors, key=lambda c: c.final_score)
        a_lat = float(top_anchor.experience.latitude)
        a_lon = float(top_anchor.experience.longitude)
        for exp in pool:
            if exp.latitude is None or exp.longitude is None:
                continue
            dist = haversine_km(a_lat, a_lon, float(exp.latitude), float(exp.longitude))
            if exp.id in merged:
                merged[exp.id].distance_km = dist
                if exp.id != top_anchor.experience.id and dist <= 25.0:
                    merged[exp.id].strategies_hit.append("geo_complement")
                    merged[exp.id].final_score = round(
                        min(0.95, merged[exp.id].final_score + 0.04), 4
                    )
                    strategy_counts["geo_complement"] += 1
            elif dist <= 15.0 and len(merged) < 3:
                strategy_counts["geo_complement"] += 1
                merged[exp.id] = HybridCandidate(
                    experience=exp,
                    final_score=0.56,
                    match_tier="GEO_COMPLEMENT",
                    strategies_hit=["geo_complement"],
                    matched_field="coordinates",
                    matched_term=top_anchor.experience.title,
                    explanation=(
                        f"Located approx. {dist} km straight-line from "
                        f"{top_anchor.experience.title}."
                    ),
                    distance_km=dist,
                )

    ranked = sorted(
        merged.values(),
        key=lambda c: (-c.final_score, c.experience.slug),
    )

    unpublished_count = 0
    unpublished_reasons: list[str] = []
    if check_unpublished_supply and not ranked:
        unpublished_count, unpublished_reasons = _count_unpublished_matches(db, nq)

    return HybridSearchResult(
        normalized_query=nq,
        candidates=ranked,
        unpublished_match_count=unpublished_count,
        unpublished_reasons=unpublished_reasons,
        strategy_counts=strategy_counts,
    )


def _format_match_explanation(tier: str, term: str) -> str:
    if tier == "EXACT_NAME":
        return "Direct destination match."
    if tier == "ALIAS":
        return f"Matches alternate name '{term}'."
    if tier == "PARTIAL_NAME":
        return f"Direct partial destination-name match for '{term}'."
    if tier == "PHONETIC_FUZZY":
        return f"Approximate name or spelling similarity ('{term}')."
    if tier == "FTS":
        return "Matches searchable experience details."
    if tier == "TOKEN":
        return f"Matches experience tag or topic '{term}'."
    return "Relevant experience match."


def _count_unpublished_matches(db: Session, nq: NormalizedQuery) -> tuple[int, list[str]]:
    """Internal-only diagnostic: count matching non-published records without exposing them."""
    if not nq.meaningful_tokens:
        return 0, []
    try:
        rows = db.execute(
            select(
                Experience.title,
                Experience.location_name,
                Experience.search_aliases,
                Experience.publication_status,
                Experience.verification_status,
            ).where(
                Experience.publication_status != PublicationStatus.PUBLISHED.value,
                Experience.is_suspended.is_(False),
            )
        ).all()
    except Exception:
        return 0, []

    hits = 0
    reasons: list[str] = []
    q_phons = set(nq.phonetic_tokens)
    for r in rows:
        blob = " ".join([r.title or "", r.location_name or "", *(r.search_aliases or [])])
        bn = normalize_query(blob)
        if any(t in bn.meaningful_tokens for t in nq.meaningful_tokens) or (
            q_phons and bool(q_phons & set(bn.phonetic_tokens))
        ):
            hits += 1
            reasons.append(f"{r.publication_status}:{r.verification_status}")
    return hits, list(dict.fromkeys(reasons))
