# Skins for sites built with Zensical

A research group whose site is built from files picks a **skin**: how the
site looks.  The host's institution picks the **brand**: its colors, faces
and sizes, from a `DESIGN.md`.  Any skin wears any brand.

| Skin | Suits | |
|---|---|---|
| `banner` | any group; the first one | A strong band across the top of the home page, with the group's name and who leads it |
| `paper` | a lab that writes; anyone who wants quiet | Like a journal: the name set large on the page itself, one reading column, news in the margin, references with hanging indents |
| `bench` | a core facility; any group whose visitors come to get something done | Like a facility's manual: key facts in a short list, the main tasks as plain panels, tables for instruments, rates and people |
| `atlas` | a collaborative or center; a group that faces funders and the public | Like a poster: the name across the full width, full-width bands, big numbered tiles for projects |

Every skin draws the same five page templates from the same front matter, so
a group changes skin by changing one line and nothing else.  What a skin must
do is in [`SKINS.md`](SKINS.md).

| Template | For | Front matter it reads |
|---|---|---|
| `rg-lab.html` | a PI-led lab, home page | `lede`, `themes` (+ `themes_title`), `news` (+ `news_title`, `news_url`), `join` |
| `rg-core.html` | a core facility other groups book, home page | `lede`, `instruments` (+ `instruments_title`), `access` (+ `access_title`), `rates`, `acknowledge` |
| `rg-collab.html` | a collaborative, home page | `lede`, `projects` (+ `projects_title`), `partners` (+ `partners_title`), `funding`, `outputs` |
| `rg-people.html` | any of them: people by role, alumni with where they went | `sections` |
| `rg-publications.html` | any of them: papers by year, with links | `years` |

Every home template also reads `extra.group` from `mkdocs.yml`: `name`, `kind`,
`home`, `home_url`, and `lead` (`name`, `title`, `url`).  A field left out is
simply not drawn, but a home page with none of them looks bare in every skin.
[`examples/walkthrough/`](examples/walkthrough/) fills every field of a lab's
home page, its People and its Publications; copy its shape.
[`examples/facility/`](examples/facility/) does the same for a core facility
(`rg-core.html`, with People and Training), and
[`examples/collaborative/`](examples/collaborative/) for a collaborative
(`rg-collab.html`, with People and Using our work).

**A hero picture** is the site's to choose, and optional: your image here.
Put one in the site's `docs/` and name it in `mkdocs.yml`:

```yaml
extra:
  group:
    hero_image: assets/hero.webp     # the site's own file; an outside address is ignored
```

Every skin shows it in full color.  `banner` and `atlas` set the group's name
over it, on a backing of the band's own color that travels with the words, so
the type stays readable over any picture.  `paper` and `bench` set it as a lead
photograph above the title.  A wide picture (about 21:9) with nothing written in
it works best.  [`hero-images/`](hero-images/) has thirteen starters to copy,
eight in color and five in grayscale.
`HERO=hero-images/ocean.webp bin/preview banner walkthrough` tries one.

Every other page gets a short strip of the same picture under the navigation,
with the page's title on the page below it.  It's full width in `banner` and
`atlas`, and framed in the column in `paper` and `bench`.  A page can choose its
own picture or none in its front matter:

```yaml
---
hero_image: assets/microscope.webp   # this page's own strip
---
```

`hero_image: false` leaves the strip off that page.

**Pictures** are never in the kit.  A person on a People page is matched by
their `id`, or by their name as a slug ("Dr. Ada Lovelace" → `ada-lovelace`),
against `ID.jpg`, `.webp` or `.png` in the folder `PHOTOS` names; `bin/preview`
copies a match into the built copy only.  Without `PHOTOS`, nobody has one, and
every skin lays the page out without them.  Every skin crops a picture square.

## Trying them

```bash
bin/preview banner walkthrough                 # the platform's default brand
bin/preview banner walkthrough fernbank        # a second, invented brand
PHOTOS=~/portraits bin/preview paper walkthrough   # people get pictures from a folder of your own
bin/preview banner walkthrough path/to/roles.yml
```

Each builds into `/tmp/rg-preview/` and prints where.  The kit itself is never
written to.  Set `ZENSICAL` to a Zensical 0.1.7 if there isn't one on the path.

## Showing them on a host

```bash
bin/pack walkthrough /tmp/packed       # one example, built in every skin, each as a zip
```

It prints the command that places each under a host's guide, at
`/examples/zensical/SKIN/`.  The archives are the built site alone, with
relative links, so they sit in any folder.

## Brands

- `brands/default/` is the platform's own look: a gentle blue, serif titles
  over a plain sans.  A host wears it until its institution gives it a
  `DESIGN.md`.
- `brands/fernbank/` is an invented field station, built nothing like the
  default.  It is here to prove a skin never assumes one brand.
- **Your institution's:** put its `DESIGN.md` beside a new `roles.yml` and ask
  an agent to follow [`AGENTS.md`](AGENTS.md).  The brand lives in your
  deployment's own repository, never in this one.

`bin/build-theme` turns a `roles.yml` into `tokens.css` and checks contrast:
every text pair at 4.5:1 and every mark at 3:1, in both schemes.  It writes
nothing if one fails.

## Where it came from

`banner` and the examples began as a kit made for an invented university's
group sites; its brand files were left behind.  Pinned against Zensical 0.1.7.
No font is downloaded and nothing is fetched from another site.
