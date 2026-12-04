"""Granular activity taxonomy, synonym matching, and activity-specific nearest-match rules."""

from __future__ import annotations

import difflib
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
    "court-turf-sports": "social-experiences",
    # Music & Entertainment
    "live-music": "music-entertainment",
    "stand-up-comedy": "music-entertainment",
    "theatre": "music-entertainment",
    "private-cinema": "music-entertainment",
    "live-sports": "music-entertainment",
    "concerts": "music-entertainment",
    "open-mic": "music-entertainment",
    # Adventure
    "trekking": "adventure",
    "cycling": "adventure",
    "kayaking": "adventure",
    "swimming": "adventure",
    "boating": "adventure",
    "water-parks": "adventure",
    "camping": "adventure",
    "rock-climbing": "adventure",
    "ziplining": "adventure",
    "aerial-adventures": "adventure",
    "water-sports": "adventure",
    "paintball": "adventure",
    "wildlife-safari": "wildlife",
    "go-karting": "adventure",
    "motorsport": "adventure",
    # Creative Experiences
    "pottery": "creative-experiences",
    "tufting": "creative-experiences",
    "painting": "creative-experiences",
    "crafts": "creative-experiences",
    "woodworking": "creative-experiences",
    "dance": "creative-experiences",
    # Food
    "food-walks": "food",
    "cooking-classes": "food",
    "cafe-exploration": "food",
    "rooftop-dining": "food",
    # Nature
    "park-walks": "nature",
    "botanical-gardens": "nature",
    "lakeside-walks": "nature",
    "waterfalls": "nature",
    # Wildlife
    "birdwatching": "wildlife",
    "nature-trails": "wildlife",
    # Heritage
    "heritage-walks": "heritage",
    "palaces-monuments": "heritage",
    "temple-visits": "heritage",
    # Culture
    "cultural-walks": "culture",
    "street-art": "culture",
    # Photography
    "photo-walks": "photography",
    "sunrise-photography": "photography",
    # Wellness
    "mindful-walks": "wellness",
    "yoga-meditation": "wellness",
    "running": "wellness",
    # Heritage (additional)
    "fort-visits": "heritage",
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
    "court-turf-sports": "court & turf sports",
    "live-music": "live music",
    "stand-up-comedy": "stand-up comedy",
    "theatre": "theatre",
    "private-cinema": "private mini theatre",
    "live-sports": "live sports & spectator matches",
    "concerts": "concerts",
    "open-mic": "open mic",
    "trekking": "trekking",
    "cycling": "cycling",
    "kayaking": "kayaking",
    "swimming": "swimming",
    "boating": "boating",
    "water-parks": "water parks",
    "camping": "camping",
    "rock-climbing": "rock climbing",
    "ziplining": "ziplining",
    "pottery": "pottery",
    "tufting": "tufting",
    "go-karting": "go-karting",
    "motorsport": "motorsport",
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
    "waterfalls": "waterfalls",
    "birdwatching": "birdwatching",
    "nature-trails": "nature trails",
    "heritage-walks": "heritage walks",
    "palaces-monuments": "palaces & monuments",
    "temple-visits": "temple visits",
    "cultural-walks": "cultural walks",
    "street-art": "street art",
    "photo-walks": "photography walks",
    "sunrise-photography": "sunrise photography",
    "mindful-walks": "mindful walks",
    "yoga-meditation": "yoga & meditation",
    "running": "running & jogging",
    "fort-visits": "fort visits",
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
    "stand-up-comedy": (
        "stand-up",
        "stand up",
        "standup",
        "standup comedy",
        "comedy",
        "comedy club",
        "comedy night",
        "comedian",
        "comedy show",
        "improv",
        "roast",
        "crowd work",
    ),
    "theatre": ("theatre", "theater", "play", "drama"),
    "live-sports": (
        "live sports",
        "live match",
        "cricket match",
        "ipl",
        "ranji",
        "football match",
        "bengaluru fc",
        "isl",
        "kabaddi",
        "pro kabaddi",
        "hockey match",
        "horse racing",
        "stadium",
    ),
    "court-turf-sports": (
        "badminton",
        "pickleball",
        "padel",
        "box cricket",
        "cricket nets",
        "football turf",
        "turf",
        "squash",
        "basketball",
        "tennis",
        "volleyball",
        "sports arena",
        "rent a court",
        "play football",
        "play badminton",
    ),
    "private-cinema": (
        "private theatre",
        "private theater",
        "private movie",
        "private movie theatre",
        "private movie theater",
        "mini theatre",
        "mini theater",
        "mini movie theatre",
        "movie theatre",
        "movie theater",
        "private screening",
        "watch party",
    ),
    "concerts": ("concert", "concerts", "music festival"),
    "open-mic": ("open mic", "open-mic", "slam poetry"),
    "trekking": ("trek", "treks", "trekking", "hike", "hiking", "hill climb"),
    "cycling": ("cycle", "cycling", "bike ride", "bicycle"),
    "kayaking": ("kayak", "kayaking", "canoeing", "paddle"),
    "swimming": ("swimming", "swim", "lap pool", "pool swim"),
    "boating": ("boating", "boat ride", "coracle", "coracle ride"),
    "water-parks": ("water park", "water parks", "waterpark"),
    "camping": ("camp", "camping", "overnight tent"),
    "rock-climbing": ("rock climbing", "bouldering", "climbing", "rappelling"),
    "ziplining": ("zipline", "ziplining", "zip line", "giant swing", "sky cycling"),
    "go-karting": (
        "go karting",
        "go-karting",
        "gokarting",
        "go kart",
        "karting",
        "atv",
        "dirt bike",
    ),
    "motorsport": ("motorsport", "racing", "off-road", "4x4"),
    "aerial-adventures": (
        "microlight",
        "flying",
        "co-pilot",
        "paramotoring",
        "powered paragliding",
        "paragliding",
        "hot-air balloon",
        "helicopter",
    ),
    "water-sports": (
        "surfing",
        "rafting",
        "white-water rafting",
        "river rafting",
        "scuba",
        "scuba diving",
        "paddleboarding",
        "jet skiing",
    ),
    "paintball": ("paintball", "laser tag"),
    "wildlife-safari": ("wildlife safari", "tiger safari", "jeep safari", "boat safari", "safari"),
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
    "waterfalls": ("waterfall", "waterfalls", "falls"),
    "birdwatching": ("bird", "birds", "birding", "birdwatching"),
    "heritage-walks": ("heritage walk", "heritage walks", "old bengaluru"),
    "palaces-monuments": ("palace", "palaces", "monument", "monuments"),
    "fort-visits": ("fort", "forts", "fort visit"),
    "temple-visits": ("temple", "temples", "temple visit", "temple visits", "mandir", "shrine"),
    "running": ("run", "running", "jog", "jogging", "running trail", "morning run"),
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
    "pottery": ("crafts", "painting", "tufting", "woodworking"),
    "tufting": ("crafts", "painting", "pottery", "woodworking"),
    "go-karting": ("motorsport",),
    "motorsport": ("go-karting",),
    "swimming": ("kayaking", "boating", "water-parks"),
    "boating": ("kayaking", "lakeside-walks", "water-parks"),
    "water-parks": ("swimming", "kayaking", "boating"),
    "waterfalls": ("lakeside-walks", "nature-trails", "trekking"),
    "temple-visits": ("heritage-walks", "palaces-monuments", "fort-visits", "cultural-walks"),
    "palaces-monuments": ("heritage-walks", "fort-visits", "cultural-walks", "temple-visits"),
    "fort-visits": ("heritage-walks", "palaces-monuments", "trekking"),
    "running": ("park-walks", "lakeside-walks", "cycling", "trekking"),
    "painting": ("crafts", "pottery", "street-art"),
    "kayaking": ("boating", "swimming", "water-parks", "lakeside-walks"),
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
    "motorsport": ("adventure",),
    "swimming": ("adventure",),
    "boating": ("adventure", "nature"),
    "water-parks": ("adventure",),
    "waterfalls": ("nature", "adventure"),
    "temple-visits": ("heritage", "culture"),
    "palaces-monuments": ("heritage", "culture"),
    "fort-visits": ("heritage", "adventure"),
    "running": ("wellness", "nature"),
    "kayaking": ("adventure", "nature"),
    "trekking": ("adventure", "nature", "wildlife"),
    "cafe-exploration": ("food", "local-exploration"),
    "science-museums": ("science-learning", "culture"),
    "yoga-meditation": ("wellness", "nature"),
}


@dataclass(frozen=True)
class ThemeSpec:
    """Broad thematic intent with associated categories, related activities, and clarification."""

    slug: str
    label: str
    keywords: tuple[str, ...]
    categories: tuple[str, ...]
    related_activities: tuple[str, ...]
    clarification_question: str
    clarification_choices: tuple[str, ...]
    companion_mode: str | None = None


THEME_SPECS: tuple[ThemeSpec, ...] = (
    ThemeSpec(
        slug="water-sports",
        label="water sports",
        keywords=("water sport", "water sports", "watersports"),
        categories=("adventure",),
        related_activities=("kayaking", "boating", "swimming", "water-parks"),
        clarification_question="Which water sport would you like to try?",
        clarification_choices=("Kayaking", "Boating", "Swimming"),
    ),
    ThemeSpec(
        slug="water",
        label="water-related experiences",
        keywords=("water", "water activity", "water activities", "aquatic"),
        categories=("nature", "adventure", "wildlife"),
        related_activities=(
            "lakeside-walks",
            "kayaking",
            "boating",
            "waterfalls",
            "water-parks",
            "swimming",
            "birdwatching",
        ),
        clarification_question="What kind of water-related experience are you interested in?",
        clarification_choices=("Lakeside walks", "Kayaking", "Waterfalls", "Swimming"),
    ),
    ThemeSpec(
        slug="mountains",
        label="mountains & hills",
        keywords=("mountain", "mountains", "hilltop"),
        categories=("adventure", "nature"),
        related_activities=("trekking", "nature-trails"),
        clarification_question="Would you like a hill trek or a scenic nature walk?",
        clarification_choices=("Trekking", "Nature trails"),
    ),
    ThemeSpec(
        slug="art",
        label="art & creative experiences",
        keywords=("art", "arts", "artistic"),
        categories=("creative-experiences", "culture"),
        related_activities=("painting", "pottery", "tufting", "street-art", "crafts"),
        clarification_question="What kind of art experience are you in the mood for?",
        clarification_choices=("Street art", "Painting", "Pottery", "Tufting"),
    ),
    ThemeSpec(
        slug="music",
        label="music & entertainment",
        keywords=("music", "musical"),
        categories=("music-entertainment",),
        related_activities=("live-music", "concerts", "karaoke"),
        clarification_question="What kind of music experience would you like?",
        clarification_choices=("Live music", "Concerts", "Karaoke"),
    ),
    ThemeSpec(
        slug="animals",
        label="wildlife & animals",
        keywords=("animal", "animals", "fauna"),
        categories=("wildlife", "nature"),
        related_activities=("birdwatching", "nature-trails"),
        clarification_question="Would you like to explore birdwatching or nature trails?",
        clarification_choices=("Birdwatching", "Nature trails"),
    ),
    ThemeSpec(
        slug="history",
        label="history & heritage",
        keywords=("history", "historical"),
        categories=("heritage", "culture"),
        related_activities=("heritage-walks", "palaces-monuments", "cultural-walks"),
        clarification_question="Which heritage experience would you like to explore?",
        clarification_choices=("Heritage walks", "Palaces & monuments"),
    ),
    ThemeSpec(
        slug="spirituality",
        label="spiritual & mindful experiences",
        keywords=("spiritual", "spirituality", "devotional"),
        categories=("heritage", "wellness"),
        related_activities=("temple-visits", "yoga-meditation", "mindful-walks"),
        clarification_question="Would you like temple visits or mindful wellness experiences?",
        clarification_choices=("Temple visits", "Mindful walks"),
    ),
    ThemeSpec(
        slug="sports",
        label="sports & active outings",
        keywords=("sport", "sports", "athletic"),
        categories=("adventure", "wellness"),
        related_activities=("cycling", "trekking", "kayaking", "rock-climbing", "go-karting"),
        clarification_question="Which active sport or outdoor activity sounds best?",
        clarification_choices=("Cycling", "Trekking", "Kayaking", "Go-karting"),
    ),
    ThemeSpec(
        slug="relaxation",
        label="relaxing experiences",
        keywords=("relax", "relaxing", "relaxation", "chill", "calm", "unwind"),
        categories=("wellness", "nature"),
        related_activities=("mindful-walks", "lakeside-walks", "park-walks", "botanical-gardens"),
        clarification_question="Would you prefer a lakeside walk or a botanical garden?",
        clarification_choices=("Lakeside walks", "Botanical gardens", "Park walks"),
    ),
    ThemeSpec(
        slug="adventure",
        label="adventurous outings",
        keywords=("adventurous", "something adventurous", "thrill"),
        categories=("adventure", "wildlife"),
        related_activities=("trekking", "kayaking", "cycling", "rock-climbing"),
        clarification_question="What kind of adventure are you looking for?",
        clarification_choices=("Trekking", "Cycling", "Kayaking"),
    ),
    ThemeSpec(
        slug="romantic",
        label="romantic outings",
        keywords=("romantic", "something romantic", "date night", "couple outing"),
        categories=("nature", "food", "heritage"),
        related_activities=(
            "lakeside-walks",
            "rooftop-dining",
            "cafe-exploration",
            "heritage-walks",
        ),
        clarification_question="Would you like a scenic lakeside walk or heritage & coffee outing?",
        clarification_choices=("Lakeside walks", "Heritage walks", "Cafe exploration"),
        companion_mode="PARTNER",
    ),
    ThemeSpec(
        slug="educational",
        label="educational experiences",
        keywords=("educational", "something educational", "learning", "learn"),
        categories=("science-learning", "heritage", "culture"),
        related_activities=("science-museums", "planetarium", "heritage-walks"),
        clarification_question="Would you like a science museum, planetarium, or heritage tour?",
        clarification_choices=("Science museums", "Planetarium", "Heritage walks"),
    ),
    ThemeSpec(
        slug="family",
        label="family & children activities",
        keywords=("family", "family activity", "children", "kids", "something for children"),
        categories=("science-learning", "nature", "creative-experiences"),
        related_activities=("science-museums", "planetarium", "park-walks", "botanical-gardens"),
        clarification_question="Would you like a science museum, planetarium, or garden outing?",
        clarification_choices=("Science museums", "Planetarium", "Botanical gardens"),
        companion_mode="FAMILY",
    ),
)


def extract_theme_intent(text: str) -> ThemeSpec | None:
    """Detect a broad thematic request so it is not misclassified as an unknown activity."""
    lower = re.sub(r"[?!.,]+$", "", text.strip().lower())
    if not lower:
        return None
    for spec in THEME_SPECS:
        if any(re.search(rf"\b{re.escape(kw)}\b", lower) for kw in spec.keywords):
            return spec
    return None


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


_GENERIC_FILLER_PHRASES: frozenset[str] = frozenset(
    {
        "something",
        "anything",
        "somewhere",
        "anywhere",
        "places",
        "place",
        "things",
        "things to do",
        "activities",
        "activity",
        "spots",
        "options",
        "ideas",
        "recommendations",
    }
)


def _is_generic_filler(phrase: str) -> bool:
    cleaned = phrase.strip().lower()
    if not cleaned or cleaned in _GENERIC_FILLER_PHRASES:
        return True
    if " " not in cleaned:
        return any(
            difflib.SequenceMatcher(None, cleaned, target).ratio() >= 0.78
            for target in ("something", "anything", "somewhere", "anywhere")
        )
    return False


def detect_explicit_activity_phrase(text: str) -> str | None:
    """Extract an explicit activity phrase even when absent from the static taxonomy."""
    stripped = re.sub(r"[?!.,]+$", "", text.strip())
    if not stripped:
        return None
    lower = stripped.lower()
    if lower in _STOP_CONVERSATION_PHRASES:
        return None
    if extract_theme_intent(lower) is not None:
        return None
    # Strip trailing location prepositional clause unless it is a time-of-day phrase
    without_loc = re.sub(
        r"\s+\b(?:in|near|around|at)\s+(?!the\s+(?:morning|afternoon|evening)\b|night\b|noon\b)[a-z][a-z\s]{2,40}$",
        "",
        lower,
    ).strip()
    # Handle standalone location-only queries like "in basaveswara nagar" or "near koramangala"
    if re.fullmatch(
        r"(?:in|near|around|at)\s+(?!the\s+(?:morning|afternoon|evening)\b|night\b|noon\b)[a-z][a-z\s]{2,40}",
        lower,
    ):
        return None
    base = without_loc or lower
    # Strip common conversational lead-ins
    lead_in = re.match(
        r"^(?:i want to|i'd like to|looking for|show me|find me|"
        r"find|try|do|some|any|something|anything)\s+(.+)$",
        base,
    )
    candidate = lead_in.group(1).strip() if lead_in else base
    if _is_generic_filler(candidate):
        return None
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

    if "private-cinema" in matched_activities:
        matched_activities = [
            "private-cinema",
            *[a for a in matched_activities if a not in {"private-cinema", "theatre"}],
        ]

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
