# Twenty Twenty-Five example: the "after"

xram, 2026-12-17, on this drawing: *"YES YES YES! that's absolutely the right direction! that's gorgeous!"*

xram, 2026-12-16, on the eleven examples: *"something about them all is so... underwhelming.  faculty want heros (and the newer sites all have ken burns style moving heros from a few images), but these are so text heavy with no contrast, and the fonts on 2025 just hurt my eyes."*

This is the redesign for **Twenty Twenty-Five only**, and the pattern the other six follow.  Everything here is built from WordPress's own blocks and Twenty Twenty-Five's own options, plus one block style that the host provides.  Nothing is installed.

It was drawn on a throwaway WordPress 7.2 with the example loaded as `examples/wordpress/build` loads it, plus `tools/scratch-after.php`.  The files here are what that site ended up holding, with addresses replaced by `{{ site }}` and `{{ picture: NAME }}`.

## What changed, and where it lives

| | Before | After | Where |
|---|---|---|---|
| Type | Manrope 300 at 22px, thin and gray | The theme's own **Literata & Fira Sans** pairing: Literata 500 titles over Fira Sans 400 at 20px | `global-styles.json` |
| Color | Default palette, violet accent unused | Same palette; "Accent 3" is a gentle blue (#2F5D8A), the slot a school's color goes in | `global-styles.json` |
| Menu | Ten pages on two lines | Five: Research, People, Publications, Join us, Contact.  The rest go in the foot.  The menu is named "Main", since the foot has two more | a Navigation menu; `header.html` (template part) |
| Home | Title "Home", a sentence, a drawing at column width | A full-width **moving hero**, then bands: white, cream, dark | `home.html` |
| Every other page | Title in the text column | Title on a cream band ("Style 1"), text column 760px instead of 645px | `page.html` (template) |
| Foot | One line | Dark ("Style 5"), a map of the site in two vertical Navigation blocks, meeting the last band with no white seam | `footer.html` (template part) |
| Teaching | Open on the page | Folded, under "About this example", at the foot of the cream band | `home.html` |
| Links | Underlined everywhere | Titles and menus underline only when pointed at or focused; a link inside running text keeps its underline | `global-styles.json` |
| Focus | Chromium's near-black ring, invisible on the dark bands | The ring takes the words' own color, so it's white on dark and dark on light | `global-styles.json` |
| Contact form | Fields 40 characters wide, off the side at 320px | Fields never wider than the column | `global-styles.json` (`css`) |

The colored bands are Twenty Twenty-Five's own section styles.  "Style 1" is the cream band and "Style 5" is the dark one, and anyone can choose them in the editor's Styles panel.  Contrast comes from changing the band, never from a colored border.

## The hero

A **Cover block, full width, 82% of the screen's height**, with its words on the left over a dark wash that fades out to the right.  The block style is "Slow drift".

**What it holds:**

1. Small capitals: the department.
2. The group's name, as the page's one `h1`, in Literata at up to 5rem.
3. The one sentence (today's `[!LEAD]`).
4. Two buttons: **Our research** (filled) and **Join us** (outline).
5. A small round **Pause** control at the bottom right.

**How it moves:**

- The Cover's first inner block is a **Gallery of one to three pictures** (class `drift-frames`).
- **Three pictures:** each zooms slowly, from 100% to 110% over about 10 seconds, and fades into the next.  The whole cycle takes 27 seconds.
- **One picture:** it breathes in and out over 30 seconds.
- The Cover's own picture is the first one, so the hero is never blank, even before anything moves.
- **A second wash** sits over the pictures and under the Cover's own.  On a phone or tablet the words reach across the whole picture, past where the Cover's wash fades, so below 1200px it's darker; above, it's light and the picture keeps its color.  Measured over every moment of the cycle at eight widths from 320 to 1920, white words stay at 5.3:1 or better.
- **The pictures are decoration,** with `alt=""`.  The words over them carry the meaning.

**Pause, with no script:**
- The control is a **Details block** (class `drift-still`).  Open means still.
- Keyboard and screen readers get it for free: it's a real disclosure, focusable, Enter toggles it, and it reports "expanded".
- **Its words say what it will do:** "Pause the moving pictures" while they move, "Play the moving pictures" while they're still.  The summary holds both verbs in two spans, and the style hides the one that doesn't apply.
- **Its focus ring is white with a dark one inside,** so it shows over any picture.  The two buttons get the same ring.
- WCAG 2.2.2 asks that anything moving for over five seconds can be paused.  This is that pause.
- Anyone whose system asks for **reduced motion** gets the first picture, still, and no control.

**Without the style:** if the host's style is missing, the gallery shows as a row of pictures inside an ordinary hero.  It degrades but doesn't break.

**In the editor**, the hero looks exactly as visitors see it, and every block on the page is valid.  (Until 2026-12-17 the Cover wasn't: its wash was missing the `wp-block-cover__gradient-background` class the editor expects.  Fixed, and checked in the editor.)

### The pictures it needs

| Picture | Size | Used in |
|---|---|---|
| 1 to 3 **wide photographs** of the group's work: a bench, a field site, an instrument | 1600×900 or larger, WebP, under 300 KB each | The hero |
| Two of the same, reused | | The Research and Join us cards |
| One **photograph of where the group meets**, with nobody in it | 3:2, same limits | The People card |

- **The hero has no people in it.**  The words sit on the left third, so pictures with calm space on the left work best, and faces under text read badly.
- **My stand-ins** (`bench`, `field`, `scope`, `meeting`) came from the image service.  They're in `/tmp/zoe-tt25/hero/` and are not in this repository.  The real ones are xram's, in the host's own pictures folder.
- **All three cards are photographs.**  The pen drawing beside two photographs read as a mistake, so the People card shows a meeting room just after a lab meeting: a whiteboard of graphs, laptops and mugs, nobody in it.  A real group photograph goes on the People page itself, where Labmates puts a face to each name.

## What Hogarth builds from this

1. **`[!HERO]` in `md2blocks`**, writing the Cover as `home.html` has it.
   - It takes: the department line, the name, the one sentence, the two buttons, and one to three pictures.
   - `hero.html` isn't separate: the first block in `home.html` is the canonical markup, as the editor saved it.  Copy it exactly, or the editor will call it invalid.
2. **The "Slow drift" style**, registered by the host as a block style on `core/cover`, with `drift.css` as its inline style.  There is no script.  Vex reads the CSS.
3. **Per theme:** the global styles, page template, and header and footer parts.  These are Twenty Twenty-Five's; each other theme gets its own once this one is agreed.
4. **The bands on Home:**
   - white: "Why it matters"
   - cream: three cards with pictures, then the folded teaching
   - dark: News, as a Query Loop of the three latest posts.  Each title is the link, so there's no underlined "Read more" in the running text
5. **The menu:** five items, the rest in the foot.

## What it does not do yet

- **The `[!LEAD]` of an inner page still sits below its band**, not in it.  Moving it into the band would finish the look.  It's a converter change.
- **Posts have no featured pictures,** so News is text only.  Hogarth's list already has featured pictures on the three posts.
- **The Pause control still reports "expanded"** when the pictures are still, since it's a Details block, not a toggle button.  Its words are right; the state word is the price of having no script.
- **The News page's title reads "Blog"**, from Twenty Twenty-Five's own template, while the menu says "News".
- **Checked against `design/accessibility.md` on 2026-12-17,** in Chromium only, at 1280 and 390 wide (the hero at eight widths).  Pictures and scripts are in `/tmp/zoe-a11y/`.  Not checked: a screen reader, Safari, Firefox.
