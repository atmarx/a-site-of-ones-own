# Examples: one site per theme, showing how to use it

A deployment shows its faculty one example site per catalog theme, at `…/examples/wordpress/{theme}/` under the guide.

Each example mixes two things.  **What belongs on each page** is the same in every theme.  **How to use this theme well** is the theme's own.  Neither is a research group.  Each page has the shape of a group's page, and where a real page would hold a person, a project or a paper, it holds a stand-in nobody could take for real, at the length a real one runs: "Graduate student", a drawn outline, a paper titled "A shorter title".  That way a theme shows what it does with twelve faces or a long author list, and nobody is asked to admire an invented professor.

xram, 2026-12-15: *"we're pulling our 'fake research group' info and replacing it with "how to use the theme effectively" -- a mix of using the theme and the content."*

## What's here

| | |
|---|---|
| `pages/` | The eight pages, the same in every theme.  Each has one `{{ theme }}` line where that theme's closed *Laying it out* goes, and ends with a closed *Keeping it true*. |
| `themes/{slug}/` | One folder per theme: `theme.md` is the page **Using {Theme} well**, and one file per page holds what goes under that page's *Laying it out*.  See [themes/README.md](themes/README.md). |
| `news/entries/` | Six short WordPress tips, posted as news, the same in every theme: the theme's list of posts and a single post are both seen, and nobody visits seven themes to collect them.  For `import-posts`. |
| `people.json` | Twelve stand-in people and four alumni, for Labmates: the shape of its `bin/seed-lab.json`, plus `photo`. |
| `load-people.php` | `wp eval-file load-people.php people.json PICTURES` loads the stand-ins into Labmates, each with its own copy of `PICTURES/portrait.png`.  Marks all it makes; replaces them on a second run; refuses a site holding anyone it didn't make. |
| `papers.bib` | Thirteen stand-in papers over four years, for teachPress's BibTeX import.  The same entries as the Zensical walkthrough. |
| `load-papers.php` | `wp eval-file load-papers.php papers.bib --user=LOGIN` puts the papers into teachPress through its own BibTeX import.  Safe to run twice: each paper is matched by its key. |
| `assemble` | `assemble THEME OUT` puts one theme's example together.  `md2blocks` takes `OUT/pages` as it is. |

## The pages

| Page | Its stand-ins |
|---|---|
| Home | The opening sentence set large, a drawing, three cards to the main pages |
| Research | Three lines of work: one at full length with a figure and a funding line, one with a long heading, one short |
| People | The roster: a long name, a four-line blurb, one with no photo, four alumni |
| Principal Investigator | A biography in four paragraphs, each saying what it is for, a portrait and a CV button |
| Publications | The papers block, grouped by year: a ten-name author list, a preprint, a chapter, a dataset, one with no link |
| Equipment and Facilities | One instrument with a drawing, one shared facility |
| Join Us | The answer first, then one part for each kind of applicant |
| Contact | The form, and where to find the group |
| Using {Theme} well | The theme's own page, last |

## Pictures

The pages name four pictures.  They come from the host's own folder, not this repository:

- `pictures/home.png`: *Drawing of a group of people around a bench, standing in for a photograph of your own group at work*
- `pictures/research-figure.png`: *Drawing of a hand-drawn chart with one line rising, standing in for a figure from your own work*
- `pictures/portrait.png`: *Drawing of a head-and-shoulders outline, standing in for a portrait*
- `pictures/instrument.png`: *Drawing of a boxy instrument on a bench, standing in for a photograph of yours*

The People page's outline is the same drawing as the portrait.

A theme's **drawn design** (`design/examples/THEME/`) names its own: `bench.webp`, `field.webp` and `scope.webp` for the hero and the cards, and `meeting.webp` for the People card.  They are photographs, not drawings, and they also come from the host's folder.  A drawing's picture that is missing stops the build before anything is made.

## The drawn designs

Where `design/examples/THEME/` holds a drawing, `build` lays it after the pages and posts are loaded:

- `design.py` reads the drawing, pours each page's folded teaching into it from the assembled pages, and puts the site's address and each picture's own number where the drawing has marks.  It needs no WordPress and is tested without one.
- `lay-design.php` runs on the example site as its own account and saves the result: the site's styles, the templates and parts, a five-page menu, Home, and for a theme that keeps its settings in the Customizer, those.

**The layout is the drawing's; the words are the pages'.**  Change a fold's words in `pages/` or `themes/THEME/`, and every drawing shows them at the next build.  The few short lines a drawing holds itself (the hero's sentence, the three cards) are copies; a test fails if the hero's sentence stops matching `pages/index.md`.

## Who does what

The words are Piper's.  The theme facts and the look in each theme are Zoe's.  The build that loads an assembled example into a throwaway site, and placing it with `site-examples`, is Hogarth's.
