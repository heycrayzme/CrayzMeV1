"""Unit tests for deterministic CRAYZ personality, completeness, and adaptive rules."""

from app.gamification.xp_rules import compute_level_progress
from app.onboarding.completeness import calculate_profile_completeness
from app.onboarding.personality import PersonalityInput, classify_crayz_personality
from app.onboarding.personality_rules import PERSONALITY_DEFINITIONS
from app.onboarding.question_rules import select_adaptive_questions


def test_personality_engine_is_deterministic_and_covers_all_personalities() -> None:
    assert len(PERSONALITY_DEFINITIONS) == 9

    sample = PersonalityInput(
        interests=("nature", "wildlife", "photography"),
        difficulty="MODERATE",
        experience_format="DIY",
        exploration_preference="BALANCED",
        companions=("SOLO",),
    )
    first = classify_crayz_personality(sample)
    second = classify_crayz_personality(sample)

    assert first == second
    assert first.primary_id == "NATURE_EXPLORER"
    assert first.primary_name == "Nature Explorer"
    assert first.secondary_id is not None
    assert first.rule_version == "v1"
    assert "You find inspiration in the outdoors" in first.template_description


def test_personality_engine_handles_empty_open_and_individual_archetypes() -> None:
    empty = classify_crayz_personality(PersonalityInput(interests=()))
    assert empty.primary_id == "CURIOUS_NOMAD"
    assert empty.secondary_id is None
    assert "INSUFFICIENT_PREFERENCE_SIGNAL" in empty.reason_codes

    adrenaline = classify_crayz_personality(
        PersonalityInput(
            interests=("adventure",),
            difficulty="CHALLENGING",
            exploration_preference="ADVENTUROUS",
        )
    )
    assert adrenaline.primary_id == "ADRENALINE_SEEKER"

    food = classify_crayz_personality(
        PersonalityInput(interests=("food",), exploration_preference="FAMILIAR")
    )
    assert food.primary_id == "FOOD_WANDERER"

    social = classify_crayz_personality(
        PersonalityInput(
            interests=("social-experiences",),
            companions=("NEW_PEOPLE",),
            experience_format="HOSTED",
        )
    )
    assert social.primary_id == "SOCIAL_EXPLORER"

    mindful = classify_crayz_personality(
        PersonalityInput(
            interests=("wellness",),
            difficulty="EASY",
            social_preferences=("PEACEFUL_PLACES",),
        )
    )
    assert mindful.primary_id == "MINDFUL_WANDERER"


def test_profile_completeness_weights_and_sensitive_exclusion() -> None:
    empty = calculate_profile_completeness(
        interests=[],
        open_to_anything=False,
        companions=[],
        preferred_duration_minutes=None,
        budget_min_minor=None,
        budget_max_minor=None,
        budget_scope=None,
        starting_city=None,
        transport=[],
        exploration_preference=None,
        experience_format=None,
    )
    assert empty.percentage == 0
    assert len(empty.missing_dimensions) == 8

    full = calculate_profile_completeness(
        interests=["nature"],
        open_to_anything=False,
        companions=["SOLO"],
        preferred_duration_minutes=120,
        budget_min_minor=0,
        budget_max_minor=50000,
        budget_scope="TOTAL_WITH_TRAVEL",
        starting_city="Bengaluru",
        transport=["METRO"],
        exploration_preference="BALANCED",
        experience_format="DIY",
    )
    assert full.percentage == 100
    assert full.missing_dimensions == ()

    flexible = calculate_profile_completeness(
        interests=[],
        open_to_anything=True,
        companions=["FLEXIBLE"],
        preferred_duration_minutes=None,
        budget_min_minor=None,
        budget_max_minor=None,
        budget_scope="FLEXIBLE",
        starting_city="Bengaluru",
        transport=["FLEXIBLE"],
        exploration_preference="ADVENTUROUS",
        experience_format="BOTH",
        skipped_sections=["time_budget_flexible"],
    )
    assert flexible.percentage == 100


def test_adaptive_questions_limit_and_level_thresholds() -> None:
    questions = select_adaptive_questions(
        interests=["photography", "food"],
        companions=["FAMILY"],
        transport=["PUBLIC_TRANSPORT"],
    )
    assert len(questions) == 2

    lvl_50 = compute_level_progress(50)
    assert lvl_50.current_level == "Curious Soul"
    assert lvl_50.next_level == "Explorer"
    assert lvl_50.xp_to_next_level == 50
    assert lvl_50.progress_percent == 50

    lvl_100 = compute_level_progress(100)
    assert lvl_100.current_level == "Explorer"
    assert lvl_100.next_level == "Adventurer"
