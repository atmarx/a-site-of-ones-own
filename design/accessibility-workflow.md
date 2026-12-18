# Accessibility workflows: the machinery that keeps us at the standard

`design/accessibility.md` sets the standard (WCAG 2.2 AA) and names the six
checks.  This page is about keeping every site and surface there without a
person having to remember to look.  Two pieces of machinery:

1. **An editor-side guardrail** so a WordPress site owner is warned in the
   editor when they make a page fail — the gap the Zensical build already
   closes for files-sites.
2. **A repeatable six-check audit** any surface can be run through, with one
   tool, the same way every time, wired into the release gate.

Both are research-and-spec here; neither is built yet.  A note on scope
first: these keep *our* surfaces and the sites we emit at the standard.  They
do not reach into a tenant's own content once it is theirs — that stays the
owner's, and the guardrail is a warning, not a lock.

---

## Part 1 — The editor-side guardrail

### The problem, stated exactly

A files-site (Zensical) owner cannot ship a failing color pair: the build
refuses it (`skins/zensical`, and `test_zensical_skins.py` enforces the
hero-contrast case at build).  A WordPress site owner has a live editor —
Appearance → Styles, the block editor — and WordPress will happily let them
pick a pale accent on white, write bad alt text, or skip a heading level and
publish it.  We want the editor to say so before they do.

### The candidate: Editoria11y

Already in the catalog (`platform/catalog.json`, `playbook/catalog.md`) as a
*supported, every-site* plugin, pinned at `3.0.9`, decision still `proposed`.
I read the pinned release in full — architecture, the risk surfaces, the
bundled vendor tree — to answer the questions the bar asks.  (Source read:
`editoria11y-accessibility-checker.3.0.9.zip` from downloads.wordpress.org,
sha256 `733223dc976e333902e736e6325db65ce67fb70e54b478e54b415d82239582be`;
the readme and the plugin page corroborate.)

**What it is.**  The official WordPress build of the open-source Editoria11y
library (a fork of TMU's Sa11y), by John Jameson / Princeton University Web
Development Services.  GPL v2-or-later (`license.txt`, and the header).  ~1,000
active installs.  Tested to WP 7.1, requires 6.5 / PHP 7.4.

**What it checks, as you type, inside the block and classic editors** — and
on the front end for logged-in authors.  This is the editor-side behavior we
want; it is gated on `edit_posts` / `edit_pages`, so our Editors *and* Authors
see it (`src/functions.php`, `src/Controller/ApiConfig.php`).  The free build
runs ~50 content tests:

- **Alt text:** missing, filename-as-alt, placeholder ("TBD"), redundant
  ("image of…"), over-long, image-links that describe the image not the
  destination.  (our 1.1.1)
- **Links:** empty, generic ("click here", "read more", "learn more"),
  filename titles, new-window-without-warning.  (our 2.4.4)
- **Structure:** skipped heading levels, empty or over-long headings, fake
  headings (all-bold paragraphs), list-shaped text not marked as a list,
  tables with no header cells.  (our 1.3.1, 2.4.6)
- **QA nudges:** all-caps runs, links to PDFs, reminders for captions and
  transcripts.

**What the free build does NOT check: contrast.**  This is the finding that
matters most.  The pale-accent-on-white case — the exact thing that motivated
this guardrail — is **not** in the free tier.  Contrast, plus page-title,
page-language, duplicate IDs, unlabeled controls, and positive tabindex, are
in the paid **CSA** add-on only.  The library *contains* contrast logic (the
bundled `ed11y.esm.js` has it), but the WP free build keeps it behind
`ed11y_is_csa_active()`, which is false without a license.  Confirmed in the
readme ("Contrast checking is not in the free tier") and in the source.

**So Editoria11y, as we would run it, closes most of the WordPress gap —
alt, headings, links, tables — but it does not close the contrast gap.**

### The bar, scored

| Bar measure | Verdict | Evidence |
|---|---|---|
| GPL-compatible | **Pass** | GPL v2-or-later; `license.txt` is the GPLv2 text. |
| No external calls *from the public site* | **Pass** | Front-end checker runs in-browser; findings POST to the site's **own** REST API (`Controller/ApiResults`, `ApiDismissals`, `ApiConfig`) and store in the site's DB.  Grep of the shipped front-end bundle (`assets/lib/js/ed11y.umd.min.js`) finds no `fetch(`, `XMLHttpRequest`, `api.freemius`, or `editoria11y.com`.  readme: "Tests run in the browser… nothing is sent to any third party." |
| No upsell/paywall *to faculty* | **Pass, with a caveat** | It **is** a freemium plugin and it **bundles the Freemius SDK** — exactly the shape the bar is wary of.  But every upsell surface (pricing/account/contact nav tabs, the trial-offer notice) lives on the plugin's own admin screens, gated `manage_options` = **Administrators only** = our support team.  Faculty are Editors; they see the checker tooltips and nothing else.  This is the precise line the catalog drew when it ejected Astra and WPForms Lite — their upsell showed to anyone who could edit a page.  Editoria11y's does not. |
| No "powered by" link | **Pass** | None on the public site. |
| Pinned + read in full | **Partly** | Catalog pins `3.0.9` but, unlike the Ollie theme, has **no `read` record** (who read it, when, sha256).  That record is the gap to close before it deploys (see below). |

### The Freemius wrinkle, in full

The free build bundles `vendor/freemius/wordpress-sdk` and initializes it
(`fs_dynamic_init()`, product id 26217).  Three things keep it inside the
spirit of the bar, and one thing I could not verify:

- The free build sets `anonymous_mode => true` and (per the config comment,
  via the maintainer's build-time strip) simulates Freemius's "skipped" state
  on every request: **no opt-in email screen, no "one step away" nag, no
  sticky notices.**  `is_org_compliant => true`.  It never asks a free user
  for their email.
- The maintainer has written a suite of wrapper classes specifically to tame
  the SDK (`src/FreemiusOptInNag.php` throttles the activation nag to
  once-per-login; `src/FreemiusTrialNotice.php` confines the trial promo to
  Editoria11y's own admin screens, once per version; `src/FreemiusSdkGuard.php`
  fails safe).  The 3.0.8 changelog explicitly "suppresses… trial offer
  notifications on admin pages that are not owned by Editoria11y."
- The readme states plainly: **"The next release is expected to remove the
  Freemius SDK entirely."**  Direction of travel is the right way.
- **Not verified:** whether the admin side, in skipped/anonymous mode, makes
  *any* call to `api.freemius.com` (update pings, license heartbeat).  I could
  not prove zero from source alone.  It would be an **admin-side** call if it
  happens — never from the public site — but "own your stuff / zero cloud
  dependencies" means we should confirm it, not assume it.  A human decision
  and a runtime check (below).

### Recommendation: adopt Editoria11y **and** build a small contrast guard

Not either/or.  Editoria11y is the right tool for the structural, alt, link
and heading checks, it runs editor-side, it is free and GPL, and faculty never
see its upsell.  Keep it.  But it does **not** catch contrast in the free tier,
and contrast is the headline reason this guardrail exists.  So:

**(a) Adopt Editoria11y, but treat it like a *reviewed* entry, not a plain
supported one.**  Give it the same `read` discipline Ollie gets:

- Record in `catalog.json` who read `3.0.9`, when, and the sha256 of the
  release read (the one above).  A pinned plugin with no reader on record
  should not be what the fleet installs.
- Because of Freemius, the platform should actively neuter the SDK rather than
  trust the skipped-state default.  The platform already owns a must-use
  plugin (`platform/mu-plugin/research-web-hosting.php`); it can define the
  Freemius opt-out/skip constants there, or set the plugin's roles so only the
  support team ever reaches its settings.  (A clean kill — `define`-ing the
  SDK off — is preferable to relying on `anonymous_mode`.)
- Re-review at the release that removes the SDK; that release is the one to
  move the pin to, and it should simplify this entry considerably.

**(b) Build our own small contrast guard for the one thing Editoria11y free
won't do.**  This mirrors what the Zensical build already does — refuse a
failing pair — but on the WordPress side it belongs on the **Global Styles
save path**, which is where a site owner's pale-accent-on-white actually gets
chosen:

- In the platform's must-use plugin, hook the save of Global Styles (the
  `wp/v2/global-styles/{id}` REST route, or the `save_post` of the
  `wp_global_styles` post type).  Read the chosen text / background / link /
  accent colors from the submitted `theme.json` fragment, compute the contrast
  ratios for the pairs that will actually render as text, and:
  - either **warn** (surface a dismissible editor notice naming the failing
    pair and its ratio — the gentle, owner-respecting default), or
  - **refuse** the save for the pairs that are unambiguously body-text-on-
    background below 4.5:1 (the strong option, matching the Zensical build).
    Which of the two is a human call (see below).
- This is small, it has no third-party anything, its logic is the same ratio
  math the audit harness uses (Part 2), and it covers the exact gap.  It is
  the "build our own small checker" option — scoped to contrast only, because
  that is the only check Editoria11y leaves open and the only one with a clean
  server-side choke point.

**(c) Carry the visitors who asked, and never fail anyone *silently*.** (From the
copilot/accessibility discussion, 2026-12-17 — Andrew.)

- **`prefers-contrast: more` auto-variant.** The browser already has the signal
  Andrew wished for — the contrast sibling of `prefers-reduced-motion`. On the
  same Global Styles save path, when an owner picks their colors, **compute a
  higher-contrast sibling of the palette and emit it under
  `@media (prefers-contrast: more)`.** The owner's aesthetic shows by default; a
  visitor whose OS asks for more contrast gets the corrected version
  automatically. Free win, nobody has to think about it.
- **`forced-colors: active` is the seventh check.** Windows High Contrast / forced
  colors throws out the author palette entirely and paints with the user's own.
  Our job is to not fight it (use system color keywords where it matters, don't
  trap meaning in a background image, keep nothing invisible). Add a
  `forced-colors` pass to the audit harness (Part 2) — it is check seven.
- **But the signal is opt-in and under-adopted, so it is a layer, not the floor.**
  The low-vision reader who never found the OS toggle, and anyone on a phone in
  sunlight, never send it — they get the *default*, which is the owner's choice,
  and WCAG is judged on that default. So the auto-variant and forced-colors
  support do **not** replace the guard; they sit beside it.
- **The guard's real rule is "no silent failures," not "rules is rules."** WCAG
  itself only governs text that carries *information* — purely decorative text,
  logos, art-as-texture are exempt. So the guard should distinguish **content
  text** (hold the line) from a **deliberate decorative/artistic choice** (an
  informed override: "this will be hard to read — keep it?"). Readable by default;
  freedom for the decorative; the only non-negotiable is that neither happens by
  accident. This is what tips the warn/refuse call toward **warn + informed
  override** for most pairs, with a hard floor only under body content text.

**Net:** Editoria11y (structural/alt/link/heading, editor-side, free) + a
platform contrast guard on Global Styles (warn + informed override, hard floor on
body text) + a `prefers-contrast` auto-variant and `forced-colors` support = the
WordPress owner gets the same "you can't quietly ship this failing" floor the
Zensical owner already has, and the visitor who declared a need is carried.

### Human decisions for Part 1

- **Warn vs. refuse** on the contrast guard.  Refusing matches the Zensical
  build and is the stronger promise; warning respects "the site is theirs."
  Likely answer: warn for accent/link pairs, refuse for body-on-background.
- **How hard to neuter Freemius** — rely on `anonymous_mode`, or `define` the
  SDK off in the mu-plugin.  I recommend the latter.
- **Confirm the admin-side Freemius network behavior** with a runtime check on
  staging (watch `api.freemius.com` with the plugin active, skipped, no
  license) before the pin's `read` record is signed.
- Whether to wait for the Freemius-removal release before flipping the
  catalog decision from `proposed` to adopted.

---

## Part 2 — The repeatable six-check audit

Today the six checks live in Zoe's head and in throwaway Playwright scripts
(`/tmp/zoe-a11y-fix/audit.js`, `targeted.js`, `drings.js`, `dopen.js`, per the
2026-12-17 audit).  That is how the guide, the desk and the TT5 example got
checked.  Nothing is committed, so the next surface starts from scratch and the
next person guesses the axe tags.  The fix is one tool that takes a surface
description and runs all six.

### Where it lives

`platform/bin/a11y-audit` — a Python orchestrator, same shape as its
neighbors (`house-check`, `launch-check`: a docstring that is the usage, exit
0/1/2, changes nothing, says what it did not do).  It shells out to a small
set of committed Playwright scripts under `platform/bin/a11y/` (promoting the
`/tmp` scripts to real files):

- `axe.js` — axe-core across widths × schemes.
- `keyboard.js` — the Tab-walk and ring resolution (today's `targeted.js` +
  `drings.js`: resolve every computed color *in the browser* so `color-mix()`
  backgrounds don't read as near-black, and find the ring where the design
  actually draws it — on the arrow, on the card).
- `reflow.js`, `textspacing.js`, `motion.js`, `herocontrast.js` — one per
  remaining check.

**Node dependency decision (human call):** axe + Playwright currently live in
`~/Code/labmates/node_modules`.  The platform must not depend on a sibling
repo.  Either vendor a `platform/a11y/package.json` with `@axe-core/playwright`
and `@playwright/test` pinned, or make the tool point at an explicit
`--node-modules` path.  Pinning in the platform is the clean answer and lets
the release gate install them in CI.

### What it takes as input

A **target manifest** — one committed file per surface family (e.g.
`design/audits/targets/guide.json`), so the surface list is itself under
review and version-controlled.  Each manifest entry:

```jsonc
{
  "name": "guide — twentytwentyfive",
  "serve": { "kind": "static-dir", "path": "…/examples/twentytwentyfive-guide/_site" },
  //   or   { "kind": "url", "base": "http://127.0.0.1:8992" }
  //   or   { "kind": "wp-env", "recipe": "…" }  for a throwaway WordPress
  "routes": ["/", "/accessibility/", "/the-editor/", "/people/"],
  "widths": [1280, 390],            // 320 is always added for reflow
  "schemes": ["light", "dark"],     // how to toggle is per-surface: media emulation, or a class/param
  "hero": [                         // optional; drives check 6
    { "text": ".wp-block-cover__inner-container", "behind": ".wp-block-cover img, .wp-block-cover" }
  ],
  "sticky": ["header.is-sticky", ".admin-bar"],   // for the "focus not hidden" part of check 2
  "accept": [                       // documented exceptions — the escape valve
    { "check": "axe", "rule": "aria-required-children", "selector": "…",
      "why": "upstream TT5 Query Loop; filed as …", "until": "2027-03-01" }
  ]
}
```

The `accept` list is load-bearing: `design/accessibility.md` says a check is
"passed" either at zero violations **or** with each one written down with why
it is wrong or why it is upstream.  The harness encodes that — an accepted
exception does not fail the run, but it is listed, dated, and expires, so a
stale excuse resurfaces.

### The six checks it runs

Exactly the six in `design/accessibility.md` §"How we check":

1. **axe-core** on every route × width × scheme, tags `wcag2a`, `wcag2aa`,
   `wcag21a`, `wcag21aa`, `wcag22aa`.  Report violations as node counts.
2. **Keyboard:** Tab through each route; record every stop's accessible name,
   measure its focus ring's contrast against the background *where the ring is
   drawn* (≥3:1, ≥2px), and assert no stop is hidden under a `sticky` element.
3. **Reflow at 320:** no sideways scroll except `table`, `pre`, and anything
   flagged.
4. **Text-spacing (1.4.12):** inject line-height 1.5 / paragraph 2em / letter
   0.12em / word 0.16em; flag clipping or overlap (the known false-positive
   surfaces here get an `accept` entry, as the TT5 audit did).
5. **Reduced-motion:** emulate `prefers-reduced-motion: reduce`; assert no
   transition or animation runs, at rest and on interaction.
6. **Hero contrast over pictures:** sample the brightest pixels behind each
   `hero.text` region from a screenshot and compute the ratio — axe cannot see
   through images.

### What it outputs

A run directory under `design/audits/runs/<date>-<surface>/`:

- `report.json` — machine-readable: per route × width × scheme × check, the
  count and the offending nodes; the resolved ring colors; the hero ratios.
- `report.md` — the human writeup in the **shape the existing audits already
  use** (`design/audits/2026-12-17-accessibility.md`): the counts table, a
  finding per fault with criterion / wrong / fix / proof, and a "what wasn't
  checked" section the tool fills in automatically (always: real screen
  reader, Safari/Firefox, forced-colors, zoom 200%, real users — the standing
  caveats).
- `shots/` — the screenshots the findings cite.
- **Exit status:** 0 only if every check is zero-violations-or-accepted; 1 if
  any un-accepted violation; 2 if it could not run.  This is what lets it be a
  gate.

### How it plugs in

- **Release gate (primary).**  The buildable surfaces need no live host — the
  guide example build, each theme example, each Zensical skin example, the
  directory rendered from sample data, the desk mock, the Security Lens build.
  A new test, `platform/tests/test_a11y_surfaces.py`, builds each, runs
  `a11y-audit` against its committed manifest, and asserts exit 0.  This joins
  the existing suite (`test_zensical_skins.py`, `test_example_guide.py`, …) so
  a change that breaks contrast or focus on any emitted surface fails the
  release, the way the Zensical build already refuses a bad pair.  Mind
  `push-only-on-the-suite's-exit-status` — the gate must read the real exit
  code, not a tail-piped log.
- **Nightly / live sites.**  Auditing a *live tenant's* WordPress is both
  slow and not ours to police — their content is theirs, and the editor-side
  guardrail (Part 1) is what watches it.  What the platform legitimately
  audits live is the surfaces it emits: the public directory, the guide, the
  example sites.  Per the `outside-watcher-is-its-own-VM` memory, uptime/cert/
  thumbnail work already belongs on a small off-host Docker VM, never a browser
  on a hosting machine — a weekly `a11y-audit` of the public emitted surfaces
  belongs on that same watcher, home-first, after launch.  It is a weekly
  check, not a per-night one.
- **Complements, never replaces, the eyes.**  The tool says which of the
  eye-only judgments (alt text truth, heading sense read aloud, reading order)
  it did *not* make, in every report — same rule the hand audits follow.

### A builder's starting point (for opus)

- Promote `/tmp/zoe-a11y-fix/*.js` to `platform/bin/a11y/*.js` — the logic is
  already proven on three surfaces; the ring-resolution trick in `drings.js`
  (resolve `color-mix()` in-browser, find the ring where it is drawn) is the
  non-obvious part and is already solved.
- The `accept`-list semantics and the `report.md` shape are the two pieces of
  real design; everything else is wiring the six existing scripts behind one
  manifest-driven runner.
- Pin the node deps in the platform; don't reach into `~/Code/labmates`.

---

## Part 3 — Surfaces audited, and the gaps

Compared `design/audits/` (one file, `2026-12-17-accessibility.md`) against
the real surfaces.

### Covered

- **The guide's WordPress theme** — `examples/twentytwentyfive-guide` on
  Twenty Twenty-Five, 5 of 25 pages, two colors (navy + shipped blue), light
  and dark, 1280/390/320.  All six checks.  (Known internal gaps named in that
  audit: the other 20 guide pages, search/404, other colors, zoom 200%.)
- **The desk / dashboard** — `design/dash` (= `platform/desk`), every view,
  light and dark, 1280/390/320.  (Minus: real host data, submitted forms,
  zoom.)
- **The Twenty Twenty-Five example** — `design/examples/twentytwentyfive`.

### Gaps — surfaces with no audit on record

- **The other six WordPress theme examples:** Ipsum, Twenty Twenty-Four,
  Twenty Twenty-Three, Extendable, Kadence, Ollie
  (`design/examples/*`, `examples/wordpress/themes/*`).  **This is the biggest
  gap** — these are the third-party and non-default themes, each teaches its
  own theme, and each fails differently.  The catalog already records that
  Kadence overflows a wide block and truncates its menu; those are the surfaces
  most likely to carry real contrast and focus faults, and none has been run
  through the six checks.
- **The Hogarth's Press example** — `examples/twentytwentyfive-press`.  Not
  audited.
- **The Zensical skins** — atlas, banner, paper, bench (`skins/zensical`).
  *Partial.*  Color contrast is refused at build and the hero-over-photo
  contrast case is unit-tested (`test_zensical_skins.py`,
  `ASitesHeroPictureIsTheSitesAndOnlyAddsContrast`).  But the **runtime** half
  of the six checks — axe, keyboard rings, reflow, text-spacing,
  reduced-motion — has not been run on rendered skin output and is not in
  `design/audits/`.
- **The directory** — the static inventory from `platform/bin/build-directory`.
  A platform-emitted public page; not audited.
- **Labmates' own output** — the people page, its four layouts, and its
  contact/consent form (`~/Code/labmates`, a separate repo).  Rendered into
  WordPress sites; not audited here.
- **The Security Lens** — the public Zensical site built from `security/`
  (`security/zensical.toml`).  Public surface; not audited.
- **The smaller public pages** — the welcome/request page
  (`platform/desk/welcome-and-request.md`), the accessibility statement, and
  the rendered terms / privacy / directory-notice pages.  Minor, but public,
  and unaudited.

Every one of these is a ready-made manifest for the Part 2 harness.  The
theme examples should go first — they are the ones a prospective group looks
at, and the ones most likely to be failing right now.

---

## The short version

- **Editoria11y:** adopt it — it is the right editor-side checker for alt,
  headings, links and tables, it is GPL, it makes no calls from the public
  site, and faculty never see its upsell.  But its free tier **does not check
  contrast**, and it bundles the Freemius SDK.  So pin + read-record it like a
  reviewed entry, neuter Freemius in the mu-plugin, and **pair it with a small
  platform contrast guard on the Global Styles save path** to close the one
  gap that motivated this.
- **The audit:** build `platform/bin/a11y-audit`, a manifest-driven runner for
  the six checks, output in the shape the hand audits already use, wired into
  the release gate for every emitted surface and onto the outside-watcher VM
  weekly for the live public ones.
- **The gaps:** six WordPress theme examples, the press example, the directory,
  the Zensical skins' runtime checks, Labmates' output, the Security Lens, and
  the small public pages — none audited.  The theme examples first.
