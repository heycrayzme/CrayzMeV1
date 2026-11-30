# XP LEDGER AND RECONCILIATION

## Append-Only Ledger & Entitlements
- `reward_entitlements` enforces `(user_id, entitlement_key)` uniqueness and tracks `ACTIVE` vs `REVERSED` state, `reversal_count`, and `reinstatement_count`.
- `xp_ledger` is strictly append-only (`xp_delta` positive for awards/reinstatements, negative for `XP_REVERSAL`).
- Authoritative XP balance is always `SUM(xp_delta)` from `xp_ledger`.

## Reversals & Reinstatements
When a verified visit is cancelled or a Passport stamp is revoked:
1. Active stamp/category/Wildcard entitlements tied to the revoked stamp are reversed via negative `XP_REVERSAL` entries (preserving `RewardEntitlement` row identity).
2. If the stamp is later reinstated, `XP_REINSTATEMENT` restores the exact reversed XP without duplicating rewards.

## Reconciliation
`run_gamification_reconciliation(db, dry_run=True|False)` inspects historical onboarding completions and active Passport stamps, computes missing entitlements, and applies them idempotently when `dry_run=False`.
