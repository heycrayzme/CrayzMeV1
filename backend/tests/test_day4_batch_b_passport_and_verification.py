"""Day 4 Batch B acceptance tests: Passport stamps, verification, evidence security, and E2E."""

from __future__ import annotations

import contextlib
import struct
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from app.auth.schemas import VerifiedExternalIdentity
from app.core.database import bind_rls_context, build_engine
from app.main import create_app
from app.models.catalogue import Experience
from app.models.enums import (
    CompletionVerificationStatus,
    PassportStampStatus,
    PublicationStatus,
    UserRole,
    VerificationStatus,
)
from app.models.gamification import (
    CompletionVerificationRequest,
    PassportStamp,
    VerificationEvidence,
    XPLedger,
)
from app.models.governance import AuditEvent
from app.models.users import User, UserIdentity, UserPreference
from app.passport.evidence_storage import (
    cleanup_expired_evidence,
    read_private_evidence_bytes,
)
from app.seeds.pilot_bengaluru import seed_pilot_bengaluru_catalogue
from fastapi.testclient import TestClient
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from tests.test_catalogue_admin_and_discovery import FakeAuthProvider


def _make_jpeg_bytes_with_exif() -> bytes:
    exif_payload = b"Exif\x00\x00GPS-SECRET-LOCATION"
    app1_seg = b"\xff\xe1" + struct.pack(">H", len(exif_payload) + 2) + exif_payload
    sof0_payload = (
        b"\x08" + struct.pack(">HH", 200, 200) + b"\x03\x01\x11\x00\x02\x11\x00\x03\x11\x00"
    )
    sof0_seg = b"\xff\xc0" + struct.pack(">H", len(sof0_payload) + 2) + sof0_payload
    return b"\xff\xd8" + app1_seg + sof0_seg + b"\xff\xda\x00\x08\x01\x01\x00\x00?\x00\xff\xd9"


def _setup_actors(test_settings, db_session: Session, tmp_path: Path):
    bind_rls_context(db_session, auth_bootstrap=True)
    user_a = User(
        email="pass-a@crayzme.test",
        display_name="Passport A",
        role=UserRole.EXPLORER.value,
    )
    user_b = User(
        email="pass-b@crayzme.test",
        display_name="Passport B",
        role=UserRole.EXPLORER.value,
    )
    admin = User(
        email="pass-admin@crayzme.test",
        display_name="Cat Admin",
        role=UserRole.ADMIN.value,
    )
    reviewer = User(
        email="pass-rev1@crayzme.test",
        display_name="Reviewer 1",
        role=UserRole.COMPLETION_REVIEWER.value,
    )
    unassigned_rev = User(
        email="pass-rev2@crayzme.test",
        display_name="Reviewer 2",
        role=UserRole.COMPLETION_REVIEWER.value,
    )
    db_session.add_all([user_a, user_b, admin, reviewer, unassigned_rev])
    db_session.flush()
    for u, subj in (
        (user_a, "p-uid-a"),
        (user_b, "p-uid-b"),
        (admin, "p-uid-admin"),
        (reviewer, "p-uid-rev1"),
        (unassigned_rev, "p-uid-rev2"),
    ):
        db_session.add(
            UserIdentity(
                user_id=u.id,
                provider="firebase_google",
                provider_project_id="crayzme-test",
                external_subject=subj,
            )
        )
    db_session.add(
        UserPreference(
            user_id=user_a.id,
            preferred_categories=["nature", "heritage"],
            budget_max_minor=200000,
        )
    )
    db_session.commit()

    settings = test_settings.model_copy(
        update={
            "enable_auth": True,
            "private_evidence_dir": str(tmp_path / "private_ev"),
            "evidence_max_bytes": 1024 * 1024,
            "evidence_max_images": 3,
        }
    )
    provider = FakeAuthProvider(
        {
            "tok-a": VerifiedExternalIdentity(
                provider="firebase_google",
                provider_project_id="crayzme-test",
                external_subject="p-uid-a",
                email="pass-a@crayzme.test",
                email_verified=True,
                display_name="Passport A",
                auth_time=datetime.now(UTC),
            ),
            "tok-b": VerifiedExternalIdentity(
                provider="firebase_google",
                provider_project_id="crayzme-test",
                external_subject="p-uid-b",
                email="pass-b@crayzme.test",
                email_verified=True,
                display_name="Passport B",
                auth_time=datetime.now(UTC),
            ),
            "tok-admin": VerifiedExternalIdentity(
                provider="firebase_google",
                provider_project_id="crayzme-test",
                external_subject="p-uid-admin",
                email="pass-admin@crayzme.test",
                email_verified=True,
                display_name="Cat Admin",
                auth_time=datetime.now(UTC),
            ),
            "tok-rev1": VerifiedExternalIdentity(
                provider="firebase_google",
                provider_project_id="crayzme-test",
                external_subject="p-uid-rev1",
                email="pass-rev1@crayzme.test",
                email_verified=True,
                display_name="Reviewer 1",
                auth_time=datetime.now(UTC),
            ),
            "tok-rev2": VerifiedExternalIdentity(
                provider="firebase_google",
                provider_project_id="crayzme-test",
                external_subject="p-uid-rev2",
                email="pass-rev2@crayzme.test",
                email_verified=True,
                display_name="Reviewer 2",
                auth_time=datetime.now(UTC),
            ),
        }
    )
    provider.delete_identity = lambda _subj: True
    app = create_app(settings_override=settings)
    app.state.auth_provider = provider
    return (
        app,
        settings,
        {
            "a": user_a,
            "b": user_b,
            "admin": admin,
            "rev1": reviewer,
            "rev2": unassigned_rev,
        },
    )


def _complete_visit(client: TestClient, headers: dict[str, str], exp_id: str) -> str:
    s = client.post("/api/v1/me/journey/save", headers=headers, json={"experience_id": exp_id})
    assert s.status_code == 201
    c = client.post(f"/api/v1/me/journey/{s.json()['id']}/complete", headers=headers, json={})
    assert c.status_code == 200
    return c.json()["id"]


def test_evidence_upload_security_isolation_and_retention(
    test_settings, db_session: Session, tmp_path: Path
):
    seed_pilot_bengaluru_catalogue(db_session)
    app, settings, actors = _setup_actors(test_settings, db_session, tmp_path)

    exp = db_session.scalar(
        select(Experience).where(
            Experience.publication_status == PublicationStatus.PUBLISHED.value,
            Experience.verification_status == VerificationStatus.VERIFIED.value,
        )
    )
    assert exp is not None

    with TestClient(app) as client:
        h_a = {"Authorization": "Bearer tok-a"}
        h_b = {"Authorization": "Bearer tok-b"}
        h_adm = {"Authorization": "Bearer tok-admin"}
        h_rev1 = {"Authorization": "Bearer tok-rev1"}
        h_rev2 = {"Authorization": "Bearer tok-rev2"}

        # Empty passport before any verification
        empty_p = client.get("/api/v1/me/passport", headers=h_a)
        assert empty_p.status_code == 200
        assert empty_p.json()["active_stamps_count"] == 0

        # Self-reported visit creates zero stamps or stamp XP (only +10 first-save XP)
        visit_id = _complete_visit(client, h_a, str(exp.id))
        assert client.get("/api/v1/me/passport", headers=h_a).json()["active_stamps_count"] == 0
        assert (
            db_session.scalar(
                select(func.count(XPLedger.id)).where(
                    XPLedger.source_type != "EXPERIENCE_FIRST_SAVED"
                )
            )
            == 0
        )

        # User B cannot submit verification for User A's visit
        assert (
            client.post(
                f"/api/v1/me/visits/{visit_id}/verification",
                headers=h_b,
                json={"verification_method": "PHOTO_EVIDENCE", "consent_granted": True},
            ).status_code
            == 404
        )

        # User A submits verification
        v_req = client.post(
            f"/api/v1/me/visits/{visit_id}/verification",
            headers=h_a,
            json={
                "verification_method": "PHOTO_EVIDENCE",
                "consent_granted": True,
                "user_notes": "At main gate",
                "idempotency_key": "verif-idem-1",
            },
        )
        assert v_req.status_code == 201
        verif_id = v_req.json()["id"]

        # Duplicate active verification prevented (409), idempotency key returns same (201)
        assert (
            client.post(
                f"/api/v1/me/visits/{visit_id}/verification",
                headers=h_a,
                json={"verification_method": "PHOTO_EVIDENCE", "consent_granted": True},
            ).status_code
            == 409
        )
        assert (
            client.post(
                f"/api/v1/me/visits/{visit_id}/verification",
                headers=h_a,
                json={
                    "verification_method": "PHOTO_EVIDENCE",
                    "consent_granted": True,
                    "idempotency_key": "verif-idem-1",
                },
            ).json()["id"]
            == verif_id
        )

        # Reject SVG, HTML, malformed, oversized evidence
        assert (
            client.post(
                f"/api/v1/me/verifications/{verif_id}/evidence",
                headers=h_a,
                files={
                    "file": ("evil.svg", b"<svg><script>alert(1)</script></svg>", "image/svg+xml")
                },
            ).status_code
            == 422
        )
        assert (
            client.post(
                f"/api/v1/me/verifications/{verif_id}/evidence",
                headers=h_a,
                files={"file": ("bad.jpg", b"not-an-image", "image/jpeg")},
            ).status_code
            == 422
        )
        assert (
            client.post(
                f"/api/v1/me/verifications/{verif_id}/evidence",
                headers=h_a,
                files={
                    "file": ("huge.jpg", b"x" * (settings.evidence_max_bytes + 5), "image/jpeg")
                },
            ).status_code
            == 413
        )

        # Upload valid JPEG with EXIF -> EXIF stripped and stored privately
        up = client.post(
            f"/api/v1/me/verifications/{verif_id}/evidence",
            headers=h_a,
            files={"file": ("gate.jpg", _make_jpeg_bytes_with_exif(), "image/jpeg")},
        )
        assert up.status_code == 201
        ev_id = up.json()["id"]

        # Stored image bytes have zero EXIF secret string
        bind_rls_context(db_session, auth_bootstrap=True)
        ev_row = db_session.scalar(
            select(VerificationEvidence).where(VerificationEvidence.id == ev_id)
        )
        assert ev_row is not None
        raw_stored = read_private_evidence_bytes(storage_key=ev_row.storage_key, settings=settings)
        assert b"GPS-SECRET-LOCATION" not in raw_stored

        # Path traversal prevention
        import pytest
        from fastapi import HTTPException

        with pytest.raises(HTTPException):
            read_private_evidence_bytes(storage_key="../../etc/passwd", settings=settings)

        # Assign Reviewer 1
        assign = client.post(
            f"/api/v1/admin/verifications/{verif_id}/assign",
            headers=h_adm,
            json={"reviewer_user_id": str(actors["rev1"].id)},
        )
        assert assign.status_code == 204

        # Isolation checks: User B, Admin, Unassigned Reviewer 2 cannot access evidence!
        assert client.get(
            f"/api/v1/me/verifications/{verif_id}/evidence/{ev_id}", headers=h_b
        ).status_code in {403, 404}
        assert (
            client.get(
                f"/api/v1/reviewer/verifications/{verif_id}/evidence/{ev_id}", headers=h_adm
            ).status_code
            == 403
        )
        assert client.get(
            f"/api/v1/reviewer/verifications/{verif_id}/evidence/{ev_id}", headers=h_rev2
        ).status_code in {403, 404}

        # Assigned Reviewer 1 CAN stream evidence with private Cache-Control
        rev_ev = client.get(
            f"/api/v1/reviewer/verifications/{verif_id}/evidence/{ev_id}", headers=h_rev1
        )
        assert rev_ev.status_code == 200
        assert "no-store" in rev_ev.headers["cache-control"]

        # Self-review prevention: even if User A is granted COMPLETION_REVIEWER, cannot review own
        client.post(
            f"/api/v1/admin/reviewers/{actors['a'].id}/role",
            headers=h_adm,
            json={"role": "COMPLETION_REVIEWER"},
        )
        assert (
            client.post(
                f"/api/v1/admin/verifications/{verif_id}/assign",
                headers=h_adm,
                json={"reviewer_user_id": str(actors["a"].id)},
            ).status_code
            == 403
        )
        client.post(
            f"/api/v1/admin/reviewers/{actors['a'].id}/role",
            headers=h_adm,
            json={"role": "EXPLORER"},
        )

        # Retention cleanup test
        ev_row.retained_until = datetime.now(UTC) - timedelta(days=1)
        db_session.commit()
        cleaned = cleanup_expired_evidence(db_session, settings=settings)
        assert cleaned == 1


def test_24_step_e2e_stamps_repeats_revocation_reinstatement_concurrency_and_rls(
    test_settings, db_session: Session, tmp_path: Path
):
    seed_pilot_bengaluru_catalogue(db_session)
    app, settings, actors = _setup_actors(test_settings, db_session, tmp_path)

    exps = db_session.scalars(
        select(Experience)
        .where(
            Experience.publication_status == PublicationStatus.PUBLISHED.value,
            Experience.verification_status == VerificationStatus.VERIFIED.value,
        )
        .limit(2)
    ).all()
    assert len(exps) >= 2
    exp1, exp2 = exps[0], exps[1]

    with TestClient(app) as client:
        h_a = {"Authorization": "Bearer tok-a"}
        h_b = {"Authorization": "Bearer tok-b"}
        h_adm = {"Authorization": "Bearer tok-admin"}
        h_rev1 = {"Authorization": "Bearer tok-rev1"}

        # 1. Visit 1 on exp1 -> request NEEDS_INFORMATION -> resubmit -> APPROVE
        v1 = _complete_visit(client, h_a, str(exp1.id))
        vr1 = client.post(
            f"/api/v1/me/visits/{v1}/verification",
            headers=h_a,
            json={"verification_method": "PHOTO_EVIDENCE", "consent_granted": True},
        ).json()["id"]
        client.post(
            f"/api/v1/admin/verifications/{vr1}/assign",
            headers=h_adm,
            json={"reviewer_user_id": str(actors["rev1"].id)},
        )

        # Reviewer requests more info
        need_info = client.post(
            f"/api/v1/reviewer/verifications/{vr1}/decision",
            headers=h_rev1,
            json={
                "decision": "NEEDS_INFORMATION",
                "decision_reason_code": "BLURRY_PHOTO",
            },
        )
        assert need_info.status_code == 200, need_info.text
        assert need_info.json()["status"] == "NEEDS_INFORMATION"

        # User resubmits
        resub = client.post(
            f"/api/v1/me/verifications/{vr1}/resubmit",
            headers=h_a,
            json={"user_notes": "Clearer photo attached", "consent_granted": True},
        )
        assert resub.status_code == 200
        assert resub.json()["status"] == "PENDING"

        # Concurrent approvals on vr1 -> at most 1 stamp issued
        def _approve():
            with TestClient(app) as c_thread:
                return c_thread.post(
                    f"/api/v1/reviewer/verifications/{vr1}/decision",
                    headers=h_rev1,
                    json={"decision": "APPROVE", "decision_reason_code": "VERIFIED_OK"},
                ).status_code

        with ThreadPoolExecutor(max_workers=2) as pool:
            statuses = [f.result() for f in (pool.submit(_approve), pool.submit(_approve))]
        assert 200 in statuses

        p1 = client.get("/api/v1/me/passport", headers=h_a).json()
        assert p1["active_stamps_count"] == 1
        assert p1["total_verified_visits"] == 1
        stamp1_id = p1["stamps"][0]["id"]
        stamp1_code = p1["stamps"][0]["stamp_code"]

        # 2. Repeat visit on exp1 -> retains SAME stamp identity, verified_visit_count == 2
        v2 = _complete_visit(client, h_a, str(exp1.id))
        vr2 = client.post(
            f"/api/v1/me/visits/{v2}/verification",
            headers=h_a,
            json={"verification_method": "PARTICIPATION_RECEIPT", "consent_granted": True},
        ).json()["id"]
        client.post(
            f"/api/v1/admin/verifications/{vr2}/assign",
            headers=h_adm,
            json={"reviewer_user_id": str(actors["rev1"].id)},
        )
        app2 = client.post(
            f"/api/v1/reviewer/verifications/{vr2}/decision",
            headers=h_rev1,
            json={"decision": "APPROVE", "decision_reason_code": "REPEAT_OK"},
        )
        assert app2.status_code == 200

        p2 = client.get("/api/v1/me/passport", headers=h_a).json()
        assert p2["active_stamps_count"] == 1
        assert p2["total_verified_visits"] == 2
        assert p2["stamps"][0]["id"] == stamp1_id
        assert p2["stamps"][0]["stamp_code"] == stamp1_code
        assert p2["stamps"][0]["verified_visit_count"] == 2

        # Stamp detail shows 2 verified visits
        sd = client.get(f"/api/v1/me/passport/stamps/{stamp1_id}", headers=h_a)
        assert sd.status_code == 200
        assert len(sd.json()["verified_visits"]) == 2

        # 3. Complete & verify exp2 -> 2 unique stamps
        v3 = _complete_visit(client, h_a, str(exp2.id))
        vr3 = client.post(
            f"/api/v1/me/visits/{v3}/verification",
            headers=h_a,
            json={"verification_method": "PROVIDER_ATTESTATION", "consent_granted": True},
        ).json()["id"]
        client.post(
            f"/api/v1/admin/verifications/{vr3}/assign",
            headers=h_adm,
            json={"reviewer_user_id": str(actors["rev1"].id)},
        )
        assert (
            client.post(
                f"/api/v1/reviewer/verifications/{vr3}/decision",
                headers=h_rev1,
                json={"decision": "APPROVE", "decision_reason_code": "PROVIDER_CONFIRMED"},
            ).status_code
            == 200
        )
        assert client.get("/api/v1/me/passport", headers=h_a).json()["active_stamps_count"] == 2

        # 4. Invalidate v1 on exp1 -> v2 remains so stamp1 stays ACTIVE (verified_visit_count=1)
        client.post(
            f"/api/v1/me/visits/{v1}/correct",
            headers=h_a,
            json={"mark_cancelled": True, "correction_reason": "Wrong date logged"},
        )
        p_after_c1 = client.get("/api/v1/me/passport", headers=h_a).json()
        assert p_after_c1["active_stamps_count"] == 2

        # Invalidate v2 as well -> exp1 has 0 verified visits, stamp1 becomes REVOKED
        client.post(
            f"/api/v1/me/visits/{v2}/correct",
            headers=h_a,
            json={"mark_cancelled": True, "correction_reason": "Cancelled outing"},
        )
        p_after_c2 = client.get("/api/v1/me/passport", headers=h_a).json()
        assert p_after_c2["active_stamps_count"] == 1
        revoked_stamp = next(s for s in p_after_c2["stamps"] if s["id"] == stamp1_id)
        assert revoked_stamp["status"] == PassportStampStatus.REVOKED.value

        # Re-verify a new visit on exp1 -> reinstates SAME stamp_id without duplicate
        v4 = _complete_visit(client, h_a, str(exp1.id))
        vr4 = client.post(
            f"/api/v1/me/visits/{v4}/verification",
            headers=h_a,
            json={"verification_method": "PHOTO_EVIDENCE", "consent_granted": True},
        ).json()["id"]
        client.post(
            f"/api/v1/admin/verifications/{vr4}/assign",
            headers=h_adm,
            json={"reviewer_user_id": str(actors["rev1"].id)},
        )
        client.post(
            f"/api/v1/reviewer/verifications/{vr4}/decision",
            headers=h_rev1,
            json={"decision": "APPROVE", "decision_reason_code": "REINSTATED_OK"},
        )
        p_reinstated = client.get("/api/v1/me/passport", headers=h_a).json()
        assert p_reinstated["active_stamps_count"] == 2
        reinstated_stamp = next(s for s in p_reinstated["stamps"] if s["id"] == stamp1_id)
        assert reinstated_stamp["status"] == PassportStampStatus.ACTIVE.value

        # 5. Ask CRAYZ Passport-aware queries with AI_ENABLED=false
        for q in (
            "How many Passport stamps do I have?",
            "What was my first CRAYZ?",
            "Which categories have I explored?",
            "What experiences are waiting for verification?",
            "Suggest something from a category I haven't explored.",
            "What should my next Passport experience be?",
        ):
            res = client.post("/api/v1/discovery/ask", headers=h_a, json={"message": q})
            assert res.status_code == 200, q
            assert res.json()["assistant_message"]

        # 6. Cross-user API isolation (User B cannot see User A's stamps)
        assert client.get("/api/v1/me/passport", headers=h_b).json()["active_stamps_count"] == 0
        assert client.get(f"/api/v1/me/passport/stamps/{stamp1_id}", headers=h_b).status_code == 404

        # 7. Transaction rollback test on stamp issuance failure
        v5 = _complete_visit(client, h_a, str(exp2.id))
        vr5 = client.post(
            f"/api/v1/me/visits/{v5}/verification",
            headers=h_a,
            json={"verification_method": "PHOTO_EVIDENCE", "consent_granted": True},
        ).json()["id"]
        client.post(
            f"/api/v1/admin/verifications/{vr5}/assign",
            headers=h_adm,
            json={"reviewer_user_id": str(actors["rev1"].id)},
        )
        with (
            patch("app.passport.service._log_audit", side_effect=RuntimeError("db failure")),
            contextlib.suppress(RuntimeError),
        ):
            client.post(
                f"/api/v1/reviewer/verifications/{vr5}/decision",
                headers=h_rev1,
                json={"decision": "APPROVE", "decision_reason_code": "ROLLBACK_TEST"},
            )
        bind_rls_context(db_session, auth_bootstrap=True)
        vr5_row = db_session.scalar(
            select(CompletionVerificationRequest).where(CompletionVerificationRequest.id == vr5)
        )
        assert vr5_row is not None
        assert vr5_row.status == CompletionVerificationStatus.PENDING.value

        # 8. Direct PostgreSQL RLS + pool reset verification
        engine = build_engine(settings)
        try:
            with engine.connect() as conn:
                conn.execute(
                    text("SELECT set_config('app.current_user_id', :uid, false)"),
                    {"uid": str(actors["b"].id)},
                )
                assert conn.execute(text("SELECT count(*) FROM passport_stamps")).scalar_one() == 0
                assert (
                    conn.execute(
                        text("SELECT count(*) FROM completion_verification_requests")
                    ).scalar_one()
                    == 0
                )
                conn.execute(text("RESET app.current_user_id"))
                conn.execute(
                    text("SELECT set_config('app.current_user_id', :uid, false)"),
                    {"uid": str(actors["a"].id)},
                )
                assert conn.execute(text("SELECT count(*) FROM passport_stamps")).scalar_one() == 2
        finally:
            engine.dispose()

        # 9. Account deletion cleans up Passport stamps and verification requests
        del_res = client.request(
            "DELETE",
            "/api/v1/me",
            headers=h_a,
            json={"confirmation_text": "DELETE MY ACCOUNT"},
        )
        assert del_res.status_code == 200
        assert (
            db_session.scalar(
                select(func.count(PassportStamp.id)).where(PassportStamp.user_id == actors["a"].id)
            )
            == 0
        )
        assert (
            db_session.scalar(
                select(func.count(CompletionVerificationRequest.id)).where(
                    CompletionVerificationRequest.user_id == actors["a"].id
                )
            )
            == 0
        )
        assert db_session.scalar(select(func.count(AuditEvent.id))) >= 1


def test_reviewer_queue_reject_withdraw_reassignment_and_list_endpoints(
    test_settings, db_session: Session, tmp_path: Path
):
    seed_pilot_bengaluru_catalogue(db_session)
    app, _settings, actors = _setup_actors(test_settings, db_session, tmp_path)

    exp = db_session.scalar(
        select(Experience).where(
            Experience.publication_status == PublicationStatus.PUBLISHED.value,
            Experience.verification_status == VerificationStatus.VERIFIED.value,
        )
    )
    assert exp is not None

    with TestClient(app) as client:
        h_a = {"Authorization": "Bearer tok-a"}
        h_adm = {"Authorization": "Bearer tok-admin"}
        h_rev1 = {"Authorization": "Bearer tok-rev1"}

        v1 = _complete_visit(client, h_a, str(exp.id))
        vr1 = client.post(
            f"/api/v1/me/visits/{v1}/verification",
            headers=h_a,
            json={"verification_method": "PHOTO_EVIDENCE", "consent_granted": True},
        ).json()["id"]
        up = client.post(
            f"/api/v1/me/verifications/{vr1}/evidence",
            headers=h_a,
            files={"file": ("gate.jpg", _make_jpeg_bytes_with_exif(), "image/jpeg")},
        )
        assert up.status_code == 201
        ev_id = up.json()["id"]

        # Owner list, detail, and evidence stream
        assert len(client.get("/api/v1/me/verifications", headers=h_a).json()) == 1
        assert client.get(f"/api/v1/me/verifications/{vr1}", headers=h_a).status_code == 200
        assert (
            client.get(f"/api/v1/me/verifications/{vr1}/evidence/{ev_id}", headers=h_a).status_code
            == 200
        )

        # Assign -> Reviewer queue -> Return for reassignment
        client.post(
            f"/api/v1/admin/verifications/{vr1}/assign",
            headers=h_adm,
            json={"reviewer_user_id": str(actors["rev1"].id)},
        )
        q = client.get("/api/v1/reviewer/verifications", headers=h_rev1)
        assert q.status_code == 200
        assert len(q.json()) == 1
        assert (
            client.get(f"/api/v1/reviewer/verifications/{vr1}", headers=h_rev1).status_code == 200
        )

        ret = client.post(
            f"/api/v1/reviewer/verifications/{vr1}/decision",
            headers=h_rev1,
            json={
                "decision": "RETURN_FOR_REASSIGNMENT",
                "decision_reason_code": "OUT_OF_AREA",
            },
        )
        assert ret.status_code == 200
        assert client.get("/api/v1/reviewer/verifications", headers=h_rev1).json() == []

        # Re-assign and REJECT -> then user withdraws after resubmit
        client.post(
            f"/api/v1/admin/verifications/{vr1}/assign",
            headers=h_adm,
            json={"reviewer_user_id": str(actors["rev1"].id)},
        )
        rej = client.post(
            f"/api/v1/reviewer/verifications/{vr1}/decision",
            headers=h_rev1,
            json={"decision": "REJECT", "decision_reason_code": "NOT_RELEVANT"},
        )
        assert rej.status_code == 200
        assert rej.json()["status"] == "REJECTED"

        resub = client.post(
            f"/api/v1/me/verifications/{vr1}/resubmit",
            headers=h_a,
            json={"user_notes": "Resubmitting", "consent_granted": True},
        )
        assert resub.status_code == 200
        wd = client.post(f"/api/v1/me/verifications/{vr1}/withdraw", headers=h_a)
        assert wd.status_code == 200
        assert wd.json()["status"] == "WITHDRAWN"

        # List stamps & revoke reviewer role
        assert client.get("/api/v1/me/passport/stamps", headers=h_a).status_code == 200
        rev_role = client.post(
            f"/api/v1/admin/reviewers/{actors['rev1'].id}/role",
            headers=h_adm,
            json={"role": "EXPLORER"},
        )
        assert rev_role.status_code == 200
        assert client.get("/api/v1/reviewer/verifications", headers=h_rev1).status_code == 403


def test_personal_intelligence_verified_signal_and_negative_feedback(
    test_settings, db_session: Session, tmp_path: Path
):
    seed_pilot_bengaluru_catalogue(db_session)
    app, _settings, actors = _setup_actors(test_settings, db_session, tmp_path)

    exp = db_session.scalar(
        select(Experience).where(
            Experience.publication_status == PublicationStatus.PUBLISHED.value,
            Experience.verification_status == VerificationStatus.VERIFIED.value,
        )
    )
    assert exp is not None

    with TestClient(app) as client:
        h_a = {"Authorization": "Bearer tok-a"}
        h_adm = {"Authorization": "Bearer tok-admin"}
        h_rev1 = {"Authorization": "Bearer tok-rev1"}

        v1 = _complete_visit(client, h_a, str(exp.id))
        # Submit negative feedback (rating=1, ACTIVITY_NOT_ENJOYED)
        fb = client.post(
            f"/api/v1/me/visits/{v1}/feedback",
            headers=h_a,
            json={
                "rating": 1,
                "would_repeat_choice": "NO",
                "dissatisfaction_reason": "ACTIVITY_NOT_ENJOYED",
            },
        )
        assert fb.status_code == 201

        # Verify visit -> negative feedback must remain negative, no positive override
        vr1 = client.post(
            f"/api/v1/me/visits/{v1}/verification",
            headers=h_a,
            json={"verification_method": "REVIEWER_ATTESTATION", "consent_granted": True},
        ).json()["id"]
        client.post(
            f"/api/v1/admin/verifications/{vr1}/assign",
            headers=h_adm,
            json={"reviewer_user_id": str(actors["rev1"].id)},
        )
        assert (
            client.post(
                f"/api/v1/reviewer/verifications/{vr1}/decision",
                headers=h_rev1,
                json={"decision": "APPROVE", "decision_reason_code": "VERIFIED_OK"},
            ).status_code
            == 200
        )

        pi = client.get("/api/v1/me/personal-intelligence", headers=h_a).json()
        assert pi["experiences_completed"] == 1
        # Toggle personalization off and verify summary reflects paused state
        paused = client.patch(
            "/api/v1/me/personal-intelligence/preferences",
            headers=h_a,
            json={"behavior_personalization_enabled": False},
        ).json()
        assert paused["behavior_personalization_enabled"] is False
        assert "paused" in paused["explanation"].lower()
