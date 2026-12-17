# Extendable example: the "after"

Drawn to `design/examples/BRIEF.md`, after Twenty Twenty-Five's approved "after".  Same hero, same bands, same rules.  Extendable's own parts do the work: its "Source Serif Pro & Inter" type pairing, its "Cobalt" color set, its inverse colors for the dark bands, its item cards, its header, and its dark three-column footer.

Drawn on a throwaway WordPress 7.2 with Extendable 2.2.3 (the catalog's version), the example loaded as `examples/wordpress/build` loads it, the host's two Extendable fixes laid, then `tools/scratch-after.php`.  The files here are what that site ended up holding, with addresses replaced by `{{ site }}` and `{{ picture: NAME }}`, and every `"id"` set to 0.

## What changed, and where it lives

| | Before | After | Where |
|---|---|---|---|
| Type | Inter for everything, headings heavy, text 16 to 18px | The theme's own **Source Serif Pro & Inter** pairing (Odesa's and Merlot's): Source Serif 700 titles over Inter 400, 18px on a phone and 19px wide | `global-styles.json` |
| Color | Purple pills (#381D92), a violet-gray band, violet dark sections | The theme's **Cobalt** set.  Primary is the gentle blue (#2F5D8A), the slot a school's color goes in.  Background Alt deepened to #E8EFF6 so it reads as a band.  Body text in the dark foreground, not Cobalt's gray.  The theme's dark ("inverse") colors moved from violet to navy | `global-styles.json` |
| Menu | Nine pages on two lines | Five: Research, People, Publications, Join us, Contact.  The rest go in the foot.  The header is otherwise the theme's own | `header.html` (template part) |
| Site name | An `h1` on every page | A plain line, so each page's own title is the one `h1`.  Still in capitals, as the theme draws it | `header.html` |
| Home | Title "Home" on a band, a sentence, a drawing at column width | A full-width **moving hero**, then bands: white, tinted, dark | `home.html` |
| Every other page | Title on a band, text column 672px | The theme's own "Page with title", taller, with the title set large.  Text column 740px | `page.html` (template) |
| News | The theme's list of posts with no `h1` | The same title band, then the theme's own "List of posts, 1 column" pattern | `news.html` (the `home` template) |
| Foot | Site name and Instagram, Facebook and X icons | Dark.  The shape of the theme's own "footer with address, dark, three columns": the name and address, then two vertical menus mapping the site.  Meets the last band with no white seam | `footer.html` (template part) |
| Teaching | Open on the page | Folded, under "About this example", at the foot of the tinted band | `home.html` |
| Links | Underlined everywhere | Titles, menus and linked headings underline only when pointed at or focused.  A link in running text keeps its underline | `global-styles.json` |

**The dark bands are the theme's own:** the `ext-inverse` class Extendable ships for "a section, a card or any block".  The foot adds one darker background color.  Titles, menus and linked headings take `currentColor`, so they read light there.  As the theme comes, they take a color fixed at the page's root and go dark on dark.

**No custom CSS** beyond `drift.css`.  Everything else is global styles and block attributes.

## How it differs from Twenty Twenty-Five

- **The hero's words sit at the bottom left,** with the buttons to the right of the sentence, over a wash that rises from the bottom.  The name is set at up to 7rem in Source Serif 700, heavy where Twenty Twenty-Five is light.
- **The first picture is the microscope:** dark and blue, it suits the theme's weight.  The bench and the shore follow.
- **Buttons are the theme's pills,** the filled one in the school's blue.
- **The cards are square-cornered**, the theme's item card on white, 4:3 pictures.
- **News is a ledger,** not a grid: the date in its own column, then the title and excerpt, one row each, with a hairline between.
- **The site name is a sans in capitals,** the theme's signature, not a serif.

## The hero

The same Cover block and "Slow drift" style as Twenty Twenty-Five: `drift.css` is the same file, byte for byte.  86% of the screen's height, the words bottom left.

**What it holds:** the department, in the theme's own "Tagline" paragraph style; the group's name as the page's one `h1`; the one sentence; **Our research** (filled) and **Join us** (outline); the Pause control at the bottom right; three pictures (`scope`, `bench`, `field`).

## The two things the host already fixes on Extendable

- **Page titles.**  The host gives the `page` template the words of the theme's own `page-with-title`.  But Extendable also stamps every new page with `page-with-title` itself (`functions.php`, on `wp_insert_post`), so that is the template the example's pages actually use.  **`page.html` is laid under both names, `page` and `page-with-title`.**  Hogarth: if `page.html` is laid only as `page`, the pages won't show it.
- **The contact form on phones.**  The theme's own form CSS loads only when the form is a block, and the example's Contact page uses the shortcode.  The host's rule (fields no wider than their column) is what keeps it in.  With it laid: Contact at 320 wide scrolls sideways by 0px, and the fields fit at 390.

The "after" changes neither.

## Proving the editor accepts it

- Home opened in the editor with Playwright: **no block invalid**, no "unexpected or invalid content".  Saved once.
- The header, footer, `page`, `page-with-title` and `home` templates, parsed in the editor: no block invalid.
- **One thing found on the way:** in 7.2 the Cover's gradient span needs the class `wp-block-cover__gradient-background`, or the editor calls the whole Cover invalid.  Twenty Twenty-Five's `home.html` doesn't have it.  Worth a recheck there.

## Accessibility

Checked against `design/accessibility.md` on Home, People, Join us, Contact and News, at 1280 and 390.  Extendable has no dark mode, so light only.

| Check | Result |
|---|---|
| **1. axe-core** (`wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa`, `wcag22aa`) | **0 violations** in all 10 runs |
| Structure | One `h1` on every page.  No skipped heading levels.  `lang="en-US"`.  The skip link and its target are there.  One header, main and footer.  Three menus, named Main, The group, Visit and join |
| **2. Keyboard** | Home at 1280: 29 stops, in reading order (skip link, name, five menu items, Our research, Join us, Pause, three cards, two folds, All the news, three posts, the foot).  Every stop shows a ring of 2px or more.  None hidden: the header doesn't stick |
| Targets | All 24px or larger except: the foot's links at 390 (23px tall, 12px apart), "All the news →" (22px), the two folds (23px) and News's category links (17px, from the theme's pattern).  Each passes 2.5.8 by spacing: nothing else within 24px |
| **3. Reflow** at 320 | 0px sideways on all five pages |
| **4. Text spacing** (1.4.12 values injected) | Nothing clipped, 0px sideways on all five |
| **5. Reduced motion** | No animation running.  First picture shown still.  Pause control hidden |
| Pause | Enter on the control opens it.  Running animations go from 6 to 0 |
| **6. Contrast over the pictures** | 30 samples (five pieces of text, three frames, two widths), each against the brightest pixel behind it: **all pass**.  Worst: the department line over the bench, 7.31:1 (needs 4.5).  The name's worst: 8.16:1 (needs 3) |
| Body text | Weight 400, 18px or more, line height 1.6 |

**Not met by the theme's parts, and not ours to change here:** Labmates draws its blurbs and "now" lines at 0.9375em, so 17.0 to 17.8px with line height 1.4.

**Looked at by eye:** the alt text of the four pictures against the pictures; headings read alone; reading order against visual order on Home at both widths, People and News at 1280, Join us and Contact at 390; the phone menu (opens, all five items, readable).

**Not checked:** a screen reader (NVDA, VoiceOver); real users; Safari and Firefox (Chromium only); text zoomed to 200% (reflow at 320 stands in for it, but isn't the same); Publications, Research, Equipment and the single post.

## What it does not do yet

- **The `[!LEAD]` of an inner page still sits below its band,** set large with the theme's loose line height.  As in Twenty Twenty-Five, moving it into the band is a converter change.
- **Posts have no featured pictures,** so News is text only, and the theme's list-of-posts pattern shows no picture.
- **The Pause control's words don't change** when paused.  Same as Twenty Twenty-Five.
- **`header.html` and `news.html` are two files Twenty Twenty-Five didn't need.**  The theme's header holds its menu as a page list that shows every page, and its list of posts has no `h1`.
