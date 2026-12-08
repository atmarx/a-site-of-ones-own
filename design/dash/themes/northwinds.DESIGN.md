---
version: alpha
name: Northwinds
description: An invented institution's theme, to show the dash taking one.  Northwinds University does not exist.
colors:
  primary: "#0c5a4a"
  on-primary: "#ffffff"
  secondary: "#9a5b13"
  tertiary: "#3d5a80"
  surface: "#fdfcf9"
  on-surface: "#1f2421"
  outline-variant: "#d9d6cc"
  error: "#a4231b"
  warning: "#855800"
  dark:
    primary: "#7fd1bd"
    on-primary: "#0d1512"
    surface: "#111715"
    on-surface: "#e6ebe8"
    outline-variant: "#2c3632"
    error: "#f28b82"
    warning: "#e2b457"
typography:
  headline-lg:
    fontFamily: '"Linux Libertine O", "Palatino Linotype", Palatino, "Book Antiqua", serif'
    fontSize: 38px
    fontWeight: 700
    lineHeight: 1.1
  headline-md:
    fontFamily: '"Linux Libertine O", "Palatino Linotype", Palatino, "Book Antiqua", serif'
    fontSize: 23px
    fontWeight: 700
    lineHeight: 1.2
  body-md:
    fontFamily: '"Noto Sans", "Segoe UI", system-ui, sans-serif'
    fontSize: 15px
    fontWeight: 400
    lineHeight: 1.5
  body-sm:
    fontFamily: '"Noto Sans", "Segoe UI", system-ui, sans-serif'
    fontSize: 13px
    fontWeight: 400
    lineHeight: 1.45
  label-md:
    fontFamily: '"Noto Sans", "Segoe UI", system-ui, sans-serif'
    fontSize: 13px
    fontWeight: 600
    lineHeight: 1.3
rounded:
  sm: 0px
  md: 2px
  lg: 2px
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
  page-title:
    textColor: "{colors.on-surface}"
    typography: "{typography.headline-lg}"
  site-name:
    textColor: "{colors.on-surface}"
    typography: "{typography.headline-md}"
  small-print:
    textColor: "{colors.on-surface}"
    typography: "{typography.body-sm}"
  sheet:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.on-surface}"
    rounded: "{rounded.lg}"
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

# Northwinds

## Overview

Northwinds University is invented, and so is this theme.  It is here to show what an institution's own `DESIGN.md` does to the dash: a spruce green in place of ink, warmer paper, an old-style serif, corners nearly square.  Nothing else about the page changes.

## Colors

- **Primary (#0c5a4a):** spruce.
- **Secondary (#9a5b13), tertiary (#3d5a80):** bronze and slate blue, for the map.
- **Surface (#fdfcf9), on-surface (#1f2421):** warm paper, green-black ink.
- **Error, warning:** kept close to the dash's own, a little warmer.

## Typography

Linux Libertine or Palatino for names; Noto Sans for the rest.

## Shapes

Nearly square: 2px.
