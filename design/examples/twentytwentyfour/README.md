# Twenty Twenty-Four example: the "after"

Twenty Twenty-Five's "after" is the pattern (`../twentytwentyfive/`).  This is the same treatment on **Twenty Twenty-Four**, built only from WordPress's own blocks, the theme's own options and block styles, and the host's one block style, "Slow drift".  Nothing is installed.

It was drawn on a throwaway WordPress 7.2 with Twenty Twenty-Four 1.6 (the catalog's checked version), the example assembled by `examples/wordpress/assemble` and `md2blocks`, the stand-in people and papers loaded, and the host's "home" template laid from the theme's "index" as `site-theme` does.  Then `tools/scratch-after.php`.  The files here are what that site ended up holding, with addresses replaced by `{{ site }}` and `{{ picture: NAME }}`, and every `"id"` set to 0.

## What changed, and where it lives

| | Before | After | Where |
|---|---|---|---|
| Type | Cardo titles over Inter at 16.8px | The same pairing, untouched: it's already serif over sans.  Inter goes to **18px at 400**, line height 1.6 | `global-styles.json` |
| Color | Rust orange "Accent / Three", unused on the example | "Accent / Three" is the school's color, a gentle blue (#2F5D8A).  Links in running text wear it (the Publications titles).  The rest is the theme's own palette | `global-styles.json` |
| Menu | Ten pages | Five: Research, People, Publications, Join us, Contact.  The rest go in the foot | a Navigation menu |
| Home | Title "Home", a centered sentence, a drawing | A full-width **moving hero**, words **centered**, then bands: white, sand, black | `home.html` |
| Every other page | Title centered in the text column, 620px | Title still centered, in Cardo, on a **sand band**; text column 720px | `page.html` (template) |
| Foot | The architecture firm's four columns | Black, shaped like the theme's own footer: the site's name and address, then two columns that map the site.  A hairline at the top parts it from the News band; no white seam | `footer.html` (template part) |
| Teaching | Open on the page | Folded under "About this example", in the theme's own **Arrow icon** Details style between rules | `home.html` |
| Links | Titles and menus already plain until hovered | The same, plus underline on **focus**, and the site's name does it too.  Links in running text keep their underline | `global-styles.json` |
| Focus | Black ring, invisible on the black bands | Links ring in their own color; buttons get dark, pale, dark rings | `global-styles.json` |

## What's Twenty Twenty-Four's own

The theme has no section styles (Twenty Twenty-Five's "Style 1" to "Style 5").  Its patterns make bands from palette colors instead, so the bands here are those: **white** ("Base / Two", as in its feature grid), **sand** ("Accent"), and **black** ("Contrast", as in its FAQ band).

- **Centered words.**  The theme centers its page titles and its own hero pattern, so the hero's words sit in the middle over a radial wash, not on the left as in Twenty Twenty-Five.  The sentence sits in the theme's own 620px column so it breaks into two even lines.
- **The asterisk.**  "Why it matters" uses the theme's **With asterisk** heading style, centered over a centered paragraph.
- **Cards without boxes.**  Each card is the theme's **Rounded** picture (4:3), a Cardo title and one line, straight on the sand.  Twenty Twenty-Five's are white boxes.
- **News as a list.**  Shaped like the theme's "List of posts without images": hairlines between rows, the date on the left in small capitals, the linked Cardo title and the excerpt on the right.  Twenty Twenty-Five's is a three-column grid.
- **The first picture is the microscope.**  It's the darkest of the three, and calm in the middle, where the words sit.

## The one rule of CSS

`global-styles.json` carries one line of custom CSS beyond `drift.css`.  Custom CSS in the user's styles **replaces** the theme's own, so the theme's own rule goes first, unchanged: `:where(.wp-site-blocks *:focus){outline-width:2px;outline-style:solid}`.  Without it, form fields and Details summaries fell back to the browser's 1px ring.

After it, one rule of ours: Contact Form 7's fields come `size="40"`, 345px wide, and pushed the Contact page **51px sideways at 320**.  `max-width:100%` on them fixes it.  It's the form's fault, not the theme's, so it will hit the other six themes too; it belongs with the host, once, not in each theme.

## Accessibility

Checked on 2026-12-17 against `design/accessibility.md`, in Chromium, on Home, People, Join us, Contact and News.  The theme has no dark mode, so it's light only.

| Check | Result |
|---|---|
| **axe-core** (wcag2a, 2aa, 21a, 21aa, 22aa), 1280 and 390 | **0 violations** on all five pages at both widths |
| **Structure** | One `h1` on each page; `lang="en-US"`; header, main and footer; three navs, the two in the foot named "The group" and "Visit and join"; Skip to content is there and works.  Home's headings run 1, 2, 3 3 3, 2, 3 3 3, 2 2 |
| **Keyboard** | Tabbed through all five: 29 stops on Home, 18 on People and Join us, 23 on Contact, 26 on News, in reading order.  Every stop shows a 2px ring.  None hides under anything sticky (the header doesn't stick) |
| **Focus rings** | Links: their own color, so black on the light bands and #F9F9F9 on the black ones.  Buttons: a dark, pale, dark ring, seen clear on the hero and on a light page (the PI's CV button).  Pause: white.  Summaries and fields: the theme's black, on white and sand |
| **Reflow at 320** | Nothing scrolls sideways on any of the five (Contact did, by 51px, before the form rule above) |
| **Text spacing** (1.4.12 values) | Nothing scrolls sideways and nothing clips.  The one "clipped" item is the hidden Skip link, as it should be |
| **Reduced motion** | No running animation on any page.  The hero shows the first picture still; the Pause control is hidden |
| **Pause** | Enter on the control stops both the fade and the zoom (same frame 3 seconds apart), reports "expanded", and Enter again starts it |
| **Contrast over pictures** | Each picture shown alone at 100% and 110% zoom, the text hidden, the brightest pixel behind each line found.  Worst cases at 1280: department line **5.48:1**, name **5.64:1**, sentence **6.79:1**, Pause label **7.28:1**.  At 390: **5.47**, **5.70**, **5.09**, **10.78** |
| **Contrast on the bands** | Body #111 on sand: 11.6:1.  News dates (sand-brown) on black: 8.4:1; excerpts (sand) on black: 11.6:1.  The blue on the page's off-white: 6.5:1 |
| **Targets** | All at least 24px, or alone with room around them: "All the news" (125×21) and News's date and category links (17px tall), which stand well apart |
| **Hover and focus** | Site name, menu, card titles, post titles and footer links: no underline at rest, underline on hover and on focus.  "All the news" in running text keeps its underline |

**Looked at by eye:** the hero's alt text against the pictures (they're decorative behind the words, and the Gallery's own alt is true); headings read alone; reading order matches what's seen at both widths.

**Not checked:** a screen reader (NVDA, VoiceOver), Firefox and Safari, zoom to 200% as its own test, real users.

## What it does not do yet

- **News is the host's page, not mine.**  The host lays the theme's "index" over its "home", so News opens on the heading **"Posts"**, not "News", with the theme's own three-column grid.  Giving it the sand band and the list shape is a template the host would lay; it's outside this folder's four files.
- **The posts here have no writer**, so News reads "by" with nothing after it.  The real build credits "Whoever wrote it"; this scratch site skipped that step.
- **Join us is not the theme's FAQ pattern.**  The FAQ on a black band would suit it, but the page is `md2blocks` output.  That's a converter change, like the `[!LEAD]` that still sits below its band.
- **The Pause control's words don't change** when paused.  `drift.css` here is the committed one, the one this was drawn and checked with.  Twenty Twenty-Five's copy was being changed while this was drawn: a second wash, "Pause"/"Play" words and its own focus rings over the hero.  Taking it means swapping `drift.css` and giving the summary the two spans it expects; the second wash only darkens, so the contrast figures above can only go up, but they haven't been measured with it.
- **The cover's markup is the editor's.**  WordPress 7.2 adds `wp-block-cover__gradient-background` to the wash and moves a paragraph's alignment into `typography.textAlign`; `home.html` has both, as the editor saved them.  Copy it exactly.
