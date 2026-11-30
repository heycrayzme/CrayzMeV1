"""Add PostgreSQL FTS, pg_trgm indexes, and searchable catalogue fields on experiences."""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "b1c2d3e4f5a6"
down_revision: str | None = "a4b5c6d7e8f9"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")

    op.add_column(
        "experiences",
        sa.Column(
            "search_aliases",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
    )
    op.add_column(
        "experiences",
        sa.Column("attraction_type", sa.String(length=80), nullable=True),
    )
    op.add_column(
        "experiences",
        sa.Column(
            "themes",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
    )
    op.add_column(
        "experiences",
        sa.Column("search_document_text", sa.Text(), nullable=False, server_default=sa.text("''")),
    )
    op.add_column(
        "experiences",
        sa.Column("search_tsv", postgresql.TSVECTOR(), nullable=True),
    )

    op.execute(
        """
        CREATE OR REPLACE FUNCTION crayzme_sync_experience_search()
        RETURNS trigger AS $$
        DECLARE
            aliases_txt text := COALESCE(
                (SELECT string_agg(v, ' ') FROM jsonb_array_elements_text(COALESCE(NEW.search_aliases, '[]'::jsonb)) AS v),
                ''
            );
            tags_txt text := COALESCE(
                (SELECT string_agg(v, ' ') FROM jsonb_array_elements_text(COALESCE(NEW.interest_tags, '[]'::jsonb)) AS v),
                ''
            );
            themes_txt text := COALESCE(
                (SELECT string_agg(v, ' ') FROM jsonb_array_elements_text(COALESCE(NEW.themes, '[]'::jsonb)) AS v),
                ''
            );
            weight_a text;
            weight_b text;
            weight_c text;
            weight_d text;
        BEGIN
            weight_a := trim(concat_ws(' ', NEW.title, NEW.location_name, aliases_txt));
            weight_b := trim(concat_ws(' ', tags_txt, COALESCE(NEW.attraction_type, ''), replace(NEW.slug, '-', ' ')));
            weight_c := trim(concat_ws(' ', themes_txt, COALESCE(NEW.locality, ''), COALESCE(NEW.city, '')));
            weight_d := trim(concat_ws(' ', NEW.short_description, NEW.detailed_description));

            NEW.search_document_text := trim(concat_ws(' ', weight_a, weight_b, weight_c, weight_d));
            NEW.search_tsv :=
                setweight(to_tsvector('simple', weight_a), 'A') ||
                setweight(to_tsvector('simple', weight_b), 'B') ||
                setweight(to_tsvector('simple', weight_c), 'C') ||
                setweight(to_tsvector('english', weight_d), 'D');
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
        """
    )

    op.execute(
        """
        CREATE TRIGGER trg_experiences_search_sync
        BEFORE INSERT OR UPDATE ON experiences
        FOR EACH ROW
        EXECUTE FUNCTION crayzme_sync_experience_search();
        """
    )

    # Backfill existing catalogue rows (fires BEFORE UPDATE trigger)
    op.execute("UPDATE experiences SET search_document_text = search_document_text")

    op.create_index(
        "ix_experiences_search_tsv_gin",
        "experiences",
        ["search_tsv"],
        unique=False,
        postgresql_using="gin",
    )
    op.create_index(
        "ix_experiences_title_trgm_gin",
        "experiences",
        ["title"],
        unique=False,
        postgresql_using="gin",
        postgresql_ops={"title": "gin_trgm_ops"},
    )
    op.create_index(
        "ix_experiences_search_text_trgm_gin",
        "experiences",
        ["search_document_text"],
        unique=False,
        postgresql_using="gin",
        postgresql_ops={"search_document_text": "gin_trgm_ops"},
    )


def downgrade() -> None:
    op.drop_index("ix_experiences_search_text_trgm_gin", table_name="experiences")
    op.drop_index("ix_experiences_title_trgm_gin", table_name="experiences")
    op.drop_index("ix_experiences_search_tsv_gin", table_name="experiences")
    op.execute("DROP TRIGGER IF EXISTS trg_experiences_search_sync ON experiences")
    op.execute("DROP FUNCTION IF EXISTS crayzme_sync_experience_search()")
    op.drop_column("experiences", "search_tsv")
    op.drop_column("experiences", "search_document_text")
    op.drop_column("experiences", "themes")
    op.drop_column("experiences", "attraction_type")
    op.drop_column("experiences", "search_aliases")
