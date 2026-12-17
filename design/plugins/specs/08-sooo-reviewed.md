# sooo-reviewed: the "Last reviewed" line

**In one line:** the owner clicks "Still true" in the editor's sidebar; the page then says `Reviewed December 2026`.  Saving an edit never moves the date.

| | |
|---|---|
| Slug | `sooo-reviewed` |
| Size | About 220 lines (PHP 110, editor JS 85, CSS 10) |
| Front-end script | None.  The sidebar panel needs an editor script. |

## Problem

WordPress prints "last modified" if a theme asks, and that date moves when someone fixes a comma.  A page about who's taking students, a methods note or a policy can be wrong with a fresh date on it, and right with an old one.  What a reader wants to know is whether someone checked that it's still true.  The owner can say that in one click, if a click is all it takes.

## What a visitor sees

At the end of a page that has been marked, one line in small type:

- `Reviewed December 2026`

The month is a `time` element carrying the full date.  A page that's never been marked shows nothing.  A page reviewed three years ago says `Reviewed December 2023`; the line is honest, and it isn't rewritten by the plugin.

## What the site owner sees

In the editor's sidebar, under **Page**, a panel titled **Still true**:

- Before marking: `Not reviewed yet.`  Button: `Mark as still true today`.
- After: `Reviewed December 17, 2026.`  Buttons: `Mark as still true today` (to renew) and `Clear`.
- Under the buttons, one line: `Editing and saving this page doesn't change this date.`
- The date is stored with the page when they press Update, like any other field.

**Settings**, **Last reviewed**: one checkbox, `Show the line at the end of a marked page, automatically.`  Default on.  To place it elsewhere, insert the **Last reviewed** block, and the automatic line doesn't repeat.

## Settings

| Setting | Default |
|---|---|
| Show the line automatically at the end of marked pages | on |

## Data stored

- **Post meta** `_sooo_reviewed_on` (a `YYYY-MM-DD` date, in the site's time zone), on pages.  Registered with `register_post_meta`, shown in REST so the sidebar can read and write it.
- **Option** `sooo_reviewed_auto`.
- **Uninstall removes** the option and all `_sooo_reviewed_on` meta, because a "reviewed" claim with no plugin to show or renew it would sit waiting to reappear, out of date, on a later install.

## How it's built

```
sooo-reviewed/
  sooo-reviewed.php            header, hooks                          ~35
  includes/meta.php            register_post_meta, sanitize, auth     ~40
  includes/line.php            the line, the_content filter           ~50
  includes/settings.php        one checkbox                           ~35
  src/panel.js                 sidebar panel, two buttons             ~85
  src/line/block.json, render  dynamic "Last reviewed" block          ~35
  uninstall.php, readme.txt
```

- **Panel:** a document sidebar panel (`PluginDocumentSettingPanel`), for pages only.
- **Meta rules:** `sanitize_callback` accepts only a valid date, not in the future, or an empty string; `auth_callback` requires `edit_post` on that page.  Nothing else writes it: no `save_post` or `wp_insert_post` hook touches this meta, which is what makes "saving doesn't change the date" true.
- **Display:** a dynamic block, and a `the_content` filter that appends the same line to a marked page that doesn't already contain the block, when the setting is on.  Only on singular pages, in the main loop, not in feeds.
- **Wording:** `Reviewed` plus `wp_date( 'F Y', $timestamp )`, so the month follows the site's language.

## Accessibility

- **3.3.2, 4.1.2:** the panel's buttons are real buttons with visible labels, and the date is text.
- **4.1.3:** pressing a button announces `Marked as still true on December 17, 2026.` through the editor's notice region.
- **1.3.1:** the line is a paragraph; the date a `time` element with `datetime`.
- **1.4.3:** inherits the theme's text color, in small type no lighter than the theme's secondary text; the readme tells themers to keep it at 4.5:1.
- **1.4.4:** `rem` units.

## Privacy and security

- **Reads:** the page's meta.  **Writes:** the meta, on the owner's action.  **Sends:** nothing.
- **Capability:** `edit_post` for that page, enforced by the meta's `auth_callback` and the REST route; the setting needs `edit_others_pages`.
- **Input:** a date string matched against `Y-m-d` and checked with `DateTimeImmutable`; a future date is rejected.
- **Output:** `esc_html`, `esc_attr` for the `datetime`.
- It stores no name: who reviewed it isn't recorded.  Revisions note the meta change in WordPress's own history only if the host has it on.

## Acceptance tests

1. A page with no meta shows no line and the panel says `Not reviewed yet.`
2. Press the button, then Update: the front end shows `Reviewed December 2026` with `datetime="2026-12-17"`.
3. Edit and save the page ten times over later days: the date doesn't change.
4. Press the button on a later day: the date changes; `Clear` removes the meta and the line.
5. A REST write by an Author who doesn't own the page is refused.  A future date and `2026-13-40` are refused.
6. With the block on the page, the automatic line doesn't print a second time.
7. With the setting off and no block, no line prints.
8. The line doesn't print in feeds, archives or the REST content of other pages.
9. A site in another language prints the month in that language.
10. The panel doesn't appear for posts or other types.
11. The Playwright run: open a page, mark it, update, view, in both light and dark; axe-core zero violations.
12. Uninstall removes the option and all the meta (`wp post meta list` finds none).

## Out of scope

- A review schedule, reminders, or a list of pages not reviewed lately.  The nag is exactly what we don't ship.
- Recording who reviewed it, or per-section dates.
- Posts and custom types.

## Open questions

1. **For xram:** should the line be on by default (my choice), so that marking a page is the only step, or only appear where the block is placed, so no page ever says something unplanned?
2. **Builder to verify:** whether `PluginDocumentSettingPanel` is imported from `@wordpress/editor` or `@wordpress/edit-post` in WordPress 7.0 and 7.2, and that a post-meta change made through `useEntityProp` marks the post as dirty so the Update button enables.
