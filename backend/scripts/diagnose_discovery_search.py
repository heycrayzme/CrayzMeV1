"""Restricted administrative diagnostic utility for hybrid discovery search."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import get_settings
from app.core.database import bind_rls_context, build_engine, build_session_factory
from app.discovery.hybrid_search import run_hybrid_retrieval
from app.discovery.normalization import normalize_query
from app.discovery.taxonomy import extract_activity_intent, extract_theme_intent
from app.models.catalogue import Experience, ExperienceCategory
from app.models.enums import PublicationStatus, VerificationStatus
from sqlalchemy import select
from sqlalchemy.orm import selectinload


def main() -> None:
    parser = argparse.ArgumentParser(description="Diagnose CRAYZME hybrid search (read-only)")
    parser.add_argument("--query", required=True, help="Search query to diagnose")
    args = parser.parse_args()

    nq = normalize_query(args.query)
    act = extract_activity_intent(args.query)
    theme = extract_theme_intent(args.query)

    engine = build_engine(get_settings())
    session_factory = build_session_factory(engine)
    with session_factory() as db:
        bind_rls_context(db, auth_bootstrap=True)
        all_exps = list(
            db.scalars(
                select(Experience).options(
                    selectinload(Experience.category_links).selectinload(
                        ExperienceCategory.category
                    ),
                    selectinload(Experience.provider),
                )
            ).all()
        )
        pub_exps = [
            e
            for e in all_exps
            if e.publication_status == PublicationStatus.PUBLISHED.value
            and e.verification_status == VerificationStatus.VERIFIED.value
            and not e.is_suspended
        ]

        pub_res = run_hybrid_retrieval(
            db, args.query, pub_exps, published_only=True, check_unpublished_supply=True
        )
        all_res = run_hybrid_retrieval(
            db, args.query, all_exps, published_only=False, check_unpublished_supply=False
        )

        payload = {
            "original_query": args.query,
            "normalized_query": {
                "cleaned": nq.cleaned,
                "meaningful_tokens": list(nq.meaningful_tokens),
                "phonetic_tokens": list(nq.phonetic_tokens),
                "expanded_terms": list(nq.expanded_terms),
            },
            "intent_interpretations": {
                "activities": act.activities,
                "implied_categories": act.implied_categories,
                "theme": theme.slug if theme else None,
            },
            "published_strategy_counts": pub_res.strategy_counts,
            "published_candidates": [
                {
                    "slug": c.experience.slug,
                    "title": c.experience.title,
                    "tier": c.match_tier,
                    "score": c.final_score,
                    "strategies": c.strategies_hit,
                    "explanation": c.explanation,
                }
                for c in pub_res.candidates[:10]
            ],
            "unpublished_match_count": pub_res.unpublished_match_count,
            "unpublished_reasons": pub_res.unpublished_reasons,
            "all_catalogue_matches_top10": [
                {
                    "slug": c.experience.slug,
                    "pub": c.experience.publication_status,
                    "ver": c.experience.verification_status,
                    "tier": c.match_tier,
                    "score": c.final_score,
                    "strategies": c.strategies_hit,
                }
                for c in all_res.candidates[:10]
            ],
        }
        print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
