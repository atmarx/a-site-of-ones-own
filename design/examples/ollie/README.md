# Ollie example: the "after"

Twenty Twenty-Five's approved "after", carried over to **Ollie 1.6.6**, and made to look like Ollie rather than Twenty Twenty-Five in another font.  Built from WordPress's own blocks, Ollie's own options and patterns, and the host's one block style ("Slow drift").  Nothing is installed.

Drawn on a throwaway WordPress 7.2 with the example assembled by `examples/wordpress/assemble ollie`, turned into blocks by `md2blocks`, loaded the way `/tmp/zoe-tt25/env/data/load.php` loads it (plus the stand-in people and papers), then `tools/scratch-after.php`.  The files here are what that site held after the editor saved them, with addresses replaced by `{{ site }}` and `{{ picture: NAME }}`, and every `"id"` set to 0.

## What changed, and where it lives

| | Before | After | Where |
|---|---|---|---|
| Type | Mona Sans for everything, text at weight 430 | Ollie's own **"Preset 6": Fraunces titles over Mona Sans**.  Fraunces 600 titles, Mona Sans 400 text at 19px, line height 1.6 | `global-styles.json` |
| Color | Violet primary, lavender tints | Ollie's own **"Blue"** set.  "Primary" holds the school's color (#2F5D8A), "Tertiary" is a tint you can see (#EEF3F8) | `global-styles.json` |
| Menu | Ten pages, current one underlined | Five: Research, People, Publications, Join us, Contact.  Named "Main", since the foot has two more | `header.html` (Ollie's "Header Light"), a Navigation menu |
| Home | Title "Home", a sentence, a drawing | A moving hero with **centered** words, then bands: white, **school blue (Ollie's "Numbers")**, tint, dark | `home.html` |
| Every other page | Title in the text column | Title on a band of the tint, text column 760px (Ollie's is 740px, already the widest of the seven) | `page.html` (template) |
| News | Cards on a tint, **no title, no `h1`** | "News" as the page's `h1` on the same tint, then Ollie's own card grid, run edge to edge | `news.html` (the `home` template, which WordPress uses for the posts page) |
| Contact | A sentence, the form, a heading | Ollie's **Contact Details**: a sentence and two buttons beside a dark card.  The card has the building and room, deliveries and after hours.  No phone and no address a machine can collect | `contact.html` (page content) |
| Join us | Three headings in a row | Ollie's **FAQ** (two columns, a "Still have questions?" bar pointed at Contact) and its **Team Members** as a small "who to ask" | `join-us.html` (page content) |
| Foot | Ollie's advert (Company, Resources, Product, YouTube) | Dark, Ollie's "Footer Dark" shape: the name and address on the left, two named lists that map the site on the right, a hairline above | `footer.html` (template part) |
| Teaching | Open on the page | Folded, under "About this example" | `home.html` |
| Links | Underlined everywhere | Titles, menus and linked headings underline only when pointed at or focused; links in running text keep theirs | `global-styles.json` |
| Focus | Chromium's ring: 1px of white on a dark band | A link's ring is its own color.  A button's is white, dark, white, 2px each | `global-styles.json` |

## What's Ollie's own, on purpose

- **Ollie does have a serif.**  Its type presets 5, 6 and 7 bring Source Serif, Montagu Slab and Fraunces.  `design/themes/by-theme.md` and `examples/wordpress/themes/ollie/theme.md` both say "no serif"; at 1.6.6 that's wrong, and the theme's words should say Preset 6 instead.
- **Bands come from the palette,** since Ollie has no section styles: "Tertiary" for the tint, "Primary" for the Numbers band, "Main" for the dark ones.  Change the school's color in "Primary" and the Numbers band, the eyebrows and the links follow.
- **Ollie's card:** white, 5px corners, the picture inset with its own corners, padding all round.  Twenty Twenty-Five's runs the picture to the card's edge.
- **Ollie's eyebrow:** a small line in the school's color above a heading ("Frequently asked", "Who to ask").
- **Ollie's button styles:** "Light" for Our research, "Tint" for Contact's second button.
- **The words sit centered**, as in Ollie's own "Hero Dark", over a round wash.  The microscope is the first picture: it's the darkest of the three and the bluest.
- **The News page is Ollie's own grid of cards**, kept.  It was already the best News of the seven; it only lacked a title.

## Where it differs from Twenty Twenty-Five's pattern, and why

- **"Join us" in the hero isn't Ollie's Outline style.**  Ollie draws that style's border with `outline`, which is also where a browser draws the focus ring, so focusing it changed nothing visible.  The button uses the Button block's own border setting instead: 2px, white, no fill.
- **Three files more than Twenty Twenty-Five's:** `contact.html` and `join-us.html` are page content, because Ollie's Contact and FAQ patterns are better than the plain pages.  `news.html` is a template, because Ollie's posts page had no title.
- **The contact form's width is left to the host's rule** (`platform/mu-plugin/research-web-hosting.php`), not copied into the global styles as Twenty Twenty-Five's now does.  It was checked: see Accessibility.
- **No custom CSS** beyond `drift.css`, which is Twenty Twenty-Five's as of b29edea, byte for byte.  The focus rings are global styles (the link and button elements' `:focus-visible`), not CSS.

## What Hogarth builds from this

1. **`home.html`'s first block is the hero, as the editor saved it.**  It's the same `[!HERO]` as Twenty Twenty-Five's, with the words centered and a round wash.
2. **Per theme:** `global-styles.json`, `header.html`, `footer.html`, `page.html` and `news.html`.
3. **Contact and Join us** need a per-theme page body.  `md2blocks` has no directive for "this theme's Contact Details".  A per-theme override for a page, or two new directives, is a question for you and Zoe.
4. **The placeholders' `"id":0` makes the editor call every Cover and Image invalid,** here and in Twenty Twenty-Five's files: with no id, the block doesn't write `wp-image-0`.  With any real id put back, every block parses valid (checked with 999 in both `home.html` and `join-us.html`).
5. **WordPress 7.2 writes a heading's alignment as `style.typography.textAlign`**, not `textAlign`.  The files here are the 7.2 editor's own serialization.

## Accessibility

Checked 2026-12-17 against `design/accessibility.md`, in Chromium, on Home, People, Join us, Contact and News.  Light only: Ollie has no dark variation.  Scripts and pictures are in `/tmp/zoe-ollie/tools/` and `/tmp/zoe-ollie/shots/`.

1. **axe-core** (`wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa`, `wcag22aa`), 5 pages × 1280 and 390: **0 violations**.  "Incomplete" only for color contrast over pictures (6 on Home, 4 on Join us), measured in check 6.
2. **Keyboard:** 29 stops on Home, 18 People, 19 Join us, 25 Contact, 23 News, in reading order.  Every stop shows a ring: links 2px in their own color, buttons white/dark/white, the hero's buttons and pause white with dark inside (`drift.css`), folds and form fields the browser's and Ollie's dark ring on light.  Nothing hides under the header (Ollie's isn't sticky).  Every target is at least 24px, except Ollie's "Uncategorized" link on a News card (23px tall), which passes on spacing.
3. **Reflow at 320:** 0px sideways on all five.  **The host's contact-form rule holds:** with it, 0px at 320 and 390; without it, 70px at 320 and 3px at 390.
4. **Text spacing:** no text clipped, and nothing sideways, at 320 and 1280.  Two flagged boxes, both by design: the hero hides the overflow of its zooming pictures, not of words (looked at, at 320); and Ollie's "Truncate 3 lines" excerpt on News cards stops at three lines with or without the spacing.  The post holds the rest.
5. **Reduced motion:** 0 animations running, the first picture still, no pause control, no transitions.  Without it: 6 animations.  Pause stops them (frames identical 3 seconds apart), says "Play", and Enter starts them again.
6. **Contrast over pictures,** against the brightest pixel behind each line of words, at 19 moments across the 27-second cycle, at 320, 390, 768, 1024, 1280, 1440 and 1920 wide.  **Worst: 8.24:1** (the sentence, 24px, at 1280).  Small text worst 9.79:1 ("Join us", 16px, at 1440).  The department line was 4.30:1 at 390 in Ollie's "Main Accent"; it's white now (10.0:1).  Team Members' names and roles: 12.56:1 at worst.  On plain color: white on the school blue 6.88, its tint on it 5.49, "Secondary" on the tint 6.92, "Main Accent" on a News card 7.68.

**By eye:** one `h1` per page (News had none); headings read alone make sense, and go down one level at a time; reading order matches what's seen.  The hero's pictures and the card pictures are `alt=""`, as decoration: the words over or under them carry the meaning.

**Not checked:** a screen reader, Safari, Firefox, real users; Windows forced colors (the buttons' clear outline is there for it, unseen); text at 200% on its own (320px reflow covers most of it).

## What it does not do yet

- **The `[!LEAD]` of an inner page sits below its band**, as in Twenty Twenty-Five's.  A converter change.
- **News cards print "Uncategorized".**  It's Ollie's card.  Either the posts get a category or the card loses its terms line.
- **Image and Numbered Features** (the steps to apply, on Join us) isn't drawn.
- **Contact Details runs at Ollie's wide width (1260px)** while the title and form keep to 760px, so their left edges don't line up on a laptop.  It's the pattern's width; narrowing it squeezed the card.
- **A few short lines are mine, not Piper's:** the Numbers' captions, the eyebrows, "Still have questions?" and its line, the Contact card's labels, "Two people answer most questions".  The three numbers are true of the example itself: 12 people, 13 papers since 2023, 4 alumni.
- **Full-page screenshots in Chromium leave some pictures unpainted** (Team Members, lower People cards).  In the window they're there.

## The scratch site

Port 8970.  Docker had no free network addresses, so its network was made by hand: `wp-env-env-877ef3e7_default`, on 10.199.70.0/24.  Remove it with `docker network rm` after `wp-env destroy`.

Best two photographs: `/tmp/zoe-ollie/shots/after-home-1280.png` and `/tmp/zoe-ollie/shots/after-contact-1280.png`.
