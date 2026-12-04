"""Application configuration management with strict production validation."""

from functools import lru_cache
from typing import Annotated, Literal
from urllib.parse import urlparse

from pydantic import AliasChoices, Field, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

AppEnvironment = Literal["development", "test", "staging", "production"]

_DEV_DB_MARKERS = ("crayzme_local_dev_only", "localhost", "127.0.0.1")


class Settings(BaseSettings):
    """Typed application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        populate_by_name=True,
    )

    app_name: str = Field(default="CRAYZME API", min_length=1, max_length=100)
    app_env: AppEnvironment = Field(default="development")
    api_host: str = Field(default="127.0.0.1", min_length=1)
    api_port: int = Field(default=8000, ge=1, le=65535)

    database_url: str = Field(
        default="postgresql+psycopg://crayzme_app:crayzme_local_dev_only@127.0.0.1:5434/crayzme_v1_dev",
        min_length=1,
    )
    db_pool_size: int = Field(default=5, ge=1, le=50)
    db_max_overflow: int = Field(default=10, ge=0, le=50)

    allowed_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:3000", "http://127.0.0.1:3000"]
    )
    trusted_hosts: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["localhost", "127.0.0.1", "testserver"]
    )

    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(default="INFO")
    enable_api_docs: bool = Field(default=False)

    # Firebase Authentication & Registration Configuration (Day 2+)
    firebase_project_id: str | None = Field(default=None)
    google_application_credentials: str | None = Field(default=None)
    enable_auth: bool = Field(
        default=False,
        validation_alias=AliasChoices("ENABLE_AUTH", "AUTH_ENABLED"),
    )
    enable_public_registration: bool = Field(
        default=False,
        validation_alias=AliasChoices("ENABLE_PUBLIC_REGISTRATION", "PUBLIC_REGISTRATION_ENABLED"),
    )
    auth_emulator_enabled: bool = Field(default=False)
    firebase_auth_emulator_host: str | None = Field(default=None)
    auth_rate_limit_per_minute: int = Field(default=30, ge=1, le=1000)
    recent_auth_max_age_seconds: int = Field(default=300, ge=30, le=3600)

    # Public platform metadata
    supported_geography: str = Field(default="Bengaluru, India", min_length=1)
    public_site_url: str = Field(default="http://localhost:3000", min_length=1)
    partner_portal_url: str | None = Field(default=None)

    # Centralized Optional AI Gateway & Spending Controls (default disabled)
    ai_enabled: bool = Field(default=False)
    llm_provider: str = Field(default="openai")
    llm_model: str = Field(default="gpt-4o-mini")
    llm_api_key: str | None = Field(default=None)
    llm_timeout_seconds: float = Field(default=10.0, ge=1.0, le=60.0)
    llm_max_retries: int = Field(default=1, ge=0, le=3)
    llm_max_output_tokens: int = Field(default=500, ge=64, le=4000)
    ai_daily_budget_inr: float = Field(default=100.0, ge=0.0, le=100_000.0)
    ai_max_requests_per_user_per_day: int = Field(default=20, ge=0, le=1000)
    ai_fallback_enabled: bool = Field(default=True)
    ai_intent_extraction_enabled: bool = Field(default=True)
    ai_experience_qa_enabled: bool = Field(default=True)

    # Private completion verification evidence storage & retention
    private_evidence_dir: str = Field(default="private_evidence")
    evidence_max_bytes: int = Field(default=5 * 1024 * 1024, ge=1024, le=20 * 1024 * 1024)
    evidence_max_images: int = Field(default=3, ge=1, le=10)
    evidence_max_dimension: int = Field(default=4096, ge=256, le=10000)
    evidence_retention_days: int = Field(default=30, ge=1, le=365)
    evidence_policy_version: str = Field(default="ev-policy-v1")
    verification_rule_version: str = Field(default="ver-v1")
    conversation_retention_days: int = Field(default=90, ge=1, le=365)
    guest_session_retention_days: int = Field(default=7, ge=1, le=90)

    # Sharing, referrals & organic growth
    public_base_url: str = Field(default="http://127.0.0.1:3000")
    share_default_expiry_days: int = Field(default=90, ge=1, le=365)
    referral_default_expiry_days: int = Field(default=90, ge=1, le=365)
    attribution_window_days: int = Field(default=30, ge=1, le=90)
    founding_explorer_capacity: int = Field(default=1000, ge=1, le=100000)

    # Development-only catalogue bulk approval (rejected in production)
    allow_dev_catalogue_approval: bool = Field(default=False)

    # Live internet validation & web search provider adapter
    web_search_provider: str = Field(default="openai_web_search")
    web_search_timeout_seconds: float = Field(default=6.0, ge=1.0, le=30.0)
    web_search_max_retries: int = Field(default=1, ge=0, le=3)
    web_search_rate_limit_per_minute: int = Field(default=30, ge=1, le=300)
    web_search_daily_budget_inr: float = Field(default=50.0, ge=0.0, le=10000.0)

    @field_validator("allowed_origins", "trusted_hosts", mode="before")
    @classmethod
    def _parse_comma_list(cls, value: object) -> list[str]:
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        if isinstance(value, list):
            return [str(item).strip() for item in value if str(item).strip()]
        raise ValueError("Expected a comma-separated string or list of strings.")

    @field_validator("database_url")
    @classmethod
    def _validate_database_url(cls, value: str) -> str:
        parsed = urlparse(value)
        if not parsed.scheme.startswith("postgresql"):
            raise ValueError("DATABASE_URL must use a PostgreSQL driver scheme.")
        if not parsed.hostname or not parsed.path or parsed.path == "/":
            raise ValueError("DATABASE_URL must specify a valid host and database name.")
        return value

    @field_validator(
        "firebase_project_id",
        "google_application_credentials",
        "firebase_auth_emulator_host",
        mode="before",
    )
    @classmethod
    def _empty_str_to_none(cls, value: object) -> object:
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @model_validator(mode="after")
    def _validate_environment_invariants(self) -> "Settings":
        if "*" in self.allowed_origins:
            raise ValueError("Wildcard '*' is not permitted in ALLOWED_ORIGINS.")
        if "*" in self.trusted_hosts:
            raise ValueError("Wildcard '*' is not permitted in TRUSTED_HOSTS.")

        if self.enable_auth and not self.firebase_project_id:
            raise ValueError("FIREBASE_PROJECT_ID is required when AUTH_ENABLED is true.")
        if self.auth_emulator_enabled and not self.firebase_auth_emulator_host:
            raise ValueError(
                "FIREBASE_AUTH_EMULATOR_HOST is required when AUTH_EMULATOR_ENABLED is true."
            )

        if self.app_env == "production":
            if self.allow_dev_catalogue_approval:
                raise ValueError("ALLOW_DEV_CATALOGUE_APPROVAL must be false in production.")
            if self.enable_api_docs:
                raise ValueError("ENABLE_API_DOCS must be false in production.")
            if self.log_level == "DEBUG":
                raise ValueError("LOG_LEVEL=DEBUG is not permitted in production.")
            if self.auth_emulator_enabled or self.firebase_auth_emulator_host:
                raise ValueError("Auth emulator settings are not permitted in production.")
            if any(marker in self.database_url for marker in _DEV_DB_MARKERS):
                raise ValueError(
                    "Production DATABASE_URL must not use development credentials or loopback."
                )
            if not self.allowed_origins:
                raise ValueError("ALLOWED_ORIGINS must be explicitly configured in production.")
            if any(
                "localhost" in origin or "127.0.0.1" in origin for origin in self.allowed_origins
            ):
                raise ValueError("Production ALLOWED_ORIGINS must not contain localhost origins.")
            if not self.trusted_hosts or any(
                host in {"localhost", "127.0.0.1", "testserver"} for host in self.trusted_hosts
            ):
                raise ValueError("Production TRUSTED_HOSTS must specify explicit production hosts.")
            if not self.public_site_url.startswith("https://"):
                raise ValueError("Production PUBLIC_SITE_URL must use https://.")

        return self

    def get_partner_portal_url(self) -> str:
        """Return environment-appropriate Partner Portal URL."""
        if self.partner_portal_url:
            return self.partner_portal_url.rstrip("/")
        if self.app_env == "production":
            return f"{self.public_site_url.rstrip('/')}/partner"
        return f"{self.public_base_url.rstrip('/')}/partner"

    @property
    def docs_url(self) -> str | None:
        return "/docs" if self.enable_api_docs and self.app_env != "production" else None

    @property
    def redoc_url(self) -> str | None:
        return "/redoc" if self.enable_api_docs and self.app_env != "production" else None

    @property
    def openapi_url(self) -> str | None:
        return "/openapi.json" if self.enable_api_docs and self.app_env != "production" else None


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()


def clear_settings_cache() -> None:
    """Clear cached settings (intended for tests)."""
    get_settings.cache_clear()
