# Accessibility: the standard we build and check against

**Target: WCAG 2.2, Level AA**, for everything SoOO emits: themes as we set them up, example sites, Zensical skins, the desk, the directory and the guide.

**Why 2.2 and not 2.1:** the law most of our hosts answer to names 2.1 AA.  2.2 AA contains all of it and adds nine success criteria, six of them at A or AA.  Building to 2.2 AA meets the legal floor with room to spare.

## The rule, as of 2026-12-17

- **DOJ's ADA Title II web rule** (28 CFR Part 35, subpart H) requires state and local government web content, which includes public universities, to meet **WCAG 2.1 Level AA**.
- **An April 2026 interim final rule moved the dates:**
  - entities serving 50,000 or more: **April 26, 2027**
  - smaller entities: **April 26, 2028**
  - The standard itself didn't change.
- **It is reported to be under legal challenge.**  Nora keeps the current status and the policy wording; this page only sets what the code must do.
- **Private universities** answer to Title III and Section 504 instead, and courts there have looked to WCAG 2.1 AA as well.

Sources: [ADA.gov, 2026 interim final rule](https://www.ada.gov/assets/pdfs/2026-ifr.pdf), [EdTech Magazine](https://edtechmagazine.com/higher/article/2025/06/guide-ada-title-ii-accessibility-rule-perfcon), [Consumer Financial Services Law Monitor](https://www.consumerfinancialserviceslawmonitor.com/2026/04/doj-extends-title-ii-ada-web-accessibility-rule-compliance-deadlines-for-state-and-local-governments/).

## What every page we make must do

Each item gives the WCAG criterion it answers.

**Structure**
- **One `h1`** per page.  Headings go down one level at a time.  (1.3.1, 2.4.6)
- **Landmarks:** a `header`, a `nav` with a name if there's more than one, a `main` and a `footer`.  (1.3.1)
- **A "Skip to content" link** that works.  WordPress block themes print one; don't remove it.  (2.4.1)
- **The page's language** is set: `lang` on `html`.  (3.1.1)

**Text and color**
- **Contrast:** at least 4.5:1 for body text, and 3:1 for large text (24px, or 18.66px bold).  This includes text over a picture: measure it against the lightest part of the picture behind the words, not the overlay color alone.  (1.4.3)
- **Non-text contrast:** 3:1 for borders of controls, focus rings and icons that carry meaning.  (1.4.11)
- **Never color alone:** a link inside running text is underlined.  A title or menu link that isn't underlined must be obviously a link by its place (a heading, a menu) and underline on hover and focus.  (1.4.1)
- **Text spacing:** nothing clips or overlaps with line height 1.5, paragraph spacing 2em, letter spacing 0.12em and word spacing 0.16em.  (1.4.12)
- **Reflow:** at 320 CSS pixels wide, nothing scrolls sideways except tables and code.  (1.4.10)
- **Resize:** text zoomed to 200% loses nothing.  (1.4.4)

**Keyboard and focus**
- **Everything works with a keyboard alone,** in a sensible order.  (2.1.1, 2.4.3)
- **A visible focus ring** on everything focusable, at 3:1 against its background, at least 2px.  (2.4.7, 1.4.11; 2.4.13 is AAA but we follow it where it's cheap)
- **Focus is never hidden** under a sticky header or a cookie bar.  (2.4.11, new in 2.2)
- **No keyboard traps.**  (2.1.2)

**Pointer and touch**
- **Targets at least 24×24 CSS pixels,** or spaced so a 24px circle around each doesn't touch another.  (2.5.8, new in 2.2)
- **No drag-only actions.**  (2.5.7, new in 2.2)

**Movement**
- **Anything that moves for more than five seconds has a pause.**  The Slow drift hero's pause is a Details block.  (2.2.2)
- **`prefers-reduced-motion: reduce`** stops every animation and transition that isn't essential.  (2.3.3 is AAA; we do it anyway)
- **Nothing flashes** more than three times a second.  (2.3.1)

**Pictures and media**
- **Every meaningful image has alt text** that says what's in it.  A decorative image has `alt=""`.  The pictures behind a hero are decorative, since the words over them carry the meaning.  (1.1.1)
- **Video has captions.**  Audio has a transcript.  (1.2.2, 1.2.3)

**Forms**
- **Every field has a visible label,** tied to it.  Errors say what's wrong in words, next to the field.  (1.3.1, 3.3.1, 3.3.2)
- **Don't ask again for what someone already typed** in the same process.  (3.3.7, new in 2.2)
- **No sign-in step that relies on a memory or puzzle test** (copying a code is fine, solving a puzzle isn't).  (3.3.8, new in 2.2)
- **Help is in the same place on every page** when a site offers it, such as a Contact link in the foot.  (3.2.6, new in 2.2)

**Links and names**
- **A link's words say where it goes,** alone or with their sentence.  No bare "Read more" without the post's name nearby; a Query Loop's linked title does this.  (2.4.4)
- **A control's visible label is in its accessible name.**  (2.5.3)

## How we check

A check is only "passed" with the evidence of each:

1. **axe-core, automatically,** on every page at 1280 and 390 wide, in light and dark where the theme has both, with the tags `wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa`, `wcag22aa`.  It's in `~/Code/labmates/node_modules/@axe-core/playwright`.  Zero violations, or each one written down with why it's wrong or why it's upstream.
2. **The keyboard, by script:** Tab through the whole page.  Record each stop's name, and check that each shows a ring and none hides under something sticky.
3. **Reflow:** the page at 320 wide.  Nothing scrolls sideways.
4. **Text spacing:** the 1.4.12 values injected as a style.  Nothing clips.
5. **Reduced motion:** the page emulated with `reducedMotion: 'reduce'`.  Nothing moves.
6. **Contrast over pictures:** sample the brightest pixels behind hero text in a screenshot and compute the ratio.  axe can't see through images.

axe tests only what a machine can decide, and on our own pages it has passed things the other five checks failed.  The rest need eyes: whether alt text is true, whether headings make sense read alone, whether the reading order matches the visual order.  Say which of those you looked at and which you didn't.

**Not checked by us, ever, unless someone does it:** a real screen reader session (NVDA, VoiceOver), and real users.  Say so in every report.
