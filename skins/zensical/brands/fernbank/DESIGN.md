---
version: alpha
name: Fernbank Field Station
description: >-
  A second brand, for proving the theme is generic: a field station in a
  river valley.  Daylight chrome, moss and ochre, a humanist sans throughout.
colors:
  primary: "#24513b"
  secondary: "#5b6359"
  tertiary: "#b8741a"
  neutral: "#f7f6f1"
  surface: "#f7f6f1"
  on-surface: "#1d2420"
  on-primary: "#ffffff"
  line: "#d9dcd3"
  white: "#ffffff"
  moss-950: "#0f1f17"
  moss-900: "#16291f"
  fern-text: "#d6e4d9"
  lichen: "#c9e4a8"
  ochre-bright: "#e9a94a"
typography:
  headline-lg:
    fontFamily: Avenir Next
    fontSize: 2.2rem
    fontWeight: 600
    lineHeight: 1.15
    letterSpacing: -0.01em
  headline-md:
    fontFamily: Avenir Next
    fontSize: 1.45rem
    fontWeight: 600
    lineHeight: 1.25
  headline-sm:
    fontFamily: Avenir Next
    fontSize: 1.15rem
    fontWeight: 600
    lineHeight: 1.3
  body-lg:
    fontFamily: Avenir Next
    fontSize: 1.15rem
    fontWeight: 400
    lineHeight: 1.6
  body-md:
    fontFamily: Avenir Next
    fontSize: 1rem
    fontWeight: 400
    lineHeight: 1.55
  body-sm:
    fontFamily: Avenir Next
    fontSize: 0.875rem
    fontWeight: 400
    lineHeight: 1.5
  label-sm:
    fontFamily: Avenir Next
    fontSize: 0.85rem
    fontWeight: 600
    lineHeight: 1.4
  caption:
    fontFamily: Avenir Next
    fontSize: 0.75rem
    fontWeight: 400
    lineHeight: 1.4
  code-sm:
    fontFamily: ui-monospace
    fontSize: 0.875rem
    fontWeight: 400
    lineHeight: 1.5
rounded:
  sm: 8px
  md: 14px
spacing:
  xs: 4px
  sm: 8px
  md: 16px
  lg: 28px
  xl: 44px
  xxl: 64px
components:
  page:
    backgroundColor: "{colors.neutral}"
    textColor: "{colors.on-surface}"
  link:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.primary}"
  header:
    backgroundColor: "{colors.white}"
    textColor: "{colors.on-surface}"
  hero:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.white}"
  divider:
    backgroundColor: "{colors.line}"
    height: 1px
  page-night:
    backgroundColor: "{colors.moss-950}"
    textColor: "{colors.fern-text}"
  panel-night:
    backgroundColor: "{colors.moss-900}"
    textColor: "{colors.fern-text}"
  link-night:
    backgroundColor: "{colors.moss-950}"
    textColor: "{colors.lichen}"
  accent-night:
    backgroundColor: "{colors.moss-950}"
    textColor: "{colors.ochre-bright}"
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    rounded: "{rounded.sm}"
---

## Overview

Fernbank is a field station: mud on the boots, notebooks in the rain.  The site
is daylight.  The header is plain white with moss ink; the only dark ground is
the home page's moss panel.  Ochre marks things, it never sets text on light.

## Colors

- **Primary — Moss (#24513b):** headings, links (underlined), buttons, the hero.
- **On-surface (#1d2420):** body text.  **Secondary (#5b6359):** metadata.
- **Tertiary — Ochre (#b8741a):** focus rings and rules only, never text on light.
- **Night:** moss-950 page, moss-900 panels, fern-text body, lichen links,
  ochre-bright for the one accent.

## Typography

One family, a humanist sans: `"Avenir Next", "Segoe UI", Candara, "Gill Sans",
"Noto Sans", sans-serif`.  Headings are semibold.  Labels are sentence case.

## Layout

Generous.  Rounder than most: `sm` 8px, `md` 14px.

## Elevation & Depth

Flat.

## Shapes

Soft corners, never pills.

## Components

The header is white.  The hero is moss with white type.

## Do's and Don'ts

- **Don't** set ochre text on light ground.
