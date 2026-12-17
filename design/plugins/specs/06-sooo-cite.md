# sooo-cite: the "Cite us" block

**In one line:** the group's preferred citation in plain text, a BibTeX version, and a Copy button that's there only when it can work.

| | |
|---|---|
| Slug | `sooo-cite` |
| Size | About 240 lines (PHP 40, editor JS 110, view JS 40, CSS 50) |
| Front-end script | Yes, about 40 lines, for the Copy button only.  Everything else works without it. |

The block is `sooo-cite/citation`.  The slug is `sooo-cite`; the plugin does one thing.

## Problem

A researcher who wants to credit the group, or a student writing a CV, hunts a paper's page for how to cite it, retypes it, and gets the title wrong.  Groups that do publish "how to cite us" bury it in a footer or a PDF.  A BibTeX version is what half of the audience wants and nobody provides.

## What a visitor sees

- The label `How to cite us`, then the citation as plain text, selectable.
- A button, `Copy citation`, which puts that text on the clipboard.  When it's done, a line beneath says `Copied.`
- A native disclosure, `BibTeX`, closed by default.  Open, it shows the entry in a monospace block, with a second button, `Copy BibTeX`.
- **Without script:** no buttons at all.  The citation and the BibTeX are there to select.  No broken control.
- **If the clipboard is refused** (an old browser, an insecure page): the text is selected for them and the line says `Press Ctrl+C or Cmd+C to copy.`

## What the site owner sees

Insert **Cite us**.  Two text areas in the block, written on the page:

- `Citation` (plain text): placeholder `Last, F., Last, F. (2026). Title. Journal, 1(2), 3-4.`
- `BibTeX`: placeholder `@article{key, ...}`

The label `How to cite us` can be edited in the block.  Nothing else is configurable.  There is no sidebar.

## Settings

None.

## Data stored

- Nothing outside the page: the text is saved in the page's own content.
- **Uninstall:** nothing to remove.  The static markup keeps both versions readable without the plugin.

## How it's built

```
sooo-cite/
  sooo-cite.php               header, register block             ~40
  src/citation/block.json     viewScript: view.js                ~35
  src/citation/edit.js        three plain-text fields            ~110
  src/citation/save.js        the static markup                  ~35
  src/citation/view.js        reveal and run Copy                ~40
  src/citation/style.css                                         ~50
  uninstall.php (empty note), readme.txt
```

- **Static block.**  Saved markup: a `div` with a group label, a paragraph, a `details` with a `pre`, and the buttons carrying the `hidden` attribute.  `view.js` removes `hidden`.  It loads only on a page that has the block (`block.json` `viewScript`).
- **Why a script:** copying to the clipboard can't be done in HTML.  Everything but the buttons works without it.
- **`view.js`:** `navigator.clipboard.writeText()` where available; otherwise select the text with a `Range` and ask for a manual copy.  No library, no network.
- **Plain text only:** fields are plain text, not rich text, so the copy is exactly what's shown.  BibTeX is not parsed or checked; the owner pastes what their reference manager gave them.
- A change to the saved markup later needs a `deprecated` entry, as in `sooo-funding`.

## Accessibility

- **1.3.1:** the block is a `div` with `role="group"` and `aria-label` equal to the visible label.
- **2.5.3:** the buttons' visible text, `Copy citation`, is their accessible name.
- **4.1.3:** `Copied.` sits in a `role="status"` region that exists in the DOM before the click.
- **2.1.1, 2.4.7, 2.5.8:** real `button`s, at least 24 px, a focus ring at 3:1.
- **1.4.3, 1.4.10:** the BibTeX block wraps rather than scrolls, or scrolls inside its own box (permitted for code); at 320 px nothing else scrolls sideways.
- **1.4.12:** no clipping under the text-spacing values.
- **2.1.2:** `details` has no trap.

## Privacy and security

- **Reads:** the page's block attributes.  **Writes:** the clipboard, on the visitor's click.  **Sends:** nothing; no request leaves the page.
- **Capability:** whoever can edit the page.
- **Output:** React escapes on save; the pasted BibTeX is text in a `pre`, never HTML.  `view.js` uses `textContent`, never `innerHTML`.
- No tracking of copies.

## Acceptance tests

1. A page with the block shows the label, the citation and a closed `BibTeX` disclosure.
2. With script, `Copy citation` puts exactly the citation on the clipboard (Playwright with clipboard permission); `Copied.` appears in the status region.
3. With script disabled: the buttons are not in the accessibility tree, and the text is selectable.
4. With the clipboard API forced to fail: the text is selected and the manual instruction shows.
5. `Copy BibTeX` copies the entry exactly, line breaks included.
6. A citation containing `<script>` and `&` shows as text and runs nothing.
7. Keyboard: Tab goes citation button, disclosure, BibTeX button, each with a ring; Space and Enter work.
8. `view.js` doesn't load on a page without the block.
9. The editor opens a saved block without "invalid content"; the deprecation test passes for version 0.1.0.
10. Deactivate the plugin: both versions still read on the page.
11. axe-core zero violations at 1280 and 390, light and dark; no sideways scroll at 320.
12. Plugin Check clean; the source is in the zip.

## Out of scope

- Generating BibTeX from the plain citation (or the reverse).
- Several citations in one block; use several blocks.
- DOI lookups, Zotero metadata, other formats (RIS, APA).
- Counting copies.

## Open questions

1. **For xram:** should the platform's own host (a deployment's setting) be able to supply a default `How to cite us` label?  I'd keep it as the page's own words.
2. **Builder to verify:** whether the `Range` selection fallback behaves on iOS Safari; I haven't seen it there.  If not, the fallback is simply the open `BibTeX` block and a sentence.
