# Twenty Twenty-Three example: the "after"

Drawn 2026-12-17 to the brief in `../BRIEF.md`, on the pattern of `../twentytwentyfive/`.

Twenty Twenty-Three's character is its ten style variations.  This one starts from **Whisper**, the variation `design/themes/by-theme.md` names: Source Serif titles over DM Sans, a frame round the whole page, links barred underneath in the accent color, and chunky outlined buttons with a heavy bottom edge.  Whisper comes lavender, crimson and indigo.  Here it keeps its shapes and loses those colors: the school's color goes in **Primary**, and nothing is violet.

It was drawn on a throwaway WordPress 7.2 with the example loaded as `examples/wordpress/build` loads it, plus `tools/scratch-after.php`.  The files here are what that site ended up holding, with addresses replaced by `{{ site }}` and `{{ picture: NAME }}`, and every `"id"` set to 0.

## What changed, and where it lives

| | Before | After | Where |
|---|---|---|---|
| Style | The default: the reader's system font, acid-green button | **Whisper**, as choosing it in Styles saves it, then recolored | `global-styles.json` |
| Type | System font everywhere; titles 58px, section headings so large a long one took four lines | Source Serif 4 titles at weight 400 (h1 up to 72px, h2 up to 44px), DM Sans 400 body at 19px (18px on a phone), line height 1.6 | `global-styles.json` |
| Color | Black, white, acid green | White page, ink `#2D3036`, navy `#0F2236` for titles and the dark bands, a pale blue-gray `#E8EEF4` for the tint and the frame.  **Primary is `#2F5D8A`, the school's slot**: the site's name, the bar under links, the bottom edge of buttons, the "About this example" label | `global-styles.json` |
| Menu | Every page | Five: Research, People, Publications, Join us, Contact.  The rest are in the foot | a Navigation menu |
| Home | Title "Home", a sentence, a drawing | A full-width **moving hero** with its words at the **bottom left**, then bands: white, tint, navy | `home.html`, `front-page.html` |
| Every other page | Title in a 650px column | Title on the tint band, text column 760px | `page.html` |
| News page | "Mindblown: a blog about philosophy", replaced by the theme's plain list | The same plain list, under a "News" title band | `news.html` |
| Foot | "Proudly powered by WordPress" | Navy, a map of the site in two named vertical menus, a hairline where it meets the News band | `footer.html` |
| Header | The theme's own | The theme's own, with its menu named "Main" so the three menus can be told apart | `header.html` |
| Links | Underlined everywhere | Running text keeps Whisper's 2px bar.  Titles, card headings and menus show a line only when pointed at or focused | `global-styles.json` |

## What's Twenty Twenty-Three's own, on purpose

- **Whisper's frame.**  The page sits in a 12px border of the tint, so the white header, the hero and the bands read as one sheet on a desk.  No other theme in the seven does this.
- **Whisper's buttons:** uppercase, outlined, a heavier bottom edge in the school's color.  "Our research" is the same button filled white.
- **Whisper's double rule** separates the cards from the folded teaching.
- **Cards with no box.**  A picture with Whisper's 10px corner, a serif title, a line, sitting straight on the tint.  Twenty Twenty-Five's cards are white boxes.
- **News as a list, not a grid:** each post a row, the date in its own column, a hairline between rows.
- **The hero's words sit at the bottom left**, over a wash that darkens from the bottom.  It opens on the shore picture, not the bench.
- **The theme has no section styles.**  The bands are its own palette slots: white is Base, the tint is Tertiary, navy is Secondary.

## What isn't the theme's, and why

- **`front-page.html`:** Twenty Twenty-Three has no page template without a title, which Twenty Twenty-Five's home uses.  This is a front page template: the header, the page's blocks, the foot.
- **`news.html`:** the catalog already gives the posts page the theme's own `index` list.  This is that list, unchanged, under the same title band as every other page.  Its "News" title is written into the template, so a group that renames the page renames it here too.
- **One line of custom CSS, in `global-styles.json`:** `.wpcf7-form-control:not([type=submit]){max-width:100%;box-sizing:border-box}`.  The contact form's fields are 40 characters wide as the form plugin draws them, which is wider than a 320px screen, and theme.json can't size a form field.  **Twenty Twenty-Five has the same fault:** its Contact page scrolls sideways at 320.  It belongs with the host, beside `drift.css`, for every theme.
- **Focus rings** are in theme.json, as `:focus-visible` outlines: 2px in the link's own color, 3px out.  On buttons the ring sits 7px inside the button, so it shows over the hero's picture.  Whisper on its own only dashes the bar.
- **Font sizes are clamps of our own.**  A fixed size in Twenty Twenty-Three's fluid type shrinks to about 14px on a phone.  Body text, excerpts, the menu and the foot are pinned at 18px or more, or 16px for the foot.

## The hero

The Cover block, `drift.css`, the pause and the reduced-motion rules are Twenty Twenty-Five's, unchanged (see `../twentytwentyfive/README.md`).  Here:

- **80% of the screen's height**, words at the bottom left, in a column up to 820px.
- **Pictures, in order:** `field`, `scope`, `bench`.  The cards use `bench` (Research), `meeting` (People) and `scope` (Join us).
- **The wash** runs from 90% navy at the bottom to 35% at the top.  The top had to be that dark: at 25%, the department line over the bench picture measured 3.78:1.

## Accessibility

Checked against `design/accessibility.md`: Home, People, Join us, Contact and News, in Chromium.  Twenty Twenty-Three has no dark mode, so light only.

| Check | Result |
|---|---|
| **1. axe-core** (wcag2a, 2aa, 21a, 21aa, 22aa), 1280 and 390 | **0 violations** in all 10 runs.  One "needs review" on Home at both widths: color contrast over the hero picture, which axe can't see through (see 6) |
| **2. Keyboard** at 1280 | Home 29 stops, People 18, Join us 18, Contact 23, News 23.  Every stop shows a ring and none is hidden; nothing is sticky.  Order follows the page.  The folds and form fields use Chromium's own ring, checked in a photograph |
| Targets under 24px | 7: four contact form fields 21px tall, three News dates 23px tall.  All pass on spacing: the nearest other target is 48px or more from each one's center |
| **3. Reflow** at 320 | 0px sideways on all five.  Before the form rule, Contact scrolled 57px |
| **4. Text spacing** (1.4.12 values injected) | Nothing clipped, nothing sideways.  The one "clipped" element is the skip link, hidden until focused by design |
| **5. Reduced motion** | Nothing animates on any page.  The hero shows its first picture, and the pause control is hidden |
| Pause | Paused: the frames are identical 3 seconds apart, and the control reports "expanded".  Resumed: they move again |
| **6. Contrast over pictures** (brightest pixel behind each line, each of the 3 frames, zoomed) | Lowest at 1280: department line **5.91:1**, name 8.40, sentence 11.37, "Join us" 13.34, pause 14.92.  At 390, lowest is 8.76.  "Our research" is navy on white, 16:1 |
| Structure | One `h1` per page; no skipped heading levels; `lang="en-US"`; header, main and footer landmarks; three menus, named Main, The group and Visit and join; skip link present |

**Looked at by eye:** focus rings on the menu, hero buttons, a card, a fold, News and the foot; the reading order against the visual order on Home; the headings read alone on Home and People.  **Alt text:** the hero pictures are decorative, and their alt text is the same as Twenty Twenty-Five's, still true of the pictures.  The card pictures have `alt=""` because the title beside each says where it goes.

**Not checked:** Safari and Firefox; 200% zoom on its own (320px reflow stands in for it); the phone menu opened by keyboard; teachPress's Publications page; a single post; a real screen reader session; real users.

## What it does not do yet

- **Single posts** keep the theme's own template, which has no title band.
- **The People and Join us `[!LEAD]`** still sits below the title band, as on Twenty Twenty-Five.
- **The hero's sentence and the department line** pass, but the bench picture has the least room to spare.  A group's own pictures need this check again.
- **`global-styles.json` is twice Twenty Twenty-Five's size**, because choosing a variation copies all of it into the site's styles.
