---
version: alpha
name: Neutral
description: The dash's own theme, for an institution that has not supplied one.  It has no brand colour.  Ink, paper, and colour only where the host has something to say.
colors:
  primary: "#243447"
  on-primary: "#ffffff"
  secondary: "#4f6b62"
  tertiary: "#6b5a7a"
  surface: "#ffffff"
  on-surface: "#1c2128"
  outline-variant: "#d3d8de"
  error: "#b3261e"
  warning: "#8a5a00"
  dark:
    primary: "#c6d2e0"
    on-primary: "#14171c"
    surface: "#14171c"
    on-surface: "#e8eaee"
    outline-variant: "#313843"
    error: "#f28b82"
    warning: "#e2b457"
typography:
  headline-lg:
    fontFamily: Charter, "Bitstream Charter", "Sitka Text", Cambria, Georgia, serif
    fontSize: 34px
    fontWeight: 700
    lineHeight: 1.15
    letterSpacing: -0.01em
  headline-md:
    fontFamily: Charter, "Bitstream Charter", "Sitka Text", Cambria, Georgia, serif
    fontSize: 21px
    fontWeight: 700
    lineHeight: 1.25
  body-md:
    fontFamily: system-ui, -apple-system, "Segoe UI", Roboto, "Noto Sans", sans-serif
    fontSize: 15px
    fontWeight: 400
    lineHeight: 1.5
  body-sm:
    fontFamily: system-ui, -apple-system, "Segoe UI", Roboto, "Noto Sans", sans-serif
    fontSize: 13px
    fontWeight: 400
    lineHeight: 1.45
  label-md:
    fontFamily: system-ui, -apple-system, "Segoe UI", Roboto, "Noto Sans", sans-serif
    fontSize: 13px
    fontWeight: 600
    lineHeight: 1.3
rounded:
  sm: 3px
  md: 6px
  lg: 10px
  full: 9999px
spacing:
  xs: 4px
  sm: 8px
  md: 16px
  lg: 24px
  xl: 40px
components:
  page:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.on-surface}"
    typography: "{typography.body-md}"
  page-dark:
    backgroundColor: "{colors.dark.surface}"
    textColor: "{colors.dark.on-surface}"
  bar:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    typography: "{typography.label-md}"
  bar-dark:
    backgroundColor: "{colors.dark.primary}"
    textColor: "{colors.dark.on-primary}"
  button:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    typography: "{typography.label-md}"
    rounded: "{rounded.md}"
    padding: 8px
  sheet:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.on-surface}"
    rounded: "{rounded.lg}"
    padding: 24px
  page-title:
    textColor: "{colors.on-surface}"
    typography: "{typography.headline-lg}"
  site-name:
    textColor: "{colors.on-surface}"
    typography: "{typography.headline-md}"
  small-print:
    textColor: "{colors.on-surface}"
    typography: "{typography.body-sm}"
  rule:
    backgroundColor: "{colors.outline-variant}"
    height: 1px
  rule-dark:
    backgroundColor: "{colors.dark.outline-variant}"
    height: 1px
  dial-needs:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.error}"
  dial-needs-dark:
    backgroundColor: "{colors.dark.surface}"
    textColor: "{colors.dark.error}"
  dial-look:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.warning}"
  dial-look-dark:
    backgroundColor: "{colors.dark.surface}"
    textColor: "{colors.dark.warning}"
  map-series-2:
    backgroundColor: "{colors.secondary}"
    textColor: "{colors.on-primary}"
  map-series-3:
    backgroundColor: "{colors.tertiary}"
    textColor: "{colors.on-primary}"
---

# Neutral

## Overview

This is the theme the dash wears until an institution gives it one.  It is meant to be replaced: an institution keeps its own `DESIGN.md` with its other settings and the dash takes its colours, faces and corners from that.

The page's character does not come from this file.  It comes from three things no theme changes: the outline of units, the strip of dials read in one order everywhere, and unbuilt pieces drawn in pencil.  A theme supplies the ink.

## Colors

Neutral has no brand colour.  Its primary is a dark slate that reads as ink, so that the only colour on a quiet page is none at all.

- **Primary (#243447):** the bar across the head, buttons, links.  An institution's own colour goes here and the page becomes theirs.
- **On-primary (#ffffff):** words on the primary.
- **Surface (#ffffff) and on-surface (#1c2128):** paper and ink.  The page's background, secondary text and hatching are mixed from these two, so they sit right on any theme.
- **Outline-variant (#d3d8de):** rules and the edges of sheets.
- **Error (#b3261e):** a dial that needs someone.  Used for nothing else.
- **Warning (#8a5a00):** a dial to look at.  Dark enough to read as text on the surface.
- **Secondary (#4f6b62) and tertiary (#6b5a7a):** the second and third series when the tree is drawn as a map.  The page itself does not use them.

The `dark` group is the same set for a dark page.

## Typography

Serif for names, sans for everything read at length.  Both are faces already on the reader's machine: the dash asks the network for nothing.

- **headline-lg, headline-md:** Charter, or the nearest transitional serif the machine has.  The page's title, and the name of a site or a unit.
- **body-md, body-sm:** the system's own sans.  Rows, notices, forms.
- **label-md:** the same sans, heavier.  Column heads, buttons, the words on a dial.

Numbers are set with tabular figures wherever they stack: space used, counts, dates.

## Layout

One column up to about 76rem, with a narrower column beside it for what is said to everyone.  The outline indents one step per level.  Columns keep the same widths down the whole outline, so a dial is found by running the eye down, not by reading each row.

Spacing steps by the scale in the tokens and nothing between.

## Elevation & Depth

Flat.  A sheet is set off from the page by its edge and the page's slightly darker ground, not by a shadow.

## Shapes

Corners come from the theme: `md` for buttons and marks' frames, `lg` for sheets.  The marks on a dial keep their own shapes whatever the theme says, because the shape is the reading: a ring is fine, a triangle wants a look, a filled square needs someone, a short dash is no reading.

## Voice & Content Strategy

The host speaks plainly and says what it knows.  A notice starts with the dial it belongs to and a word for how much it matters.  Colour never carries a reading alone.

A piece that is not built says "Not yet" and what it waits on, and never when.  A piece the hosting team can already do by hand says "By asking".

## Components

- **bar:** the head of the page, in the primary.
- **button:** one filled button per sheet at most; the rest are plain links.
- **sheet:** a site, opened.
- **rule:** a hairline between rows.
- **dial-needs, dial-look:** a dial's mark and its word.
- **map-series-2, map-series-3:** the map's second and third series.

## Do's and Don'ts

- Do change every colour, face and corner here.
- Do keep error and warning readable as text on your surface (4.5 to 1).
- Don't give `primary` a colour close to `error` or `warning`: the page would cry wolf.
- Don't rely on your colours to tell fine from failing.  The shapes and the words do that; leave them.
