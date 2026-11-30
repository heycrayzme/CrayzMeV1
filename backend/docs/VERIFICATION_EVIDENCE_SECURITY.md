# Verification Evidence Security

- **Private Storage Boundary**: Evidence is stored under `settings.private_evidence_dir` (`private_evidence/`) outside `frontend/public` and `backend/storage/public`.
- **Opaque Identifiers & Path Safety**: Files use generated `ev_<uuid>.<ext>` keys; any `/`, `\`, or `..` traversal is rejected (`400`).
- **Content Validation & Sanitization**:
  - Accepts JPEG, PNG, and WebP only (magic-byte verified).
  - Rejects SVG, HTML, XML, scripts, malformed images, and oversized files (`> 5 MB`).
  - Strips JPEG APP/EXIF/GPS segments before writing to disk (`_strip_jpeg_metadata_and_get_dimensions`).
  - Computes SHA-256 checksums for privacy-preserving duplicate detection (`DUPLICATE_EVIDENCE_CHECKSUM`) without exposing other users.
- **Authenticated Streaming**: Served only via `/api/v1/me/verifications/{id}/evidence/{ev_id}` or `/api/v1/reviewer/verifications/{id}/evidence/{ev_id}` with `Cache-Control: private, no-store, max-age=0` and `X-Content-Type-Options: nosniff`.
- **Production Note**: Local MVP performs pure-Python format/dimension/EXIF sanitization; production deployment requires dedicated antivirus/malware scanning before persistence.
