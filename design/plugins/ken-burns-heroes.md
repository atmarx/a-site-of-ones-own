# Ken Burns heroes: what the directory has, what we read, and what we should do

xram, 2026-12-17: *"let's see if we can find a plugin or otherwise write something to make the ken burns style heros - let them enable it."*  And: *"we don't deploy something we haven't full read and looked for issues, and we submit issues back when we find them."*

**Recommendation: package our own Slow drift as a small plugin.**  None of the five plugins worth shortlisting clears the [catalog bar](../../playbook/catalog.md) and the [accessibility page](../accessibility.md) together.  Reasons are at the end.

Surveyed on 17 December 2026 against the WordPress.org directory, by Zoe.  The zips were read in `/tmp/zoe-plugins/` and aren't in this repository.

## What we're comparing against

Slow drift is a block style on `core/cover`: [`drift.css`](../examples/twentytwentyfive/drift.css), 65 lines, no script.

- The Cover holds a Gallery of one to three pictures, which crossfade with a slow zoom.
- A Details block is the pause.  It stops both the zoom and the fade.
- Under reduced motion it shows the first picture, still.
- Every word on the hero is an ordinary block in the page.

Any plugin has to beat that, or do something it can't.

## How we searched

We used the directory's public API (`query_plugins`), 26 searches:

- *ken burns, kenburns, slow zoom, zoom effect, zoom animation, background zoom*
- *crossfade, fade slider, cover slider, cover slideshow, cover block, cover animation, animated cover*
- *hero slider, hero slideshow, hero section, hero block*
- *background slider, background slideshow, slideshow, slideshow block, slider block, block slider, image slider block, carousel block, accessible slider*

That gave 254 distinct plugins.  We dropped:

- anything without a release since 17 June 2026, or not tested against 7.x;
- anything that only works inside Elementor, Divi, Bricks or another page builder;
- WooCommerce galleries, lightboxes, logo tickers and review sliders;
- big block collections where a slider is one block of forty and the rest is upsell (Kadence Blocks, Otter, Stackable, Essential Blocks, Spectra, Getwid, Superb Blocks).

**Kadence Blocks** is already on watch in the catalog for selling in the dashboard, and its readme doesn't mention a Ken Burns effect.  **Ghost Kit** has the "drifting background" loop we'd want, but loop animations are in its paid edition.  **Smart Slider 3** and **MetaSlider** are visual builders outside the page, with paid editions advertised in the dashboard.

## The shortlist

| | Plugin | Maintained by | Last release | Tested | Installs | Sells or nags in the dashboard | Talks to other servers | Zip | Ken Burns | Pause control |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **General Slider** 2.3.14 | One developer | 2026-12-14 | 7.2 | 40 | A review request that comes back monthly | Its demo library, on a personal GitHub Pages site | 672 KB | Yes, looping | Stops slides, not the zoom |
| 2 | **SlideCraft** 3.0.0 (slug `wp-smart-flexslider`) | One developer | 2026-10-16 | 7.1 | 100 | A migration notice | Video embeds, loaded without a click | 496 KB | Yes, once per slide | Stops slides, not the zoom |
| 3 | **Ananyoo Accessible Carousel** 2.11.9 | A small accessibility consultancy | 2026-12-06 | 7.1.5 | 400 | Its own menu; an About page selling audits | No | 146 KB | No | Yes, when autoplay is on |
| 4 | **Gutenslider** 7.3.9 | One developer | 2026-12-16 | 7.2 | 10,000 | Yes: Freemius opt-in and a paid edition | Freemius, once opted in; video providers | 1.7 MB | No (fade only) | No, only pause on hover |
| 5 | **Animicro** 2.0.0 | One developer | 2026-09-27 | 7.1.5 | 60 | No (it went fully free in 2.0) | No | 209 KB | Yes, as a CSS class | No |

We read the first three in full; they're the next section.  Here's why we didn't spend a full read on the last two.

**Gutenslider** is the most capable of the five, and the closest to how we work.
- It's a real block whose slides hold other blocks, so the words over a hero would be ordinary blocks.
- It's maintained, and its own code is reasonable: about 10,900 lines of PHP and JS source.
- **It carries the Freemius SDK:** about 55,000 more lines of PHP, set to `anonymous_mode => false` and `has_paid_plans => true` (`includes/freemius.php:33-54`).  That means a "connect your account" screen on activation and a paid edition behind it.  That fails two lines of the bar: no selling in the dashboard, no account at a third party.  We'd also have to read an SDK five times the size of the plugin at every release.
- **For accessibility, it pauses only on hover,** which is no help to keyboard or touch.  It honors reduced motion by default, but a site's author can turn that off per slider: Advanced, "Autoplay for visitors who prefer reduced motion" (`src/blocks/slider/mount.js:491-497`).  So the setting belongs to the author, not the visitor.
- And it has no Ken Burns zoom.

**Animicro** has the effect itself: add the class `.am-ken-burns` to an image and it zooms between 1 and 1.15 forever (`frontend/dist/assets/ken-burns-*.js`).
- It checks reduced motion before starting, which is right.
- **There's no pause, and the zoom loops forever** (`repeat: Infinity`), so it fails WCAG 2.2.2 as designed.
- It doesn't crossfade between pictures.
- It's built for page builders: you apply class names by hand.
- Its front end is a minified build; the source is linked from the readme, on GitHub.

## The three we read

*Each of these was read file by file: every PHP file, and every JavaScript file that isn't a known third-party library.  Minified bundles were pretty-printed outside the plugin folder first.  Line counts are from `wc -l`.  Nothing was run on a WordPress site.*

**What isn't in this file.**  The project keeps any security finding in someone else's software out of public view until its maintainer has answered.  A plugin with no entry below for security has no security finding we're willing to publish yet.  It doesn't mean none exists.  Those go to the private upstream reports.

### General Slider 2.3.14

`general-slider.2.3.14.zip`, sha256 `073555723b4e01a5878b456be02ec389ed9ab0dd83994a90aaa0bab151a88db6`.

| | |
|---|---|
| **Code** | 4,356 lines of PHP, 457 lines of JS, 926 lines of CSS.  Splide 4.1.4 bundled, byte-identical to upstream. |
| **Shape** | A slider is its own post type, built on an admin screen and placed with a block or shortcode.  The words of the hero live in the slider, not in the page. |
| **External requests** | The Demo Library screen fetches a list from the author's GitHub Pages site (cached 6 hours), then downloads the chosen demo and its images.  YouTube and Vimeo embeds on the front end when used. |
| **Escaping and sanitizing** | Slide fields are escaped on output (`esc_html`, `esc_attr`, `esc_url`); slide text goes through `wp_kses_post`; settings are checked against allowlists. |
| **Capabilities and nonces** | Every admin action we found has a nonce and a capability check. |
| **Front end** | Splide and its own files load only where a slider renders.  Inline `<style>` per slider. |
| **Ken Burns** | Pure CSS, `animation: gs-kb 14s ease-in-out infinite alternate` (`assets/css/frontend.css:585`).  Forever. |
| **Pause** | A real button with a changing label, but it stops only the slide advance.  **The zoom keeps moving.**  With autoplay off there's no button at all, and Ken Burns still runs. |
| **Reduced motion** | Honored for autoplay, transitions, Ken Burns and self-hosted video; **not** for YouTube or Vimeo, which keep `autoplay=1`. |
| **Targets** | Dots are 8–9 px in most skins and 3 px tall in one, under 2.5.8's 24 px. |
| **Dashboard** | One menu.  A review request on its own screens after 15 days that comes back every 30 days until you say you've left a review; there's no "no". |
| **On activation** | Makes a **published** starter slider and copies four pictures (about 575 KB) into the Media Library, unasked. |
| **Readme** | Says "no external libraries"; it bundles Splide. |

**Verdict:** it fails WCAG 2.2.2 as built, because the pause doesn't stop the zoom.  It also fails "content lives in the site's pages": the hero is a separate admin object.  Forty installs, one maintainer.  Not for us.

### SlideCraft 3.0.0 (`wp-smart-flexslider`)

`wp-smart-flexslider.3.0.0.zip`, sha256 `028a967627bf33e0437a9f207448cfc529b6b527823f4ff9c640f68fe5264275`.

| | |
|---|---|
| **Code** | 4,257 lines of PHP plus the stock Composer autoloader.  **All JavaScript is minified, with no source in the zip and none linked from the readme:** `frontend.js` 107 KB (Swiper 14.3.0, per `package.json`), `admin.js` 127 KB (a React builder), plus 50 KB of chunks. |
| **Shape** | A visual builder in the admin, placed with a block, shortcode or PHP function.  As with General Slider, the hero's words live outside the page. |
| **External requests** | None of its own.  YouTube (no-cookie) and Vimeo (`dnt=1`) iframes are injected when their slide shows, not on a click.  Four bundled OFL fonts, loaded only if a slider picks one. |
| **Escaping and sanitizing** | Careful.  Every field goes through a schema on save and is escaped on output.  Layer text goes through a short `wp_kses` allowlist; colors through `sanitize_hex_color`; slider settings reach the page as `esc_attr( wp_json_encode() )` in a data attribute, not inline script. |
| **Capabilities and nonces** | Every REST route has a permission callback.  The preview page and notice dismissal use nonces. |
| **Front end** | On block themes, loads only where a slider is.  On classic themes, `block.json`'s `script`/`style` load everywhere, which contradicts the readme. |
| **Ken Burns** | CSS, once per slide activation, about 6.2 s by default, active slide only.  Good design. |
| **Pause** | A real button with `aria-pressed`, keyboard-reachable, 34 px; autoplay pauses on focus and when the tab is hidden.  **The pause doesn't stop a zoom already running**, and a one-slide hero with Ken Burns gets no pause button.  The ticker layout can't be paused except by hovering. |
| **Reduced motion** | Honored for Ken Burns, transitions, autoplay and entrance animations; **not** for video backgrounds. |
| **Labels** | Pause reads as "Play slideshow, pressed" because both the label and `aria-pressed` change.  The whole-slide link gets `aria-label=""` when there's no title. |
| **Dashboard** | One menu; a migration notice for sites coming from the old plugin.  No upsell, no review nag. |
| **Reviews** | Two reviews, averaging one star. |

**Verdict:** the best-built of the three, and its Ken Burns is the gentlest.  But we can't read it the way we read everything else: there's no source for 280 KB of JavaScript, which is also against WordPress.org's guideline 4.  Its pause has the same 2.2.2 gap, and the hero lives outside the page.  Not for us unless the source appears, and even then the hero would still live outside the page.

### Ananyoo Accessible Carousel 2.11.9

`ananyoo-accessible-carousel.2.11.9.zip`, sha256 `74e25fcff9b2f0b23ca350d2671b9cecf178b78836e74e5243dd1da15cbbbf18`.

| | |
|---|---|
| **Code** | 2,117 lines of PHP (602 of them WooCommerce-only), 2,038 lines of JS, 1,704 lines of CSS.  No build step: what ships is what runs. |
| **Shape** | Real blocks (Slider, Slide, Card, Scroller), but a slide's heading, text and one link are **fields**, not inner blocks.  No core Buttons, no second button. |
| **External requests** | None, front end or admin.  The About page links to the authors' site, including a box selling accessibility audits. |
| **Escaping and sanitizing** | Sound throughout.  Free-text CSS lengths are trimmed and matched against a strict pattern; colors through `sanitize_hex_color`; heading level limited to h2–h4. |
| **Capabilities and nonces** | The Patterns screen needs `manage_options` and saves through the Settings API.  The About page needs only `edit_posts`, so Contributors see the sales box.  No AJAX or REST routes of its own. |
| **Front end** | Its script loads only where the block is.  Without script, a plain list. |
| **Motion** | Fade (0.5 s, fixed) or slide.  **No zoom of any kind.**  Autoplay is off by default and never starts under reduced motion, and the reduced-motion CSS sets every transition and animation to `none`. |
| **Pause** | A real button whose text is its name ("Pause"/"Play"), 44 px, with a status message on change.  Focus always pauses.  Meets 2.2.2 for what it moves. |
| **Hero fit** | Full width and 100svh work.  The words sit in a solid box, at most 30rem.  Below 600 px it becomes a stacked card, so on phones it isn't a hero.  A Ken Burns zoom would be our own CSS, and with one slide or autoplay off there'd be no pause button to stop it. |
| **Dashboard** | Its own top-level menu ("How to use", "Patterns").  No notices or nags. |

**Verdict:** the most careful about accessibility of anything we found, and the one we'd learn from.  But it isn't a Ken Burns hero, and making it one means our CSS on top of someone else's markup.  That's two things to read instead of one.

### Gutenslider and Animicro, for completeness

Read in part, as described above:
- **Gutenslider:** the Freemius setup, the reduced-motion override and the pause.
- **Animicro:** the Ken Burns module, the admin notices and the REST permission check (`manage_options` plus a REST nonce).

## Packaging our own: "Slow drift" as a plugin

### What it would hold

| File | What | Lines, about |
|---|---|---|
| `slow-drift.php` | Header, one `init` hook: `wp_register_style()` for `drift.css`, then `register_block_style( 'core/cover', … 'style_handle' => … )`.  One `get_block_type_variations` filter adding "Hero with slow drift" to `core/cover`. | 70–90 |
| `drift.css` | The stylesheet as it is today | 65 |
| `readme.txt` | Directory readme: description, FAQ (the pause, reduced motion, what happens if it's switched off), changelog | 60–80 |
| `uninstall.php` | Not needed: it stores nothing | 0 |

**About 150 lines of code, and 220 with the readme.  The zip would be under 10 KB.**

- **No JavaScript at all.**  WordPress takes block variations from PHP through the `get_block_type_variations` filter (documented in the Block Variations reference), with `innerBlocks` set as nested arrays.  So there's no build step and nothing minified.  Reading the next release is a ten-minute job.
- **The variation inserts** a full-width Cover at 82% of the screen's height, in the Slow drift style, holding:
  - a Gallery with the class `drift-frames` and three empty Image placeholders;
  - a Group with a small-caps line, a heading, a sentence and two buttons;
  - the Details block, class `drift-still`, with the summary "Pause the moving pictures".
  
  The owner picks the pictures and writes the words.  It's the [Twenty Twenty-Five example's](../examples/twentytwentyfive/README.md) hero without its pictures.
- **The style registered with a `style_handle`** loads in the editor too, so the hero looks the same while it's being written.  The Cover's Styles panel shows "Slow drift" beside "Default", so an owner can switch an existing hero on or off without the variation.

### "Let them enable it"

This needs one decision, because owners are Editors, and on this platform Editors can't activate plugins.

- **The switch is the style.**  The plugin goes on every site with the catalog (it's inert until a Cover chooses it), and choosing Slow drift in a Cover's Styles panel, or inserting "Hero with slow drift", is how an owner enables it.  Choosing Default turns it off again.  This needs nothing new from the platform.
- **Or on request**, the way The Events Calendar is: installed for a group that asks.  That's more friction for something this small, and it doesn't hand control to the owner any more than the style does.

We recommend the first.

### Why a plugin and not the host's mu-plugin

- **It leaves with them.**  Our pitch is "leave any time".  A hero styled by a host-only mu-plugin falls back to a row of thumbnails on any other host.  A plugin from the directory goes with the site and keeps the hero moving.
- **Without it, the hero degrades but doesn't break.**  The gallery shows as a row of pictures inside an ordinary hero, and every word is still in the page.  That's the bar's "content survives leaving it".
- **It's one path, not two:** the same file serves our fleet and anyone else.

### What WordPress.org would ask of it

Labmates is our model (`~/Code/labmates`: `readme.txt`, `phpcs.xml.dist`, `bin/plugin-check.sh`).

- **License:** GPL-2.0-or-later in the header and `readme.txt`, which is the project's license for PHP that runs in WordPress.
- **`readme.txt`** with `Contributors: atmarx`, `Requires at least`, `Tested up to`, `Requires PHP`, `Stable tag`, and a plain description that says what it does with no superlatives.
- **Slug:** `slow-drift` is free in the directory today, and so are `slow-drift-hero`, `drift-hero` and `cover-drift`.  The display name mustn't lead with a trademark; "Slow Drift" is ours.
- **Prefix everything** (`slow_drift_` for functions, `slow-drift` for handles), and use the text domain `slow-drift` for the labels "Slow drift", "Hero with slow drift" and "Pause the moving pictures".
- **Human-readable code:** trivially true, with no build.
- **No outside calls, no tracking, no "powered by" link, no admin notices.**  We have none to remove.
- **[Plugin Check](https://wordpress.org/plugins/plugin-check/) clean**, run the way `bin/plugin-check.sh` runs it on Labmates, and WordPress coding standards from Labmates' `phpcs.xml.dist`.
- **No settings page.**  If one is ever added, it needs a capability check and a nonce.
- **Screenshots** for the listing: a hero moving, paused, and in the editor.
- **What the listing must not do:** point at this repository or name a deployment.  What the platform puts on a site never points back at our source.  The plugin header's Plugin URI and Author URI stay unset, or go to the directory page.

### What it still needs before anyone uses it

Our own bar, which we'd hold ourselves to before anyone else's:

- **The pause label doesn't change** when paused (README, "What it does not do yet").  A screen reader hears "expanded", which is honest but awkward.  It's worth one more try at the words.
- **The pause control's contrast fails over a bright picture.**  That's our own bug, found while writing this.
  - The control sits bottom right, where the hero's dark wash is only 12%.
  - Over a white picture, the white label on `rgb(0 0 0 / 0.25)` works out to about **2.3:1**, against the 4.5:1 that 1.4.3 asks.
  - At 0.55 it's about 5.7:1.
  - The pictures are the owner's, so the backing has to hold up over any of them.  It goes to 0.55 before packaging, and the ratio gets measured over a white picture, not worked out on paper.
- **Seen in Chromium only.**  Safari and Firefox are next, and `:has()` is what the pause relies on.
- **A screen reader session** hasn't been done, by us or anyone.

## Drafted upstream issues (public ones only; not filed)

These are drafts for xram to file from his own account, if he chooses.  They're accessibility and behavior bugs, fit for a public tracker or the plugin's support forum.  Anything security-related is drafted separately and privately.  Each cites the zip read above.

### General Slider

**1. Pause doesn't stop Ken Burns, and Ken Burns without autoplay has no pause (WCAG 2.2.2)**

> With Ken Burns on, every slide image runs `animation: gs-kb 14s ease-in-out infinite alternate` (`assets/css/frontend.css:585`).  The Pause button stops Splide's autoplay but nothing stops the zoom, so the page keeps moving after a visitor asks it to stop.  The button is only rendered when autoplay is on (`includes/Renderer.php:204`), so a slider with Ken Burns and no autoplay moves forever with no control.  WCAG 2.2.2 (Level A) asks that anything moving for more than five seconds can be paused.
>
> Suggested fix: when paused, add a class to the root and `.gs-paused .gs-slide__img { animation-play-state: paused; }`; pause background video on the same event; render the button whenever Ken Burns or video is on, not only with autoplay.

**2. Reduced motion doesn't reach YouTube and Vimeo backgrounds**

> Under `prefers-reduced-motion: reduce`, autoplay, transitions, Ken Burns and self-hosted video all stop (`assets/js/frontend.js:48-92`, `assets/css/frontend.css:685-691`), but YouTube and Vimeo iframes are still built with `autoplay=1` (`includes/Renderer.php:400`, `:416`).  Suggest `autoplay=0` or a poster image under reduced motion.

**3. Smaller things: dot size, review notice, activation, readme**

> - Dots are 8–9 px in most skins (`assets/css/frontend.css:185`, `:399`, `:467`) and 3 px tall in Minimal (`:532`), under the 24 px of WCAG 2.5.8.
> - The review notice's "Maybe later" brings it back every 30 days for good; please add a permanent "No thanks" (`includes/Review_Notice.php:128-136`).
> - Activation publishes a starter slider and adds four images to the Media Library without asking (`general-slider.php:70`); offering the demo would be kinder.
> - The readme says "no external libraries" (`readme.txt:119`, `:353`), but Splide 4.1.4 is bundled; worth saying so, with its license.

### SlideCraft

**1. Pause doesn't stop Ken Burns; one-slide heroes and tickers have no pause (WCAG 2.2.2)**

> `.sc-kenburns` (frontend CSS) has no paused state, so pressing Pause stops the next slide but not the zoom already running.  `Renderer::controls()` returns no controls when there's one slide (`src/render/class-renderer.php:703`), so a one-picture hero with Ken Burns (about 6.2 s by default) has nothing to stop it.  The ticker layout gets no pause button at all and only pauses on hover.
>
> Suggested fix: `.slidecraft.is-paused .sc-kenburns { animation-play-state: paused; }`; render the pause button whenever Ken Burns, video or a ticker is in use.

**2. Video backgrounds ignore reduced motion and Pause; embeds load without a click**

> Video backgrounds start with `autoplay=1` whatever `prefers-reduced-motion` says, and Pause doesn't stop them.  YouTube and Vimeo iframes are injected as soon as their slide is active, including the first slide on load, so a visitor's browser contacts those hosts before they've chosen to play anything.  A poster with a play button would solve both.

**3. Where's the source for `build/*.js`?**

> The zip ships about 280 KB of minified JavaScript built from `assets/src/**`, which isn't included, and the readme doesn't link a repository.  WordPress.org's guideline 4 asks for human-readable code or a link to the source.  We read every release before installing it, and can't read these files.  A link in the readme would fix it.

**4. Smaller accessibility and loading notes**

> - The pause button changes both its label and `aria-pressed`, so it's announced as "Play slideshow, pressed".  Change one or the other, not both.
> - The whole-slide link gets `aria-label=""` when the slide has no title or alt (`src/render/class-renderer.php:389`), and image or logo links with empty alt have no name (`:628`, `:690`).
> - On classic themes, `blocks/slider/block.json`'s `script` and `style` make WordPress load them on every page, which contradicts the readme's "nothing loads without a slider".

### Ananyoo Accessible Carousel

**1. No lower limit on the autoplay interval in PHP or JS**

> The editor offers 4–20 seconds, but `blocks/slider/render.php:22` only applies `absint`, and `assets/js/view.js:37` accepts any number.  An author in the code editor can save `"interval": 100` and slides will change ten times a second.  Suggest clamping to 4000–20000 ms in both places.

**2. "Skip carousel" lands on the carousel's own controls**

> The skip target is printed at the end of the section (`blocks/slider/render.php:197`), but `view.js` appends the control bar after it (`root.appendChild( navbar )`).  After skipping, the next Tab reaches Previous, Next, the dots and Pause.  Insert the control bar before the target.

**3. Control names fall back to English**

> `view.js:89-90, 106` and `scroller-view.js:53-54` read `data-i18n-prev/next/choose`, which `render.php` never prints, and "Carousel paused/playing" is hard-coded (`view.js:154`).  Print them as translatable data attributes like the others.

**4. The first slide's picture is lazy-loaded**

> Every slide image has `loading="lazy"` (`blocks/slide/render.php:147`), which delays a hero's main picture, against the comment at `blocks/slider/render.php:165`.

### Gutenslider

**1. No pause control for autoplay; the reduced-motion override is the author's, not the visitor's**

> Autoplay pauses only on hover (`src/blocks/slider/markup.js:341`), which keyboard and touch users can't do; WCAG 2.2.2 asks for a control.  And Advanced → "Autoplay for visitors who prefer reduced motion" (`src/blocks/slider/mount.js:491-497`) lets an author overrule a visitor's system setting.  Suggest a visible pause button whenever autoplay is on, and dropping the override, or keeping it only together with that button.

## Recommendation: package Slow drift, and keep reading the directory

**Build the plugin.**  Slow drift becomes a plugin of about 150 lines: one PHP file that registers the style and the "Hero with slow drift" variation, plus `drift.css`.  It goes in the catalog as "on every site", maintained by this project, and goes to the directory the way Labmates is going.

Why, against the bar:

1. **It's the only option that passes WCAG 2.2.2.**
   - All three plugins with Ken Burns let the zoom keep moving after Pause, or have no Pause at all for one picture.
   - Gutenslider has no pause button.
   - Animicro has no pause of any kind.
   - Ours stops the zoom and the fade together.
2. **The hero stays in the page.**  In General Slider and SlideCraft the words of the hero live in a separate admin object.  In ours, every word is a block in the page.  Switch the plugin off and the words are still there, with the pictures in a row.
3. **We can read every release in ten minutes.**  No script, no build, no SDK.  The nearest plugins are 2,000 to 10,000 lines.  The most popular, Gutenslider, ships 55,000 lines of an account SDK on top of its own code.
4. **Nothing sells, nothing calls out.**  The bar's "sells in the dashboard" and "no account at a third party" rule out Gutenslider.  General Slider's review notice and Ananyoo's audit box are small, but they're there.
5. **It leaves with them.**  A directory plugin travels with an exported site, unlike the host's mu-plugin.

**What it costs us:**
- Maintaining it.  It's 65 lines of CSS against core's Cover, Gallery and Details markup, so a core release that renames a class breaks it quietly.  The nightly check should look at an example hero after each WordPress update.
- The directory's review queue.  Until the plugin is listed, a host keeps it as a file, the way it keeps Labmates.

**Before it's packaged**, fix our own two gaps from "What it still needs": the pause control's contrast (2.3:1 over a bright picture) and a better pause label.  Then Vex reads it.

**What we'd learn from the others:**
- From Ananyoo: a status message when paused, and focus pausing.
- From SlideCraft: a zoom that runs once per picture instead of looping.  That suits a page someone is trying to read, and it's worth trying in Slow drift as an option.

**Not now, maybe later:** Ananyoo Accessible Carousel is the plugin to watch for a *carousel* need, for example rotating news on a department page.  It cleared everything we read except fitting this job.

**The weekly habit xram asked for:**
- Each week, one search theme in the directory, the shortlist by the same columns as above, and a full read of the top one or two.
- A short build-log post ("what plugins we're looking at").  The first is `plugin-watch-draft.md`.
- Public bugs drafted for xram; security findings drafted privately.
- What clears the bar goes to the catalog as a pin, with who read it and the sha256, the way Ollie is held.
