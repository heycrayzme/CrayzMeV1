"""Granular activity taxonomy, synonym matching, and activity-specific nearest-match rules."""

from __future__ import annotations

import re
from dataclasses import dataclass

TAXONOMY_VERSION = "v1.0.0"

# Granular activities mapped to their parent top-level category (preserving all 13 categories).
ACTIVITY_TO_CATEGORY: dict[str, str] = {
    # Social Experiences
    "pub-activity": "social-experiences",
    "nightlife": "social-experiences",
    "karaoke": "social-experiences",
    "board-games": "social-experiences",
    "meetups": "social-experiences",
    "social-clubs": "social-experiences",
    "group-activities": "social-experiences",
    # Music & Entertainment
    "live-music": "music-entertainment",
    "stand-up-comedy": "music-entertainment",
    "theatre": "music-entertainment",
    "concerts": "music-entertainment",
    "open-mic": "music-entertainment",
    # Adventure
    "trekking": "adventure",
    "cycling": "adventure",
    "kayaking": "adventure",
    "camping": "adventure",
    "rock-climbing": "adventure",
    "ziplining": "adventure",
    # Creative Experiences
    "pottery": "creative-experiences",
    "tufting": "creative-experiences",
    "painting": "creative-experiences",
    "crafts": "creative-experiences",
    "woodworking": "creative-experiences",
    "dance": "creative-experiences",
    # Adventure (motorsport / karting)
    "go-karting": "adventure",
    # Food
    "food-walks": "food",
    "cooking-classes": "food",
    "cafe-exploration": "food",
    "rooftop-dining": "food",
    # Nature
    "park-walks": "nature",
    "botanical-gardens": "nature",
    "lakeside-walks": "nature",
    # Wildlife
    "birdwatching": "wildlife",
    "nature-trails": "wildlife",
    # Heritage
    "heritage-walks": "heritage",
    "palaces-monuments": "heritage",
    # Culture
    "cultural-walks": "culture",
    "street-art": "culture",
    # Photography
    "photo-walks": "photography",
    "sunrise-photography": "photography",
    # Wellness
    "mindful-walks": "wellness",
    "yoga-meditation": "wellness",
    # Local Exploration
    "neighbourhood-walks": "local-exploration",
    "market-exploration": "local-exploration",
    # Science & Learning
    "science-museums": "science-learning",
    "planetarium": "science-learning",
}

ACTIVITY_LABELS: dict[str, str] = {
    "pub-activity": "pub activity",
    "nightlife": "nightlife",
    "karaoke": "karaoke",
    "board-games": "board games",
    "meetups": "meetups",
    "social-clubs": "social clubs",
    "group-activities": "group activities",
    "live-music": "live music",
    "stand-up-comedy": "stand-up comedy",
    "theatre": "theatre",
    "concerts": "concerts",
    "open-mic": "open mic",
    "trekking": "trekking",
    "cycling": "cycling",
    "kayaking": "kayaking",
    "camping": "camping",
    "rock-climbing": "rock climbing",
    "ziplining": "ziplining",
    "pottery": "pottery",
    "tufting": "tufting",
    "go-karting": "go-karting",
    "painting": "painting",
    "crafts": "crafts",
    "woodworking": "woodworking",
    "dance": "dance",
    "food-walks": "food walks",
    "cooking-classes": "cooking classes",
    "cafe-exploration": "cafe exploration",
    "rooftop-dining": "rooftop dining",
    "park-walks": "park walks",
    "botanical-gardens": "botanical gardens",
    "lakeside-walks": "lakeside walks",
    "birdwatching": "birdwatching",
    "nature-trails": "nature trails",
    "heritage-walks": "heritage walks",
    "palaces-monuments": "palaces & monuments",
    "cultural-walks": "cultural walks",
    "street-art": "street art",
    "photo-walks": "photography walks",
    "sunrise-photography": "sunrise photography",
    "mindful-walks": "mindful walks",
    "yoga-meditation": "yoga & meditation",
    "neighbourhood-walks": "neighbourhood walks",
    "market-exploration": "market exploration",
    "science-museums": "science museums",
    "planetarium": "planetarium",
}

ACTIVITY_SYNONYMS: dict[str, tuple[str, ...]] = {
    "pub-activity": ("pub", "pubs", "brewery", "breweries", "taproom", "bar", "bars", "drinks"),
    "nightlife": ("nightlife", "clubbing", "evening social", "lounge"),
    "karaoke": ("karaoke", "sing along"),
    "board-games": ("board game", "board games", "boardgame", "tabletop"),
    "meetups": ("meetup", "meetups", "meet people", "socialize"),
    "social-clubs": ("social club", "social clubs", "book club", "supper club"),
    "group-activities": ("group activity", "group activities", "team outing"),
    "live-music": ("live music", "acoustic", "gig", "gigs", "jazz", "band"),
    "stand-up-comedy": ("stand-up", "stand up", "comedy", "comedian", "comedy show"),
    "theatre": ("theatre", "theater", "play", "drama"),
    "concerts": ("concert", "concerts", "music festival"),
    "open-mic": ("open mic", "open-mic", "slam poetry"),
    "trekking": ("trek", "treks", "trekking", "hike", "hiking", "hill climb"),
    "cycling": ("cycle", "cycling", "bike ride", "bicycle"),
    "kayaking": ("kayak", "kayaking", "canoeing", "paddle", "water sport", "water sports"),
    "camping": ("camp", "camping", "overnight tent"),
    "rock-climbing": ("rock climbing", "bouldering", "climbing"),
    "ziplining": ("zipline", "ziplining", "zip line"),
    "go-karting": ("go karting", "go-karting", "gokarting", "go kart", "karting"),
    "pottery": (
        "pottery",
        "ceramic",
        "ceramics",
        "clay",
        "ceramic workshop",
        "clay workshop",
        "wheel throwing",
    ),
    "tufting": ("tufting", "rug tufting", "rug making", "punch needle"),
    "painting": ("paint", "painting", "watercolor", "watercolour", "sketching", "canvas"),
    "crafts": ("craft", "crafts", "diy workshop", "origami", "macrame"),
    "woodworking": ("woodworking", "carpentry"),
    "dance": ("dance", "dancing", "salsa"),
    "food-walks": ("food walk", "food walks", "street food", "breakfast walk"),
    "cooking-classes": ("cooking class", "cooking classes", "baking class", "culinary workshop"),
    "cafe-exploration": ("cafe", "cafes", "café", "cafés", "coffee", "filter coffee", "kaapi"),
    "rooftop-dining": ("rooftop", "rooftop dining", "skyline dining"),
    "park-walks": ("park", "parks"),
    "botanical-gardens": ("botanical", "garden", "gardens"),
    "lakeside-walks": ("lake", "lakes", "lakeside"),
    "birdwatching": ("bird", "birds", "birding", "birdwatching"),
    "heritage-walks": ("heritage walk", "heritage walks", "old bengaluru"),
    "palaces-monuments": ("palace", "palaces", "fort", "monument", "temple"),
    "street-art": ("street art", "mural", "murals", "graffiti"),
    "photo-walks": ("photo walk", "photography walk", "flower walk"),
    "yoga-meditation": ("yoga", "meditation", "breathwork", "pranayama"),
    "science-museums": ("science", "museum", "museums"),
    "planetarium": ("planetarium", "astronomy", "space", "stargazing", "star gazing"),
}

ADULT_RESTRICTED_ACTIVITIES: frozenset[str] = frozenset({"pub-activity", "nightlife"})

# Activity-specific nearest-match relationships (never treat broad category alone as sufficient).
ACTIVITY_RELATED_ACTIVITIES: dict[str, tuple[str, ...]] = {
    "pub-activity": (
        "nightlife",
        "live-music",
        "karaoke",
        "rooftop-dining",
        "social-clubs",
        "stand-up-comedy",
    ),
    "nightlife": ("pub-activity", "live-music", "karaoke", "rooftop-dining", "concerts"),
    "karaoke": ("live-music", "open-mic", "pub-activity", "nightlife"),
    "live-music": ("concerts", "open-mic", "karaoke", "nightlife", "pub-activity"),
    "stand-up-comedy": ("open-mic", "theatre", "live-music", "concerts"),
    "pottery": ("crafts", "painting", "woodworking"),
    "tufting": ("crafts", "painting", "woodworking"),
    "go-karting": ("motorsport",),
    "painting": ("crafts", "pottery", "street-art"),
    "kayaking": ("trekking", "cycling", "camping", "lakeside-walks"),
    "trekking": ("cycling", "rock-climbing", "camping", "nature-trails"),
    "cafe-exploration": ("food-walks", "rooftop-dining", "board-games", "social-clubs"),
    "yoga-meditation": ("mindful-walks", "park-walks", "lakeside-walks"),
}

ACTIVITY_RELATED_CATEGORIES: dict[str, tuple[str, ...]] = {
    "pub-activity": ("social-experiences", "music-entertainment"),
    "nightlife": ("social-experiences", "music-entertainment"),
    "karaoke": ("social-experiences", "music-entertainment"),
    "live-music": ("music-entertainment", "social-experiences"),
    "stand-up-comedy": ("music-entertainment", "social-experiences"),
    "pottery": ("creative-experiences", "culture"),
    "tufting": ("creative-experiences",),
    "go-karting": ("adventure",),
    "kayaking": ("adventure", "nature"),
    "trekking": ("adventure", "nature", "wildlife"),
    "cafe-exploration": ("food", "local-exploration"),
    "science-museums": ("science-learning", "culture"),
    "yoga-meditation": ("wellness", "nature"),
}


@dataclass(frozen=True)
class ActivityExtractionResult:
    """Extracted granular activities, implied parent categories, and human label."""

    activities: list[str]
    implied_categories: list[str]
    understood_label: str | None


def normalize_activity_text(text: str) -> str:
    """Normalize capitalization, punctuation, hyphenation, and simple plural suffixes."""
    cleaned = re.sub(r"[-_/]+", " ", text.lower())
    cleaned = re.sub(r"[^a-z0-9\s]", " ", cleaned)
    tokens: list[str] = []
    for tok in cleaned.split():
        if len(tok) > 4 and tok.endswith("ies"):
            tokens.append(f"{tok[:-3]}y")
        elif len(tok) > 4 and tok.endswith("es") and not tok.endswith("ses"):
            tokens.append(tok[:-2])
        elif len(tok) > 3 and tok.endswith("s") and not tok.endswith("ss"):
            tokens.append(tok[:-1])
        else:
            tokens.append(tok)
    return " ".join(tokens)


_STOP_CONVERSATION_PHRASES: frozenset[str] = frozenset(
    {
        "hi",
        "hello",
        "hey",
        "help",
        "ok",
        "okay",
        "thanks",
        "thank you",
        "yes",
        "no",
        "something different",
        "surprise me",
        "start over",
        "start fresh",
        "reset",
        "show preferences",
        "my preferences",
    }
)


def detect_explicit_activity_phrase(text: str) -> str | None:
    """Extract an explicit activity phrase even when absent from the static taxonomy."""
    stripped = re.sub(r"[?!.,]+$", "", text.strip())
    if not stripped:
        return None
    lower = stripped.lower()
    if lower in _STOP_CONVERSATION_PHRASES:
        return None
    # Strip common conversational lead-ins
    lead_in = re.match(
        r"^(?:i want to|i'd like to|looking for|show me|find me|"
        r"find|try|do|some|any|something)\s+(.+)$",
        lower,
    )
    candidate = lead_in.group(1).strip() if lead_in else lower
    # Pure constraint/location phrases should not become activity names
    if re.fullmatch(
        r"(?:under|below|max|around|about|near|in|within|for|with)?\s*"
        r"(?:₹|rs\.?)?\s*\d+(?:\s*(?:rupees|inr|hr|hrs|hour|hours|min|mins|minutes))?",
        candidate,
    ):
        return None
    if len(candidate) < 3 or len(candidate.split()) > 5:
        return None
    return candidate


def extract_activity_intent(text: str) -> ActivityExtractionResult:
    """Extract normalized granular activity tags and implied parent categories from text."""
    lower = text.strip().lower()
    norm_text = normalize_activity_text(text)
    matched_activities: list[str] = []
    for activity, synonyms in ACTIVITY_SYNONYMS.items():
        if any(
            re.search(rf"\b{re.escape(syn)}\b", lower)
            or re.search(rf"\b{re.escape(normalize_activity_text(syn))}\b", norm_text)
            for syn in synonyms
        ):
            matched_activities.append(activity)

    implied_cats = list(
        dict.fromkeys(
            ACTIVITY_TO_CATEGORY[a] for a in matched_activities if a in ACTIVITY_TO_CATEGORY
        )
    )
    label = ACTIVITY_LABELS.get(matched_activities[0]) if matched_activities else None
    return ActivityExtractionResult(
        activities=matched_activities,
        implied_categories=implied_cats,
        understood_label=label,
    )
