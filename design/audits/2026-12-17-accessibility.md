# Accessibility audit, 2026-12-17: the guide's theme, the desk, and Twenty Twenty-Five's example

Checked against `design/accessibility.md` (WCAG 2.2 AA, six checks).  Every fault found below is fixed, and each fix was proved by the same check that found it.  Not committed: Zoe reviews.

**Where it was run:**
- **The guide:** `examples/twentytwentyfive-guide/` laid on a throwaway WordPress 7.2 (Twenty Twenty-Five 1.6) by `wp-env`, port 8992.  The 25 pages come from `md2blocks.py guide`, then `apply.php` as its README says.  It was run twice: once with a navy (`color=#1f3b5c`, close to the site the findings came from), once with the gentle blue it ships with (`#3d6a96`).
- **Pages:** the home page, and four inner pages: Accessibility, The Editor, The People Page, The Homepage.
- **The desk:** `design/dash/index.html`, served from the repository root.  Every view the mock offers: the nine readers, "every name" for a college lead, the Northwinds theme, and the page-views page.  Each in light and dark, at 1280 and 390, and at 320 for reflow.  The "before" was a snapshot of `HEAD` served on its own port, so the two never mixed.
- **Browser:** Chromium only (Playwright).  axe-core with the tags `wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa`, `wcag22aa`.
- **Scripts, results and photographs:** `/tmp/zoe-a11y-fix/` (`audit.js`, `targeted.js`, `drings.js`, `dopen.js`; `before*/`, `after*/`; `before-*.png`, `after-*.png`, `dbefore-*.png`, `dafter-*.png`).

## The counts

| Check | Guide, before | Guide, after | Desk, before | Desk, after |
|---|---|---|---|---|
| 1. axe violations (nodes) | 20 (`list`, every page, both widths) | **0**, with either color | 232 (116 `nested-interactive`, 116 `target-size`) | **0** |
| axe, with every row opened | | | 316 (160 + 156) | **0** |
| 2. Keyboard: rings under 3:1 | 71 (navy); 0 with the gentle blue, at 3.35:1 | **0**: 11.42:1 navy, 5.68:1 blue | 24 ("Sign out", light, every view and width) | **0** |
| 2. Keyboard: rings under 2px | 10 (WordPress's skip link) | **0** | 0 | 0 |
| 3. Reflow at 320 | 0 | 0 | 0 | 0 |
| 4. Text spacing | 1 flag, checked by eye: nothing clipped | the same | 0 | 0 |
| 5. Reduced motion, at rest | 0 | 0 | 0 | 0 |
| 5. Reduced motion, a topic card pointed at and opened | 2 transitions run | **0** | | |
| 6. Contrast over pictures | none behind text: the cover is a gradient, measured as a color | | none | |

**Keyboard stops:** the guide's are unchanged (377 over ten runs).  The desk's fell from 1,888 to 1,772: the 116 are the address links that sat inside closed rows; each is now in its row's opened sheet.

**What the generic keyboard script still flags, and why it's wrong:**
- **"No ring" on the menu's two fold toggles:** the ring is drawn round the arrow inside the button, not on the button.  `targeted.js` measures it there: white, 2px, 11.42:1.
- **"Ring over picture" on the cover's search:** the cover is a gradient.  `targeted.js` measures the ring against both ends: 11.42:1 and 17:1 on navy, 5.68:1 and 12.6:1 on the blue.
- **On the desk, "1.65:1" everywhere in light:** the script read `color-mix()` backgrounds as near-black.  `drings.js` resolves every color in the browser, finds the ring wherever the design draws it (a radio's ring is on its card), and is the count in the table.

## The guide

### G1, serious, every page: focus can't be seen on the header (2.4.7, 1.4.11)
- **Wrong:** links on the header and the band took Twenty Twenty-Five's dark ring, rgb(16,16,16): 1.67:1 on the navy.  The fold toggles had the same.  With the blue it measured 3.35:1, which is why the shipped color passed.
- **Fix:** Styles, Elements, Link, Focus: the ring is `currentColor`, 2px, 2px off.  White on the header, the band, the cover and the dropdowns; the site's color on paper.  Toggles: their ring is drawn round the arrow, in `currentColor`.
- **Proof:** `targeted.js`, focused by Tab.  Site title, menu links, both toggles and the breadcrumbs: 1.67:1 before, 11.42:1 after on navy, 5.68:1 on blue.  The phone's "Open menu" and the menu it opens (390): white rings.  Photographs: `before-` and `after-header-focus-link.png`, `-header-focus-toggle.png`, `after-dropdown.png`, `after-overlay-390.png`.
- **Found while there:** WordPress's own "Skip to content" had a 1px ring.  The new link ring made it 2px, gray on its pale box; it's drawn 5px inside the box, where it measures about 8:1 (`after-skip-link.png`).

### G2, serious (axe), every page: a list straight inside a list (1.3.1)
- **Wrong:** the footer's two maps were Page Lists inside vertical Navigation blocks.  WordPress 7.2 wraps any inner block whose markup holds an `<li>` in the menu's own `<ul>`, so the Page List's `<ul>` sat straight inside it.  It does this to any Page List placed directly in a Navigation.
- **Fix:** each map is a bare Page List under its heading (`footer.html`).  It still keeps itself up to date.  Three lines of Additional CSS give it the menu's look: no bullets, the menu's spacing, the words' own color, underlined when pointed at or focused.  The footer's two `nav` landmarks go; the headings still name the lists.
- **Proof:** axe, 20 nodes before (2 per page and width), 0 after.  The footer looks the same: `before-footer.png`, `after-footer.png`.
- **Changed with it:** `platform/tests/test_example_guide.py`, whose footer test required the Navigation wrapper.  It now requires the bare Page List on one line, which `apply.php` still removes whole when a section is missing.  A site missing a section now keeps that column's heading.

### G3, moderate, every page: the fold toggles are 9×9, 4px from their links (2.5.8)
- **Fix:** each toggle is a 24×24 box, its arrow drawn where it was.  The box reaches into the space after it, and its margins give back the difference, so the menu is laid out as before.  Hidden in the phone menu as before.
- **Proof:** `targeted.js`: box 9×9 before, 24×24 after.  The arrow is still 9×9 and 4px from its link.  axe's `target-size` was "incomplete" (couldn't decide) on these at 1280 on every page before, and is gone after.

### G4, serious, home: topic cards show their words on hover and focus (1.4.13, 4.1.2)
- **Wrong:** pointing at a card, or tabbing to it, showed its words over the text below while the Details stayed closed.  A screen reader heard "collapsed".  Escape did nothing.  An opened card's words also lay over the card below, which could hide that card's title when it had focus (2.4.11).
- **What I chose:** **hover-to-open is dropped.**  The words show only when the Details block is open: a click, a tap, Enter or Space.  They open in the card, pushing what follows down, as they already did on a touch screen.  Pointing still lifts the card with its shadow, so it says "this opens"; it shows no words.
- **Why not keep hover-to-open:** CSS can't set `open`.  So words shown by pointing always disagree with what a screen reader is told, and nothing but a script closes them on Escape.  The guide adds no script to a site.  "Dismissible" can't be met, and the state stays false.
- **Cost, said plainly:** a mouse needs a click now.  On a wide screen, opening one card makes its row taller, and the cards beside it grow with it (`after-topics-open.png`).
- **Found while there:** the "+" was read aloud as part of every title ("…template +").  It is now `content:"+"/""`, which a screen reader skips.
- **Proof:** `targeted.js`, on the second card.  Words visible while closed: on hover and on focus before, and still after Escape; never after.  Open: words shown, nothing below covered (1 element covered before, 0 after).  The title's accessible name loses the "+".  Photographs: `before-` and `after-topics-hover.png`, `-topics-focus.png`, `-topics-open.png`.

### G5, serious, home: the search field's and button's rings can't be seen on the cover (2.4.7, 1.4.11)
- **Wrong:** a dark ring on the navy: the field's 1.67:1 and 1.12:1, the button's 2.05:1 and 3.05:1 against the gradient's two ends.
- **Fix:** on the header, the band and the cover, a field's or a button's ring is white, 2px off.
- **Proof:** `targeted.js`: 11.42:1 and 17:1 on navy, 5.68:1 and 12.6:1 on the blue.  `before-` and `after-home-search-focus-input.png`, `-button.png`.

### G6, minor, home: the cards' "+" turn and shadow fade ignore reduced motion (2.3.3, our rule)
- **Fix:** both transitions sit inside `@media (prefers-reduced-motion: no-preference)`.
- **Proof:** emulated reduced motion, a card pointed at and clicked.  Before: two transitions run (box-shadow, the "+" turning), 0.2s each.  After: none, 0s.

## The desk

### D1, serious (axe): a link inside each site row's `<summary>` (4.1.2)
- **Wrong:** the site's address was a link inside the row, and the row is a `<summary>`: a control inside a control.
- **Fix:** the row shows the address as words, in the same place and size, no longer underlined.  The link moves to the opened sheet's first line, as the same address.  A site's card keeps its link: it isn't in a summary.
- **Proof:** axe `nested-interactive`, 116 nodes before, 0 after, closed and opened.  `dname.js`: the row has no link inside it.  Photographs: `dbefore-` and `dafter-row-*.png`, `-row-open-*.png`, light and dark, 1280 and 390.
- **Cost:** reaching a site from the list is two presses (open, then the address) instead of one.  The test that recorded why rows got a link ("a list of twenty sites, and no way to visit one from it") now requires the link in the opened sheet instead.  That's a change to `platform/tests/test_dash_page.py`.

### D2, serious (axe): the address links are 18px tall and touch their neighbors (2.5.8)
- **Fix:** the sheet's address link is at least 24px tall.  The card's address link is left as drawn: nothing pressable is near it, and axe passes it.
- **Proof:** axe `target-size`, 116 nodes before, 0 after.  With every row opened: 0, and all 40 links measure 24px.

### D3, serious, light only: "Sign out" has no visible ring (2.4.7, 1.4.11)
- **Wrong:** the ring and the bar were both the accent color: 1:1.
- **Fix:** a ring in the bar takes the bar's words' color: white on the accent bar in light; in dark the bar is the page's surface and the ring its ink.
- **Proof:** `drings.js`: 24 rings under 3:1 before, all of them "Sign out"; 0 after, over 1,030 stops.  `dbefore-` and `dafter-bar-focus-*.png`.

### Advisory: the column heads are `aria-hidden`, so a row's cells have no labels (1.3.1)
- **Fix:** each cell carries its column's name as hidden text ("Who runs it:", "Last edited:", "Space used:").  The dials already said theirs.  The head row stays hidden; it's drawn for the eye.
- **Proof:** a row's accessible name, before: "Tanaka Lab … Jun Tanaka 5 days ago … 1.8 of 5 GB".  After: "… Who runs it: Jun Tanaka Last edited: 5 days ago … Space used: 1.8 of 5 GB".

`platform/desk/dash.js` and `dash.css` are byte-for-byte copies of the design's, as `OneDesign` requires.

## Twenty Twenty-Five's example, fixed earlier the same day

From commit `b29edea`; `design/examples/twentytwentyfive/README.md` has the detail.

| Finding | Criterion | Fix | Proof |
|---|---|---|---|
| Hero words fell to 1.96–2.9:1 at 390 and 768, where the Cover's wash fades | 1.4.3 | A second wash on the pictures, stronger below 1200px | Sampled over a whole cycle at eleven widths: 5.31:1 at worst |
| The pause pill's backing too light | 1.4.11 | Darker backing | 3.41:1, passes |
| Focus rings invisible on the dark bands | 2.4.7, 1.4.11 | Rings take the text's color; the hero's buttons and the pause get white with a dark ring inside | Keyboard walk |
| The pause said "Pause" when paused | 2.5.3, 4.1.2 | It says Play when still (two spans swap, no script); 33px tall | By eye and keyboard |
| Hero pictures had alt text | 1.1.1 | `alt=""`: decoration, the words carry the meaning | Markup |
| Two unnamed menus | 1.3.1 | The header's menu is named "Main" | axe |
| Contact Form 7 fields scrolled sideways at 320 | 1.4.10 | Fields never wider than the column | Reflow at 320 |
| The Cover was invalid in the editor (missing `wp-block-cover__gradient-background`) | not WCAG | Re-exported from WordPress | Checked in the editor |

One thing stays: the pause still reports "expanded" when still, since it's a Details block.  Its words are right.

## What wasn't checked

- **A screen reader,** NVDA or VoiceOver.  The names above come from Chromium's accessibility tree, not from listening.
- **Safari and Firefox.**  Chromium only.  The `content: "+" / ""` alternative-text syntax is newer in some browsers; where it isn't understood, the plain `"+"` line before it applies and the "+" is read as before.
- **Forced colors** (Windows High Contrast).
- **The guide's other 20 pages**, and its search-results and 404 pages.  The five checked share every template part.
- **Colors other than the two tried.**  The rings are `currentColor` or white, so they follow the words; any color `apply.php` accepts holds white words at 4.5:1, so it holds a white ring at 3:1.
- **The desk with real host data,** and its forms submitted.  Desk views were all reached.
- **Zoom to 200%,** and the eye-only checks beyond what's written here: whether headings read well alone, whether the reading order matches the visual order.
- **Real users.**
