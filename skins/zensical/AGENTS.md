# For an agent: turn a DESIGN.md into this theme's roles.yml

Your job is to read someone's `DESIGN.md` and write `roles.yml`, the file that
says which of its tokens plays each role the theme draws.  You do not write
CSS, and you do not edit `skins/`.  If the skins can't express the brand, say
so to your human instead of patching them.

## Read first

1. The whole `DESIGN.md`: the YAML front matter **and** the prose.  The prose
   carries the rules the YAML can't: which colours are for marks only, what
   the dark scheme is, where the accent goes, which colour never sets text.
2. `brands/default/`, the platform's own gentle blue, and `brands/fernbank/`,
   a field station built nothing like it.  Their `roles.yml` files are the
   reference mappings.

## Write roles.yml

Keep its shape: `design`, `schemes.light`, `schemes.dark`, `chrome`, `type`,
`shape`, `space`, and optional `assets`.  `bin/build-theme` lists anything
missing.

- **A value is a reference into the front matter,** `"{colors.primary}"`,
  `"{typography.headline-md}"`, `"{rounded.sm}"`, `"{spacing.lg}"`.
- **If the YAML has no token for a role,** use a literal with its source:
  `{ value: ..., from: "DESIGN.md section" }`.  Font stacks are the usual case,
  because DESIGN.md typography names one family and the prose gives the stack.
  Don't invent a colour that isn't in the file.  If you need one, stop and ask.
- **Schemes.**  `light` and `dark` each need: `surface`, `raised` (cards and
  panels), `ink`, `ink-muted`, `heading`, `rule` (hairlines, decorative), `link`,
  `link-hover`, `focus`, `accent` (non-text marks: the rule under a title),
  `button-bg`, `button-ink`, `code-bg`.  If the DESIGN.md has no dark scheme,
  say so: don't build one from guesses.  Map its darkest ground and its text on
  it, and flag the result for review.
- **Chrome** is the header, tabs, footer and the home page hero.  It doesn't
  change with the scheme.  Read where the brand puts its header: dark-on-light
  brands get a light header, like `second-brand`.  The hero is the one bold
  place on the site: the brand's strongest ground with its title colour.
- **Type.**  Three stacks (`heading-stack`, `body-stack`, `mono-stack`) and ten
  levels: `display` (the group's name, scaled up by the theme), `h1`, `h2`,
  `h3`, `lede`, `body`, `small`, `label`, `caption`, `code`.  Each level references
  a typography token.  Add `label-case: uppercase` only if the DESIGN.md says
  labels are uppercase.
- **Assets** are optional brand files: `hero-texture` (behind the hero) and
  `mark` (the favicon and logo).  Each needs `file` and `from`.  A texture can
  take `position` and `mirror: true`, to keep a strong point clear of the name.
  `blend: true` treats the texture as a grayscale picture (dark marks on white)
  laid under the hero colour instead of over it, at `strength` 0.05–0.6
  (default 0.3), fading toward the text side.  It only ever pushes the band
  away from its type, so the contrast gate still holds; the build refuses it if
  the hero's type isn't all lighter, or all darker, than `hero-bg`.  Any
  school's colour shows through, so one research picture can serve every brand.
- **Respect the "never" lines.**  If the DESIGN.md says a colour never sets
  text on light ground, it can't be a light `link`, `ink-muted` or `heading`,
  even if it passes contrast.

## Build and check

```bash
bin/build-theme path/to/roles.yml --out /tmp/check   # contrast report; nothing written on failure
bin/preview banner lab path/to/roles.yml            # a full example site in a temp folder; try every skin
```

Every pair must pass: 4.5:1 for text, 3:1 for focus rings and accent marks.
On a failure, choose a different token for the role.  Don't lower the bar, and
don't edit the CSS.

Then render the example and look at it, in both schemes and at phone width.
The things that go wrong are visible, not computable: a texture's bright spot
behind the name, a header that looks like a second hero, an accent used twice
in one view.

## Hand back

Give your human the finished `roles.yml`, the contrast report, and a short list
of the choices you made that the DESIGN.md didn't spell out.  Those choices are
what they need to review.
