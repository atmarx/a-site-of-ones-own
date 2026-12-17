# sooo-funding: funding acknowledgment

**In one line:** a small block that writes the standard "this work was supported by" sentence from three fields, for the foot of a page or the Research page.

| | |
|---|---|
| Slug | `sooo-funding` |
| Size | About 220 lines (PHP 60, JS 130, CSS 15) |
| Front-end script | None.  The editor needs a small script for the fields. |

## Problem

Grants usually require an acknowledgment on the web, in near-standard words, with the award number.  Groups write it by hand, differently on each page, with the number typed wrong or missing, and with a link to the funder that's gone in two years.  Whoever checks (a program officer, a compliance office) finds a sentence that's close but not it.

## What a visitor sees

One sentence, in the page's own type:

- `This work was supported by National Science Foundation under award number 0000000.`
- Without a number: `This work was supported by National Science Foundation.`
- With an extra sentence, after it: `Any opinions, findings, and conclusions are those of the authors.`

The link, if given, wraps the award number (or the funder's name when there's no number), pointing at the award's page.  Opens in the same tab.

(Those names and the number are examples; the block ships with none.)

## What the site owner sees

Insert **Funding acknowledgment**.  The block has three fields in the sidebar and shows the sentence live on the page:

- `Funder` (required): placeholder `For example: National Science Foundation`
- `Award number` (optional)
- `Link to the award (optional)`: help text `Use the award's own page if there is one.`
- `Extra sentence (optional)`: help text `Some funders ask for a disclaimer.  Paste their words here.`

With no funder yet, the editor shows `Add the funder's name.`  and the front end prints nothing.

**The pattern**, `Funding`, offers a heading and the block, for the foot of a page: `Funding` (h2) over the sentence.

## Settings

None.  A setting would be a second place to keep a fact that belongs on the page.

## Data stored

- Nothing outside the page.  The block's text lives in the page's own content, as plain HTML plus block attributes.
- **Uninstall:** nothing to remove.  The sentence stays on every page as ordinary text, which is the point: grant acknowledgments mustn't vanish when a plugin does.

## How it's built

```
sooo-funding/
  sooo-funding.php             header, register block, register pattern   ~45
  src/acknowledgment/block.json                                         ~35
  src/acknowledgment/edit.js   InspectorControls, live sentence         ~90
  src/acknowledgment/save.js   the static sentence                      ~40
  src/acknowledgment/style.css                                          ~15
  uninstall.php (empty note), readme.txt
```

- **Block:** `sooo-funding/acknowledgment`, **static**: `save` writes the sentence as a `<p>`, so with the plugin gone the page still reads right.  Attributes: `funder`, `award`, `url`, `extra`, all strings.
- **Why a script:** a block's own fields need an editor component.  There's no front-end script.  Source is shipped (`src/`) with the built files, with the build command in the readme, as the directory asks.
- **The sentence** is one translatable string with placeholders: `This work was supported by %1$s under award number %2$s.`  A change to it later needs a `deprecated` entry, or every saved block turns invalid.  The plan: write the deprecation test first.
- **Pattern:** registered in PHP with `register_block_pattern`, category `text`.

## Accessibility

- **1.3.1:** a real paragraph; the pattern's heading is an `h2`, which the builder must set to fit the page (the heading order must still descend by one).
- **2.4.4:** the link's words are the funder or the award number, which name where it goes; with the sentence around them they say what it is.
- **1.4.1:** a link in running text keeps its underline (theme's rule).
- **1.4.3:** inherits the theme's text color; the plugin sets none.
- **3.3.2:** every sidebar field has a visible label.

## Privacy and security

- **Reads and writes:** page content only.  **Sends:** nothing.
- **Capability:** whoever can edit the page.  Anyone without `unfiltered_html` has the markup passed through the usual KSES filter on save.
- **Output:** `save` is React, so values are escaped; the URL is checked to be `http` or `https`.  A `javascript:` link is refused in the editor and again when the block is validated.

## Acceptance tests

1. Funder and award: the front end prints the exact sentence above.
2. Funder only: no "under award number".
3. Funder, award and URL: the award number is a link with `href` equal to the URL.
4. URL with no award: the funder's name is the link.
5. A `javascript:` or `data:` URL is rejected in the editor and never reaches the saved content.
6. A funder containing `<img onerror=...>` is saved as text and renders as text.
7. Empty funder: nothing prints on the front end.
8. Editor loads a page with the block with no "invalid content" warning; a second load after saving shows none either.
9. Deactivate the plugin: the page still shows the sentence; reactivate: the block is intact and editable.
10. The deprecation test: a block saved by version 0.1.0 still validates in the current build.
11. The `Funding` pattern inserts an `h2` and the block, in the correct order.
12. axe-core zero violations at 1280 and 390 wide, light and dark; heading order unchanged by the pattern when it follows an `h2`.
13. Plugin Check clean; the source folder and build command are in the zip.

## Out of scope

- Funder-specific wording (NSF, NIH and others each have their own rules); the owner pastes it in "Extra sentence".
- Looking up an award from a funder's database.
- Several awards in one sentence; use one block per award.
- Legal advice.  The readme says the block writes a common sentence, and the funder's terms are the authority.

## Open questions

1. **For xram:** should the sentence be the same for every site, or should a host be able to change the default wording (a deployment's setting)?  Everything else about the platform says "campus facts go in the overlay"; I've kept the wording fixed so the plugin stays a plain one.
2. **Builder to verify:** that the Funding pattern's `h2` works inside the Research page's template without breaking heading order; the pattern may need a variant without a heading.
