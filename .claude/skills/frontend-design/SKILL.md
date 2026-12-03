---
name: frontend-design
description: Redesign a Vue 3 application's UI into a modern SaaS-style interface with a vertical left sidebar instead of a top nav bar, a consistent spacing and type scale built on design tokens, and polished cards, tables, and forms. Use when asked to modernize, restyle, or reskin a Vue 3 app, or to move its navigation into a sidebar.
---

# SaaS Sidebar Redesign

Turn a Vue 3 app with a top navigation bar into a modern SaaS layout: persistent left sidebar, one consistent design system, polished pages. This is a visual and layout change only. Routes, API calls, stores, and business logic stay as they are.

Read the project's CLAUDE.md files first. They override anything here (for example: which agent must edit `.vue` files, design-system rules, "no emojis in UI", whether new dependencies are allowed).

## Ground rules

- **Do not change behavior.** No route, API, filter, or data-flow changes. If you find a bug, report it; do not fix it inside this redesign.
- **No new dependencies** (no Tailwind, no icon packages, no component libraries) unless the user asks. Use hand-written CSS with CSS custom properties and inline SVG icons. Registry and lockfile settings may be locked down.
- **No emojis** as icons or decoration. Use SVG.
- **Keep i18n working.** Every visible label goes through the app's translation function. Add any new keys to every locale file.
- **Comment non-obvious logic** (z-index choices, `min-width: 0`, sticky offsets, focus handling) with the reason, not a restatement.
- **Work in small, verifiable steps** and keep the app running at each step. Do not leave it half-migrated.

## Phase 1: Audit (read-only)

Capture facts before designing. Run these and write down the results.

1. **Shell:** open the root component (`App.vue`). Find the top nav, any sticky bars (filter bars, banners), the main content wrapper, and where global styles live.
2. **Nav source:** list routes in the router file and the nav links. Note links that are hard-coded instead of translated, and links that use `$route.path ===` (breaks on nested routes).
3. **Colors:** `grep -rhoE "#[0-9a-fA-F]{6}\b" --include='*.vue' src | sort | uniq -c | sort -rn | head -20`. The top results become your palette tokens.
4. **Layering:** `grep -rn "z-index" --include='*.vue' src`. Record the existing scale (nav, sticky bars, dropdowns, modals). The sidebar must slot under dropdowns and modals.
5. **Fixed-height assumptions:** `grep -rnE "70px|100vh|sticky|top: [0-9]+px|max-width: 1[0-9]{3}px" --include='*.vue' src`. Anything keyed to the old nav height or a centered max-width will break.
6. **Dropdowns and popovers:** find components with `position: absolute` and `right: 0` or `left: 0` (profile menus, language switchers). These need re-anchoring when they move into a sidebar.
7. **Responsiveness:** `grep -rn "@media" --include='*.vue' src | wc -l`. If this is near zero, the app has no responsive behavior and you are adding it.
8. **Baseline screenshots:** with the app running, capture every route at 1440px wide (and Japanese or other long-label locales if the app has them). You will compare against these at the end.

Report the audit to the user in a few lines before editing.

## Phase 2: Design tokens

Add a single `:root` block in the global stylesheet (usually `App.vue` unscoped `<style>`). Derive colors from the audit so the existing look is preserved, not replaced. Use this structure and adjust values:

```css
:root {
  /* Color: map to the app's existing palette */
  --color-bg: #f8fafc;
  --color-surface: #ffffff;
  --color-border: #e2e8f0;
  --color-text: #0f172a;
  --color-text-muted: #64748b;
  --color-primary: #2563eb;
  --color-primary-soft: #eff6ff;
  --color-success: #10b981;
  --color-warning: #f59e0b;
  --color-danger: #ef4444;

  /* Spacing: 4px base. Use only these. */
  --space-1: 0.25rem; --space-2: 0.5rem; --space-3: 0.75rem;
  --space-4: 1rem;    --space-6: 1.5rem; --space-8: 2rem; --space-12: 3rem;

  /* Shape and depth */
  --radius-sm: 6px; --radius-md: 8px; --radius-lg: 12px;
  --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.06);
  --shadow-md: 0 4px 12px rgba(15, 23, 42, 0.08);

  /* Type scale */
  --text-xs: 0.75rem; --text-sm: 0.875rem; --text-base: 1rem;
  --text-lg: 1.125rem; --text-xl: 1.5rem; --text-2xl: 1.875rem;

  /* Layout */
  --sidebar-width: 15.5rem;
  --sidebar-width-collapsed: 4.5rem;

  /* Layers: keep the app's existing order; sidebar sits below dropdowns and modals */
  --z-sidebar: 100;
}
```

Rules:
- Do not mass-rewrite every hex in every file. Replace hex values with tokens in the files you touch, and leave the rest consistent with the token values so nothing looks off.
- If the app is not already on a slate/neutral palette, ask the user for brand colors instead of inventing them.
- Shared classes already defined globally (`.card`, `.stat-card`, `.badge`, `.table-container`, `.page-header`) are the main lever. Restyle them once, and every page improves.

## Phase 3: The shell

Build the sidebar layout in the root component. The full template and CSS skeleton are in [references/shell-template.md](references/shell-template.md). Requirements:

**Structure**
- Two-column CSS grid: `grid-template-columns: var(--sidebar-width) minmax(0, 1fr)`. The `minmax(0, 1fr)` and `min-width: 0` on the content column are required. Without them, wide tables stretch the grid and push the page sideways.
- Sidebar: `position: sticky; top: 0; height: 100vh; overflow-y: auto`. Do not use `position: fixed` plus margin offsets.
- Sidebar contents, top to bottom: brand block, primary nav, then a footer area holding the language switcher and profile menu.
- Content column: global filter bar (if any) first, then the routed view in a padded, max-width container.

**Navigation**
- Drive nav items from a data array (`to`, translation key, icon), not copy-pasted links. Keep the existing order and routes.
- Each item: 20px inline SVG icon (stroke, `currentColor`) plus label. Use `router-link` with `exact-active-class` for `/` so Overview is not active on every page.
- Active state: soft primary background, primary text, and a 3px left indicator. Hover: neutral background. Visible `:focus-visible` outline for keyboard users.
- Long labels (other locales) truncate with ellipsis and carry a `title` attribute.

**Things that break when the nav moves**
- **Sticky offsets:** anything with `top: 70px` (or the old nav height) must become `top: 0`.
- **Centered max-width containers** (`max-width: 1600px; margin: 0 auto` on nav, filters, content) must move to a single content wrapper. Do not leave three of them.
- **Dropdowns in the footer** that used `top: calc(100% + ...)` and `right: 0` now clip or open off-screen. Re-anchor them to open upward (`bottom: calc(100% + 0.5rem); left: 0`) and keep their z-index above the sidebar.
- **Modals** use `position: fixed` and must cover the sidebar. Do not put `transform`, `filter`, or `will-change` on any ancestor of a modal, because that makes `fixed` relative to that ancestor.
- **Header pieces** (language switcher, profile) were laid out horizontally in the bar. Check each one's own styles for assumptions about a horizontal row.

## Phase 4: Pages and shared components

With the shell and tokens in place, polish in this order:

1. **Shared global classes** (`.card`, `.stat-card`, `.badge`, `.table-container`, `.page-header`, `.loading`, `.error`): one consistent radius, border, padding, and shadow.
2. **Page headers:** title, description, and any page actions aligned in one pattern across every view.
3. **Tables:** consistent cell padding, sticky or tinted header row, subtle row hover, right-aligned numeric columns, tabular numbers (`font-variant-numeric: tabular-nums`).
4. **Forms and controls:** selects, inputs, buttons, and sliders share height, radius, border, and focus ring. Primary, secondary, and destructive button variants.
5. **Modals:** same radius, shadow, and header pattern.
6. **Spacing audit:** replace ad-hoc `margin`/`padding` values in touched files with tokens. Page padding and gap between cards must be identical on every view.
7. **Empty, loading, and error states** match each other visually.

Do not rewrite chart internals (SVG geometry, scales). Restyle colors and fonts only.

## Phase 5: Responsive

The sidebar must not make small screens unusable.

- **At or above 1024px:** full sidebar.
- **Below 1024px:** collapse to an icon rail (`--sidebar-width-collapsed`) with labels hidden but available through `title` and `aria-label`.
- **Below 768px:** sidebar becomes an off-canvas drawer opened by a hamburger button in a slim top bar. Include an overlay, close on overlay click and on Escape, `aria-expanded` on the button, and close the drawer on route change.
- Cards and grids use `auto-fit`/`minmax`. Tables scroll horizontally inside `.table-container`, never the whole page.

## Phase 6: Verify

Use the browser tool the project specifies (often Playwright MCP) against the running dev server.

1. Every route renders with no new console errors. Compare against the baseline errors from Phase 1; errors that existed before are not yours.
2. Screenshots at 1440px, 1024px, and 390px for every route. Compare to the baseline for layout regressions.
3. Active nav state is correct on every route, including `/`.
4. Open every dropdown (profile, language) and every modal. Confirm they are fully visible, above the sidebar, and close correctly.
5. Scroll a long page: the sidebar stays put, the filter bar sticks at the top of the content column, nothing overlaps.
6. Switch to each other locale and check for label truncation and layout breakage.
7. Keyboard: Tab reaches every nav item in order with a visible focus ring; Escape closes the mobile drawer.
8. Production build passes (`npm run build`). Delete any generated output directory that was not there before and is not tracked.
9. Run the project's existing tests if any.

Tips for data-heavy pages: browser snapshots of large tables can exceed output limits. Prefer screenshots and small `evaluate` calls that return only what you need, or search the saved output file for the text you are checking.

## Delegation

If the project requires a Vue specialist agent for `.vue` edits, delegate as follows:
1. One agent builds the shell and tokens (`App.vue` plus any locale keys). Do this first and alone; every other change depends on it.
2. After that, split page and component polish across agents by disjoint files (one view or one component group per agent), in parallel.
3. Give each agent the token block, the rules in this file, and an explicit list of files it may touch.

## Final report to the user

State what changed, what you verified and how, what you did not verify, and any pre-existing problems you noticed but left alone.
