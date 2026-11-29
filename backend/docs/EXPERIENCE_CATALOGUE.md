# CRAYZME Experience Catalogue Model (Day 3, Batch A)

Implemented in `backend/app/models/catalogue.py`, `backend/app/schemas/experiences.py`, and `backend/app/seeds/pilot_bengaluru.py`.

## Logical Information Groups

- **Identity & Format**: `Experience` supports `DIY`, `HOSTED`, and `BOTH`, plus `OfferingType` (`PERMANENT`, `RECURRING`, `ONE_TIME`), `interest_tags`, primary/secondary categories (`ExperienceCategory`), `difficulty`, `risk_level`, `verification_status`, and `publication_status`.
- **Geographic**: `country`, `state`, `city`, `locality`, `location_name`, `address_or_meeting_point`, `geographic_coverage`, `location_precision`, and validated paired `latitude`/`longitude` (`Numeric(9,6)`).
- **Cost & Time**: Integer minor units (`BigInteger`) with `cost_basis` (`PER_PERSON`, `PER_GROUP`), `cost_type` (`FREE`, `ESTIMATED_PAID`, `CONFIRMED_PAID`, `UNKNOWN`), fee breakdown (`entry_fee_minor`, `equipment_fee_minor`, `booking_fee_minor`, `estimated_transport_cost_minor`), `pricing_verified_at`, `pricing_source`, `estimated_duration_minutes`, `duration_max_minutes`, `preparation_minutes`, and timezone-aware `validity_start_at`/`validity_end_at`/`event_start_at`/`event_end_at`.
- **Suitability & Actionable**: `suitable_companions`, `age_min`/`age_max` + `age_suitability_confirmed`, `accessibility_information` + `accessibility_confirmed`, `indoor_outdoor`, `weather_sensitive`, `how_to_reach`, `public_transport_guidance`, `parking_info`, `what_to_carry`, `diy_instructions`, `booking_instructions`, `safety_information`, `safety_precautions`, and `cancellation_policy`.
- **Provider Readiness (`providers` table)**: `Provider` stores `name`, `website`, `public_contact`, `external_reference`, `eligibility_status` (`PENDING`, `ELIGIBLE`, `SUSPENDED`), and `confidential_evidence_json` (never exposed publicly).
- **Provenance & Media**: `ExperienceSource` (`is_confidential` kept out of public APIs) and `ExperienceMedia` with attribution and license tracking.
