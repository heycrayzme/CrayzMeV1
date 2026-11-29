# CRAYZME Authorization Matrix

| Resource / Action | Guest | Explorer | Reviewer | Catalogue Admin |
|---|---|---|---|---|
| Public categories & verified `/experiences/{slug}` | Allow | Allow | Allow | Allow |
| Unrestricted `/api/v1/experiences` listing | Removed (`410`) | Removed (`410`) | Removed (`410`) | Use `/api/v1/admin/experiences` |
| `POST /api/v1/discovery/recommendations` & `/ask` | Allow (session-isolated) | Allow (user-isolated) | Allow (user-isolated) | Allow (own user only) |
| Confirm permanent preferences | Deny (`401`) | Own `user_id` only | Own `user_id` only | Own `user_id` only |
| Private `journeys`, `user_preferences`, `xp_ledger`, `discovery_conversations` | Own `session_key` (conv/req only) | Own `user_id` only (API + RLS) | Own `user_id` only (API + RLS) | **Own `user_id` only (never other consumers)** |
| `/api/v1/admin/experiences` (read / review) | Deny (`401`/`403`) | Deny (`403`) | Allow | Allow |
| `/api/v1/admin/experiences` (create / edit / publish / suspend / import) | Deny (`401`/`403`) | Deny (`403`) | Deny (`403`) | Allow |
