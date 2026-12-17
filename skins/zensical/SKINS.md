# What a skin must do

A skin is one look for a research group's site built with Zensical.  The
host's institution gives the colours, faces and sizes, in its `DESIGN.md`; a
group picks the skin.  Switching skins is one line in `mkdocs.yml`, and
nothing on the group's pages changes.  So every skin keeps the same promises.

## The promises

1. **It is a whole Zensical `custom_dir`,** a folder under `skins/`: a
   `main.html`, the five templates and its own CSS under `assets/rg/`.

2. **It draws the same five templates from the same front matter:**
   `rg-lab.html`, `rg-core.html`, `rg-collab.html`, `rg-people.html` and
   `rg-publications.html`.  The comment at the top of each template in
   `skins/banner/` lists the fields.  A skin may show a field differently, or
   in a different place, and may leave an optional one out.  It may not need a
   field the others don't have.  Every example builds under every skin with
   `--strict`, unchanged:

   ```bash
   for ex in $(ls examples); do for b in default fernbank; do bin/preview SKIN $ex $b; done; done
   ```

   The kit carries one example, `walkthrough`, which draws `rg-lab.html`,
   `rg-people.html` and `rg-publications.html`.  Until it carries one for a
   core facility and one for a collaborative, try `rg-core.html` and
   `rg-collab.html` with an example of your own before you change them.

3. **Colours, faces, sizes, corners and space come only from the roles** in
   the generated `tokens.css` (`--rg-*`).  No colour literal in a skin's CSS
   (no hex, `rgb()`, `hsl()` or colour name) apart from `transparent` and
   `currentColor`.  A tint is `color-mix()` of two roles.  No font is named:
   use the three stacks.  `tokens.css` is written by `bin/build-theme` from a
   brand's `roles.yml`; a skin never ships one.

4. **Text sits only on the grounds the contrast check covers.**
   `bin/build-theme` checks these pairs, and nothing else:
   - each scheme: `ink`, `ink-muted`, `heading`, `link`, `link-hover` on
     `surface`; `ink`, `ink-muted`, `heading`, `link` on `raised`, and `accent` (a mark)
     there too; `ink` on `code-bg`;
     `button-ink` on `button-bg`; `focus` and `accent` (marks, not text) on
     `surface`
   - the chrome: `header-ink`, `header-title` on `header-bg`; `header-accent`
     (a mark) on `header-bg`; `hero-ink`, `hero-title`, `hero-label`,
     `hero-link` on `hero-bg`; `hero-ink`, `hero-link` on `hero-panel`;
     `hero-accent` (a mark) on `hero-bg`

   A tint made with `color-mix()` is a new ground the check never saw.  Text
   on one is allowed only when the tint is at most 8% away from a checked
   ground, and the text is a colour checked on that ground.

5. **Nothing is fetched from anywhere else.**  No web fonts, no CDN, no
   script from another site, no image hot-linked.  The page works with the
   host's own files alone.

6. **It works in both schemes, at phone width, from the keyboard.**  Nothing
   scrolls sideways at 390 pixels.  Focus is visible everywhere, in `focus`.

7. **It is plain to read.**  Explanations are short; the rest is folded.  No
   coloured stripe down the left of a card.  No shadow or gradient a brand did
   not ask for.

8. **It says what it is for** in a `README.md` in its folder: who it suits,
   and what it does that the others don't, in a paragraph.

## Trying one

```bash
bin/preview SKIN EXAMPLE [default|fernbank|path/to/roles.yml]      # EXAMPLE: a folder under examples/
```

It builds into `/tmp/rg-preview/` and leaves the kit alone.  Set `ZENSICAL`
to a Zensical 0.1.5 if there isn't one on the path.

If a skin needs a role the brands don't give, don't make one up in the CSS.
Say so: a new role goes in `bin/build-theme`, every brand's `roles.yml` and
`AGENTS.md` at once.
