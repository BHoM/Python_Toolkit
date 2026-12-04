# BH UI Design Standards — Design Guide

Based on version 2 of the guide (9 October 2026). This copy is edited for a public repository: brand artwork, the
reference implementation file and project-specific screens are not included.

This is the visual and interaction system for BH applications and tools (web apps, plugin UIs, dashboards, utilities).
Apply these tokens and patterns whenever scaffolding or styling an interface so it feels like part of one family.

## Core principle: everything is a token

Every colour is a CSS custom property, redefined under `html[data-theme=dark]`. Never hardcode a hex colour in a component — reference the variable — so dark mode works automatically. Theme is toggled by setting `data-theme="dark"` / `data-theme="light"` on `<html>`.

## Colour tokens

```css
:root{
  --page:#F9F9F7;        /* app background */
  --surface:#ffffff;     /* cards, inputs, top bar */
  --soft:#EBEAEA;        /* subtle fills: table headers, chips, dashed drop zones */
  --text:#121212;        /* primary text */
  --muted:#555555;       /* secondary/help text */
  --border:#D7D6D6;      /* default hairline border */
  --strong:#C9C8C8;      /* dashed borders, stronger dividers */
  --nav:#fff;            /* sidebar/nav background (white in light theme) */
  --selected:#F2F2F2;    /* active nav row background */
  --nav-text:#121212;    /* nav link text */
  --nav-active-text:#121212;
  --nav-label:#555555;   /* nav group labels ("COMPONENTS") */
  --nav-count:#8C8C8C;   /* item counts in the nav; search placeholder */
  --nav-hover:#F7F7F7;   /* nav row hover */
  --lime:#c4d600;        /* BH Lime — the one accent colour: active states, progress fill, featured actions */
  --accent:#000;         /* checkbox/radio/toggle accent */
  --success:#6cc24e;
  --delete:#bc204b;
  --warning:#eb671c;
  --track:#e8eae7;       /* scrollbar / progress track */
  --thumb:#797575;       /* scrollbar thumb */
  --progress:#797575;    /* progress bar track */
  --pressed:#797575;     /* active/pressed button fill */
  --link:var(--text);    /* hyperlink text + underline */
  --link-hover:#555555;  /* hyperlink hover text (lighter in light mode) */
}
html[data-theme=dark]{
  --page:#202125; --surface:#28292d; --accent:#fff;
  --soft:#30343a; --text:#f9F9F7; --muted:#b7bbc0;
  --border:#3c3d40; --selected:#3c3d42; --strong:#697078;
  --nav:#292a2e; --track:#30343a; --thumb:#8a9098;
  --nav-text:#d2ccc8; --nav-active-text:#fff; --nav-label:#b7bbc0;
  --nav-count:#8a9098; --nav-hover:#33363B;
  --progress:#59616a; --pressed:#747d86;
  --featured-text:#121212;
  --secondary-bg:#33363B; --secondary-border:#5A5E66;
  --secondary-hover-bg:#41454B; --secondary-hover-border:#6B7078;
  --primary-hover:#b1b1b1;
  --link-hover:#b7bbc0;  /* hyperlink hover text (darker in dark mode) */
}
```

Lime (`--lime` / `#C4D600`) is a single, deliberately scarce accent — active nav indicator, progress fill, "featured" button, active tab underline. Don't spread it across many elements at once; the palette is otherwise built from near-neutral greys plus one status colour trio (success/delete/warning).

## Typography

Font stack: `'Segoe UI', Tahoma, Geneva, Verdana, sans-serif` everywhere — no display/serif font.

Use only these six size / line-height pairs. Don't introduce in-between sizes such as 14, 15, 20 or 30px.

| Role | Size / line-height | Used for |
|---|---|---|
| Display | 32 / 40 | Big stat and KPI numbers |
| Page title | 24 / 32 | The page's `<h1>` |
| Section | 18 / 24 | `<h2>`, the product title in the top bar, icon glyphs |
| Sub-heading | 16 / 22 | `<h3>`, card and panel titles |
| Body | 13 / 20 | Everything else: paragraphs, inputs, buttons, table cells, intro text, field labels, eyebrows |
| Caption | 12 / 16 | Help text, small table detail, pills, tags, tooltips, nav group labels, code |

Headings may be weight 600 or 700; match the surrounding screen. Small uppercase labels (nav group labels, eyebrows) use the Caption or Body size with `letter-spacing:.12em` and bold weight; sidebar group labels use `var(--nav-label)`.

Section and nav titles are plain words ("Foundations", "Dashboard"), never numbered ("01 Foundations").

Copy tone: concise, engineering register, units always shown (`22°C`, `10 l/s/person`, `4 ACH`) rather than vague labels.

## Hyperlinks

Inline links in body text and captions use the `.link` class. They don't introduce a link colour: a link is the same colour as the text around it and is marked by its underline alone.

- **Rest**: `color:var(--link)` (which is `var(--text)`), underlined in the same colour, `text-decoration-thickness:1px`, `text-underline-offset:3px`.
- **Hover**: the underline fades to transparent and the text shifts to `var(--link-hover)`, which is lighter in light mode (`#555555`) and darker in dark mode (`#b7bbc0`). Both colour changes transition over 150ms ease.
- **Focus**: `:focus-visible` gets a 2px outline in `var(--text)` with a 2px offset.
- Links take the size of the text they sit in (Body 13/20 or Caption 12/16). Never bold or lime.

```css
.link{color:var(--link);text-decoration:underline;text-decoration-color:var(--link);text-decoration-thickness:1px;text-underline-offset:3px;cursor:pointer;transition:color .15s ease,text-decoration-color .15s ease}
.link:hover{color:var(--link-hover);text-decoration-color:transparent}
.link:focus-visible{outline:2px solid var(--text);outline-offset:2px}
```

This is for links in running text. Navigation links (sidebar, breadcrumb, top-bar search results) and button-styled links (`a.btn`) keep their own component styles.

## Layout shell

- **Top bar**: 56px tall, sticky, `background:var(--surface)`, bottom border `1px solid var(--border)`. A single flex row (`padding:0 16px 0 22px; gap:16px`), not a `268px | 1fr` grid. The left side is the brand group:
  - the company logo (24px tall) starting at x=22, so it lines up with the sidebar's link text;
  - a vertical divider, `1px × 24px`, `background:var(--strong)`, with `margin:0 20px`;
  - the product title (Section 18/24, weight 600, no letter-spacing, ellipsis if too long);
  - the maturity tag, 12px after the title.

  The right side (`margin-left:auto`, `gap:8px`) holds, in order:
  - a **search field** with a results dropdown (described below), plus 8px extra space after it;
  - the theme toggle with its labels;
  - an **account avatar**: a 32px circle filled with `var(--text)`, initials in `var(--surface)` 12/16 bold, 8px extra space before it. It opens the account menu.

  The theme toggle is `.theme` (48×26, 13px radius, 18px knob that travels 20px — not the 45px `.switch` used for form settings), with plain `<span>Light</span>` / `<span>Dark</span>` labels either side: Body 13/20, regular weight, `var(--text)`, no uppercase or letter-spacing, 8px gap.

  The top bar is identical whether the sidebar is open or collapsed. Only on narrow screens (≤900px), where the sidebar is an overlay, a second burger (`.top-burger`) appears before the logo when the sidebar is closed. At ≤900px the search, divider and Light/Dark words are hidden. At ≤600px the product title is hidden too, leaving logo + tag.
- **Top-bar search field**: `.top-search`, 320×36, 1px `var(--border)`, no radius, `padding:0 12px`, no icon, placeholder in `var(--nav-count)`. The border turns `var(--text)` on focus. A small `/` key hint (20px, `var(--soft)` fill, bordered) sits inside the right edge and hides on focus or once there's text. Pressing `/` anywhere outside a field focuses the search.
- **Search results dropdown**: built on the ARIA combobox pattern. The input has `role="combobox"`, `aria-expanded`, `aria-controls` and `aria-activedescendant`; the list has `role="listbox"` with `role="option"` items.
  - **Panel**: as wide as the field, 4px below it, `var(--surface)`, 1px `var(--border)`, `box-shadow:0 8px 24px rgba(0,0,0,.15)`, max 360px tall with scrolling.
  - **Results**: up to 8, each a two-line option. The name is Body 13/20, with the matched characters bold. Its location in the app sits underneath in Caption 12/16 `var(--muted)`.
  - **Ranking**: names that start with the query, then names with a word starting with it, then names containing it, then location matches, then matches in the component's help text.
  - **Highlighted option**: `var(--selected)` fill with the 4px lime left border, the same treatment as the active nav row. The first result is highlighted by default.
  - **Keyboard**: ↑/↓ move, Enter opens, Esc closes (a second Esc clears). Mouse hover moves the highlight.
  - **Choosing a result**: jumps to the heading or opens the page, then clears and closes the search.
  - **No results**: a muted "No results match "…"" line.
- **Burger glyph**: a 24×24 SVG, `viewBox="0 0 24 24"`, `stroke-width="2"`, round caps, path `M4 6h16M4 12h16M4 18h16`, inside a 40×40 transparent icon button. Never fake it with CSS bars, because they render heavier. If inline SVG isn't possible, use the same SVG as a CSS `mask` over `background:currentColor`.

**Maturity tags** — the small pill next to the product title (and on any tool card or list row) says how far along a tool is. Use one of four, with the sentence-case label exactly as written, each in its own brand colour (lime is deliberately not used):

| Tag | Fill (both themes) | Text | Contrast | Meaning |
|---|---|---|---|---|
| Beta | Bright Green `#6CC24E` | `#121212` | 8.4:1 | Feature-complete, being tested ahead of wider rollout |
| Alpha | Bright Blue `#00A9E0` | `#FFFFFF` | 2.7:1 | Working but not yet polished or validated |
| Prototype | Bright Purple `#702F8A` | `#FFFFFF` | 8.5:1 | Earliest working version, expect change |
| Coming soon | Bright Grey `#E3E0D6` | `#121212` | 14.2:1 | Announced but not yet available |

All four are identical in the light and dark themes, so no theme overrides are needed. Alpha uses white text by choice; at 2.7:1 it is below the 4.5:1 guideline for small text, so keep the tag bold and at its full 12px size, and use Mid Blue `#006DA8` (5.6:1 with white) if that tag ever needs to be more legible. Bright Grey is close to a white page, so on light surfaces give the Coming soon tag a faint edge (`box-shadow:inset 0 0 0 1px rgba(0,0,0,.22)`); drop the edge in the dark theme.

Shape: `display:inline-flex; align-items:center; justify-content:center; height:18px; padding:0 10px 2px; font-size:12px; line-height:16px; font-weight:700; border-radius:4px`, the one place a small corner radius is used. The 2px of bottom padding is deliberate: Segoe UI sits low in its line box, so this centres the text optically in the pill. Keep the colours as CSS variables (`--mat-beta`, `--mat-beta-fg` and so on) so they can be changed in one place. A finished tool drops the tag entirely. Don't invent other labels such as "Internal" or a team name.

**Logo** — use the official logo artwork, never a text imitation. It is not stored in this repository: obtain the light
and dark variants from the brand team, swap between them with the theme (no CSS filters), and size them with
`height:24px;object-fit:contain`.

- **Body layout**: grid `268px nav | 1fr main`. The nav is `position:sticky`, full remaining height, `background:var(--nav)` (white in light, `#292a2e` in dark) with a `1px solid var(--border)` right edge.
  - **Head row**: the first row is the burger (`aria-label="Hide navigation"`, `aria-expanded`) followed by the first group label, in a flex row with `gap:6px; padding-left:8px; margin-bottom:8px`. The nav itself has `padding:8px 0 20px`.
  - **Group labels**: 12/16, bold, uppercase, `letter-spacing:.12em`, `var(--nav-label)`, `padding:0 18px 8px`.
  - **Links**: 13/20 in `var(--nav-text)`, `padding:9px 24px 9px 18px` plus a 4px transparent left border, so the text starts at x=22. Each link is a flex row with `justify-content:space-between`. An optional **count** sits on the right: 12/16, `var(--nav-count)`, tabular numbers.
  - **States**: hover is `var(--nav-hover)`. Active is `var(--selected)` (`#F2F2F2`) with a **lime** 4px left border, bold text in `var(--nav-active-text)`, and the count staying regular weight.
  - **Sub-headings**: the active section expands to list its sub-headings (`.nav-sub`, straight after the link). Only the active section is expanded.
    - Each sub-link is Body 13/20, regular, `var(--nav-label)`, `padding:5px 24px 5px 34px` plus the 4px transparent border, so the text is indented 12px from its parent.
    - Hover is `var(--nav-hover)` with `var(--nav-text)`.
    - The sub-heading currently in view (`.current`, updated on scroll) is `var(--nav-active-text)` at weight 600. It gets no lime bar or fill, because those stay on the parent.
    - Give the target headings ids and `scroll-margin-top` so they land below the top bar.
  - Anything else placed in the nav (project cards, footer buttons) uses the same 18px side inset.
- **Main content**: `padding:30px`, `max-width:1500px`. Section headings get `margin-top:38px` and `scroll-margin-top` so in-page anchor nav lands below the sticky top bar.
- **Collapsible sidebar (burger)**: the burger in the sidebar's head row adds a `nav-collapsed` class to `<body>`.
  - On desktop the nav column animates from 268px to a **56px rail**: still white, with its right border, and holding only the burger in the same spot (x=8, the top of the rail). The group label and links are hidden, and the main area takes the rest of the width.
  - Clicking the burger again reopens the sidebar. Swap its `aria-label`/`title` between "Hide navigation" and "Show navigation", and keep `aria-expanded` in sync.
  - Don't add other icons to the rail. It is only there to hold the burger.
  - Full-page overlays start at `left:268px` (or `56px` when collapsed).
- **Responsive (≤900px)**: the sidebar starts closed and the burger opens it as a fixed overlay (268px wide, `transform:translateX(-100%)` when closed) without reflowing the page. Choosing a link closes it again. Any 2/3/4-column grids collapse to 1 column.
- **Settings drawer**: a fixed panel anchored to the right edge (`width:330px`), slid in/out with `transform:translateX(105%)` ↔ `translateX(0)`.
- **Account menu**: opened from the avatar. It's a small fixed dropdown (`right:16px; top:52px`) with plain buttons stacked vertically: Settings (opens the settings drawer), Help, About, Tutorial, Report bug, View change log. Don't put separate help/settings/"more" icon buttons in the top bar.

## Components

**Buttons** (`.btn`, 40px tall, `padding:0 16px`, square corners — no border-radius anywhere in this system):
- `.primary` — solid `var(--text)` fill, `var(--surface)` text. The default call-to-action.
- `.secondary` — surface background, 1px border in text colour. The default/neutral action.
- `.featured` — solid lime fill. Use sparingly for one standout action.
- `.destructive` — solid `var(--delete)` fill, white text. Irreversible actions only.
- `.icon` — 40×40 square icon-only button, transparent, `border-radius:0`, with the glyph inside at 20×20 (`.icon svg{width:20px;height:20px}`); hover tints with `--secondary-hover-bg`; an active "pressed" state fills solid with `--pressed` + white icon for tactile click feedback.
All hover states are subtle background/border shifts; avoid drop shadows or scale transforms.

**Tabs** — flex row, `gap:18px`, bottom border on the row; the active tab gets a 3px **lime** underline and full-strength text colour, inactive tabs are muted.

**Breadcrumb** — an `<ol>` in `<nav aria-label="Breadcrumb">`. Earlier levels are muted links that darken and underline on hover, separated by a small CSS chevron; the current page is bold text with `aria-current="page"` and is not a link. For long paths collapse the middle behind a small bordered "…" button that reveals the hidden levels.

**Stepper** — an `<ol>` of steps for a short, ordered task. Each step is a 30px circle with a label beneath and a 2px connector line to the previous step. Completed steps are filled black with a tick, the current step is **lime** with its number and `aria-current="step"`, upcoming steps are outlined with muted labels. Pair it with Back and Next buttons (Next becomes Finish on the last step). Show "Step n of N" in a soft panel below.

**Tooltip** — shown on hover and keyboard focus (`role="tooltip"`, linked with `aria-describedby`). The standard tooltip is a short one-sentence bubble, Caption size: near-black with white text in the light theme, `#3c3d42` with a 1px `#697078` edge in the dark theme, with a small arrow. For a heads-up use the tinted tooltip, which takes the colours of the Note, Tip and Important feedback notes: a tinted background, an icon (`i`, `+`, `!`) and a bold coloured lead sentence followed by regular text. In the dark theme the Important tooltip is a dark brown block (`#3d2915`) with an orange (`#f0a060`) bold lead and light body text.

**FAQ / accordion** — bordered card, header is a full-width button with the question plus a chevron SVG that rotates 180° on open; body is hidden/shown by toggling an `.open` class (no animation needed, but a short transition on the arrow rotation).

**Feedback notes** — a left 4px colour bar + tinted header + plain body, three variants sharing one class shape (`.feedback-note.<variant>`):
- `note` — blue (`#036EA9` bar/text, `#D9F2FA` header bg) — general callouts.
- `tip` — teal (`#00A499` / `#DEF3F2`) — usage tips.
- `important` — orange (`#D06A13` / `#F9ECE0`) — steps critical to correct use.
Each has an icon, an uppercase bold title, and body copy below. In the **dark theme** a note is a single tinted block with no side bar or header band: `note` `#10364a` with a `#6cc3ee` title, `tip` `#0f3533` with `#4fd1c5`, `important` `#3d2915` with `#f0a060`, and light body text (`var(--text)`).

**Form inputs** — `.input`, 48px tall (compact/utility contexts may use 40 or 32px), 1px border, no radius, `padding:0 12px`. A `.field` wraps a bold 13px label above the input and an optional muted `.help` line below. Selects use the same `.input` shape. Search inputs get a left-inset icon (`padding-left:42px`).

**Selection controls** — native checkboxes/radios styled via `accent-color:var(--accent)` (no custom SVG replacements needed); a custom pill toggle switch (`.switch`, 45×26px, knob slides via `transform:translateX(...)`, `aria-pressed` drives state) for boolean settings.

**Token / chip input** — a bordered box containing removable pill chips (`.token` + `×` remove button) with a borderless text input inline at the end for adding new ones (Enter to add, Backspace on empty to remove last).

**Drag-and-drop file zone** — large dashed border (`2px dashed var(--strong)`) box with soft fill and centred prompt text.

**List-to-list transfer** (available items ↔ selected items) — two bordered panels side by side with a centre arrow glyph between them; each panel has a header (title + a pill count badge) and a scrollable list of draggable item cards (drag handle, name, muted description, and a move-direction button as a non-drag fallback). Empty panels show a dashed "Drag items here" placeholder. Include a live-region status line announcing moves, plus Reset / Save actions.

**Save/status panel** — a status dot (`--success` green) + short state label ("Changes saved" / "Draft saved" / "Published") + muted last-saved timestamp, with secondary ("Save draft") and primary ("Publish") buttons.

**Tables** — plain bordered cells, `var(--soft)` header background, 13px text, numeric columns right-aligned. Status/result cells use a `.pill` badge (soft fill, bordered, bold small text, optional status dot) rather than colour-coding whole rows. Reserve the pill treatment for genuine status/state values (a result, a workflow stage) — a plain descriptive/categorical column (a type, a discipline, a name) should render as ordinary text like any other cell, not get boxed just because it happens to come from a fixed set of values.

**Data table** — the pattern for a list of records the reader scans, sorts and totals (a takeoff, a schedule, a results list). It is a bordered panel in three parts:
- *Toolbar* (min 64px, 1px `var(--text)` rule beneath): the title (Section 18/24) with a `.pill` count tag ("19 spaces"), a 40px filter field with a search icon, one or two groups of view tabs (bold 13px, 3px lime underline on the active one, sitting on the toolbar's bottom rule), and a secondary Export button with a chevron pushed to the right.
- *Table*: horizontal hairlines only (no vertical rules or cell boxes); header labels in Caption size, bold, uppercase, `letter-spacing:.08em`, each a button that sorts and shows ↑ or ↓ on the active column (`aria-sort` on the `<th>`); a native checkbox column with a select-all in the header (indeterminate when partly selected); an optional 12px colour swatch before the name; names bold, descriptive columns muted; numeric columns right-aligned with `font-variant-numeric:tabular-nums`; a status `.pill` with a coloured dot (success green for OK, warning orange for check). The body scrolls inside a fixed height (about 300px) with a sticky header, using `box-shadow:inset 0 -1px 0` for the header rule because borders don't stick. Unticked rows dim to muted text; never use `opacity`.
- *Footer*: hairline above, muted 13px text with the key figure in bold Sub-heading 16/22 (for example "Total **588.55 m²** over 19 spaces") and a selected count ("19 of 19 selected").
Keep the older bordered table for small, static grids such as the example screens.

**Progress bar** — a track (`var(--progress)` background) with a lime fill inside, both fully rounded (this is the one place a pill radius is used), typically paired with a percentage caption underneath.

**Metric / KPI card** — a plain `.card` containing a large bold number (32–42px), an uppercase bold label, a muted sub-caption, and often a progress bar underneath.

## Composite page patterns

Use these as starting layouts for whole screens.

- **Dashboard**: a filter row (2–4 selects side by side) → a row of metric/KPI cards → a 2-column row of charts → a
  detailed results table below.
- **Detailed inputs**, for a library of records each carrying many parameters:
  - **Page header**: eyebrow, page title, a lead line, and a secondary Export ▾ button on the right.
  - **Layout**: a two-column grid, about 1 : 2.
  - **Library card (left)**: title, a 40px search field, and a scrolling list grouped under soft-grey category headers
    (bold, `.08em`, muted). Each item is a full-width row with a hairline beneath and a status dot on the right. The
    active item gets `var(--selected)`, the 4px lime bar, bold text and a teal dot.
  - **Detail card (right)**:
    - **Header**: a muted eyebrow above the record name (18/24). On the right, a version chip (soft fill), secondary
      buttons, and a status tag: For review is orange `#D06A13` on `#F9ECE0`, Approved is teal `#00756E` on `#DEF3F2`,
      Draft is muted on soft.
    - **Tabs**: with the lime underline.
    - **Parameter panels**: a stack of bordered panels, each with a bold title and its source reference right-aligned
      in muted text, then a table with columns PARAMETER · VALUE · UNIT · SOURCE · actions. Header labels are Caption,
      bold, uppercase, `.08em`, on a soft fill.
    - **Values**: editable 120×36 inputs in bold. Units and sources are muted, with a `⋯` icon button at row end.
    - **Edits**: an edited value turns orange (border `#D06A13`, fill `#F9ECE0`). A sticky save bar ("n unsaved
      changes · Discard · Save draft") appears at the bottom of the card.
- **Plugin / utility window** (for add-ins in desktop host applications): a compact borderless card with a 36px title
  row (12px bold title, 46×35 caption buttons, red close on hover) and 10px content margins. Controls are 26px high
  with 12px text; table rows are 30px with hairline separators. A 55px footer holds load/save actions on the left and
  OK then Cancel on the right, with 8px between buttons. Disabled controls drop to 50% opacity, never recoloured.

## Interaction conventions

- Prefer a single page-level scroll; avoid nested scrollbars except for genuinely long or wide content (fixed-height preview boxes, or horizontally-scrollable technical tables).
- Keep hover/active feedback subtle — background/border tint, not shadows or motion. The one exception is a solid "pressed" fill on buttons/icons for a split second on click, giving tactile confirmation.
- Icon-heavy chrome (top bar, nav) always needs an accessible label even when only an icon is shown at narrow widths.
- When adding a new colour need, extend the token list (add a variable with light + dark values) rather than hardcoding — this keeps dark mode correct for free.
