"""Deterministic achievement definitions and qualification rules (ach-v1.0.0)."""

from __future__ import annotations

from dataclasses import dataclass

ACHIEVEMENT_RULE_VERSION = "ach-v1.0.0"

FIRST_ACHIEVEMENT_CODE = "CRAYZ_JOURNEY_BEGINS"
FIRST_ACHIEVEMENT_TITLE = "CRAYZ Journey Begins"
FIRST_ACHIEVEMENT_DESCRIPTION = (
    "You have discovered your exploration personality and taken your first step beyond routine."
)


@dataclass(frozen=True, slots=True)
class AchievementDefinitionSpec:
    code: str
    title: str
    description: str
    criteria_summary: str
    icon_key: str
    achievement_category: str
    rule_type: str
    threshold: int = 1
    category_slug: str | None = None


CATEGORY_ACHIEVEMENT_SPECS: tuple[tuple[str, str, str, str], ...] = (
    ("NATURE_LOVER", "Nature Lover", "nature", "Complete 5 unique verified nature experiences."),
    (
        "ADVENTURE_SEEKER",
        "Adventure Seeker",
        "adventure",
        "Complete 5 unique verified adventure experiences.",
    ),
    (
        "HERITAGE_HUNTER",
        "Heritage Hunter",
        "heritage",
        "Complete 5 unique verified heritage experiences.",
    ),
    (
        "CULTURE_EXPLORER",
        "Culture Explorer",
        "culture",
        "Complete 5 unique verified culture experiences.",
    ),
    (
        "PHOTOGRAPHY_EXPLORER",
        "Photography Explorer",
        "photography",
        "Complete 5 unique verified photography experiences.",
    ),
    ("FOOD_WANDERER", "Food Wanderer", "food", "Complete 5 unique verified food experiences."),
    (
        "MINDFUL_WANDERER",
        "Mindful Wanderer",
        "wellness",
        "Complete 5 unique verified wellness experiences.",
    ),
    (
        "CREATIVE_SOUL",
        "Creative Soul",
        "creative-experiences",
        "Complete 5 unique verified creative experiences.",
    ),
    (
        "LOCAL_EXPLORER",
        "Local Explorer",
        "local-exploration",
        "Complete 5 unique verified local exploration experiences.",
    ),
    (
        "WILDLIFE_EXPLORER",
        "Wildlife Explorer",
        "wildlife",
        "Complete 5 unique verified wildlife experiences.",
    ),
    (
        "MUSIC_ENTHUSIAST",
        "Music Enthusiast",
        "music-entertainment",
        "Complete 5 unique verified music and entertainment experiences.",
    ),
    (
        "SOCIAL_EXPLORER",
        "Social Explorer",
        "social-experiences",
        "Complete 5 unique verified social experiences.",
    ),
    (
        "CURIOUS_MIND",
        "Curious Mind",
        "science-learning",
        "Complete 5 unique verified science and learning experiences.",
    ),
)

ACHIEVEMENT_SPECS: tuple[AchievementDefinitionSpec, ...] = (
    AchievementDefinitionSpec(
        code=FIRST_ACHIEVEMENT_CODE,
        title=FIRST_ACHIEVEMENT_TITLE,
        description=FIRST_ACHIEVEMENT_DESCRIPTION,
        criteria_summary="Complete CRAYZME onboarding for the first time.",
        icon_key="curiosity",
        achievement_category="ONBOARDING",
        rule_type="ONBOARDING",
        threshold=1,
    ),
    AchievementDefinitionSpec(
        code="FIRST_CRAYZ",
        title="First CRAYZ",
        description="Earned your very first verified lifetime Passport stamp.",
        criteria_summary="Earn 1 active lifetime Passport stamp.",
        icon_key="stamp",
        achievement_category="MILESTONE",
        rule_type="STAMP_COUNT",
        threshold=1,
    ),
    *[
        AchievementDefinitionSpec(
            code=code,
            title=title,
            description=f"Explored {slug.replace('-', ' ')} deeply with 5 verified stamps.",
            criteria_summary=criteria,
            icon_key=slug,
            achievement_category="CATEGORY",
            rule_type="CATEGORY_STAMPS",
            threshold=5,
            category_slug=slug,
        )
        for code, title, slug, criteria in CATEGORY_ACHIEVEMENT_SPECS
    ],
    AchievementDefinitionSpec(
        code="WILDCARD_HERO",
        title="Wildcard Hero",
        description="Stepped outside your comfort zone on 3 verified Wildcards.",
        criteria_summary="Complete 3 unique verified Wildcard experiences.",
        icon_key="wildcard",
        achievement_category="WILDCARD",
        rule_type="WILDCARD_COUNT",
        threshold=3,
    ),
    AchievementDefinitionSpec(
        code="BEYOND_ROUTINE",
        title="Beyond Routine",
        description="Earned verified stamps across 5 distinct categories.",
        criteria_summary="Explore 5 distinct verified primary categories.",
        icon_key="diversity-5",
        achievement_category="DIVERSITY",
        rule_type="CATEGORY_DIVERSITY",
        threshold=5,
    ),
    AchievementDefinitionSpec(
        code="CURIOUS_NOMAD",
        title="Curious Nomad",
        description="Earned verified stamps across 10 distinct categories.",
        criteria_summary="Explore 10 distinct verified primary categories.",
        icon_key="diversity-10",
        achievement_category="DIVERSITY",
        rule_type="CATEGORY_DIVERSITY",
        threshold=10,
    ),
    AchievementDefinitionSpec(
        code="EVERY_KIND_OF_CRAYZ",
        title="Every Kind of CRAYZ",
        description="Earned verified stamps across all 13 primary categories.",
        criteria_summary="Explore all 13 initial primary categories.",
        icon_key="diversity-13",
        achievement_category="DIVERSITY",
        rule_type="CATEGORY_DIVERSITY",
        threshold=13,
    ),
    AchievementDefinitionSpec(
        code="CRAYZ_10",
        title="10 Verified Stamps",
        description="Collected 10 active lifetime Passport stamps.",
        criteria_summary="Earn 10 active lifetime Passport stamps.",
        icon_key="milestone-10",
        achievement_category="MILESTONE",
        rule_type="STAMP_COUNT",
        threshold=10,
    ),
    AchievementDefinitionSpec(
        code="CRAYZ_25",
        title="25 Verified Stamps",
        description="Collected 25 active lifetime Passport stamps.",
        criteria_summary="Earn 25 active lifetime Passport stamps.",
        icon_key="milestone-25",
        achievement_category="MILESTONE",
        rule_type="STAMP_COUNT",
        threshold=25,
    ),
    AchievementDefinitionSpec(
        code="CRAYZ_50",
        title="50 Verified Stamps",
        description="Collected 50 active lifetime Passport stamps.",
        criteria_summary="Earn 50 active lifetime Passport stamps.",
        icon_key="milestone-50",
        achievement_category="MILESTONE",
        rule_type="STAMP_COUNT",
        threshold=50,
    ),
    AchievementDefinitionSpec(
        code="CRAYZ_100",
        title="100 Verified Stamps",
        description="Collected 100 active lifetime Passport stamps.",
        criteria_summary="Earn 100 active lifetime Passport stamps.",
        icon_key="milestone-100",
        achievement_category="MILESTONE",
        rule_type="STAMP_COUNT",
        threshold=100,
    ),
    AchievementDefinitionSpec(
        code="REDISCOVERER",
        title="Rediscoverer",
        description="Returned to a favorite experience 3 verified times.",
        criteria_summary="Complete 3 valid verified visits to the same experience.",
        icon_key="repeat",
        achievement_category="REPEAT",
        rule_type="REPEAT_VISITS",
        threshold=3,
    ),
    AchievementDefinitionSpec(
        code="FOUNDING_EXPLORER",
        title="Founding Explorer",
        description="Part of the beginning — among Bengaluru's first 1,000 CRAYZME explorers.",
        criteria_summary="Qualify for the Founding Explorer 1000 launch campaign.",
        icon_key="founding-explorer",
        achievement_category="CAMPAIGN",
        rule_type="CAMPAIGN_ENTITLEMENT",
        threshold=1,
    ),
)

ACHIEVEMENT_SPEC_BY_CODE: dict[str, AchievementDefinitionSpec] = {
    s.code: s for s in ACHIEVEMENT_SPECS
}
