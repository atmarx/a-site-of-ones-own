# Ten small plugins: build specs

xram, 2026-12-17: *"we wrote that entire Labmates because it was useful for other people, but we can test develop them in house first."*

Each plugin starts private on our hosts, installed from a file, and goes to WordPress.org only once it has proved itself.  So each is built as if it were already listed.

## The ten, in build order

| # | Slug | One line | Size | Needs script? |
|---|---|---|---|---|
| 1 | [`sooo-taking-students`](01-sooo-taking-students.md) | One setting (Yes for a term, Not this year, Ask me), shown as a badge block | ~250 lines | No (editor preview only) |
| 2 | [`sooo-stale-news`](02-sooo-stale-news.md) | Hides the home page's News when the newest post is old; one email to the owner; data for the nightly report | ~220 | No |
| 3 | [`sooo-link-previews`](03-sooo-link-previews.md) | Open Graph and Twitter card tags from what the page already has; steps aside for SEO plugins | ~230 | No |
| 4 | [`sooo-funding`](04-sooo-funding.md) | A block that writes the standard "supported by" sentence from funder, award and link | ~220 | Editor only |
| 5 | [`sooo-pdf-nudge`](05-sooo-pdf-nudge.md) | A dismissible note after a PDF upload: untagged PDFs are hard for screen readers | ~200 | Editor only (small) |
| 6 | [`sooo-cite`](06-sooo-cite.md) | Preferred citation, BibTeX, and a Copy button that degrades to selectable text | ~240 | Yes (Copy button only) |
| 7 | [`sooo-contents`](07-sooo-contents.md) | Automatic "On this page" list of h2 and h3, with anchors added to the output only | ~230 | Editor only |
| 8 | [`sooo-reviewed`](08-sooo-reviewed.md) | "Still true" in the sidebar stores a date; the page shows "Reviewed MONTH YEAR" | ~220 | Editor only |
| 9 | [`sooo-email-shield`](09-sooo-email-shield.md) | Encodes addresses in the output, readable and clickable, no script | ~110 | No |
| 10 | [`sooo-color-scheme`](10-sooo-color-scheme.md) | Light, dark or system, remembered in the browser only | ~260 | Yes (front end) |

"Editor only" means a script for the block editor and none for visitors.  Sizes count our own code, not tests, readme or build output.  They're estimates.

**Three have no script of any kind** (2, 3, 9) and five more have none for visitors (1, 4, 5, 7, 8).  Only 6 and 10 put script in front of a visitor, and both degrade to a working page without it.

## The rules every one of them follows

Said once, here, and not repeated in the specs.

**For the directory**
- **GPL-2.0-or-later,** in the header and `readme.txt`.
- **Escape on output, sanitize on input.**  Nonce and capability check on every action that writes.
- **Assets are enqueued.**  No hand-written `<style>` or `<script>` in the page.  Generated CSS goes through `wp_add_inline_style`.
- **No upsell, no dashboard nags,** no review requests, no "powered by".
- **Nothing fetched from another site,** no tracking, no phoning home.
- **Source ships with built files,** and the readme says how to build.
- **Plugin Check clean,** and the WordPress coding standards, run the way Labmates runs them (`bin/plugin-check.sh`, `phpcs.xml.dist`).

**Names and headers**
- **Slug `sooo-NAME`,** text domain the same, prefix `sooo_NAME_` for functions and options.
- **`Update URI: false`** in the header, so WordPress.org can never offer a stranger's same-named plugin as an update.
- **Plugin URI and Author URI unset.**  What a plugin emits never points at our repository.
- `Requires at least: 7.0`, `Requires PHP: 8.1`, `Tested up to: 7.2`, `Contributors: atmarx`, as Labmates has them.  Start at `0.1.0`.

**House style (from `~/Code/labmates`)**
- One main file that only requires `includes/*.php` and hooks them; one `uninstall.php` that says what goes and what stays.
- Content survives the plugin: where a page can carry a plain copy of what the plugin shows (4, 6), it does.  Where a stale copy would be false (1, 2, 8), it doesn't, and the spec says so.
- Block registered from a `block.json`; dynamic blocks have a `render_callback`; static blocks have a `deprecated` plan before the first release.

**Who may do what**
- **Owners are Editors,** and Editors can't activate plugins.  So an owner-facing settings screen needs `edit_others_pages`, not `manage_options`.  See the first shared unknown, below.
- Visitors never need a capability, and no plugin takes input from a visitor.

**Accessibility:** WCAG 2.2 AA, as set in [`design/accessibility.md`](../../accessibility.md).  Each spec says which criteria it touches.  Every plugin's tests run axe-core with `wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa`, `wcag22aa` at 1280 and 390 wide, light and dark where there's a dark style.  Nobody has tested with a screen reader; say so in every report.

**Tests:** PHPUnit for the PHP, Playwright for the pages, in `tests/phpunit` and `tests/e2e`, the way Labmates lays them out.  The acceptance list in each spec is the order to write them in.

**Where they're built:** private on our hosts first, installed from a zip.  The catalog bar applies to us as it does to others: one job each, no account anywhere, content in the site's own database, someone reads each release.

## Should any two be one plugin?

**I'd merge 4 and 6 (funding and cite), and nothing else.**  I'm recommending it; it's not decided.

- **For:** both are a static block with a few plain-text fields, no settings, no data outside the page, and both live on the same two pages (Research and the foot).  They'd share one build, one readme and one review each release.  `block.json` loads a block's front-end script only where that block appears, so the merged plugin wouldn't put script on a page that holds only the funding sentence.
- **Against:** a listing says one job.  A group that wants only a citation gets a funding block it doesn't use.  The catalog bar's "one job the site actually needs" argues for keeping them apart; the saving is a second readme and a second zip.
- **My lean:** merge, as "credit and cite", unless the directory listing of one thing matters more than the upkeep of two.

**Considered and not recommended:**
- **2 and 8** (stale news, last reviewed): both are about whether content is still true.  But they differ in everything underneath: one uses cron and email and a class on a template, the other post meta and an editor panel.  One would carry the other's weight.
- **1 and 2:** both are settings screens over a site fact, but the shared part is a few lines of Settings API.
- **7, 8 and 9:** different jobs, different failure modes; a bug in one shouldn't be able to take down another.

## Shared unknowns, for the builder

**Answered by Zoe, 2026-12-17, from WordPress 7.2's own source on a scratch site:**
- **1, yes.**  `wp-admin/options.php` line 47 applies `option_page_capability_{$option_page}`, so a plugin can lower its settings form to `edit_others_pages`.  The menu page's own capability is set separately, in `add_options_page`.
- **2, yes.**  `wp-includes/blocks.php` has `_wp_enqueue_auto_register_blocks()`.  A block with `supports.autoRegister` and a `render_callback` is shown in the editor through ServerSideRender with no `edit.js` of its own.  So "needs script" drops to No for those blocks.  Prove it on the first one built.
- **Plugin 2's email:** our hosts set `admin_email` to the hosting team's support address (`platform/bin/new-site`), not the owner.  Email the site's owners: the users the platform gives the owner role.  Don't use `admin_email`.

The original questions, as written:

These cut across several plugins.  I haven't guessed them into the specs.

1. **Editor-level settings:** the Settings API's own form handler asks for `manage_options`.  I believe a filter, `option_page_capability_{group}`, lets a plugin lower that, but I haven't checked it on 7.x.  Affects 1, 2, 5, 8, 10.
2. **PHP-only block registration:** whether WordPress 7 can register a block from PHP alone (I remember a `supports.autoRegister` flag).  If yes, `edit.js` disappears from 1, 2, 7 and parts of 8, and "needs script" in the table turns to No for them.
3. **The converter's markers:** plugins 2 and 3 depend on a CSS class (`sooo-news-section`) and a lead-paragraph class that Hogarth's converter must write.  Those belong in the converter's own spec, and they should be agreed before building either.

## Order of risk

Roughly, from safe to hard: **9, 4, 6, 1** (small and well understood) → **2, 3, 8, 7** (a few WordPress behaviors to confirm) → **5** (depends on how to detect an editor upload) → **10** (rests on how a theme's variation turns into CSS; prove it on one theme first).  The build order above is what was asked for; this is where I'd expect to lose time.
