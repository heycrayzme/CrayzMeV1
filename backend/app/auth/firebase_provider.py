"""Encapsulated authentication provider boundary with Firebase Admin SDK."""

import logging
import os
import threading
from datetime import UTC, datetime
from typing import Protocol

import firebase_admin
from firebase_admin import auth as firebase_auth
from firebase_admin import credentials
from firebase_admin import exceptions as firebase_exceptions

from app.auth.exceptions import (
    AuthDependencyUnavailableError,
    ExpiredTokenError,
    InvalidTokenError,
    RevokedTokenError,
    UnverifiedEmailError,
)
from app.auth.schemas import VerifiedExternalIdentity
from app.core.config import Settings

logger = logging.getLogger("crayzme.auth.provider")


class AuthIdentityProvider(Protocol):
    """Provider-agnostic interface for verifying bearer ID tokens and deleting identities."""

    def verify_id_token(
        self, token: str, *, check_revoked: bool = True
    ) -> VerifiedExternalIdentity: ...

    def delete_identity(self, external_subject: str) -> bool: ...


class FirebaseAuthProvider:
    """Official Firebase Admin SDK implementation of AuthIdentityProvider."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._lock = threading.Lock()
        self._app: firebase_admin.App | None = None

    def _get_or_init_app(self) -> firebase_admin.App:
        if not self._settings.enable_auth or not self._settings.firebase_project_id:
            raise AuthDependencyUnavailableError(
                "Firebase authentication is not enabled on this server."
            )

        if self._app is not None:
            return self._app

        with self._lock:
            if self._app is not None:
                return self._app

            if (
                self._settings.auth_emulator_enabled
                and self._settings.firebase_auth_emulator_host
                and self._settings.app_env != "production"
            ):
                os.environ["FIREBASE_AUTH_EMULATOR_HOST"] = (
                    self._settings.firebase_auth_emulator_host
                )

            app_name = f"crayzme-{self._settings.firebase_project_id}"
            try:
                self._app = firebase_admin.get_app(app_name)
                return self._app
            except ValueError:
                pass

            try:
                cred = (
                    credentials.Certificate(self._settings.google_application_credentials)
                    if self._settings.google_application_credentials
                    else credentials.ApplicationDefault()
                )
                self._app = firebase_admin.initialize_app(
                    cred,
                    options={"projectId": self._settings.firebase_project_id},
                    name=app_name,
                )
                return self._app
            except Exception as exc:
                logger.error(
                    "Failed to initialize Firebase Admin SDK",
                    extra={"error_class": exc.__class__.__name__},
                )
                raise AuthDependencyUnavailableError() from exc

    def verify_id_token(
        self, token: str, *, check_revoked: bool = True
    ) -> VerifiedExternalIdentity:
        if not token or len(token) > 16384:
            raise InvalidTokenError()

        firebase_app = self._get_or_init_app()

        try:
            decoded = firebase_auth.verify_id_token(
                token,
                app=firebase_app,
                check_revoked=check_revoked,
            )
        except firebase_auth.ExpiredIdTokenError as exc:
            raise ExpiredTokenError() from exc
        except firebase_auth.RevokedIdTokenError as exc:
            raise RevokedTokenError() from exc
        except (
            firebase_auth.InvalidIdTokenError,
            firebase_auth.CertificateFetchError,
            ValueError,
        ) as exc:
            if isinstance(exc, firebase_auth.CertificateFetchError):
                raise AuthDependencyUnavailableError() from exc
            raise InvalidTokenError() from exc
        except firebase_exceptions.FirebaseError as exc:
            logger.warning(
                "Firebase verification dependency error",
                extra={"error_class": exc.__class__.__name__},
            )
            raise AuthDependencyUnavailableError() from exc

        expected_project = self._settings.firebase_project_id
        if not expected_project or decoded.get("aud") != expected_project:
            raise InvalidTokenError("Token audience does not match this Firebase project.")

        uid = decoded.get("uid") or decoded.get("sub")
        if not uid or not isinstance(uid, str):
            raise InvalidTokenError()

        firebase_claim = decoded.get("firebase") or {}
        sign_in_provider = (
            firebase_claim.get("sign_in_provider") if isinstance(firebase_claim, dict) else None
        )
        if sign_in_provider != "google.com":
            raise InvalidTokenError("Only Google sign-in is supported in this release.")

        email_verified = bool(decoded.get("email_verified", False))
        email = decoded.get("email")
        if not email_verified or not email:
            raise UnverifiedEmailError()

        auth_time_raw = decoded.get("auth_time")
        auth_time = (
            datetime.fromtimestamp(int(auth_time_raw), tz=UTC)
            if isinstance(auth_time_raw, int | float)
            else None
        )

        return VerifiedExternalIdentity(
            provider="firebase_google",
            provider_project_id=expected_project,
            external_subject=uid,
            email=str(email),
            email_verified=True,
            display_name=str(decoded["name"]) if decoded.get("name") else None,
            picture_url=str(decoded["picture"]) if decoded.get("picture") else None,
            auth_time=auth_time,
            sign_in_provider=sign_in_provider,
        )

    def delete_identity(self, external_subject: str) -> bool:
        """Delete the external Firebase user record; returns False on transient failure."""
        try:
            firebase_app = self._get_or_init_app()
            firebase_auth.delete_user(external_subject, app=firebase_app)
            return True
        except firebase_auth.UserNotFoundError:
            return True
        except Exception as exc:
            logger.warning(
                "External Firebase user deletion failed; local durable deletion retained",
                extra={"error_class": exc.__class__.__name__},
            )
            return False
