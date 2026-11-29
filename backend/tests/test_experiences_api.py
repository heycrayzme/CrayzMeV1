"""Tests for experience detail lookup and removal of unrestricted catalogue browsing."""

from app.models.enums import PublicationStatus, VerificationStatus
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.fixtures.catalogue_fixtures import create_synthetic_category, create_synthetic_experience


def test_unrestricted_experiences_listing_is_removed(client: TestClient) -> None:
    response = client.get("/api/v1/experiences")
    assert response.status_code == 410
    assert response.json()["error"]["code"] == "unrestricted_catalogue_disabled"


def test_experience_detail_lookup_and_unpublished_exclusion(
    client: TestClient, db_session: Session
) -> None:
    nature = create_synthetic_category(db_session, slug="nature", name="Nature")
    create_synthetic_experience(
        db_session,
        slug="verified-walk",
        title="Verified Botanical Walk",
        categories=[nature],
    )
    create_synthetic_experience(
        db_session,
        slug="secret-draft-walk",
        publication_status=PublicationStatus.DRAFT.value,
        verification_status=VerificationStatus.PENDING.value,
        categories=[nature],
    )
    db_session.commit()

    ok_response = client.get("/api/v1/experiences/verified-walk")
    assert ok_response.status_code == 200
    detail = ok_response.json()
    assert detail["slug"] == "verified-walk"
    assert detail["title"] == "Verified Botanical Walk"
    assert "diy_instructions" in detail
    assert "audit_events" not in detail

    draft_response = client.get("/api/v1/experiences/secret-draft-walk")
    assert draft_response.status_code == 404

    missing_response = client.get("/api/v1/experiences/does-not-exist")
    assert missing_response.status_code == 404


def test_experiences_rejects_invalid_slug_parameter(client: TestClient) -> None:
    bad_slug = client.get("/api/v1/experiences/INVALID_SLUG!")
    assert bad_slug.status_code == 422
    assert bad_slug.json()["error"]["code"] == "validation_error"
