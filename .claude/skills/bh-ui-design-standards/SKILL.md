---
name: bh-ui-design-standards
description: BH UI design system - colour tokens (light/dark), typography scale, layout shell and component patterns (buttons, links, tabs, accordions, feedback notes, form inputs, tables, drag-and-drop lists, navigation, dashboards, detailed-input screens, plugin windows). Use whenever building, scaffolding, styling or reviewing a user interface (app, tool, dashboard, plugin or add-in UI, web page), even if styling is not mentioned. Not for backend or data logic with no UI.
---

# BH UI Design Standards

Tools should read as one family of products, whether web app, dashboard or plugin window. This skill holds that shared
visual language.

## What to do

1. **Read [references/design-guide.md](./references/design-guide.md)** before writing UI code: colour tokens (light and
   dark), the type scale, the layout shell and how each component looks and behaves.
2. **Use tokens, not one-off hex values**, so dark mode works throughout.
3. **Pick the closest composite pattern**: overview data -> dashboard; a library of records with many parameters ->
   detailed inputs; a small add-in window -> plugin window.
4. For other frameworks (React, WPF, tkinter), translate the values (colours, sizes, spacing, states) and behaviour into
   that framework's idioms.
5. **Test UI behaviour with pytest** (see [bhom-python testing](../bhom-python/SKILL-TESTING.md)).

## When something is not covered

Extend the system in its own spirit: reuse existing tokens, keep corners square (radius only on pills, progress bars and
maturity tags), keep the lime accent scarce and hover states subtle. No new accent colour, font or shadow-heavy style.

## In this repository

- Shared style rules live in `python_toolkit.style`; tkinter UI lives in `python_toolkit_ui`.
- The current tkinter themes (`python_toolkit_ui/theming/*.tcl`) and matplotlib style sheets **do not yet follow this
  guide**. Match the existing theme when changing existing tkinter widgets; retheming is separate, deliberate work.
- This repository is public. Do not add logos or other brand artwork, reference implementations, or project-specific
  material to this skill.
