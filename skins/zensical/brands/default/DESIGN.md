---
version: alpha
name: Research web hosting (default)
description: >-
  The look a host wears until its institution gives it a DESIGN.md of its
  own: a gentle blue, daylight pages, serif titles over a plain sans.  It is
  meant to be replaced, and to look finished until it is.
colors:
  primary: "#2b5a87"
  primary-deep: "#1d3f60"
  secondary: "#56606d"
  tertiary: "#3d78b5"
  neutral: "#f6f8fa"
  surface: "#f6f8fa"
  on-surface: "#1b232d"
  on-primary: "#ffffff"
  line: "#d7dde5"
  white: "#ffffff"
  night-950: "#0f1823"
  night-900: "#172433"
  night-text: "#d3dce7"
  night-muted: "#a9b6c5"
  sky: "#9fc6ee"
  sky-pale: "#cfe3f7"
typography:
  headline-lg:
    fontFamily: Charter
    fontSize: 2.25rem
    fontWeight: 700
    lineHeight: 1.15
    letterSpacing: -0.01em
  headline-md:
    fontFamily: Charter
    fontSize: 1.5rem
    fontWeight: 700
    lineHeight: 1.25
  headline-sm:
    fontFamily: Charter
    fontSize: 1.2rem
    fontWeight: 700
    lineHeight: 1.3
  body-lg:
    fontFamily: system-ui
    fontSize: 1.15rem
    fontWeight: 400
    lineHeight: 1.6
  body-md:
    fontFamily: system-ui
    fontSize: 1rem
    fontWeight: 400
    lineHeight: 1.6
  body-sm:
    fontFamily: system-ui
    fontSize: 0.875rem
    fontWeight: 400
    lineHeight: 1.5
  label-sm:
    fontFamily: system-ui
    fontSize: 0.85rem
    fontWeight: 600
    lineHeight: 1.4
  caption:
    fontFamily: system-ui
    fontSize: 0.78rem
    fontWeight: 400
    lineHeight: 1.4
  code-sm:
    fontFamily: ui-monospace
    fontSize: 0.875rem
    fontWeight: 400
    lineHeight: 1.5
rounded:
  sm: 4px
  md: 8px
spacing:
  xs: 4px
  sm: 8px
  md: 16px
  lg: 24px
  xl: 40px
  xxl: 64px
components:
  page:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.on-surface}"
  link:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.primary}"
  header:
    backgroundColor: "{colors.white}"
    textColor: "{colors.on-surface}"
  hero:
    backgroundColor: "{colors.primary-deep}"
    textColor: "{colors.white}"
  divider:
    backgroundColor: "{colors.line}"
    height: 1px
  page-night:
    backgroundColor: "{colors.night-950}"
    textColor: "{colors.night-text}"
  panel-night:
    backgroundColor: "{colors.night-900}"
    textColor: "{colors.night-text}"
  link-night:
    backgroundColor: "{colors.night-950}"
    textColor: "{colors.sky}"
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    rounded: "{rounded.sm}"
---

## Overview

The platform's own look, for a host whose institution has not given it one.
Daylight pages, a white header, and one deep blue panel on the home page.  It
says nothing about any university: no crest, no motto, no second colour.

## Colors

- **Primary — blue (#2b5a87):** headings, links (underlined), buttons.
- **Primary-deep (#1d3f60):** the home page's panel, with white type.  Nowhere else.
- **On-surface (#1b232d):** body text.  **Secondary (#56606d):** metadata.
- **Tertiary (#3d78b5):** focus rings and the short rule under a title.  It is a
  mark, and never sets text.
- **Dark scheme:** night-950 page, night-900 panels, night-text body,
  night-muted metadata, sky links, sky-pale on hover.  Tertiary's place is
  taken by sky.

## Typography

Titles in a book serif: `Charter, "Bitstream Charter", "Sitka Text", Cambria,
Georgia, serif`.  Everything else in the system's own sans: `system-ui,
-apple-system, "Segoe UI", Roboto, "Noto Sans", sans-serif`.  Code in
`ui-monospace, Menlo, Consolas, monospace`.  No font is downloaded.  Labels
are sentence case.

## Layout

A comfortable measure, generous space between sections.

## Elevation & Depth

Flat.  Hairlines, not shadows.

## Shapes

Small corners: 4px on controls, 8px on panels.

## Components

The header is white with blue ink.  The hero is primary-deep with white type.

## Do's and Don'ts

- **Don't** set tertiary text on light ground.
- **Don't** use primary-deep anywhere but the home page's panel.
