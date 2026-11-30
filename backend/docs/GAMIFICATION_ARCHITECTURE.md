# GAMIFICATION ARCHITECTURE (Day 5 Batch A)

CRAYZME's gamification engine is a deterministic, server-authoritative, privacy-preserving subsystem under `backend/app/gamification/`.

## Core Modules
- `reward_rules.py` (`xp-v1.0.0`): Canonical XP amounts, daily caps in `Asia/Kolkata`, and deterministic entitlement key builders.
- `level_rules.py` (`levels-v1.0.0`): Explorer Level thresholds (`Curious Soul` -> `CRAYZ Legend`) and unbounded post-5000 progression.
- `achievement_rules.py` (`ach-v1.0.0`): 24 deterministic achievement definitions (`CRAYZ_JOURNEY_BEGINS`, `FIRST_CRAYZ`, 12 category badges, `WILDCARD_HERO`, `BEYOND_ROUTINE`, `EXPLORE_EVERYWHERE`, `CURIOUS_EXPLORER`, milestone stamps, `REDISCOVERER`).
- `reward_engine.py`: Transactional per-user locked (`SELECT ... FOR UPDATE`) entitlement issuance, append-only `XP_REVERSAL` / `XP_REINSTATEMENT`, and achievement evaluation/revocation/reinstatement.
- `reconciliation.py`: Dry-run and idempotent historical reconciliation from `users`, `passport_stamps`, and `xp_ledger`.
- `service.py` & `router.py`: Private `/api/v1/me/gamification/*` APIs.
