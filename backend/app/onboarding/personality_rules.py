"""Configurable definitions and weighted rules for the 9 CRAYZ personality types."""

from dataclasses import dataclass

PERSONALITY_RULE_VERSION = "v1"


@dataclass(frozen=True, slots=True)
class PersonalityDefinition:
    id: str
    display_name: str
    short_description: str
    template_description: str
    icon_name: str
    visual_theme: str
    associated_interests: tuple[str, ...]
    preferred_styles: tuple[str, ...]
    novelty_affinities: tuple[str, ...]
    social_affinities: tuple[str, ...]
    suggested_categories: tuple[str, ...]
    tie_order: int


PERSONALITY_DEFINITIONS: tuple[PersonalityDefinition, ...] = (
    PersonalityDefinition(
        id="NATURE_EXPLORER",
        display_name="Nature Explorer",
        short_description="Drawn to open canopies, morning trails, lakes, and living ecosystems.",
        template_description=(
            "You find inspiration in the outdoors and enjoy noticing details others might miss. "
            "Your next CRAYZ could take you somewhere familiar in a completely new way."
        ),
        icon_name="trees",
        visual_theme="forest",
        associated_interests=("nature", "wildlife", "photography"),
        preferred_styles=("DIY", "EASY", "MODERATE"),
        novelty_affinities=("BALANCED", "FAMILIAR"),
        social_affinities=("SOLO", "PARTNER", "PEACEFUL_PLACES"),
        suggested_categories=("nature", "wildlife", "photography"),
        tie_order=1,
    ),
    PersonalityDefinition(
        id="ADRENALINE_SEEKER",
        display_name="Adrenaline Seeker",
        short_description="Energized by steep climbs, active challenges, and bold outdoor grit.",
        template_description=(
            "You come alive when the trail gets steeper and the morning starts early. "
            "Your next CRAYZ rewards effort with unforgettable summit views and momentum."
        ),
        icon_name="mountain",
        visual_theme="lime",
        associated_interests=("adventure", "wildlife"),
        preferred_styles=("CHALLENGING", "MODERATE", "EXPERT", "DIY"),
        novelty_affinities=("ADVENTUROUS", "BALANCED"),
        social_affinities=("FRIENDS", "SOLO"),
        suggested_categories=("adventure", "nature", "wildlife"),
        tie_order=2,
    ),
    PersonalityDefinition(
        id="CULTURE_HUNTER",
        display_name="Culture Hunter",
        short_description="Curious about stories, living heritage, architecture, and local lore.",
        template_description=(
            "Every street, temple carving, and neighbourhood landmark holds a story waiting for "
            "you. Your next CRAYZ connects Bengaluru's past with its living culture."
        ),
        icon_name="landmark",
        visual_theme="forest",
        associated_interests=("heritage", "culture", "science-learning", "local-exploration"),
        preferred_styles=("DIY", "BOTH", "EASY"),
        novelty_affinities=("BALANCED", "FAMILIAR"),
        social_affinities=("SOLO", "FAMILY", "PARTNER"),
        suggested_categories=("heritage", "culture", "science-learning"),
        tie_order=3,
    ),
    PersonalityDefinition(
        id="CREATIVE_SOUL",
        display_name="Creative Soul",
        short_description="Inspired by craft, visual framing, music, and hands-on expression.",
        template_description=(
            "You notice light, texture, and rhythm wherever you go. Your next CRAYZ blends "
            "hands-on making, visual storytelling, and spaces that spark fresh ideas."
        ),
        icon_name="palette",
        visual_theme="sage",
        associated_interests=("creative-experiences", "photography", "music-entertainment"),
        preferred_styles=("HOSTED", "BOTH", "EASY"),
        novelty_affinities=("BALANCED", "ADVENTUROUS"),
        social_affinities=("SOLO", "SMALL_GROUPS", "FRIENDS"),
        suggested_categories=("creative-experiences", "photography", "music-entertainment"),
        tie_order=4,
    ),
    PersonalityDefinition(
        id="FOOD_WANDERER",
        display_name="Food Wanderer",
        short_description="Explores cities through filter coffee rituals, markets, and flavours.",
        template_description=(
            "To you, a city is best understood one breakfast counter and neighbourhood market "
            "at a time. Your next CRAYZ pairs local taste with unhurried discovery."
        ),
        icon_name="utensils",
        visual_theme="lime",
        associated_interests=("food", "local-exploration", "culture"),
        preferred_styles=("DIY", "BOTH", "EASY"),
        novelty_affinities=("FAMILIAR", "BALANCED"),
        social_affinities=("FRIENDS", "PARTNER", "FAMILY"),
        suggested_categories=("food", "local-exploration", "culture"),
        tie_order=5,
    ),
    PersonalityDefinition(
        id="SOCIAL_EXPLORER",
        display_name="Social Explorer",
        short_description="Thrives on shared energy, group sessions, and welcoming communities.",
        template_description=(
            "The best moments are the ones you share with friends or new faces. Your next CRAYZ "
            "brings people together around lively workshops, games, and shared curiosity."
        ),
        icon_name="users",
        visual_theme="sage",
        associated_interests=("social-experiences", "music-entertainment", "food"),
        preferred_styles=("HOSTED", "BOTH", "MODERATE"),
        novelty_affinities=("BALANCED", "ADVENTUROUS"),
        social_affinities=("FRIENDS", "NEW_PEOPLE", "COMFORTABLE_WITH_CROWDS"),
        suggested_categories=("social-experiences", "music-entertainment", "food"),
        tie_order=6,
    ),
    PersonalityDefinition(
        id="MINDFUL_WANDERER",
        display_name="Mindful Wanderer",
        short_description="Seeks calm mornings, restorative pockets, and unhurried presence.",
        template_description=(
            "You value space to breathe, quiet corners, and experiences that leave you restored "
            "rather than rushed. Your next CRAYZ turns simple hours into grounded calm."
        ),
        icon_name="heart-pulse",
        visual_theme="sage",
        associated_interests=("wellness", "nature"),
        preferred_styles=("EASY", "DIY"),
        novelty_affinities=("FAMILIAR", "BALANCED"),
        social_affinities=("SOLO", "PEACEFUL_PLACES"),
        suggested_categories=("wellness", "nature"),
        tie_order=7,
    ),
    PersonalityDefinition(
        id="CURIOUS_NOMAD",
        display_name="Curious Nomad",
        short_description="Open-minded explorer following curiosity across varied everyday worlds.",
        template_description=(
            "You follow curiosity wherever it leads without boxing yourself into one routine. "
            "Your next CRAYZ balances familiar comforts with fresh local discoveries."
        ),
        icon_name="compass",
        visual_theme="forest",
        associated_interests=("local-exploration", "science-learning", "culture"),
        preferred_styles=("BOTH", "DIY", "MODERATE"),
        novelty_affinities=("BALANCED",),
        social_affinities=("SOLO", "FRIENDS", "PARTNER"),
        suggested_categories=("local-exploration", "nature", "culture"),
        tie_order=8,
    ),
    PersonalityDefinition(
        id="WILDCARD_EXPLORER",
        display_name="Wildcard Explorer",
        short_description="Loves unexpected detours and surprising experiences within real limits.",
        template_description=(
            "Routine is your cue to try something left-field. Your next CRAYZ brings serendipity "
            "and surprise while staying grounded in your time and practical comfort."
        ),
        icon_name="sparkles",
        visual_theme="lime",
        associated_interests=("creative-experiences", "adventure", "science-learning"),
        preferred_styles=("BOTH", "HOSTED", "CHALLENGING"),
        novelty_affinities=("ADVENTUROUS",),
        social_affinities=("NEW_PEOPLE", "FRIENDS", "SOLO"),
        suggested_categories=("creative-experiences", "adventure", "local-exploration"),
        tie_order=9,
    ),
)

PERSONALITY_BY_ID: dict[str, PersonalityDefinition] = {
    item.id: item for item in PERSONALITY_DEFINITIONS
}
