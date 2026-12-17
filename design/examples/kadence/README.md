# Kadence example: the "after"

The Twenty Twenty-Five pattern, carried to **Kadence 1.6.0.2**.  Kadence is classic-hybrid: its header, foot, type and color are Customizer settings, not block templates.  So where Twenty Twenty-Five has `footer.html` and `page.html`, this folder has **`theme-mods.json`**: every setting changed, by its exact name.

It was drawn on a throwaway WordPress 7.2 with the example loaded as `examples/wordpress/build` loads it (pages, posts under "Whoever wrote it", Labmates' stand-ins, teachPress's papers), the host's Kadence styles and footer setting, then `tools/scratch-after.php`.  The files are what that site held after one save in the editor, with addresses replaced by `{{ site }}` and `{{ picture: NAME }}`.  Nothing is installed: no Kadence Blocks, no plugin.

## Files

| File | What it is |
|---|---|
| `home.html` | Home's content, as the editor saved it.  Every block valid. |
| `theme-mods.json` | The theme mods, the `kadence_global_palette` option, the menu, the three footer widget areas, the Additional CSS, and Home's own Kadence page settings (`_kad_post_*`). |
| `global-styles.json` | Two rules: linked headings and post titles underline only on hover or focus.  Kadence prints user global styles because it ships a `theme.json`. |
| `drift.css` | The host's "Slow drift" style, unchanged from Twenty Twenty-Five. |

There is no `page.html`: Kadence draws a page in PHP, so the page's look is the `page_*` mods.

## What changed

| | Before | After | Where |
|---|---|---|---|
| Type | The system font, 17px | Kadence's own **Playfair Display** titles (from its "Playfair Display & Raleway" pairing) over **Source Sans Pro** 400 at 19px, line height 1.65 (from its "Montserrat & Source Sans Pro" pairing).  Raleway at 400 read thin; Source Sans doesn't.  Fonts are served from the site itself (`load_fonts_local`), so visitors never call Google | `base_font`, `heading_font`, `h1_font`…`h4_font`, `brand_typography` |
| Color | Kadence's default palette | Palette 1 is the school's color, `#2F5D8A`.  The grays lean slightly blue; Palette 3 (`#14202E`) is the foot, Palette 4 (`#243244`) the News band | `kadence_global_palette` |
| Menu | The first five pages, Contact and News missing | Research, People, Publications, Join us, Contact, in the header and the phone drawer.  Kadence's own **underline** menu style | `nav_menu_locations`, `primary_navigation_style` |
| Home | Title band "Home", a drawing, cards with a thick top rule | A **transparent header** over a moving hero, then bands: white, tinted, slate, and the dark foot | `home.html`, `_kad_post_transparent` |
| Every other page | Centered title, lines 1,168px wide | Title left on the tinted band, in Playfair at 56px; the text in Kadence's own **white card**, 860px wide | `page_title_*`, `page_layout: narrow` |
| Foot | One line | Kadence's **footer builder**: three widget areas, the group's name and address, then two vertical menus; the host's line below a hairline | `footer_items`, `footer_middle_*`, `footer1`–`footer3` |
| News list | "Uncategorized" on every post, an empty "By" | No category, shorter excerpts, titles at 26px | `post_archive_*` |

## What's Kadence's own

- **The transparent header** over the hero, switched on for Home alone.  Kadence's "Disable on pages" is on everywhere else.
- **The white card** on every inner page, on the pale ground.
- **The phone drawer**, dark, with the page you're on set on the school's color.  As it came, the current page was blue on dark (2.6:1).
- **The hero's words sit at the bottom left**, not the middle, under a wash that darkens top and bottom.
- **The cards are square-cornered,** with a soft shadow.

## Additional CSS, and why

Kadence has no setting for five things the bar asks for.  Five rules in the Customizer's Additional CSS:

1. Its menu underline shows on hover but not on keyboard focus.
2. Its site name never underlines.
3. Its focus ring is the browser's thin one.  The rule draws 2px in the text's own color.
4. Its form fields' border is `#CBD5E0`, 1.45:1 on white.  The rule uses Palette 6 (5.9:1).
5. Its footer widget links lose their focus underline to its own `.widget-area a` rule.

## The hero

The same as Twenty Twenty-Five's, with the same `drift.css`, second wash and Pause/Play label.  There are four differences:

- the field picture comes first;
- the words sit at the bottom left;
- the filled button is in the school's color;
- the Cover's own wash runs top to bottom (0.66, 0.46, 0.52, 0.88), not left to right.  The transparent header's white name and menu sit at the top right, where a left-to-right wash has faded out.

Its markup needs `wp-block-cover__gradient-background` on the wash, or the editor calls it invalid.  Kadence pads a full-width Cover's inner container on the front end and not in the editor, so in the editor the words sit 24px further left.

## Accessibility

WCAG 2.2 AA, the six checks, on Home, People, Join us, Contact and News, in Chromium:

1. **axe** (`wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa`, `wcag22aa`), 1280 and 390: **0 violations** on all ten.  Kadence has no dark mode, so there is none to check.
2. **Keyboard:** 13 to 28 stops a page.  Every stop has a 2px ring, and none is hidden: the header isn't sticky.  Skip link first.  In the phone drawer, focus moves through the five items and Close, and Escape closes it and returns focus to "Open menu".
3. **Reflow at 320:** no sideways scroll on any of the five.
4. **Text spacing:** nothing clips, and nothing scrolls sideways.
5. **Reduced motion:** the first picture, still, with nothing running and the pause hidden.  Pause by Enter: frames identical 3 seconds apart; a second Enter resumes.
6. **Contrast over pictures:** I hid the words, showed each picture alone at its 110% zoom, and found the brightest pixel behind each line.  That was done at seven widths (320, 390, 768, 1024, 1280, 1440 and 1920).
   - **Worst result:** 4.89:1, for the department line at 1280 over the bench picture.  The menu's worst is 4.92:1, the `h1`'s 5.47:1 and the sentence's 6.96:1.
   - **Everything else** is higher.  The outline button is 11:1 and the pause 13:1.
   - **A fade between two pictures** can't be brighter than the brighter of the two, so the cycle is covered.
   - **My first wash failed** with the bench picture: 2.1:1 behind the `h1`.

**The phone drawer**, opened by keyboard: white words on Palette 3, and the current page white on Palette 1 (6.6:1).

**Looked at by eye:** heading order, reading order against visual order, and the pause's label.  **Not checked:** a screen reader, Safari, Firefox, 200% zoom, and real users.

## What it does not do yet

- **Piper's Kadence words are out of date in two places.**  `themes/kadence/people.md` says the roster is in "the system font".  `themes/kadence/index.md` says Home's title sits in a tinted band, and Home now has no title band.
- **The opening sentence on inner pages** is set at Kadence's "larger" size with the body's 1.65 line height, so its lines sit far apart.  It still sits below the band, as on Twenty Twenty-Five.
- **The Pause control still reports "expanded"** when the pictures are still, as on Twenty Twenty-Five.  Its words do change: "Pause" while they move, "Play" while they're still.
