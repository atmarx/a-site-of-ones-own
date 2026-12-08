# The dash: a mock

A drawing of the dash, with invented data, for whoever turns it into the page.  Northwinds University does not exist, and neither does anyone or any site named here.

Open `index.html` in a browser, straight from the folder.  It asks the network for nothing.  The dark strip across the top is the mock's own: it picks who is looking, which theme, and light or dark.  It is not part of the page.

## Three people, one page

| Who | What they see | What they may do here |
|---|---|---|
| A researcher | Their own sites and the ones they were invited to, each one opened | Open a site's dashboard.  Invite someone to a site that is theirs, as proposer or approver, and remove them |
| A college's admin | Every site under the college, as an outline | Read.  Write the college's welcome, shown above the list |
| The web team | Every site, as an outline | Ask for a hold, and for the release of one they asked for |

It is one page with a narrower or wider cut.  The head, the dials, a site's sheet and the side column are the same pieces in all three.

**Someone can be two of these at once.**  A person named on a unit may also run a site, or have been invited to one, inside the unit or outside it.  Their page is still the unit's, and their own sites come first under "Your sites": the researcher's card, folded, with its door and their standing on it.  A site of theirs outside the unit is in that block and nowhere else: the unit's sentence, its dials, the map and the outline count only the unit, and the block says so.  If one of those outside sites needs someone, the sentence at the head says that apart ("Your own site needs someone too.").

**A refusal is said where it was asked.**  The table at the foot is the whole record, but on a researcher's page it sits under every card.  So the newest answer about access to a site, when it is a refusal, is also shown in that site's "Who has access", above the invite button, to its faculty member.  It goes when a later request about that site is carried out.

## Asking for a site

The words are Piper's, in `welcome-and-request.md`.  What is drawn from them:

- **Someone with no site** gets a page that is the welcome and the form and nothing else: no dials, no side column.  The head is still a sentence.  On a first visit it is the welcome's first line; after asking it says where the request stands ("The hosting team has a question for you.").
- **The two kinds are described where they are chosen.**  The welcome's comparison and the form's first question were the same thing said twice, so they are one: two panels side by side, files first, the same four questions on the same lines in both, and the whole panel chooses.  "Not sure yet" is a third, slimmer choice under them.
- **"Your requests"** is the reader's own, newest first.  Open ones come first on the page; answered ones sit folded beside the form.  A question from the hosting team shows a triangle, its words and its day.
- **Three open requests close the form**, and the page says so in the form's place.
- **The hosting team** gets the open requests as one folded line near the top ("3 requests for a new site are open, 1 not answered yet"), each with addresses, the note as the asker's own words, and the command that answers it.  Nothing is answered from the page.
- **Everywhere else** the form waits behind "Ask for another site" under the list, and the box in the side column that used to be pencil is a link to it.

**In pencil:** answering a question.  The host can ask one; the page cannot yet take the reply.

**What the page reads that an institution may want to set:** `D.words` with `within` ("two working days"), `suggest` ("Zensical") and `also` ("MkDocs, Hugo and Jekyll").  Without it, those are the words.

## What holds it together

Three things, none of which a theme changes.

- **The strip of dials.**  One mark per dial, in the same order everywhere: at the head with counts in words, on every unit with its worst reading and how many sites share it, on every site.  The columns keep one width down the whole outline, so a dial is found by running the eye down.
- **Four shapes.**  A ring is fine.  A triangle wants a look.  A filled square needs someone.  A short dash is no reading.  The colour agrees with the shape and is never the only signal, and each mark carries its words for a screen reader.
- **Pencil.**  A piece that is not on the page yet has a dashed edge, hatching, and a tag in words.  Its text stays at reading strength.  It is never a button or a link, so it takes no focus.

## What is drawn live, and what is in pencil

**Live:** the outline of units; per site, who runs it, last edited, space used against its limit, public or not, on hold or not; the dials and their counts; a site's backup line; the day a rebuild was last rehearsed; asking for a hold and for release; what was asked here and what the host did.  From the build order of 2026-12-08: a researcher's own sites, who has access (faculty member, approvers, proposers), the click through to a site's dashboard, the invitation form, and the college's welcome and its form.

**"By asking"** (the host can do it today; the page has no button): a copy to take away, a launch, a site's earlier names, its plugins and theme.

**"Not yet"**, each with what it waits on: notices from the hosting team; page views; back up, copy or check now; break glass; help from an assistant; the terms accepted and when; an Accessibility dial.

Two rules the drawing keeps.  A pencilled piece never sits in a site's row as if it were that site's state: the unbuilt dial is at the head and in no row.  And a pencilled piece shows no invented numbers: no empty chart, no zero.

## The map

For a college's admin and the web team, the same tree is drawn as a map above the outline, by hierloom.  A researcher's page has none: three sites are not a tree.

**hierloom is not in this repository.**  The mock loads `vendor/hierloom.js` if a copy has been put there (the folder is ignored by git) and says "The map is not installed" if not.  The outline is complete without it, and it is what a keyboard and a screen reader walk.

- **Where:** a full-width panel between the dials and the outline, which folds away.  A map needs width; the side column is too narrow for it.
- **Three strips, not one per dial.**  *Worst reading* (fine, no reading, look at, needs someone), ranked, so a unit rolls up to its worst.  *On which dial*, one chip per dial that is not fine on some site.  *In view* (public, not yet public, on hold).  The outline's columns say exactly which dial stands where; the map answers where in the tree the trouble is.  Six strips of three chips each would be twenty chips over a small picture.
- **A site's label is its address without the institution's ending** (`selwick.chem`), never its title.  The title is the site's own words; it is in the side panel as "Its own title", marked as from the site.
- **Size** is space used.  **On hold** is an alarm, so it survives every fold.
- **Choosing a site opens its row** in the outline and moves there.  That is the only script the map needs from the page: a few lines, at the foot of `dash.js`.
- **The page tells the map light or dark** with `theme=`.  Left alone it follows the reader's system, and would turn dark inside a light page.

## The data it wants

`data.js` is the desk's list as the host writes it today, with five additions.  Each is marked NEW in the file.

1. **`readings`** on every site: `fine`, `look`, `needs` or nothing, for each dial.  Today the list carries only notices, so a dial that was read and found fine looks the same as one nobody read.  The strip has to tell them apart.
2. **`used_mb` and `quota_mb`** as numbers, so the space can be drawn.
3. **`people[].standing`**: `faculty`, `approver` or `proposer`, from the host's own record.
4. **`welcome`** on a unit: plain text, who wrote it, the day.
5. **`viewer`**: the person's name and which of the three cuts this is.

`old`, `theme` and `plugins` are in the file for the day those pieces are built.  The page does not print them yet.

## The theme

The page reads its colours, faces and corners from CSS variables and from nowhere else.  They are all read in one block at the top of `dash.css`, each with a fallback, so a theme that leaves one out still gives a page.

- `DESIGN.md` is the theme the platform ships: **Neutral**.  It has no brand colour.  Its primary is a dark slate, so the only colour on a quiet page is none.
- `themes/northwinds.DESIGN.md` is an invented institution's theme, here to show the swap.
- `tools/design-to-css.py` writes a `DESIGN.md`'s tokens out as variables.  It is the mock's tool and checks nothing.

**The variables the page reads:**

| For | Variable, in the order tried |
|---|---|
| Paper, ink | `--color-light-surface`, `--color-surface`; `--color-light-on-surface`, `--color-on-surface` |
| The bar, buttons, links | `--color-light-primary`, `--color-primary`; words on it `--color-light-on-primary`, `--color-on-primary` |
| Needs someone; look at | `--color-light-error`, `--color-error`; `--color-light-warning`, `--color-warning` |
| Rules | `--color-light-outline-variant`, `--color-outline-variant` |
| Dark page | the same with `dark` in place of `light` |
| Faces | `--font-headline-md`, `--font-headline`; `--font-body-md`, `--font-body` |
| Sizes | `--text-headline-lg`, `--text-headline-md`, `--text-body-md`, `--text-body-sm`, `--text-label-md`, `--font-weight-label-md`, `--tracking-headline-lg` |
| Corners | `--rounded-sm`, `-md`, `-lg`, `-full`, then `--radius-*` |
| Spacing | `--spacing-xs` to `--spacing-xl` |

Secondary text, the page's ground, the pencil's edge and the hatching are mixed from the theme's ink and paper.  A theme does not set them.

hierloom reads the same names for paper, ink, primary, error, warning, rules, faces and corners.  The page also reads four it does not: `on-primary`, the sizes, the spacing and the label's weight.

**Checked against the format's own tool** (`@google/design.md`, run in a container, 2026-12-08):

- Both themes lint with no errors and no warnings.  The linter checks that error and warning read as text on the surface, light and dark.
- Its CSS export gives the names above (`--color-*`, `--font-*`, `--text-*`, `--radius-*`, `--spacing-*`).  It writes `--radius-*` and not `--rounded-*`; hierloom looks for `--rounded-*` first, so the page reads both.
- **Its CSS export refuses a grouped name**: with `colors.dark.primary` in the file it stops with `INVALID_TOKEN_NAME`.  Grouping is in the format, and it is how a theme carries a dark page.  So the host has to flatten groups itself, with hyphens.
- **Its CSS export puts a whole list of faces in one pair of quotes**, which makes the list one face that no machine has.  Our themes give a list in `fontFamily` so there is something to fall back to.  The host should write the list out as it stands, after checking what characters are in it.

## For whoever builds the page

- Everything is under `.rwh-dash`, so it can sit inside another page's frame.
- Nothing opens or closes by script, the map aside.  The outline, a site's sheet, the invitation and the welcome's form are all `<details>`.  `dash.js` exists only to draw three people's pages from one file.
- The dark page is asked for with `data-scheme="dark"`.  It does not follow the reader's system setting, because the page may sit inside a frame that is always light.
- Below about 56rem the columns give way to the same readings in words on each row.

## Not checked

- One browser, Chromium, at three widths.  No Firefox, no Safari.
- The map was seen drawn, themed and folded, and its "open" was seen to open a row by sending the event by hand.  Nobody has clicked through it, filtered it or used its list view on this page.
- No screen reader has read it, and nobody has walked it by keyboard.
- Secondary text's contrast is by arithmetic (about 6 to 1 on Neutral's paper), not measured on the page.
- Eighteen sites.  An institution has hundreds; the outline has not been tried at that size, and nothing here pages or searches.
- The forms do nothing.
- A theme with a light primary on a light page, or one whose primary is close to its error colour, would read badly.  Nothing here stops it.
