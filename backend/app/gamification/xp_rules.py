"""Deterministic XP and level threshold rules."""

from dataclasses import dataclass

ONBOARDING_XP_AMOUNT = 50
ONBOARDING_IDEMPOTENCY_KEY = "onboarding:first_completion"


@dataclass(frozen=True, slots=True)
class LevelDefinition:
    name: str
    required_xp: int


LEVEL_DEFINITIONS: tuple[LevelDefinition, ...] = (
    LevelDefinition(name="Curious Soul", required_xp=0),
    LevelDefinition(name="Explorer", required_xp=100),
    LevelDefinition(name="Adventurer", required_xp=500),
    LevelDefinition(name="Trailblazer", required_xp=1000),
    LevelDefinition(name="Pathfinder", required_xp=2500),
    LevelDefinition(name="CRAYZ Legend", required_xp=5000),
)


@dataclass(frozen=True, slots=True)
class LevelProgress:
    current_level: str
    current_level_min_xp: int
    next_level: str | None
    next_level_threshold: int | None
    xp_to_next_level: int
    progress_percent: int


def compute_level_progress(xp_balance: int) -> LevelProgress:
    """Compute level name, next threshold, and progress percentage deterministically."""
    safe_xp = max(0, xp_balance)
    current_idx = 0
    for idx, level in enumerate(LEVEL_DEFINITIONS):
        if safe_xp >= level.required_xp:
            current_idx = idx
        else:
            break

    current = LEVEL_DEFINITIONS[current_idx]
    if current_idx + 1 >= len(LEVEL_DEFINITIONS):
        return LevelProgress(
            current_level=current.name,
            current_level_min_xp=current.required_xp,
            next_level=None,
            next_level_threshold=None,
            xp_to_next_level=0,
            progress_percent=100,
        )

    nxt = LEVEL_DEFINITIONS[current_idx + 1]
    span = max(1, nxt.required_xp - current.required_xp)
    earned_in_tier = safe_xp - current.required_xp
    percent = min(100, max(0, round((earned_in_tier / span) * 100)))
    return LevelProgress(
        current_level=current.name,
        current_level_min_xp=current.required_xp,
        next_level=nxt.name,
        next_level_threshold=nxt.required_xp,
        xp_to_next_level=max(0, nxt.required_xp - safe_xp),
        progress_percent=percent,
    )
