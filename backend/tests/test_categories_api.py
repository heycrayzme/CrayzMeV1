"""Tests for public category endpoints."""

from app.models.enums import PublicationStatus, VerificationStatus
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.fixtures.catalogue_fixtures import create_synthetic_category, create_synthetic_experience


def test_list_categories_orders_active_and_excludes_inactive(
    client: TestClient, db_session: Session
) -> None:
    nature = create_synthetic_category(
        db_session, slug="nature", name="Nature", display_order=1, is_active=True
    )
    create_synthetic_category(
        db_session, slug="adventure", name="Adventure", display_order=2, is_active=True
    )
    create_synthetic_category(
        db_session, slug="hidden", name="Hidden", display_order=3, is_active=False
    )

    create_synthetic_experience(
        db_session,
        slug="published-nature-walk",
        publication_status=PublicationStatus.PUBLISHED.value,
        verification_status=VerificationStatus.VERIFIED.value,
        categories=[nature],
    )
    create_synthetic_experience(
        db_session,
        slug="draft-nature-walk",
        publication_status=PublicationStatus.DRAFT.value,
        verification_status=VerificationStatus.PENDING.value,
        categories=[nature],
    )
    db_session.commit()

    response = client.get("/api/v1/categories")
    assert response.status_code == 200
    body = response.json()
    assert body["total_items"] == 2
    assert [item["slug"] for item in body["items"]] == ["nature", "adventure"]
    assert body["items"][0]["published_experience_count"] == 1
    assert body["items"][1]["published_experience_count"] == 0
