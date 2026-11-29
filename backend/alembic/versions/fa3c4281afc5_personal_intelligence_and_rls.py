"""personal_intelligence_and_rls

Revision ID: fa3c4281afc5
Revises: 99630b722400
Create Date: 2026-11-30 03:03:49.908387
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "fa3c4281afc5"
down_revision: str | Sequence[str] | None = "99630b722400"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

USER_OWNED_TABLES = (
    "user_preferences",
    "xp_ledger",
    "user_achievements",
    "journeys",
    "experience_visits",
    "feedback",
    "passport_stamps",
    "user_interest_affinities",
    "user_experience_signals",
)

SESSION_OR_USER_TABLES = (
    "discovery_conversations",
    "discovery_messages",
    "discovery_requests",
)


def upgrade() -> None:
    op.create_table(
        "discovery_conversations",
        sa.Column("user_id", sa.UUID(), nullable=True),
        sa.Column("session_key", sa.String(length=128), nullable=True),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column(
            "temporary_overrides",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "last_intent_json",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_discovery_conversations_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_discovery_conversations")),
    )
    op.create_index(
        "ix_discovery_conversations_session",
        "discovery_conversations",
        ["session_key", "created_at"],
        unique=False,
    )
    op.create_index(
        "ix_discovery_conversations_user",
        "discovery_conversations",
        ["user_id", "created_at"],
        unique=False,
    )

    op.create_table(
        "user_interest_affinities",
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("category_slug", sa.String(length=80), nullable=False),
        sa.Column("affinity_score", sa.Numeric(precision=5, scale=4), nullable=False),
        sa.Column("source", sa.String(length=24), nullable=False),
        sa.Column("sample_count", sa.Integer(), nullable=False),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "source IN ('ONBOARDING', 'COMPLETION', 'EXPLICIT')",
            name=op.f("ck_user_interest_affinities_valid_affinity_source"),
        ),
        sa.CheckConstraint(
            "affinity_score >= 0 AND affinity_score <= 1",
            name=op.f("ck_user_interest_affinities_valid_affinity_score"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_user_interest_affinities_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_user_interest_affinities")),
        sa.UniqueConstraint(
            "user_id", "category_slug", name="uq_user_interest_affinities_user_cat"
        ),
    )

    op.create_table(
        "discovery_messages",
        sa.Column("conversation_id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=True),
        sa.Column("session_key", sa.String(length=128), nullable=True),
        sa.Column("role", sa.String(length=16), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column(
            "extracted_intent_json",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column("discovery_request_id", sa.UUID(), nullable=True),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "role IN ('USER', 'ASSISTANT', 'SYSTEM')",
            name=op.f("ck_discovery_messages_valid_message_role"),
        ),
        sa.ForeignKeyConstraint(
            ["conversation_id"],
            ["discovery_conversations.id"],
            name=op.f("fk_discovery_messages_conversation_id_discovery_conversations"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["discovery_request_id"],
            ["discovery_requests.id"],
            name=op.f("fk_discovery_messages_discovery_request_id_discovery_requests"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_discovery_messages_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_discovery_messages")),
    )
    op.create_index(
        "ix_discovery_messages_conv_created",
        "discovery_messages",
        ["conversation_id", "created_at"],
        unique=False,
    )

    op.create_table(
        "user_experience_signals",
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("experience_id", sa.UUID(), nullable=False),
        sa.Column("signal_type", sa.String(length=24), nullable=False),
        sa.Column(
            "metadata_json",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "signal_type IN ('VIEWED', 'DISMISSED', 'SAVED_FOR_LATER', 'COMPLETED')",
            name=op.f("ck_user_experience_signals_valid_experience_signal_type"),
        ),
        sa.ForeignKeyConstraint(
            ["experience_id"],
            ["experiences.id"],
            name=op.f("fk_user_experience_signals_experience_id_experiences"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_user_experience_signals_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_user_experience_signals")),
    )
    op.create_index(
        "ix_user_exp_signals_user_created",
        "user_experience_signals",
        ["user_id", "created_at"],
        unique=False,
    )

    # Enforce RLS on user-owned tables (FORCE ROW LEVEL SECURITY ensures even table owners cannot bypass)
    for tbl in USER_OWNED_TABLES:
        op.execute(f"ALTER TABLE {tbl} ENABLE ROW LEVEL SECURITY;")
        op.execute(f"ALTER TABLE {tbl} FORCE ROW LEVEL SECURITY;")
        op.execute(
            f"""
            CREATE POLICY {tbl}_owner_isolation ON {tbl}
            USING (
                user_id = NULLIF(current_setting('app.current_user_id', true), '')::uuid
                OR current_setting('app.rls_context', true) = 'auth_bootstrap'
            )
            WITH CHECK (
                user_id = NULLIF(current_setting('app.current_user_id', true), '')::uuid
                OR current_setting('app.rls_context', true) = 'auth_bootstrap'
            );
            """
        )

    for tbl in SESSION_OR_USER_TABLES:
        op.execute(f"ALTER TABLE {tbl} ENABLE ROW LEVEL SECURITY;")
        op.execute(f"ALTER TABLE {tbl} FORCE ROW LEVEL SECURITY;")
        op.execute(
            f"""
            CREATE POLICY {tbl}_session_or_user_isolation ON {tbl}
            USING (
                (
                    user_id IS NOT NULL
                    AND user_id = NULLIF(current_setting('app.current_user_id', true), '')::uuid
                )
                OR (
                    user_id IS NULL
                    AND session_key IS NOT NULL
                    AND session_key = NULLIF(current_setting('app.current_session_key', true), '')
                )
                OR current_setting('app.rls_context', true) = 'auth_bootstrap'
            )
            WITH CHECK (
                (
                    user_id IS NOT NULL
                    AND user_id = NULLIF(current_setting('app.current_user_id', true), '')::uuid
                )
                OR (
                    user_id IS NULL
                    AND session_key IS NOT NULL
                    AND session_key = NULLIF(current_setting('app.current_session_key', true), '')
                )
                OR current_setting('app.rls_context', true) = 'auth_bootstrap'
            );
            """
        )

    # Users & UserIdentity RLS (self-access + narrow auth_bootstrap lookup only)
    op.execute(
        """
        ALTER TABLE users ENABLE ROW LEVEL SECURITY;
        ALTER TABLE users FORCE ROW LEVEL SECURITY;
        CREATE POLICY users_self_or_bootstrap ON users
        USING (
            id = NULLIF(current_setting('app.current_user_id', true), '')::uuid
            OR current_setting('app.rls_context', true) = 'auth_bootstrap'
        )
        WITH CHECK (
            id = NULLIF(current_setting('app.current_user_id', true), '')::uuid
            OR current_setting('app.rls_context', true) = 'auth_bootstrap'
        );

        ALTER TABLE user_identities ENABLE ROW LEVEL SECURITY;
        ALTER TABLE user_identities FORCE ROW LEVEL SECURITY;
        CREATE POLICY user_identities_self_or_bootstrap ON user_identities
        USING (
            user_id = NULLIF(current_setting('app.current_user_id', true), '')::uuid
            OR current_setting('app.rls_context', true) = 'auth_bootstrap'
        )
        WITH CHECK (
            user_id = NULLIF(current_setting('app.current_user_id', true), '')::uuid
            OR current_setting('app.rls_context', true) = 'auth_bootstrap'
        );
        """
    )


def downgrade() -> None:
    op.execute("DROP POLICY IF EXISTS user_identities_self_or_bootstrap ON user_identities;")
    op.execute("ALTER TABLE user_identities DISABLE ROW LEVEL SECURITY;")
    op.execute("DROP POLICY IF EXISTS users_self_or_bootstrap ON users;")
    op.execute("ALTER TABLE users DISABLE ROW LEVEL SECURITY;")

    for tbl in SESSION_OR_USER_TABLES:
        op.execute(f"DROP POLICY IF EXISTS {tbl}_session_or_user_isolation ON {tbl};")
        op.execute(f"ALTER TABLE {tbl} DISABLE ROW LEVEL SECURITY;")

    for tbl in USER_OWNED_TABLES:
        op.execute(f"DROP POLICY IF EXISTS {tbl}_owner_isolation ON {tbl};")
        op.execute(f"ALTER TABLE {tbl} DISABLE ROW LEVEL SECURITY;")

    op.drop_index("ix_user_exp_signals_user_created", table_name="user_experience_signals")
    op.drop_table("user_experience_signals")
    op.drop_index("ix_discovery_messages_conv_created", table_name="discovery_messages")
    op.drop_table("discovery_messages")
    op.drop_table("user_interest_affinities")
    op.drop_index("ix_discovery_conversations_user", table_name="discovery_conversations")
    op.drop_index("ix_discovery_conversations_session", table_name="discovery_conversations")
    op.drop_table("discovery_conversations")
