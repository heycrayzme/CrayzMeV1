"""Generalized query normalization, tokenization, and Indian place-name phonetic utilities."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

# Common Indian city / place spelling equivalences (used only as non-destructive expansion).
CANONICAL_LOCALE_SYNONYMS: dict[str, tuple[str, ...]] = {
    "bengaluru": ("bangalore", "blr"),
    "bangalore": ("bengaluru", "blr"),
    "malleswaram": ("malleshwaram",),
    "malleshwaram": ("malleswaram",),
    "hesaraghatta": ("hesarghatta",),
    "hesarghatta": ("hesaraghatta",),
    "savandurga": ("savanadurga",),
    "savanadurga": ("savandurga",),
    "nandi": ("nandhi",),
    "nandhi": ("nandi",),
}

_STOP_TOKENS: frozenset[str] = frozenset(
    {
        "a",
        "an",
        "the",
        "in",
        "at",
        "on",
        "near",
        "around",
        "for",
        "to",
        "of",
        "with",
        "and",
        "or",
        "place",
        "places",
        "somewhere",
        "something",
        "show",
        "me",
        "find",
        "want",
        "go",
        "can",
        "i",
        "watch",
        "this",
        "weekend",
    }
)


@dataclass(frozen=True)
class NormalizedQuery:
    """Structured normalized representation preserving the raw user query."""

    original: str
    folded: str
    cleaned: str
    tokens: tuple[str, ...]
    meaningful_tokens: tuple[str, ...]
    singular_tokens: tuple[str, ...]
    phonetic_tokens: tuple[str, ...]
    expanded_terms: tuple[str, ...]


def fold_unicode(text: str) -> str:
    """Apply NFKD unicode decomposition and strip combining diacritics."""
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def singularize_token(tok: str) -> str:
    """Apply conservative English plural normalization without mangling proper nouns."""
    if len(tok) > 4 and tok.endswith("ies"):
        return f"{tok[:-3]}y"
    if len(tok) > 4 and tok.endswith("es") and not tok.endswith(("ses", "xes", "zes")):
        return tok[:-2]
    if len(tok) > 3 and tok.endswith("s") and not tok.endswith(("ss", "us")):
        return tok[:-1]
    return tok


def indian_phonetic_key(token: str) -> str:
    """Compute transliteration-aware phonetic key for Indian place & activity names.

    Handles common Romanization variations:
    - long/short vowels (ee/i/e -> i, oo/u -> u, aa -> a)
    - aspirated consonants (th->t, dh->d, bh->b, gh->g, kh->k, chh->ch)
    - sibilants (sh->s) and labiodentals (w->v)
    - repeated consonants (nn->n, ll->l, etc.)
    """
    t = fold_unicode(token).lower().strip()
    t = re.sub(r"[^a-z0-9]", "", t)
    if not t:
        return ""
    # Digraphs first (before vowel/consonant collapse)
    t = t.replace("sh", "s").replace("chh", "ch")
    t = t.replace("th", "t").replace("dh", "d").replace("bh", "b")
    t = t.replace("gh", "g").replace("kh", "k").replace("ph", "f")
    t = t.replace("w", "v")
    # Vowel harmonization for Indian transliterations (e.g. Nandeeshwara/Nandishwara/Nandeswara)
    t = re.sub(r"ee|ea|ie", "i", t)
    t = re.sub(r"oo|ou", "u", t)
    t = re.sub(r"aa", "a", t)
    if len(t) > 4:
        t = t.replace("e", "i")
    # Collapse repeated adjacent letters
    t = re.sub(r"(.)\1+", r"\1", t)
    return t


def normalize_query(text: str) -> NormalizedQuery:
    """Normalize a user search query while preserving the original string."""
    folded = fold_unicode(text)
    cleaned = re.sub(r"[-_/]+", " ", folded.lower())
    cleaned = re.sub(r"[^a-z0-9\s]", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    tokens = tuple(cleaned.split()) if cleaned else ()
    meaningful = tuple(t for t in tokens if t not in _STOP_TOKENS and len(t) >= 2)
    if not meaningful and tokens:
        meaningful = tokens

    singulars = tuple(dict.fromkeys(singularize_token(t) for t in meaningful))
    phonetics = tuple(
        dict.fromkeys(k for k in (indian_phonetic_key(t) for t in singulars) if len(k) >= 3)
    )

    expanded: list[str] = list(meaningful)
    for tok in meaningful:
        if tok in CANONICAL_LOCALE_SYNONYMS:
            expanded.extend(CANONICAL_LOCALE_SYNONYMS[tok])
    for s in singulars:
        if s not in expanded:
            expanded.append(s)

    return NormalizedQuery(
        original=text,
        folded=folded,
        cleaned=cleaned,
        tokens=tokens,
        meaningful_tokens=meaningful,
        singular_tokens=singulars,
        phonetic_tokens=phonetics,
        expanded_terms=tuple(dict.fromkeys(expanded)),
    )


def phonetic_prefix_similarity(q_phon: str, target_phon: str) -> float:
    """Score phonetic similarity between two phonetic keys (0.0 to 1.0)."""
    if not q_phon or not target_phon:
        return 0.0
    if q_phon == target_phon:
        return 1.0
    if target_phon.startswith(q_phon) and len(q_phon) >= 4:
        return 0.88
    if q_phon in target_phon and len(q_phon) >= 4:
        return 0.80
    # Character bigram Dice similarity for minor medial vowel differences (savandurga/savanadurga)
    if len(q_phon) < 4 or len(target_phon) < 4:
        return 0.0
    b1 = {q_phon[i : i + 2] for i in range(len(q_phon) - 1)}
    b2 = {target_phon[i : i + 2] for i in range(len(target_phon) - 1)}
    if not b1 or not b2:
        return 0.0
    return (2.0 * len(b1 & b2)) / (len(b1) + len(b2))
