# CRAYZME V1 — Conversation-First Explore UX Architecture

## 1. Desktop Two-Column Workspace (`>= 1024px`)
- **Left Column (`lg:col-span-4`, ~35%, sticky viewport height)**: Persistent `AskCrayzPanel` (`layout="workspace"`) with independent scrollable conversation history (`aria-label="Conversation history"`), `"Latest"` jump button when reading older messages, direct-submit natural-language quick-action chips, concise `"What do you feel like doing?"` input (`Enter` to submit, `Shift+Enter` for newline), and `"Start fresh"` reset action.
- **Right Column (`lg:col-span-8`, ~65%)**: Compact greeting, `"Refine preferences"` toggle (collapsed by default), current intention summary, closest-match banner, up to 3 recommendation cards (`grid gap-4 md:grid-cols-2 xl:grid-cols-3`), Stage 4 constructive resolution card when 0 matches exist, and Journey awareness bar.
- No duplicate Ask CRAYZ section below the recommendations and no redundant floating launcher on `/explore` or `/discover`.

## 2. Mobile-First Discovery (`< 1024px`)
- Recommendations and intention summary appear prominently at the top with bottom clearance (`pb-36`).
- Compact persistent bottom composer (`data-testid="mobile-ask-composer"`, `env(safe-area-inset-bottom)`) keeps `"What do you feel like doing?"` and Send accessible without scrolling.
- `"Chat"` button opens an accessible `82dvh` conversation bottom sheet (`AskCrayzPanel` `layout="workspace"`) that auto-collapses after a successful recommendation update.

## 3. Natural-Language Quick Actions & State Isolation
- Quick chips submit directly with natural-language labels (`"Something creative"`, `"Surprise me"`, `"Something nearby"`, `"Free experiences"`, `"Family time"`, `"Something adventurous"`, `"Something different"`).
- `formatConsumerMessage()` translates any legacy enum tokens in stored history at presentation time without rewriting DB records.
- `DiscoveryProvider` resets shared discovery state automatically whenever authentication identity (`status` / `user.id`) changes.
