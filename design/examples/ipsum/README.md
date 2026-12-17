# Ipsum example: the "after"

Ipsum's turn at the treatment Twenty Twenty-Five got on 2026-12-17.  Same bones (moving hero, white, tinted and dark bands, a dark foot that maps the site), but drawn in Ipsum's own manner: its dotted rules, its 10px corners, its Manrope labels, its inverted ground.

It was drawn on a throwaway WordPress 7.2 with Ipsum 1.0 (the catalog's pin), the example loaded as `examples/wordpress/build` loads it, plus `tools/scratch-after.php`.  The files here are what that site ended up holding, with addresses replaced by `{{ site }}` and `{{ picture: NAME }}`, and every `"id"` set to 0.

## What changed, and where it lives

| | Before | After | Where |
|---|---|---|---|
| Type | Inter for everything; titles 35px at 500 | **Besley 500 titles over Inter 400 at 18px**, line height 1.6.  Manrope stays as Ipsum's label voice: menu, buttons, dates, folds | `global-styles.json` |
| Color | Default palette; Accent (#3355ff) used only in the bar that sweeps a post's top | Same palette.  **Accent holds the school's color** (#2F5D8A).  **Surface**, the theme's faint wash of its ink, becomes a 10% wash of that color, so tints, quotes and table heads go pale blue together | `global-styles.json` |
| Menu | Ten pages on one line | Five: Research, People, Publications, Join us, Contact.  The rest go in the foot | a Navigation menu |
| Home | Title "Home", a sentence, a drawing in a 640px column | A full-width **moving hero**, then bands: white, Surface, Strong Contrast | `home.html` |
| Every other page | Title in the text column | Title on a Surface band, text column 720px instead of 640px | `page.html` (template) |
| Foot | "Designed with WordPress" and three icons | Strong Contrast ground, a map of the site in two vertical Navigation blocks, and **the site search**, meeting the last band with no seam | `footer.html` (template part) |
| Search | A button floating at the bottom right of every page, over the text on a phone | Gone from the page; a labeled Search block in the foot | `search-bar.html` (template part, emptied) |
| Join us | Three headings and paragraphs | **Ipsum's Text FAQs**: one question per kind of applicant that opens and closes, the first open | `join-us.html` |
| Links | Site title underlined until pointed at (Ipsum's reverse) | Titles, menus and linked headings underline only on hover or focus; links in running text keep Ipsum's dotted underline | `global-styles.json` |

### The type: why Besley over Inter

Ipsum's two serif choices, Besley and STIX Two Text, are whole-site typography variations: pick one and the body goes serif too.  So "serif titles over sans text" isn't on offer the usual way.

It is one step away, though.  Both serifs are registered in Ipsum's own `theme.json`, so **Styles, Typography, Headings** can set Besley for headings alone and leave the text in Inter.  That's what this does.  No font is added.

Besley over STIX Two Text because Besley has more character at title sizes, and it keeps Ipsum from looking like Twenty Twenty-Five's Literata in another color.  STIX is the fallback if a school wants the plainer, journal look.

### What's Ipsum's own here, on purpose

- **The bands** are Ipsum's two grounds: Surface (its tinted cards) and Strong Contrast (its inverted sections, like About Row).  Ipsum has no section styles, so these are palette colors on Group blocks.
- **The cards** have no box: a picture with Ipsum's 10px corners, a Besley title, a line.  Twenty Twenty-Five's are white boxes on cream.
- **News on Home** is rows, not a grid: date in Manrope capitals on the left, title and excerpt on the right, Ipsum's dotted rule between rows (its Archive Minimal shape).
- **The hero's words** sit at the bottom left, over a wash that pools in that corner, not across a left-to-right fade.
- **Buttons** keep Ipsum's 10px corners and Manrope, at 16px instead of 14px.
- **The folds** are Ipsum's Details style: dotted rule, Manrope summary, a small triangle.
- **Join us** is Ipsum's Text FAQs pattern with the example's own words.  Accordion headings are `h2`, so the page's outline stays one level under the title.
- **The News page** is drawn the theme's way, as Ipsum's own page says it should be.

## The hero

The same Cover block and "Slow drift" style as Twenty Twenty-Five (`drift.css` is identical), with Ipsum's differences:

- **80% of the screen's height**, words at the **bottom left**.
- **The wash** is a radial gradient from the bottom-left corner: `radial-gradient(160% 140% at 0% 100%, 0.85 → 0.68 → 0.36 → 0.12 black)`.  It was tuned by measurement (see Accessibility), not by eye.  A lighter one failed on the bench picture.
- **Pictures:** field, scope, bench, in that order.  The tide pools open it because the rocks give the bottom-left corner a dark, quiet floor.
- **The department line** is Manrope 700 in capitals, Ipsum's label voice.  The name is Besley 500 at up to 5.5rem.
- **The Pause control** has its dotted top rule turned off on the block (Ipsum gives every Details block one, and it drew a line above the pill).  That's a block setting, not CSS.

## Pictures

The four stand-ins from Twenty Twenty-Five, none new: `field`, `scope`, `bench` in the hero; `scope`, `meeting`, `bench` on the cards (Research, People, Join us).

## What Hogarth builds from this

The same as Twenty Twenty-Five's list, plus two Ipsum parts:

1. **`search-bar.html`:** Ipsum's templates all end with a Search Bar part pinned to the bottom of the screen.  Saving this part empty takes the floating button off every page at once, without touching a template.  The foot's search replaces it.  It needs `core/template-part` top margin 0 (in `global-styles.json`) or the empty part leaves a strip of page under the foot.
2. **`join-us.html`:** Join us in Text FAQs.  The words are the page's own; only the shape changed.  This wants a converter answer: either `md2blocks` learns an FAQ construct, or Ipsum's `join-us.md` asks for the pattern and this page stays hand-made.

## Accessibility

Checked 2026-12-17 against `design/accessibility.md`, on Home, People, Join us, Contact and News, in Chromium at 1280 and 390 wide.  Ipsum's default palette is light only, so there's no dark run.

1. **axe-core** (wcag2a, 2aa, 21a, 21aa, 22aa): **0 violations on all 10 runs.**  Home leaves 5 color-contrast items "incomplete" each run: the hero's text over pictures, which axe can't see through.  Check 6 covers them.
2. **Keyboard:** 16 to 31 stops a page, in reading order.  Every stop shows a 2px ring (Ipsum's dotted ring; buttons' ring raised from 1px to 2px), and **none is hidden** under anything (the floating search was the one thing that could have).  The one exception is core's "Skip to content" link: it has no outline, but it is itself the indicator, appearing in a box when focused.  Upstream.
3. **Reflow at 320:** no sideways scroll on Home, People, Join us or News.  **Contact scrolls 49px sideways:** Contact Form 7's fields carry `size="40"` and Ipsum doesn't set form fields to the column's width.  Not fixed here: the fix is in the form's tags or a line of host CSS, and both are outside this folder.  Worth checking on every theme.
4. **Text spacing:** nothing clips.  The script flags the hero (it clips its own zooming pictures, by design) and the accordion toggles (a 1px overflow); both were looked at and the words are whole.
5. **Reduced motion:** nothing moves on Home, People, Join us or News; the hero shows the first picture still and hides the pause.  On Contact, one CSS animation runs: Contact Form 7's hidden "sending" spinner.  Upstream.
6. **Contrast over the pictures,** brightest pixel behind the words, each of the three pictures, at zoom 1 and 1.1:
   - body text (department line, sentence): **8.76:1** at 1280, **5.15:1** at 390 (needs 4.5)
   - the name: **6.12:1** at 1280, **4.03:1** at 390 (large text; needs 3)
   - "Join us" outline button: 14.2 and 11.9; Pause control: 10.8 and 12.8
   - The worst case is the bench picture at phone width, where the words sit higher in the frame.

Also: hero pause verified (frames identical 3 seconds apart when paused, moving again when resumed), every block on Home and Join us valid in the editor and saved once, one `h1` per page and headings that step down one level at a time, `lang` set, one `header`, `main` and `footer` each, foot navigations named "The group" and "Visit and join".  The menu is named "Primary"; Ipsum's phone overlay carries a second menu that WordPress names "Primary 2".  Harmless, but a screen reader lists both.  Upstream.

**Looked at by eye:** alt text on the three hero frames (true; the Cover's own copy is `alt=""`), card pictures decorative with `alt=""` since the titles say where they go, headings read alone on Home and Join us.  **Not checked:** 200% zoom, any screen reader, Safari or Firefox, real users.

## What it does not do yet

- **The People page's Ipsum note is now wrong.**  `examples/wordpress/themes/ipsum/people.md` and `theme.md` warn that the floating search covers the text; with this, it doesn't.  Piper's words, outside this folder.
- **The News page shows a post's markdown link raw** ("[Read the paper →](…)").  That's the scratch loader's doing, not the theme's; the real build's `import-posts` makes it a link.
- **The `[!LEAD]` of an inner page still sits below its band,** as on Twenty Twenty-Five.
- **The Pause control's words don't change** when paused, as on Twenty Twenty-Five.
