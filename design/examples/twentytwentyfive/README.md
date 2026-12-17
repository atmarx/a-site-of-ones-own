# Twenty Twenty-Five example: the "after"

xram, 2026-12-16, on the eleven examples: *"something about them all is so... underwhelming.  faculty want heros (and the newer sites all have ken burns style moving heros from a few images), but these are so text heavy with no contrast, and the fonts on 2025 just hurt my eyes."*

This is the redesign for **Twenty Twenty-Five only**.  The other six wait until xram has seen this one.  Everything here is built from WordPress's own blocks and Twenty Twenty-Five's own options, plus one block style that the host provides.  Nothing is installed.

It was drawn on a throwaway WordPress 7.2 with the example loaded as `examples/wordpress/build` loads it, plus `tools/scratch-after.php`.  The files here are what that site ended up holding, with addresses replaced by `{{ site }}` and `{{ picture: NAME }}`.

## What changed, and where it lives

| | Before | After | Where |
|---|---|---|---|
| Type | Manrope 300 at 22px, thin and grey | The theme's own **Literata & Fira Sans** pairing: Literata 500 titles over Fira Sans 400 at 20px | `global-styles.json` |
| Colour | Default palette, violet accent unused | Same palette; "Accent 3" is a gentle blue (#2F5D8A), the slot a school's colour goes in | `global-styles.json` |
| Menu | Ten pages on two lines | Five: Research, People, Publications, Join us, Contact.  The rest go in the foot | a Navigation menu |
| Home | Title "Home", a sentence, a drawing at column width | A full-width **moving hero**, then bands: white, cream, dark, white | `home.html` |
| Every other page | Title in the text column | Title on a cream band ("Style 1"), text column 760px instead of 645px | `page.html` (template) |
| Foot | One line | Dark ("Style 5"), a map of the site in two lists | `footer.html` (template part) |
| Teaching | Open on the page | Folded, under "About this example" | `home.html` |

The coloured bands are Twenty Twenty-Five's own section styles.  "Style 1" is the cream band and "Style 5" is the dark one, and anyone can choose them in the editor's Styles panel.  Contrast comes from changing the band, never from a coloured border.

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

**Pause, with no script:**
- The control is a **Details block** (class `drift-still`).  Open means still.
- Keyboard and screen readers get it for free: it's a real disclosure, focusable, Enter toggles it, and it reports "expanded".
- WCAG 2.2.2 asks that anything moving for over five seconds can be paused.  This is that pause.
- Anyone whose system asks for **reduced motion** gets the first picture, still, and no control.

**Without the style:** if the host's style is missing, the gallery shows as a row of pictures inside an ordinary hero.  It degrades but doesn't break.

**In the editor**, the hero looks exactly as visitors see it, and every block on the page is valid.

### The pictures it needs

| Picture | Size | Used in |
|---|---|---|
| 1 to 3 **wide photographs** of the group's work: a bench, a field site, an instrument | 1600×900 or larger, WebP, under 300 KB each | The hero |
| The same pictures, reused | | The three cards below (Research, People, Join us) |

- **The hero has no people in it.**  The words sit on the left third, so pictures with calm space on the left work best, and faces under text read badly.
- **My stand-ins** (`bench`, `field`, `scope`) came from the image service.  They're in `/tmp/zoe-tt25/hero/` and are not in this repository.  The real ones are xram's, in the host's own pictures folder.
- **The People card keeps the pen drawing** of a group at a bench.  That's the "your group photo here" picture.

## What Hogarth builds from this

1. **`[!HERO]` in `md2blocks`**, writing the Cover as `home.html` has it.
   - It takes: the department line, the name, the one sentence, the two buttons, and one to three pictures.
   - `hero.html` isn't separate: the first block in `home.html` is the canonical markup, as the editor saved it.  Copy it exactly, or the editor will call it invalid.
2. **The "Slow drift" style**, registered by the host as a block style on `core/cover`, with `drift.css` as its inline style.  There is no script.  Vex reads the CSS.
3. **Per theme:** the global styles, page template and footer part.  These are Twenty Twenty-Five's; each other theme gets its own once this one is agreed.
4. **The bands on Home:**
   - white: "Why it matters"
   - cream: three cards with pictures
   - dark: News, the three latest posts
   - white: the folded teaching
5. **The menu:** five items, the rest in the foot.

## What it does not do yet

- **The `[!LEAD]` of an inner page still sits below its band**, not in it.  Moving it into the band would finish the look.  It's a converter change.
- **Posts have no featured pictures,** so News is text only.  Hogarth's list already has featured pictures on the three posts.
- **The Pause control's words don't change** when paused.  The icon does, and a screen reader hears "expanded".  "Pause the moving pictures" was the best single label I found.
- **Seen in Chromium only**, at 1280 and 390 wide.  Not checked: a screen reader, Safari, Firefox.
