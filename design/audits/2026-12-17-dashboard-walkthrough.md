# Dashboard walkthrough — usability & accessibility, 2026-12-17

A faculty-eyes walkthrough of the dash, for Zoe.  I role-played real Northwinds
faculty — smart, not web developers, reluctant, short on time — doing real tasks,
and wrote down every point of friction, confusion, dead end and accessibility
problem.  This builds on `design/audits/2026-12-17-accessibility.md` (the desk,
directory and guide axe/keyboard/reflow pass earlier the same day); it does not
repeat it.  New accessibility findings are the ones that audit missed or that the
faculty tasks surfaced — chiefly the **request form**, the **college lead's naming
queue**, **opened folds at 320px**, and the **WordPress editor flow**.

**Report only.  Nothing was changed, committed or pushed.**

## What I actually drove vs. couldn't

**Driven locally, reproduced:**
- The dash mock (`design/dash/index.html`) in headless Chromium (Playwright), every
  persona the mock offers, light and dark, at 1280 / 390 / 320, with forms and folds
  both closed and **expanded** (the state the prior audit did not exercise).  axe-core
  with the five WCAG tags, a focus-ring walk, 320 reflow, reduced-motion.
- A **real local WordPress** (wp-env, WordPress 7.2, Twenty Twenty-Five block theme,
  the Labmates plugin, the seeded "Brackish Water Lab" of 22 people).  Logged in to
  wp-admin as a faculty member and did the real tasks: add a person through Labmates,
  edit a page, recolor in Appearance → Styles, preview, publish — and measured
  contrast after the recolor.  (Details in the WordPress section.)

**Could not drive here, needs the live home box (Hogarth's):**
- The forms in the mock do nothing — every "submit" is drawn, not wired.  So the
  *outcome* of asking for a site, naming someone, inviting, or publishing a zip is
  not testable here.  I tested the drawing, the fields, the reveal logic and the a11y.
- The map (hierloom) is not in the repo, so its keyboard/filter behaviour is untested
  (as the prior audit also noted).
- Real page-view figures, real host data at hundreds-of-sites scale, real notices.
- No screen reader (NVDA/VoiceOver) and no real users — accessible *names* below come
  from Chromium's accessibility tree, not from listening.  Forced-colors untested.

## Top findings, ranked

| # | Sev | Where | Finding |
|---|-----|-------|---------|
| 1 | serious | WordPress, Appearance → Styles → Colors | **A faculty member can silently break site-wide contrast by choosing a "softer" text color** — no warning in the picker.  A plausible gray (`#9b9b9b`) drops body text to **2.78:1** and lights up **117 axe `color-contrast` nodes** on `/people/`.  The platform's a11y guarantee ends the moment a PI opens Styles. |
| 2 | serious | Labmates "Edit their details" dialog | **The dialog's heading / accessible name is stuck at "Loading…"** after it's fully loaded — a screen-reader user hears the add-person form announced as "Loading…" indefinitely.  Plugin-level, so every deployment. |
| 3 | serious | request form + college welcome form | **(i) info toggles are 18×18px** — under the 24px floor of SC 2.5.8.  axe flags 12 nodes in states the prior "desk = 0" never expanded. |
| 4 | serious | opened site folds @320px | **Reflow (1.4.10) breaks at 320** once "All 6 readings" / a site's sheet is open — ~28px of horizontal scroll.  The earlier reflow pass measured folds *closed*. |
| 5 | moderate | college lead's naming queue | **`<details>` info buttons nested inside `<h3>`** — the heading's accessible name swallows the whole folded paragraph; interactive content inside a heading. |
| 6 | moderate | college lead's naming queue | **Repeated, context-free action names** — "Name them" / "No" / "A site of their own" are identical per asker; a screen-reader user can't tell whom a "No" declines.  "No" (decline) is also the faintest thing on the row — an underlined link beside a filled button. |
| 7 | moderate | WordPress, Styles | **The "Link" color control is a dead no-op in TT5** — a set link color never applies and nothing says why. |
| 8 | moderate | Labmates add-person | **Two competing "Name" fields** (block-editor post title vs the details-form Name); the big title field looks authoritative but isn't.  Section also **defaults to "Principal Investigator"** — forget to change it and a new undergrad lands in the PI group. |
| 9 | minor | request form (new PI) | "Where the group sits" is a **free-text box** for a new PI (should be the institution's unit picker); no visible required-field markers. |
| 10 | minor | "moving"/waiting state | A *waiting* requester is still shown the **expanded two-door choice** (no-site users get the doors as primary content; users with sites get a folded "Ask for another site") — mild; consider folding the doors once a request is pending. |

**Checked and *clear* (so nobody re-chases them):** focus rings on the filled
primary buttons (they pass — see note under check 2); duplicate element IDs (none);
invite-form radio grouping (safely scoped per `<form>`); banner landmarks (exactly
one; per-site headers are correctly scoped inside `<article>`); reduced-motion (clean);
every form control has an accessible name.

---

## Persona walkthroughs

### 1. Brand-new PI, no site — asking for one  (`who=fresh`)

**Verdict: strong.  The scariest page in the product is not scary.**

The landing is a clear `<h1>` "Welcome", a plain question — "You do not have a site
here yet.  Which brings you here?" — and two door cards: *A site for me or my group*
and *I look after sites for a department or college*.  Nothing else.  A reluctant
person is not confronted with a wall of fields; the form appears only after they pick
a door (`section.ask-site` is `display:none` until the `door` radio is chosen).  Good
progressive disclosure.

Pick the first door and the request form unfolds (screenshot
`/tmp/zoe-dash/shots/fresh-after-kind.png`).  The five "kind" choices are grouped so
they don't overwhelm: the two real options (files / browser) side by side with their
full paragraphs, "Not sure yet" slimmer below, then under a quiet rule **"Or, a site
you already have"** → *Move it here* and *Leave it where it is: list it in the
directory*.  The migration path (persona 2) is right there and legible.  The static /
SSG option is presented as a true equal, not a lesser one — matches Piper's words and
xram's "both paths equally supported" note.

Reassurance is in the right place: *"A person on the hosting team reads every
request."*  Expectations set, not instant, not scary.

Friction (minor):
- **"Where the group sits" is a free-text input** in this view.  A new PI often won't
  know the canonical unit string, and the data model is inconsistent about it
  (request `R14` stores `unit: "Biology"`, a label, where sites store `node: "bio"`, a
  code).  On the live box this must be the institution's **unit picker**, not free
  text, or the queue fills with "Bio" / "Biology dept" / "Dept. of Biology".
- **No visible required-field markers.**  group name and unit read as required but
  nothing says so until submit (and submit does nothing in the mock).  SC 3.3.2 wants
  the requirement visible up front.
- **"The faculty or staff member responsible"** carries "Leave this empty only if that
  is you."  It's subtle for a reluctant reader; some will type their own address into
  an email field that wanted the *other* person's.  Harmless, but a moment of doubt.

Mobile (390): the form reflows beautifully to one column, full-width fields, cards
stacked (`/tmp/zoe-dash/shots/fresh-390.png`).  No horizontal scroll at 320.

### 2. PI migrating a site in  (`who=moving`, kind=move)

The "Move it here, with our help" card says the right thing — *"From another WordPress
site, an external hosting service, or anywhere else.  We carry it over to a new site
here, you check it, and only then does anything change."*  That last clause is exactly
the reassurance a nervous owner of an existing Wix/WordPress site needs.

In the waiting state (`/tmp/zoe-dash/shots/moving-1280.png`) the status line is plain
— "Your request is with the hosting team." — and the pending request shows the source
URL it'll be carried from.  Good.

Friction (minor, #10): below the pending request the page re-presents **both door
cards, expanded**, as if inviting a fresh start.  The returning-researcher view folds
the same affordance to a single "Ask for another site" line.  For someone who just
submitted and is anxious, seeing the start-over doors again can read as "maybe it
didn't go through."  Consider folding the doors in the waiting state too.

### 3. Faculty who looks after a department/college — the lead's queue  (`who=college`)

This is Marta Lindqvist, lead of the College of Arts and Sciences.  The three task
actions all exist and are discoverable: for each person **asking to help**, a row with
their name, address, self-reported label, the unit and their note, then **Name them**
(filled button) · **No** · **A site of their own** (screenshot
`/tmp/zoe-dash/shots/college-team3.png`).  "A site of their own" is the "send them back
to the first door" action, exactly as the task describes.  Already-named people show
**Take off**; not-yet-counted "yes"es show **Take back**, with an (i) explaining the
day's grace.  The information is all there and the layout is calm.

But this section — which the 2026-12-17 audit did not cover — carries the review's
densest cluster of problems:

- **(i) buttons nested inside the `<h3>` headings** (#5).  "Asking to help" and
  "Waiting a day" are each an `<h3>` that *contains* its explanatory `<details>`.  So
  the heading's accessible name is not "Asking to help" — it's "Asking to help About
  answering Each signed in here and asked to be named on a unit you lead…", the whole
  folded paragraph.  A screen-reader user navigating by heading hears the essay.  And
  an interactive `<summary>` living inside a heading is odd semantics.  The mock's own
  README already forbids putting an (i) inside a `<p>` ("A browser closes the paragraph
  …") — the same rule needs to extend to headings.  The fix is the same as everywhere
  else on the page: the (i) sits on a sibling `<div>` line, not inside the heading.

- **Repeated, context-free action names** (#6).  "Name them", "No" and "A site of
  their own" are byte-identical for Dana and for Theo.  Tabbing the buttons, a
  screen-reader user hears "Name them, No, A site of their own, Name them, No, A site
  of their own" with nothing tying a button to a person.  "No" alone is the worst — its
  entire accessible name is the word "No".  This is the *same class of defect* the
  prior audit fixed on the desk's site rows by adding hidden per-cell labels ("Who runs
  it:", …); the naming queue just wasn't in scope that day.  Each control wants the
  asker's name in its accessible name (e.g. visually-hidden "Dana Whitfield").

- **The decline action is the faintest thing on the row** (also #6).  "No" and "A site of
  their own" are small underlined text links next to a solid filled "Name them".
  Declining a colleague — the consequential, less-reversible choice — has the least
  visual weight and is easy to fire by mistake or to read as part of the sentence.

- **"Take back" vs "Take off"** are two different words for removing someone, a step
  apart, distinguished only by an (i).  A reluctant admin will blur them.  Worth a
  plainer pairing, or at least making the (i) explanation reachable without expanding.

### 4. Researcher managing their own sites  (`who=researcher`)

Ines Pallish, five sites.  Dense but well-organized (`/tmp/zoe-dash/shots/researcher-1280.png`).
The status line is genuinely plain — "Nothing needs you.  2 sites of yours want a
look."  Each WordPress site's primary action is a clear **"Open its dashboard"**;
file-built sites instead show a drop-zone and a file picker where the door would be.
Error messaging is excellent and in the host's own voice: the bench-notes publish
refusal ("The archive has a PHP file in it.  A site of files runs nothing here…") and
the methods fetch failure ("The last fetch published nothing… The server answered
404.") both say what's wrong and what it means.  The unbuilt pieces are honestly
drawn as dashed "By asking" / "Not here yet" chips at the foot — no fake numbers, no
pretending.  This is the design doing what it set out to do.

Dark mode on mobile holds up (`/tmp/zoe-dash/shots/researcher-390-dark.png`): legible,
amber warnings read clearly, cards stack, sparklines render.

The one real problem here is the 320px reflow in opened folds (check 3 below), shared
with the college view.

---

## Accessibility — the six checks (building on 2026-12-17)

Run with `~/Code/labmates/node_modules/@axe-core/playwright` and Playwright-Chromium,
scoped to `.rwh-dash`, tags `wcag2a wcag2aa wcag21a wcag21aa wcag22aa`.  Scripts and
screenshots in `/tmp/zoe-dash/dash/` and `/tmp/zoe-dash/shots/`.  Crucially I ran each
view **with the request form revealed and every `<details>` opened** — the interactive
states the earlier pass (folded reader views) did not reach.

### Check 1 — axe: NEW target-size (2.5.8) failures  [serious, #1]

12 violation nodes across `fresh / moving / college / researcher / whole`, all one
rule: **`target-size`**.  The failing elements are the **(i) info-button
`<summary>` toggles**, which are **18×18px** everywhere (confirmed systemic), below the
24×24 floor:

- In the **request form**, the per-field (i) (`About this field`) at 390px sits tight
  against its label and fails — on every persona that shows the form.
- In the **college welcome form**, "About writing the welcome" fails at both 1280 and
  390 (axe measured it at 5.7×18).

Elsewhere on the desk the same 18px (i) passes *only by spacing* (a 24px circle around
it happens not to touch a neighbour).  That's why the prior pass, scanning folded
reader views, reported 0 — it never opened the forms where the (i)s crowd their
neighbours.  Fix is a sizing one: give the (i) summary a 24×24 hit area (the guide did
exactly this for its fold toggles in finding G3 — draw the mark where it is, pad the
box out to 24).

Apart from `target-size`, **axe is clean** across the whole matrix with forms and folds
expanded — 0 nodes of anything else.

### Check 2 — keyboard: focus rings  [PASS — recorded so it isn't re-chased]

I initially read the filled primary buttons ("Open its dashboard", "Name them", "Ask
for the site") as having an invisible 1:1 focus ring, because the outline color equals
the button's fill.  **That is wrong** — the outline is drawn with `outline-offset: 2px`,
so it lands on the *page surface behind* the button, not on the fill.  Measured there:
**12.67:1** (dashboard button on white), **11.65:1** (Name them on the cream asker
card), **11.73:1** (Ask for the site), **10.63:1** in dark mode.  All pass 2.4.7 / 1.4.11.
Screenshot `/tmp/zoe-dash/shots/focus-open-dashboard.png` shows the visible ring.  The
one genuine 1:1 case — a filled control on a same-colored surface — is "Sign out" on
the bar, and the prior audit already fixed it (D3).  No new focus-ring finding.

The link-styled buttons in the team queue ("No", "A site of their own", "Take
back/off", "See the report") all take a 12.67:1 ring and stay underlined.  Fine for
*visibility*; their problem is the *name*, not the ring (#6).

### Check 3 — reflow at 320px: NEW failure in opened folds  [serious, #2]

`fresh` (the request form) reflows cleanly — `scrollWidth == 320`, no overflow.  But
**`college` and `researcher` overflow horizontally once a site's folds are open**:
`scrollWidth` 369 / 350 against a 320 viewport.  The offenders are the opened
"readings in words" rows — `.says` / `.say` / `.say-dial` / `.say-text` — e.g. "Content
freshness — No reading: Nothing has been read for this site," and the moved site-visit
address line.  It is not a `nowrap` problem (white-space is normal): the `.says` grid
track computes to ~315px and the row's grid (`20px 287px`) plus the card's padding puts
its right edge at ~348px, ~28px past the viewport.  So the opened sheet is simply too
wide for 320 by about one card-padding.  A real faculty member on a phone who taps "All
6 readings" gets sideways scroll (SC 1.4.10).  The earlier reflow pass read 0 because
it measured the folds **closed**.  Fix: `min-width: 0` / `max-width: 100%` on the grid
and let the sheet subtract its own padding at the narrow width.

### Check 4 — text spacing (1.4.12)

Not separately re-run; the earlier pass found nothing clipped on the desk and the
layout is fluid.  Flagging as inherited, not independently re-verified here.

### Check 5 — reduced motion  [PASS]

Emulated `prefers-reduced-motion: reduce` on the request form and card interactions:
**no element reports a non-zero transition or animation duration.**  Clean, consistent
with the prior pass.

### Check 6 — contrast over pictures

N/A on the dash — it has no hero images; the only "picture" surfaces are theme-mixed
flats, which axe measures as colors.  (The picture-contrast risk lives in the themed
WordPress sites — see the WordPress section's recolor test.)

### Items checked and found clear

- **Duplicate element IDs:** none, on `fresh` / `college` / `researcher` with forms
  expanded.  (`label[for]` associations are safe.)
- **Invite-form radio grouping:** the same site (research.cas) renders its invite form
  twice (in "Your sites" and in the outline), both using
  `name="level-research.cas.northwinds.example"` — but they sit in **separate `<form>`
  elements**, so the radio groups don't merge.  No collision.  (Worth keeping in mind
  for the real build: keep each invite in its own form.)
- **Banner landmarks:** exactly one `<header>` is a top-level banner; the five per-site
  `<header>`s are scoped inside `<article class="card">`, which is valid.  Each site
  being an `<article>` is good structure.
- **Accessible names:** every `input` / `select` / `textarea` has one (wrapped `<label>`,
  `label[for]`, or `aria-label`).  My first structural dump reported "NONE" for the
  wrapped-label and aria-label controls; that was a weak query, corrected on recheck.

---

## WordPress — the PI updating their actual site

Driven on a **real local WordPress** (wp-env, WP 7.2, Twenty Twenty-Five, Labmates,
the seeded "Brackish Water Lab").  Logged in as a faculty member and did the real
tasks: add a lab member through Labmates (consent flow both ways), edit the home page
text, recolor in Appearance → Styles → Colors, preview, publish — and measured contrast
after the recolor.  Screenshots in `/tmp/zoe-dash/wp/` (`09`–`12` consent, `25` the
palette picker, `30-people-recolored.png` the washed-out roster, `40` the editor).
This is the persona the dash mock can't cover, and it surfaced the single most serious
finding in the whole review.

### Serious — silent contrast break from Styles → Colors  [finding #1; reproduced locally]

This is the headline.  The Global Styles **color picker has a hex field and palette
swatches but no legibility check** — none of the "this may be hard to read" messaging
WordPress shows in the *block-level* color panel appears here.  Set **Text** to a soft
brand gray (`#9b9b9b` — exactly the kind of "we want a softer look" choice a PI makes)
and the whole site drops below threshold: body text measured at **2.78:1** (needs
4.5:1), and axe reports **117 `color-contrast` nodes on `/people/`** and **20 on the
home page**, at both 1280 and 390.  Every name, role, blurb and section heading on the
roster goes sub-threshold — see `30-people-recolored.png`, where the roster is visibly
washed out.  The one-click *alternative-palette* grid is an even faster route to the
same break.

The point for SoOO: **the platform's accessibility guarantees — the carefully-tuned
themes, the guide's checker, this whole audit trail — end the instant a faculty member
opens Styles and picks a color they like.**  Nothing in the editor warns them, and the
break ships to the public site on Publish.  Worth considering a contrast guard, or
locking the Text/Base pair, or at minimum surfacing WP's own contrast warning in the
global picker.  **Live-box flag:** only Twenty Twenty-Five was tested here; the risk is
theme-independent in principle, but the six-theme catalog should get the same probe on
Hogarth's box — this is the one I'd act on first.

### Serious — Labmates "Edit their details" dialog announces as "Loading…"  [finding #2; reproduced locally]

The add/edit-person modal's heading (its accessible name) stays **"Loading…"** even
after the form is fully loaded and interactive (`06`/`09`/`10`).  A screen-reader user
who opens the form to add a lab member hears the dialog announced as "Loading…"
indefinitely; it should resolve to "Add person" or the person's name.  This is in the
plugin, so it reaches **every deployment**, WordPress editor flow — exactly the kind of
a11y gap the desk/directory audit couldn't see.  Zim/the People-plugin owners (Labmates,
in `~/Code/labmates`) should pick this up.

### Moderate — the "Link" color control is a dead no-op in TT5  [finding #7; reproduced]

Content links render as `currentColor` (#111) with underline, and a link color set in
Styles never applies (`a:where(:not(.wp-element-button)){color: currentColor}`).  A PI
who sets a brand link color sees no change and no explanation.  (Underline-only link
distinction is WCAG-fine; the *dead control* is the problem.)

### Moderate — two competing "Name" fields, and a risky Section default  [finding #8; reproduced]

The block-editor **post title** and the details-form **"Name"** both exist; the typed
post title didn't persist while the form's Name did.  For a non-dev it's unclear which
is authoritative, and the big title field at the top *looks* like where you type the
name but isn't.  Separately, the add-person **Section defaults to "Principal
Investigator"** (`09`) — forget to change it and a new undergrad lands in the PI
section; a neutral/empty default would be safer.

### Minor — editor onboarding friction  [observed]

First editor open throws the "Welcome to the block editor" modal — one more thing a
reluctant professor dismisses before the form.  And the admin sidebar a PI faces is
long, with **teachPress ("Publications")** and **Team Members ("Teams")** sitting
alongside Labmates' "People" — parallel concepts that compete with the People plugin and
could confuse.  Worth asking whether faculty sites need those menus visible.  (The "Save"
button on an already-published post reads "Save" while the snackbar says "Post updated"
— core-WP label noise, not a product defect.)

### What's genuinely good here — keep it

- **Consent gating is excellent and works end-to-end.**  You cannot save a *shown*
  person without ticking "They agreed to be listed here" **and** choosing how (In person
  / By email / In writing, revealed on tick).  Saving without it is blocked with a boxed,
  plain-language message: *"Tick this once they have agreed — or switch on Hidden to save
  without showing them."* (`10-after-save.png`).  The server stamps the consent date and
  who recorded it.  Confirmed both ways: a consented person appears on `/people/`; a
  no-consent person is held back.  **A faculty member cannot accidentally publish someone
  who didn't agree** — the thing that matters most about a people page.
- **Photo consent is separate**, and a no-photo person shows a monogram ("PT"/"DO"), not
  an empty frame (`30-people-recolored.png`).
- **EXIF is stripped on upload**, said plainly: *"Notes stored inside the file are
  removed, including where it was taken and any photographer's credit."*  Good default.
- Home-page text edit → "Post updated" → live on the frontend worked cleanly; nothing a
  PI could break there without undo.

---

## What needs a human, or a live run on Hogarth's home box

- **Finding #1 (silent contrast break) across the real theme catalog.**  I measured it
  on Twenty Twenty-Five only.  The risk is theme-independent in principle, but each of
  the six catalog themes should get the same recolor probe on the home box, and someone
  needs to decide the response — a contrast guard, locking the Text/Base pair, or
  surfacing WordPress's own warning in the global picker.  This is the one to act on
  first.
- **Finding #2 (Labmates "Loading…" dialog heading)** is a plugin bug (Labmates,
  `~/Code/labmates`) — hand to Zim / the People-plugin owners; it reaches every site.
- **The dash forms' actual outcomes.**  Everything submit-shaped in the mock is drawn,
  not wired.  Asking for a site, naming someone, declining, inviting, publishing a zip —
  the *result* needs the live desk.  I verified the drawing, the reveal logic, the a11y.
- **A screen reader (NVDA/VoiceOver)** on both the dash and the WordPress editor flow.
  Findings #2, #5 and #6 are the ones most worth confirming by ear — they're about what
  a screen reader *announces*, and my evidence is the Chromium accessibility tree, not
  listening.
- **The map (hierloom)** — not in the repo; its keyboard/filter behaviour is untested.
- **Scale** — the outline at hundreds of sites; nothing here pages or searches.

## What wasn't checked

- Chromium only; no Firefox, Safari, or forced-colors (Windows High Contrast).
- No real users; no screen reader (names are from the accessibility tree).
- Text-spacing (1.4.12) was inherited from the 2026-12-17 pass, not independently re-run.
- The WordPress recolor was measured on the rendered public pages; the Site Editor's own
  "Save" is flaky under automation, so the numeric recolor was applied via the global-
  styles record (the *"no warning in the picker"* observation is from the real picker UI,
  `25-accent-pale.png`).  Global styles were restored afterward; the env is clean.
- Evidence (scripts, JSON, screenshots): `/tmp/zoe-dash/dash/`, `/tmp/zoe-dash/shots/`
  (dash), and `/tmp/zoe-dash/wp/` (WordPress).
