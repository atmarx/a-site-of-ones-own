# sooo-taking-students: the "Taking students?" switch

**In one line:** one setting, three answers, shown as a badge wherever the group wants it, and it's the same answer everywhere.

| | |
|---|---|
| Slug | `sooo-taking-students` |
| Size | About 250 lines of PHP and JS, 40 of CSS |
| Front-end script | None |

## Problem

A prospective student reads the Join us page to learn one thing: is anyone taking students?  Today the answer is a sentence somewhere in a paragraph, written two years ago and copied onto the home page, where it disagrees with itself.  Nobody remembers to change it.  A student writes to a group that's full, or doesn't write to one that has room.  The owner needs one place to say it, and every page to follow.

## What a visitor sees

A small badge, one line, with an optional second line of note beneath it.  On Join us it sits under the page's one sentence.  On Home it sits beside the hero's **Join us** button.

- `Taking students: Yes, for Fall 2027`
- `Taking students: Not this year`
- `Taking students: Ask me`

The note, if there is one, follows in smaller type: `Email me with a paragraph about what you want to work on.`

- The words carry the answer.  Color is a hint, never the signal.
- The badge has its own solid background, so it reads over a hero picture.
- If the plugin is off, nothing shows.  A stale copy of "Yes" is worse than none, so the block saves no copy of the answer.

## What the site owner sees

Settings, **Taking students?** (Editors and up), with:

- **Status**, three radio buttons: `Yes, taking students`, `Not this year`, `Ask me`.
- **Which term?**  Appears under Yes.  Help text: `For example: Fall 2027.`
- **A short note (optional).**  Help text: `One sentence, 140 characters at most.`
- Below the form: `Last changed December 17, 2026.`  Plain text, no prompting.

Errors, next to the field:
- Yes with no term: `Say which term, for example Fall 2027.`
- Note too long: `Keep the note to 140 characters.`

In the editor, the block shows the badge as visitors will see it, and its sidebar has one link: `Change this in Settings, Taking students?`  The block has no fields of its own.

## Settings

| Setting | Default |
|---|---|
| Status | `Ask me` |
| Which term? | empty (only used when Yes) |
| Note | empty |

## Data stored

- Option `sooo_taking_students`: array of `status`, `term`, `note`, `changed` (a date).  Not autoloaded beyond the default; it's tiny.
- No post meta, no user meta.
- **Uninstall removes** the option.  Page content keeps only the block comment, which renders as nothing without the plugin.

## How it's built

```
sooo-taking-students/
  sooo-taking-students.php     header, requires, hooks              ~40
  includes/settings.php        register_setting, page, sanitize     ~110
  includes/block.php           register block, render callback      ~50
  src/badge/block.json         name sooo-taking-students/badge       ~25
  src/badge/edit.js            ServerSideRender + one link          ~25
  src/badge/style.css          badge, three states                  ~40
  uninstall.php, readme.txt
```

- **Block:** `sooo-taking-students/badge`, dynamic (`render_callback`; `save` returns null).  Supports `align` and `spacing.margin`.  No color support, on purpose: the badge's contrast is ours to guarantee.
- **Pattern:** `Taking students badge`, a Group holding the block, for the Join us page and for the hero's button row.  The platform's `[!HERO]` and Join us builders insert the block markup directly.
- **Hooks:** `init` (block, setting), `admin_menu`, `admin_init`.
- **Script:** the editor preview only, and only if WordPress 7's PHP-only block registration doesn't make even that unnecessary (see Open questions).

## Accessibility

- **1.4.3, 1.4.11:** text at least 4.5:1 on the badge's own background in light and dark; the badge's border at least 3:1.  Measured, not assumed.
- **1.4.1:** the state is in words.  The three states differ in border style as well as color.
- **1.3.1:** a paragraph with the label in `strong`.  No ARIA needed.
- **1.4.4, 1.4.10, 1.4.12:** sizes in `rem`; wraps at 320 px; nothing clips under the text-spacing values.
- **3.3.1, 3.3.2:** settings fields have visible labels; errors name the field in words.
- **2.5.8:** nothing to click.

## Privacy and security

- **Reads:** its option.  **Writes:** its option, on save.  **Sends:** nothing.
- **Capability:** `edit_others_pages` to see and save the screen.  Visitors only read.
- **Input:** status checked against the three allowed values; term and note through `sanitize_text_field`, with length limits; settings form carries the Settings API nonce.
- **Output:** every string through `esc_html`; the state class from a fixed list.

## Acceptance tests

1. A fresh install shows `Taking students: Ask me`.
2. Status Yes with term `Fall 2027` shows `Taking students: Yes, for Fall 2027`; the saved page content doesn't contain "Fall 2027".
3. Status Yes with an empty term refuses to save and shows `Say which term, for example Fall 2027.` beside the field.
4. A status outside the three values, posted by hand, is rejected and the old value stays.
5. A note of 141 characters is refused; `<script>` in a note is stripped.
6. A user with the Author role can't open the screen or post to it.
7. A post to the settings handler without the nonce fails.
8. Changing the status changes the badge on Home and Join us on the next load, with no page edited.
9. Deactivating the plugin leaves both pages rendering with no badge and no stray text.
10. axe-core, tags `wcag2a`, `wcag2aa`, `wcag21aa`, `wcag22aa`: zero violations at 1280 and 390 wide, light and dark, over a white hero picture and a black one.
11. At 320 px wide, no sideways scroll; with the 1.4.12 text-spacing values, no clipped text.
12. Uninstall removes `sooo_taking_students` from the options table.
13. Plugin Check and the WordPress coding-standards run come back clean.

## Out of scope

- Several answers (per project, per degree level).
- Application forms, waitlists, counting how many people looked.
- Expiring on its own (see below).

## Open questions

1. **For xram:** should `Yes, for Fall 2027` fall back to `Ask me` by itself once the term starts?  It keeps the badge honest, but it needs a date field, and one more setting is a cost.  I lean no: the settings page shows the last-changed date, and the stale-news guard's habit is enough.
2. **Builder to verify:** whether WordPress 7 can register a block from PHP alone (a `supports.autoRegister` flag, as I remember it), which would remove `edit.js` here and in plugins 6, 7 and 8.  Not assumed.
