# CRAYZME V1 — Discovery State Architecture

## 1. Root Cause of `"some pub activity"` Desynchronization
1. **Intent Extraction Gap**: `_CATEGORY_KEYWORDS` in `app/discovery/conversations.py` lacked `social-experiences`, `music-entertainment`, and activity-level terms (`pub`, `nightlife`, `live music`, etc.). `"some pub activity"` parsed to `requested_categories = []`, causing `generate_recommendations()` to fall back to saved onboarding preferences (`Cubbon Park`, `Basavanagudi Heritage Walk`, `Malleswaram Heritage & Filter Coffee Walk`) and return `"Here are 3 tailored CRAYZ recommendations for your outing."`.
2. **Split Frontend State**: `DiscoverPage` and `AskCrayzPanel` previously held separate local arrays (`response` vs `latestPicks`) and separate loading/error states, and `DiscoverPage` did not sync its preference controls or clear stale cards reliably on 0-result or out-of-order async responses.

## 2. Single Source of Truth (`DiscoveryProvider`)
`frontend/src/lib/discovery/store.tsx` wraps the application inside `RootLayout` and holds:
- `conversationId`, `discoveryRequestId`, `requestVersion` (monotonically increasing sequence guard), `latestRequestLabel`, `discoveryResponse`, `temporaryOverrides`, `loading`, and `error`.
- Both `/explore` (`DiscoverPage`) and `AskCrayzPanel` (inline and floating `AskCrayzLauncher`) consume and mutate this single store.
- Out-of-order async responses (`version !== requestSeqRef.current`) are dropped.
- Every new query replaces the previous recommendation set atomically; 0-result responses clear previous cards and display constructive clarification; technical errors set `error` without masking the failure.
