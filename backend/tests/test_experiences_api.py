"""Tests for public experience listing, filtering, pagination, and detail lookup."""

from app.models.catalogue import Provider
from app.models.enums import (
    ExperienceType,
    ProviderEligibilityStatus,
    PublicationStatus,
    VerificationStatus,
)
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.fixtures.catalogue_fixtures import create_synthetic_category, create_synthetic_experience


def test_experiences_endpoint_returns_empty_list_when_none_published(
    client: TestClient, db_session: Session
) -> None:
    nature = create_synthetic_category(db_session, slug="nature", name="Nature")
    create_synthetic_experience(
        db_session,
        slug="draft-place",
        publication_status=PublicationStatus.DRAFT.value,
        verification_status=VerificationStatus.PENDING.value,
        categories=[nature],
    )
    create_synthetic_experience(
        db_session,
        slug="review-place",
        publication_status=PublicationStatus.REVIEW_REQUIRED.value,
        verification_status=VerificationStatus.NEEDS_REVIEW.value,
        categories=[nature],
    )
    create_synthetic_experience(
        db_session,
        slug="verified-unpublished",
        publication_status=PublicationStatus.VERIFIED.value,
        verification_status=VerificationStatus.VERIFIED.value,
        categories=[nature],
    )
    db_session.commit()

    response = client.get("/api/v1/experiences")
    assert response.status_code == 200
    body = response.json()
    assert body["items"] == []
    assert body["pagination"]["total_items"] == 0
    assert body["pagination"]["total_pages"] == 0


def test_experiences_listing_filters_and_paginates_safely(
    client: TestClient, db_session: Session
) -> None:
    nature = create_synthetic_category(db_session, slug="nature", name="Nature", display_order=1)
    heritage = create_synthetic_category(
        db_session, slug="heritage", name="Heritage", display_order=2
    )

    create_synthetic_experience(
        db_session,
        slug="pub-nature-1",
        title="Published Nature 1",
        experience_type=ExperienceType.DIY.value,
        categories=[nature],
    )
    eligible_provider = Provider(
        name="Test Hosted Provider",
        eligibility_status=ProviderEligibilityStatus.ELIGIBLE.value,
    )
    db_session.add(eligible_provider)
    db_session.flush()

    exp2 = create_synthetic_experience(
        db_session,
        slug="pub-nature-2",
        title="Published Nature 2",
        experience_type=ExperienceType.HOSTED.value,
        categories=[nature],
    )
    exp2.provider_id = eligible_provider.id
    db_session.flush()
    create_synthetic_experience(
        db_session,
        slug="pub-heritage-1",
        title="Published Heritage 1",
        experience_type=ExperienceType.DIY.value,
        categories=[heritage],
    )
    create_synthetic_experience(
        db_session,
        slug="archived-nature",
        publication_status=PublicationStatus.ARCHIVED.value,
        verification_status=VerificationStatus.VERIFIED.value,
        categories=[nature],
    )
    db_session.commit()

    page_1 = client.get("/api/v1/experiences?page=1&page_size=2")
    assert page_1.status_code == 200
    data_1 = page_1.json()
    assert len(data_1["items"]) == 2
    assert data_1["pagination"] == {
        "page": 1,
        "page_size": 2,
        "total_items": 3,
        "total_pages": 2,
    }

    filtered = client.get("/api/v1/experiences?category=nature&experience_type=DIY")
    assert filtered.status_code == 200
    filtered_data = filtered.json()
    assert [item["slug"] for item in filtered_data["items"]] == ["pub-nature-1"]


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


def test_experiences_rejects_invalid_query_and_slug_parameters(client: TestClient) -> None:
    bad_page = client.get("/api/v1/experiences?page=0")
    assert bad_page.status_code == 422
    assert bad_page.json()["error"]["code"] == "validation_error"

    bad_size = client.get("/api/v1/experiences?page_size=200")
    assert bad_size.status_code == 422

    bad_slug = client.get("/api/v1/experiences/Invalid_Slug!")
    assert bad_slug.status_code == 422
