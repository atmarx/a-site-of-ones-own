# The dash: a mock

A drawing of the dash, with invented data, for whoever turns it into the page.  Northwinds University does not exist, and neither does anyone or any site named here.

Open `index.html` in a browser, straight from the folder.  It asks the network for nothing.  The dark strip across the top is the mock's own: it picks who is looking, which theme, and light or dark.  It is not part of the page.

## Three people, one page

| Who | What they see | What they may do here |
|---|---|---|
| A researcher | Their own sites and the ones they were invited to, each one opened | Open a site's dashboard, or publish a new version of a site built from files.  Invite someone to a site that is theirs, as proposer or approver, and remove them |
| A college's admin | Every site under the college, as an outline | Read.  Write the college's welcome, shown above the list |
| The web team | Every site, as an outline | Ask for a hold, and for the release of one they asked for |

It is one page, in one column, with a narrower or wider cut.  The head, the dials and a site's sheet are the same pieces in all three.

## The page says the short thing

The operator's word, 2026-12-08, on the first drawing: *"holy moley - the desk looks INTENSE!  we want to keep it simple, so lots of text hidden behind (i) info tooltips, collapsed divs etc"*.  So the page is redrawn on one rule: **what a reader came for is on the page; what explains it is behind a button; what is not their first question is folded.**

- **The button.**  A small ringed *i* beside the thing it explains.  It is a `<details>`, so it opens with no script, by mouse, touch or keyboard.  The script only adds two courtesies: pressing anywhere else closes it, and Escape closes it and returns to the button.  On a narrow screen its words take the page's width under the line they belong to.
- **The head** is the sentence and one short line: how many sites, and how old the reading is.  Who the list is for, where the readings come from and the day a rebuild was last rehearsed are behind that line's button.
- **The dials are one line**: a mark, a name, and a count when a dial is not fine.  The four shapes are explained behind the line's button.  Each dial's full sentence is the mark's own words for a screen reader, and its hover title.
- **A site, opened, says only what is not fine**, or "Every dial fine."  Under that are two folded lines: all the readings with the site's facts, and who has access.  The fold with a refusal in it opens by itself.
- **A unit in the outline opens by itself only when something under it needs someone.**  The top of the tree is always open.  Choosing a site on the map opens its row and every unit above it.
- **The map is folded**, one press away, with one row of filters.  The first thing on the page is the sentence and the rows.
- **What was asked here** is one line that counts the refusals.  It opens by itself when the newest answer is a refusal said nowhere else on the page.
- **Pencil is at the foot.**  Every piece the page does not carry yet is one dashed chip there, in two rows: what the hosting team already does by asking, and what waits on something.  What each waits on is behind its button.  They used to sit beside the list and inside every site, where they were most of the words on the page.

**A site built from files has no door, so its card says what it is where the door would be:** "Built from files", and one line on what is there now.  Under the head, in the card's own width, is a dashed box to drop the site's zip on, with a file field in it for choosing one instead, the largest zip the page takes, and an *i* for how to make the zip and what the host refuses.  It is in sight and not folded: publishing is what this card is for, and a place to drop a file has to be seen to be dropped on.  Once a file is chosen the card says its size, and only then shows the one sentence a person needs before they press ("It replaces everything on the site now.") and the button.  A drop sends nothing.  A file that is not a zip, or is larger than the page takes, is turned away at once, in a sentence, and nothing stays chosen.  A refusal by the host is said on the card in the host's own sentence, above the box.  A site the host fetches is offered no form: its line names the server, and a fetch that published nothing is said in the same place.  Nobody is a proposer on such a site, so inviting someone there offers one level and says so.  The mock has one of each, both Ines Pallish's.

- **The line on what is there now is only as good as what the page is told.**  For a fetched site that is the host's record.  For one sent from the card, the page knows only what its reader sent, so it says "You last published on" and nothing about anyone else.

**Someone can be two of these at once.**  A person named on a unit may also run a site, or have been invited to one, inside the unit or outside it.  Their page is still the unit's, and their own sites come first under "Your sites": the researcher's card, folded, with its door and their standing on it.  A site of theirs outside the unit is in that block and nowhere else: the unit's sentence, its dials, the map and the outline count only the unit, and the block says so.  If one of those outside sites needs someone, the sentence at the head says that apart ("Your own site needs someone too.").

**A refusal is said where it was asked.**  The table at the foot is the whole record, but it is folded.  So the newest answer about access to a site, when it is a refusal, is shown in that site's "Who has access", above the invite button, to its faculty member, and that fold is open.  It goes when a later request about that site is carried out.

## Asking for a site

The words are Piper's, in `welcome-and-request.md`.  What is drawn from them:

- **Someone with no site** gets a page that is the welcome and the form and nothing else: no dials.  The head is still a sentence.  On a first visit it is the welcome's first line, then "You do not have a site yet.  To get one, ask below."; how long an answer takes is behind that line's button, and what the service is, is one folded line.  After asking, the sentence says where the request stands ("The hosting team has a question for you.").
- **The two kinds are chosen side by side**, files first, each with its opening paragraph, and the whole panel chooses.  "Not sure yet" is a third, slimmer choice under them.  The four questions asked of both ("What it asks of you" and the rest) are one table, row for row, folded under them as "Compare the two, side by side".  Every word is still Piper's; none was cut, only folded.
- **Each field's help is behind its button.**  One line stays in sight, because the form is filled in wrong without it: "Leave this empty only if that is you."  The box "That is me" beside the second person stays in sight too.  
- **"Your requests"** is the reader's own, newest first.  Open ones come first on the page; answered ones sit folded beside the form.  A question from the hosting team shows a triangle, its words and its day.
- **Three open requests close the form**, and the page says so in the form's place.
- **The hosting team** gets the open requests as one folded line near the top ("3 requests for a new site are open, 1 not answered yet"), each with addresses, the note as the asker's own words, and the command that answers it.  Nothing is answered from the page.
- **Everywhere else** the form is one folded line under the list: "Ask for another site".
- **A question is answered on the page**, in a box under the hosting team's words.

**What the page reads that an institution may want to set:** `D.words` with `within` ("two working days"), `suggest` ("Zensical") and `also` ("MkDocs, Hugo and Jekyll").  Without it, those are the words.

## What holds it together

Three things, none of which a theme changes.

- **The strip of dials.**  One mark per dial, in the same order everywhere: at the head with its name and a count, on every unit with its worst reading and how many sites share it, on every site.  The columns keep one width down the whole outline, so a dial is found by running the eye down.
- **Four shapes.**  A filled green circle is fine.  A triangle wants a look.  A filled square needs someone.  A short dash is no reading.  The colour agrees with the shape and is never the only signal, and each mark carries its words for a screen reader.
- **Pencil.**  A piece that is not on the page yet has a dashed edge and hatching, under a heading that says which kind it is.  It is never a control.  The one thing in it that takes focus is the button that says what it waits on.

## What is drawn live, and what is in pencil

**Live:** the outline of units; per site, who runs it, last edited, space used against its limit, public or not, on hold or not; the dials and their counts; a site's backup line; the day a rebuild was last rehearsed; asking for a hold and for release; what was asked here and what the host did.  From the build order of 2026-12-08: a researcher's own sites, who has access (faculty member, approvers, proposers), the click through to a site's dashboard, the invitation form, and the college's welcome and its form.

**"By asking"** (the host can do it today; the page has no button): a copy to take away, a launch, a site's earlier names, its plugins and theme.

**"Not yet"**, each with what it waits on: notices from the hosting team; page views, on a host whose list carries none (see below); back up, copy or check now; break glass; help from an assistant; the terms accepted and when; an Accessibility dial.

### Page views

Drawn, and waiting on the host for its figures.  The sites are counted already; nothing yet brings the counts back to this list.

- **On a site, one line:** thirty bars, a day each and oldest first, the total beside them in words, and a button for what the figures are.  It sits in a site's opened sheet, so on a researcher's card it is always in view and in the outline it shows when a row is opened.  It is not a column of the outline: a count is not a reading, and nothing is decided by it.
- **Each bar is against the site's own best day.**  The strip shows a shape and never a rank, so a small group's quiet month does not look like a failure beside a busy one.
- **A day nobody read the site keeps a stub of a bar.**  A day before the site was counted has none.  A site the host does not count has no line at all.
- **The line is a link to a page about that one site:** this page asked with `?views=` and the site's address.  It says the total in a sentence, then four figures, the thirty days large, the same figures as a table behind a fold, the most read pages, and where readers came from.
- **Only a site on the reader's own list is shown.**  Asked for any other, the page says it is not on the list and nothing else.

What it wants from the host, marked NEW in `data.js`:

- per counted site, `views: { until: "2026-12-08", days: [30 numbers or null] }`, in the list every reader is already handed;
- for the one site asked for, `detail: { site, visitors: [30], pages: [{ name, views }], from: [{ name, views }] }`, each list longest first and short: seven rows is plenty.

The mock invents its figures from each site's address, the same on every load.

Two rules the drawing keeps.  A pencilled piece never sits in a site's row as if it were that site's state: the unbuilt dial is at the foot and in no row.  And a pencilled piece shows no invented numbers: no empty chart, no zero.

## The map

For a college's admin and the web team, the same tree is drawn as a map above the outline, by hierloom, behind one folded line.  A researcher's page has none: three sites are not a tree.

**hierloom is not in this repository.**  The mock loads `vendor/hierloom.js` if a copy has been put there (the folder is ignored by git) and says "The map is not installed" if not.  The outline is complete without it, and it is what a keyboard and a screen reader walk.

- **Where:** a full-width panel between the dials and the outline, folded until asked for.  It is handed the tree the first time it is opened, because a folded widget has no size to draw in.
- **Two strips.**  *Worst reading* (fine, no reading, look at, needs someone), ranked, so a unit rolls up to its worst.  *In view* (public, not yet public, on hold).  The outline's columns say exactly which dial stands where; the map answers where in the tree the trouble is.  A strip per dial was tried and was three rows of chips over a small picture.
- **A site's label is its address without the institution's ending** (`selwick.chem`), never its title.  The title is the site's own words; it is in the side panel as "Its own title", marked as from the site.
- **Size** is space used.  **On hold** is an alarm, so it survives every fold.
- **Choosing a site opens its row** in the outline, and the units above it, and moves there.  That is the only script the map needs from the page: a few lines, at the foot of `dash.js`.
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
- Nothing needs script to open or close, the map aside.  The outline, a site's folds, every information button, the invitation and the welcome's form are all `<details>`.  The script closes an information button when something else is pressed, and that is a courtesy.
- **An information button is never put inside a `<p>`.**  A browser closes the paragraph in front of it and the layout breaks; the line it sits on is a `<div>`.
- The dark page is asked for with `data-scheme="dark"`.  It does not follow the reader's system setting, because the page may sit inside a frame that is always light.
- Below about 56rem the columns give way to the same readings in words on each row.

## Not checked

- One browser, Chromium, at two widths.  No Firefox, no Safari.
- The redraw of 2026-12-08 was seen with five invented readers, light at both widths and dark at one.  The information buttons were pressed by a browser under test; nobody has used one on a phone in the hand, where the words open under the line and may sit below the fold of the screen.
- The map was seen drawn, themed and folded, and its "open" was seen to open a row by sending the event by hand.  Nobody has clicked through it, filtered it or used its list view on this page.
- No screen reader has read it, and nobody has walked it by keyboard.
- Secondary text's contrast is by arithmetic (about 6 to 1 on Neutral's paper), not measured on the page.
- Eighteen sites.  An institution has hundreds; the outline has not been tried at that size, and nothing here pages or searches.
- The forms do nothing.
- A theme with a light primary on a light page, or one whose primary is close to its error colour, would read badly.  Nothing here stops it.
