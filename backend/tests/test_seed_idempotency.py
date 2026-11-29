"""Tests for idempotent Day 1 seeding and unverified candidate safety."""

from app.models.catalogue import Category, Experience
from app.models.enums import PublicationStatus, VerificationStatus
from app.seeds.seed_data import seed_initial_catalogue
from sqlalchemy import func, select
from sqlalchemy.orm import Session


def test_seed_script_is_idempotent_and_keeps_candidates_unpublished(db_session: Session) -> None:
    first_run = seed_initial_catalogue(db_session)
    assert first_run["categories_created"] == 13
    assert first_run["candidates_created"] == 15
    assert first_run["achievements_created"] == 1

    second_run = seed_initial_catalogue(db_session)
    assert second_run["categories_created"] == 0
    assert second_run["candidates_created"] == 0
    assert second_run["category_links_created"] == 0
    assert second_run["achievements_created"] == 0

    total_categories = db_session.scalar(select(func.count(Category.id)))
    total_experiences = db_session.scalar(select(func.count(Experience.id)))
    published_count = db_session.scalar(
        select(func.count(Experience.id)).where(
            Experience.publication_status == PublicationStatus.PUBLISHED.value
        )
    )
    verified_count = db_session.scalar(
        select(func.count(Experience.id)).where(
            Experience.verification_status == VerificationStatus.VERIFIED.value
        )
    )

    assert total_categories == 13
    assert total_experiences == 15
    assert published_count == 0
    assert verified_count == 0
