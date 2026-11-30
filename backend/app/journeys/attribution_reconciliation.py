"""Read-only historical attribution reconciliation dry-run classifier."""

from __future__ import annotations

from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import bind_rls_context
from app.models.discovery import DiscoveryRequest, Recommendation
from app.models.journeys import ExperienceVisit, Journey


@dataclass(slots=True)
class HistoricalAttributionReport:
    total_journeys: int = 0
    journeys_with_recommendation_id: int = 0
    total_visits: int = 0
    visits_with_recommendation_id: int = 0
    classifications: dict[str, int] = field(default_factory=dict)
    items: list[dict[str, str]] = field(default_factory=list)


def run_historical_attribution_dry_run(db: Session) -> HistoricalAttributionReport:
    """Classify journeys & visits with NULL recommendation_id without modifying records."""
    bind_rls_context(db, auth_bootstrap=True)
    journeys = db.scalars(select(Journey)).all()
    visits = db.scalars(select(ExperienceVisit)).all()

    report = HistoricalAttributionReport(
        total_journeys=len(journeys),
        journeys_with_recommendation_id=sum(1 for j in journeys if j.recommendation_id is not None),
        total_visits=len(visits),
        visits_with_recommendation_id=sum(1 for v in visits if v.recommendation_id is not None),
    )

    counts: dict[str, int] = {
        "RELIABLY_ATTRIBUTABLE": 0,
        "AMBIGUOUS_ATTRIBUTION": 0,
        "DIRECTLY_SELECTED": 0,
        "RETROSPECTIVE": 0,
        "UNKNOWN_ORIGIN": 0,
    }

    for j in journeys:
        if j.recommendation_id is not None:
            continue
        if j.source_context == "EXPERIENCE_DETAIL":
            cls = "DIRECTLY_SELECTED"
        else:
            candidates = db.scalars(
                select(Recommendation)
                .join(DiscoveryRequest, DiscoveryRequest.id == Recommendation.discovery_request_id)
                .where(
                    DiscoveryRequest.user_id == j.user_id,
                    Recommendation.experience_id == j.experience_id,
                    Recommendation.created_at <= j.created_at,
                )
            ).all()
            if len(candidates) == 1:
                cls = "RELIABLY_ATTRIBUTABLE"
            elif len(candidates) > 1:
                cls = "AMBIGUOUS_ATTRIBUTION"
            else:
                cls = "UNKNOWN_ORIGIN"
        counts[cls] += 1
        report.items.append({"entity": "journey", "id": str(j.id), "classification": cls})

    for v in visits:
        if v.recommendation_id is not None:
            continue
        if v.is_retrospective or v.completion_source == "RETROSPECTIVE":
            cls = "RETROSPECTIVE"
        else:
            cls = "UNKNOWN_ORIGIN"
        counts[cls] += 1
        report.items.append({"entity": "visit", "id": str(v.id), "classification": cls})

    report.classifications = counts
    return report
