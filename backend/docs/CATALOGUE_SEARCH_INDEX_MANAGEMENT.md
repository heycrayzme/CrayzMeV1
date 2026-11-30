# Catalogue Search Index Management

**Migration:** `backend/alembic/versions/b1c2d3e4f5a6_hybrid_search_fts_pg_trgm.py`

## Schema & Indexes
- Extension: `pg_trgm` (`CREATE EXTENSION IF NOT EXISTS pg_trgm`)
- Columns on `experiences`:
  - `search_aliases` (`JSONB`, default `'[]'`)
  - `attraction_type` (`VARCHAR(80)`, nullable)
  - `themes` (`JSONB`, default `'[]'`)
  - `search_document_text` (`TEXT`)
  - `search_tsv` (`TSVECTOR`)
- GIN Indexes:
  - `ix_experiences_search_tsv_gin` (`gin (search_tsv)`)
  - `ix_experiences_title_trgm_gin` (`gin (title gin_trgm_ops)`)
  - `ix_experiences_search_text_trgm_gin` (`gin (search_document_text gin_trgm_ops)`)

## Automatic Synchronization
PostgreSQL `BEFORE INSERT OR UPDATE` trigger `trg_experiences_search_sync` (`crayzme_sync_experience_search()`) automatically rebuilds `search_document_text` and weighted `search_tsv` on every `INSERT` or `UPDATE` to `experiences`. No application restart or external search daemon is required.

## Diagnostic CLI (Read-Only)
```powershell
python scripts/diagnose_discovery_search.py --query "nandi"
```
Reports normalized tokens, phonetic keys, intent interpretations, strategy counts, published candidates, and internal unpublished supply diagnostics without mutating data.
