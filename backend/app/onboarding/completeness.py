"""Deterministic profile completeness calculator (Step B9)."""

from dataclasses import dataclass

COMPLETENESS_WEIGHTS: dict[str, int] = {
    "interests": 25,
    "companions": 10,
    "time_budget": 15,
    "budget": 15,
    "starting_city": 10,
    "transport": 10,
    "novelty_preference": 10,
    "experience_format": 5,
}


@dataclass(frozen=True, slots=True)
class CompletenessResult:
    percentage: int
    completed_dimensions: tuple[str, ...]
    missing_dimensions: tuple[str, ...]
    suggested_next_action: str | None


def calculate_profile_completeness(
    *,
    interests: list[str] | tuple[str, ...],
    open_to_anything: bool,
    companions: list[str] | tuple[str, ...],
    preferred_duration_minutes: int | None,
    budget_min_minor: int | None,
    budget_max_minor: int | None,
    budget_scope: str | None,
    starting_city: str | None,
    transport: list[str] | tuple[str, ...],
    exploration_preference: str | None,
    experience_format: str | None,
    skipped_sections: list[str] | tuple[str, ...] = (),
) -> CompletenessResult:
    """
    Calculate deterministic completeness (0-100) from practical preference dimensions.
    Excludes accessibility, exact address, marketing consent, and demographics.
    """
    skipped = set(skipped_sections)
    checks = {
        "interests": (len(interests) > 0 or open_to_anything) and "interests" not in skipped,
        "companions": len(companions) > 0 and "companions" not in skipped,
        "time_budget": (preferred_duration_minutes is not None or "time_budget_flexible" in skipped)
        and "time_budget" not in skipped,
        "budget": (
            budget_min_minor is not None
            or budget_max_minor is not None
            or budget_scope == "FLEXIBLE"
        )
        and "budget" not in skipped,
        "starting_city": bool(starting_city and starting_city.strip()),
        "transport": len(transport) > 0 and "transport" not in skipped,
        "novelty_preference": exploration_preference is not None and "novelty" not in skipped,
        "experience_format": experience_format is not None and "experience_format" not in skipped,
    }

    completed = tuple(dim for dim, ok in checks.items() if ok)
    missing = tuple(dim for dim, ok in checks.items() if not ok)
    percentage = sum(COMPLETENESS_WEIGHTS[dim] for dim in completed)

    suggested = (
        f"Add your {missing[0].replace('_', ' ')} preference to sharpen recommendations."
        if missing
        else None
    )

    return CompletenessResult(
        percentage=percentage,
        completed_dimensions=completed,
        missing_dimensions=missing,
        suggested_next_action=suggested,
    )
