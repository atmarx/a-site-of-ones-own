# sooo-contents: the Contents block

**In one line:** an automatic "On this page" list of a page's h2 and h3 headings, linking to anchors, rendered on the server.  It adds the anchors without touching what's saved.

| | |
|---|---|
| Slug | `sooo-contents` |
| Size | About 230 lines (PHP 150, editor JS 60, CSS 20) |
| Front-end script | None |

## Problem

Long pages, such as a Research page with six projects, a guide, a policy, a methods note, make a reader scroll to find the part they want.  A contents list fixes that, but writing one by hand means typing anchors that go stale when a heading changes, and headings without anchors can't be linked to at all.  The built-in Table of Contents block exists in the editor, but it's a saved list of links that has to be refreshed by hand when headings move.  We want the list to be true whenever the page loads.

## What a visitor sees

- A short label, `On this page`, over a list of the page's headings: h2 at the top level, h3 nested beneath.
- Each item is a link to its heading.  After the jump, the heading isn't hidden under a sticky header.
- A page with fewer than two headings shows nothing: no empty list.
- The headings themselves look exactly as before.

## What the site owner sees

Insert **Contents**.  In the editor, the block shows the list of the headings as they currently stand, updating as they type, which is a preview and isn't saved.  The sidebar has one field:

- `Label`, default `On this page`.

Help text under the block in the editor: `To leave a heading out, give it the CSS class sooo-contents-skip.`

## Settings

None.  The block's one attribute is the label.

## Data stored

- Nothing: the page holds only the block's comment and label.
- **Uninstall:** nothing to remove.  Without the plugin the block shows nothing and the headings simply have no anchors.

## How it's built

```
sooo-contents/
  sooo-contents.php            header, register block, hooks         ~40
  includes/scan.php            find h2/h3 in the final HTML, make ids ~90
  includes/render.php          the block's marker, the list          ~40
  src/contents/block.json                                             ~25
  src/contents/edit.js         live list from the editor's blocks     ~60
  src/contents/style.css       list, scroll-margin                    ~20
  uninstall.php (empty note), readme.txt
```

- **Server-rendered, in one pass.**  Block rendering happens before the page's later headings exist, so the block prints a marker.  A `the_content` filter at priority 12 (after blocks render) then reads the finished HTML, finds each `h2` and `h3`, gives each without an `id` one, and replaces the marker with the list.  This also catches headings that other blocks print, such as synced patterns.
- **Adding anchors:** the HTML API (Tag Processor) sets `id` on the headings.  The *saved* content is never changed; the ids exist only in the output.
- **Making an id:** `sanitize_title()` of the heading's text; if the id is already used on the page (or exists elsewhere in the content), add `-2`, `-3`.  If the text yields nothing (an emoji), `section-N`.  An existing id is always kept.
- **When it runs:** only on pages that contain the block (`has_block`).  Pages without it are untouched.
- **Scroll offset:** `scroll-margin-top` on headings with ids, set from a CSS custom property (`--sooo-contents-offset`, default `2rem`) that a site's sticky-header CSS can raise.  Plain CSS, no script, no smooth scrolling.
- **The limit:** the block works inside page content.  Placed in a template part, it finds the template's own content, not the page's.  The readme says so.
- **People lists and similar:** headings that other blocks print are included.  Use the skip class.

## Accessibility

- **2.4.1, 2.4.5:** a second way to move around a long page.
- **1.3.1:** a `nav` named `On this page`, holding a list; nesting reflects the headings' own levels.
- **2.4.4:** each link's words are the heading's words.
- **2.4.11:** `scroll-margin-top` keeps a jumped-to heading clear of a sticky header; the test uses the Twenty Twenty-Five sticky header on the example site.
- **2.4.3:** focus stays on the link; the browser's fragment navigation moves the viewport.  Check whether our themes also move focus to the target; if they don't, that's the browser's behavior, not ours.
- **1.4.1:** links in the list are distinguished by place and underline on hover and focus, as a menu is; or underlined in all states if the theme's lists aren't recognizable as navigation.
- **2.5.8:** list items spaced so each target is at least 24 px tall.

## Privacy and security

- **Reads:** the page's rendered content.  **Writes:** nothing.  **Sends:** nothing.
- **Capability:** whoever can edit the page may insert the block; visitors need nothing.
- **Output:** every heading's text is run through `wp_strip_all_tags()` then `esc_html()`; every `href` is `#` plus `esc_attr()` of the id.  Ids are limited to `sanitize_title()` output.

## Acceptance tests

1. A page with h2 and h3 headings and the block prints a list: h2 at the top level, h3 nested under the h2 above them.
2. Every link's target exists, exactly once, on the page.
3. A heading that already has an id keeps it; the list links to it.
4. Two headings with the same text get `-2`; ids don't collide with existing ones.
5. A heading with only an emoji gets `section-N`.
6. The saved `post_content` is byte-identical before and after viewing.
7. A page with one heading shows no list; with no block, no headings get ids.
8. A heading with `sooo-contents-skip` isn't listed and gets no id.
9. A heading with markup (`<em>`, `&amp;`) is listed as plain, escaped text.
10. Headings from a synced pattern are listed and have ids.
11. In the editor the list updates as a heading is typed, and the page opens with no invalid-content warning.
12. With a sticky header on, jumping to a heading leaves its text fully visible (measure the position).
13. Keyboard: Tab through the list, Enter jumps, the target is in view.
14. axe-core zero violations at 1280 and 390, light and dark; heading order unchanged.
15. Deactivate: the page renders, headings intact, no stray marker text in the output.

## Out of scope

- h1, h4 and below, or a depth setting.
- A floating or "back to top" control.
- Highlighting the current section as you scroll (needs script).
- Menus or contents lists for other pages.

## Open questions

1. **Builder to verify:** whether the HTML API in WordPress 7 can read a heading's full text with nested tags in a single pass, or whether `wp_strip_all_tags()` over a regex match is needed for the text.  I've written the spec to use the Tag Processor for setting ids only.
2. **Builder to verify:** that a `the_content` filter at priority 12 sees the final block output on every supported theme's page template, including when the page is displayed by a Post Content block inside a template.
