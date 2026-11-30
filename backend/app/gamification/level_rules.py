"""Versioned Explorer level rules (levels-v1.0.0)."""

from __future__ import annotations

from app.gamification.xp_rules import LEVEL_DEFINITIONS, LevelProgress, compute_level_progress

LEVEL_POLICY_VERSION = "levels-v1.0.0"

LEVEL_CODE_MAP: dict[str, str] = {
    "Curious Soul": "CURIOUS_SOUL",
    "Explorer": "EXPLORER",
    "Adventurer": "ADVENTURER",
    "Trailblazer": "TRAILBLAZER",
    "Pathfinder": "PATHFINDER",
    "CRAYZ Legend": "CRAYZ_LEGEND",
}

__all__ = [
    "LEVEL_CODE_MAP",
    "LEVEL_DEFINITIONS",
    "LEVEL_POLICY_VERSION",
    "LevelProgress",
    "compute_level_progress",
]
