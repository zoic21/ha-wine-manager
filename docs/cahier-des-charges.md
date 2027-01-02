# Wine Manager requirements and milestones

The linked guides define the detailed behavior, field rules, and user workflows for each milestone. The checks recorded below describe earlier tests on Home Assistant Core 2026.12.3. Repeat the relevant checks when behavior changes.

## Progress

- [x] J0 · Desktop and mobile mockups
- [x] J1 · Installation, navigation, and settings
- [x] J2 · Cellar views, wine records, and stock movements
- [x] J3 · Label scanning, review, and duplicate detection
- [x] J4 · History, statistics, and filters
- [x] J5 · Food pairings and sommelier conversations
- [ ] J6 · End-to-end validation in Home Assistant before distribution

### J0 reference cellar

The [original designs](maquettes.md) were approved on December 26, 2026. Use them for workflow and hierarchy. Follow current Home Assistant components for presentation. Start each independent scenario with **32 bottles of 8 wines** on six shelves with capacities of 8, 10, 6, 4, 6, and 6. These are test data only.

## J1 · Installation and navigation

Follow the [installation instructions](../README.md#installation) and [settings guide](reglages.md). Support a fresh setup without sensors or AI, an empty state with manual entry, and reopening an existing configuration entry without losing data.

- Use the Home Assistant sidebar, one responsive header, four native tabs, and consistent menu and back behavior. Use the bottom bar on phones and top navigation on desktop. Keep the active tab and history in sync.
- Scope plum accents to Wine Manager in light and dark modes. Preserve distinct maturity and movement colors. Coordinate the label, badge, drinking window, and taste gauges by wine type.
- Default to the grid. Store the household view, label style, optional capacity, sensors, and AI configuration in Home Assistant. Show actual readings only. A hidden measurement retains the selected sensor. A visible reading opens entity details.
- Restrict changes to administrators. Keep the four settings sections in the panel. Open display by default and AI from the scanner or sommelier shortcut. Summarize collapsed sections, leave 12 px before the first field, preserve focus on the chevron, and keep collapsed headings free of gray backgrounds.
- Retain unsaved changes across sections. Handle rapid toggles and entity selection without overflow. Cancel must discard changes. Save and reload must preserve valid settings. Guard batch and restore tools against unsaved edits.

**Recorded checks.** Loaded from `custom_components` in Chromium at 320–1440 px in both themes. Covered an empty cellar, manual entry, switching to list view, canceling and saving settings, unavailable sensors, and panel reload.

## J2 · Inventory and records

Use the [cellar guide](cave.md), [display rules](reglages.md#display-and-sorting), and [wine editor](fiches.md#edit-a-wine-in-yaml) for detailed interactions. Enforce write permissions on the server. Other users can browse, search, filter, and locate bottles.

### Views and layout

- Derive grid, list, and shelf plan from the same inventory. Aggregate across shelves. Display producer first, optional cuvée, vintage, virtual label, location, and quantity. Keep the whole card usable without triggering nested stock actions.
- Apply search and filters across pages. Keep maturity counters stable when selecting a maturity. Show the selected result count separately. Support the [drinking window chart](statistiques.md#which-bottles-to-open-first) and [incomplete records](fiches.md#find-incomplete-records). A zero pairing score counts as supplied.
- Below 650 px, put the grid page menu below the wines. Otherwise place it before the view selector. Automatic grid sizes are 4 below 650 px, 6 below 950 px, and 8 above that range. Automatic list sizes are 5 below 650 px and 10 otherwise. Retain the first visible wine on size changes. Persist choices per user, browser, and view. Preserve pagination across shelf visits and reset it for a new search.
- Keep list headings visible while scrolling. Make sorting reversible. Provide the same options through the mobile filter menu. In the plan, show shelf stock, available spaces when known, full years or a dash, and counts for grouped bottles. Preserve plan position on selection. Search the entire inventory in pages of 20 when locating a wine. Distinguish the active shelf from other locations.
- Use stable IDs independent of names and positions. Allow multiple racks, manual shelf ordering, natural sorting (0, 2, 10), and moving a whole shelf between racks. Save layout changes together without changing stock, limits, or history. Do not remove occupied storage or reduce limits below stock.

### Wine records and transactions

- Require a producer. Distinguish vintages and formats. Default to 75 cl and support custom sizes and multiple grape varieties. Keep serving and decanting fields separate. Display optional multiline remarks below stock only when present. Limit remarks to 4,000 characters, include them in backups, and exclude them from AI requests.
- Preserve the draft when switching between form and YAML. Validate the entire editable record before saving. Keep stock, locations, tastings, and the generated taste profile outside YAML.
- Support swipe dismissal on mobile and a resizable desktop panel. Show the left handle on hover, focus, and drag. Track the pointer immediately. Arrow keys resize in 16 px steps. Double-click restores 560 px within the available width.
- Validate source quantity, destination, shelf space, and total capacity on the server. Default moves to the available source quantity. Keep the quantity when switching destinations. Support desktop drag and drop. A transfer changes location only.
- Save stock and the dated movement atomically. Reject stale or duplicate requests. Preserve existing records on restock. Record the chosen shelf on withdrawal, offer tasting and undo, and retain marked reversals in storage. Support editing tasting comments and older ratings independently of stock.
- Provide the [four stock sensors](statistiques.md#home-assistant-sensors) on one device. Use the whole inventory regardless of panel filters. Refresh after saved changes and at the local year boundary.

**Recorded checks.** Start with four bottles of Les Terrasses 2022 on shelf 2 and two on shelf 4. Remove one from shelf 2 through the grid. Expect three on that shelf, five for the wine, and 31 overall. Undo and restart to recover 4, 2, and 32. Verify a withdrawal restricted to shelf 4 in the plan. Earlier tests covered duplicate requests, read-only access, and capacity limits.

## J3 · Label recognition and review

Follow the [scan and completion guide](fiches.md) and [privacy rules](sommelier.md#privacy).

1. Allow administrators to use the camera or gallery, zoom, crop, retake, or switch to manual entry. Require an attachment-capable AI task only for recognition. Strip metadata, process the image temporarily, and store a generated label.
2. Return an editable draft with producer, cuvée, appellation, vintage, color, grape varieties, and size. Distinguish readable fields from defaults and optional AI advice. A default size does not count as recognized.
3. Compare against existing records locally. Show compatible candidates for uncertain color and require review for uncertain years. Show stock before and after a proposed restock. Preserve existing details, ratings, and remarks.
4. Keep taste, drinking window, serving, decanting, and pairing suggestions optional. Never infer purchase price, purchase date, or personal ratings. Default to one bottle. Validate quantity, shelf, and optional unit price before confirmation. Cancellation and failed requests leave stock unchanged.

### Completion and corrections

- Offer missing fields only during normal completion. Preserve zero scores. Never guess vintage or size. Ignore stale responses. Keep aromas and four 0–100 taste estimates read-only. Allow editing dish scores separately.
- Follow the [batch review rules](fiches.md#update-several-wines) for field selection, explicit replacement, preview, progress, and errors. Keep optional web search separate from label recognition.
- Preview [name and region corrections](fiches.md#correct-producers-and-regions). For optional AI analysis of ambiguous producer names, group 20 distinct names per request. Indicate request counts and possible charges. Accept only fragments of the original name and identify AI suggestions.

| Scan scenario | Expected result |
| --- | --- |
| Les Roches 2021 | Seven recognized fields. Reject two bottles on shelf 3 with one free space. On shelf 4 create one record and one entry, bringing stock to 34. |
| Les Terrasses 2022 | Add one bottle on shelf 4. Keep the record and rating. Total for the wine rises from six to seven. |
| Sancerre 2023 | Confirm or correct the uncertain year. Choosing 2024 creates a separate record and preserves 2023 stock. |

**Recorded checks.** Chromium used a virtual camera and a controlled AI task. Covered the three cases, incomplete fields, errors, permissions, concurrency, double taps, cancellation, and both themes on mobile and desktop layouts. Physical camera capture, the companion app, and provider accuracy still need testing on the target installation.

## J4 · History and statistics

Use the [history and statistics guide](statistiques.md) for formulas, controls, and filter behavior.

- Request paginated movements or twelve monthly summaries from Home Assistant. Use local calendar boundaries. Exclude undone movements. Show transfers without changing totals. Retain access to depleted wines.
- Support month, year, all dates, and movement direction. Keep period totals independent of pagination. Provide touch, pointer, and keyboard access to charts. Link selected stock months to history.
- Calculate six- and twelve-month stock trends, current inventory value, capacity, and constant-stock maturity projections. Distinguish cumulative priority from annual deadlines. Open the corresponding wines from each count.
- Group by wine type, region, or vintage. Show quantities or known values and shares. Open records from the ring or legend. Distinguish missing and zero prices. Hide the ring for a zero total. On mobile, preserve page and legend scroll positions when switching between quantity and value and when returning after reconnection.

**Recorded checks.** Expect 32 bottles across eight wines, €687 in value, and 80% of 40 spaces occupied. Starting with nine bottles, add 40 and remove 17. Expect four priority bottles of L’Estivale 2025, 20 ready, and eight to hold. Both priority views must agree. Earlier Chromium checks covered both periods, filters, empty and missing data, depleted wines, undo, local month boundaries, and a restart after J3 at 320–1440 px in both themes. Physical phone testing remains open.

## J5 · Sommelier

Follow the [sommelier guide](sommelier.md) for local matching, provider data, and history limits.

- Compute eight dish pairings locally from current stock. Accept optional scores from 0 to 100. Treat zero as specific to that dish. With no scores, distinguish poultry from beef and oysters from fish. Show an empty result if no dessert match exists.
- Explain recommendations and show vintage, available rating, serving temperature, quantity, and locations. Allow opening records, locating bottles, and authorized withdrawals.
- Use a separate conversation agent without home control. Limit the shortlist to 24 candidates and apply price and availability constraints. Recheck suggestions after stock or record changes. Reject invalid responses. Offer another idea excluding the previous selection and allow retries without duplicating exchanges.
- Store 20 private conversations per account separately from inventory. Show the latest exchange time and move active conversations to the top. Keep the first exchange and seven most recent follow-ups. Reopen locally, revalidate choices, and exclude chats from cellar backups.

**Recorded checks.** Switching from red meat to fish changed Les Terrasses to Sancerre. For roast lamb with a red wine strictly below €20, only the €18 and €14 wines qualified. After the first ran out, only Gamay remained. Tests covered missing prices, the strict boundary, permissions, resumed conversations, invalid responses, and concurrent stock changes. Chromium used a simulated agent at 320–1440 px in both themes. Provider quality and physical phone rendering remain unverified.

## J6 · Release validation

Repeat the workflows in Home Assistant on desktop and phone, in both themes. Check back navigation, keyboard focus, margins, long fields, dialogs, and horizontal overflow. Test concurrent writes from two devices, network errors, server permissions, persistence, and privacy in logs. Document optional services and limitations. Identify real screenshots separately from mockups.

On a clean installation, add a wine manually, find it by photo, open a bottle from the plan, restart, and compare grid, list, history, and statistics. Repeat manual operations with AI disabled.

### Recovery checks

- Start with six bottles, open one, and interrupt write verification. Block further writes until reload. Expect five bottles. Add two and verify seven bottles and three movements.
- Test damaged and missing storage. Never silently initialize an empty replacement. Restore and verify entry identity, records, stock, and history. Reconcile every wine on every shelf with its movement log.
- Upgrade an installed cellar and restore a 1.1.1 local copy. Supply a default rack for missing layouts, migrate legacy imports and gifts, and preserve dates and quantities. Ignore retired links and image references.

### Transfers and automatic backups

Apply the [backup and recovery guide](sauvegardes.md). Verify the `wine_manager` format, version, export date, size limit, inventory, ordered layout, and log. Preview without writes in empty and populated cellars. Require explicit replacement confirmation. Reject unauthorized, malformed, incompatible, inconsistent, over-capacity, or stale requests. Test across installations without changing destination settings.

- Save at most one compressed copy per local date at 3 a.m. Verify before rotating. Load backup dates only when opened, newest first. Preview the latest. Distinguish no copies from a loading failure and support retry. Reset confirmation on date change.
- Create four successful backups. Empty the cellar for seven nights and reload several times. Verify that the last three files stay byte-for-byte identical. Repeat with depleted records and fully reset JSON.
- Restore an earlier date and verify inventory, history, and resumed rotation. Simulate interrupted writes, missing storage, and differences between disk and memory. Preserve previous backups. Reject restoration if stock changed during preview.
