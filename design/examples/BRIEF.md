# Brief: give each theme's example the Twenty Twenty-Five treatment

xram, 2026-12-17, on `design/examples/twentytwentyfive/`: *"YES YES YES! that's absolutely the right direction! that's gorgeous!"*  Later the same day: *"let's also extend this back to the other themes and zensical."*

Six themes still look like the "before": `twentytwentyfour`, `twentytwentythree`, `extendable`, `ipsum`, `kadence`, `ollie`.  Each gets an "after" in `design/examples/THEME/`, with the same files and folder shape as Twenty Twenty-Five's.

## Read first

1. `design/examples/twentytwentyfive/README.md`, `home.html`, `footer.html`, `global-styles.json`, `page.html`, `drift.css` and `tools/scratch-after.php`: the approved pattern, and how it was built.
2. `design/accessibility.md`: the standard (WCAG 2.2 AA) and the six checks.  An "after" that fails it isn't done.
3. `design/themes/by-theme.md`: what each theme is good at, its patterns, its style variations, its traps.
4. `examples/wordpress/README.md` and `examples/wordpress/themes/THEME/`: how the example is assembled, and the theme's own words.

## The pattern, and what must stay the theme's own

**The same on every theme:**
- **Home opens on a full-width hero:** a Cover block in the "Slow drift" style (`drift.css`, registered by an mu-plugin, as in `scratch-after.php`).  It has the department line in small capitals, the group's name as the page's one `h1`, the one sentence, two buttons (Our research, filled; Join us, outline), the pause control, and one to three pictures.
- **Bands below:** white for "Why it matters", tinted for three picture cards with the folded "About this example" under them, dark for News, then a dark foot that maps the site.
- **News:** a Query Loop of the three latest posts: date, linked title, excerpt, and no "Read more" in the running text.
- **The menu is five items:** Research, People, Publications, Join us, Contact.  The rest go in the foot.
- **Every other page:** the title sits on a tinted band, with a wider text column below.
- **Body text:** regular weight (400), at least 18px, line height at least 1.5.  Titles are a serif over a sans body where the theme can do it.  Where it can't, say so and pick its most readable pairing.
- **Color:** the school's color goes in one swatch.  The default is a gentle blue (`#2F5D8A` or the theme's nearest slot).  Never violet; never a colored left border on a card.
- **Title, menu and linked-heading links** underline only on hover or focus.  Links in running text keep their underline.
- **No white seam** between the last band and the foot.

**The theme's own, used on purpose:** that theme's section styles or block styles for the bands, its own type pairings, its own patterns where they're better than ours (Ollie's Contact and FAQ, Ipsum's FAQ, Kadence's header builder settings).  The seven should look like seven themes, not one theme in seven fonts.  If two of them come out looking alike, push the differences: type, spacing, the shape of the cards, where the hero's words sit.

**Built only from:** core blocks, the theme's own options and patterns, and the one host block style.  No plugin, no custom CSS beyond what `drift.css` already is, unless the theme leaves no other way.  If so, say what and why in the README.

**Pictures:** reuse the stand-ins in `/tmp/zoe-tt25/build/pictures/`: `bench.webp`, `field.webp` and `scope.webp` for the hero, and `meeting.webp` for the People card.  Don't generate new ones.  You may choose a different first picture for the hero if it suits the theme.

## How to work

- **A throwaway WordPress 7.2,** with `@wordpress/env` from `~/Code/labmates/node_modules/.bin/wp-env`.  Copy `/tmp/zoe-tt25/env/.wp-env.json` into `/tmp/zoe-THEME/env/`, then:
  - use your assigned port;
  - set `"testsEnvironment": false`;
  - add the theme to `themes` (a WordPress.org zip URL; check `playbook/catalog.md` for the pinned version);
  - point the mappings at your own folders.
- **Activate the theme by name.**  A fresh 7.2 starts on Ipsum, not the default theme.
- **Load the example** the way `/tmp/zoe-tt25/env/data/load.php` does, from that theme's assembled pages.  Then write your own `after.php` modeled on `scratch-after.php`.
- **Global styles:** update the user global-styles post, then re-set its `wp_theme` term (`wp_update_post` drops it).  Delete any stray `wp_global_styles` posts.
- **Prove the editor accepts the markup:** open the home page in the editor with Playwright, check no block shows "This block contains unexpected or invalid content", and save once.  Then export what WordPress holds, as `home.html`, `footer.html`, `global-styles.json` and `page.html`.  Put `{{ site }}` and `{{ picture: NAME }}` placeholders where addresses were, and set every `"id"` to 0.
- **Photographs** go in `/tmp/zoe-THEME/shots/`, never in the repository.  Take home, People, Join us and News at 1280 and 390, plus one with the hero paused, and one under reduced motion.
- **Run every check in `design/accessibility.md`** on home, People, Join us, Contact and News.  Put the results in your README under "Accessibility", including what you didn't check.
- **When done, stop your site:** `wp-env stop`.

## Rules

- **Write only inside `design/examples/THEME/`** and `/tmp/zoe-THEME/`.  Don't edit anything else in the repository, don't commit and don't push.  Zoe reviews and commits.
- **American spelling** in everything you write.
- **Don't name any real institution.**  The example is "Example Group" in the "Department of Example Studies".
- **Your final reply** says what changed against the theme's "before", what's the theme's own, the accessibility results with numbers, what you couldn't do, and your two best photograph paths.  Keep it under 400 words.
