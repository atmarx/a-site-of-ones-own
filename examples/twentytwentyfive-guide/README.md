# Example: a guide on Twenty Twenty-Five

This is the design of the service's own guide: the first site on every host, the one a new owner is sent to.  It is pages of instructions, read on the way to doing something, so the design has one job: the page's name is the first thing seen, the ways in are the second, and the text is easy to read at length.

**Nothing here is code but one thing:** a few lines of Additional CSS for the topic cards, described below.  Every other line is a choice made in the Site Editor, using fonts, colours and blocks the theme ships.  The four `.html` files are the templates as the editor saves them, kept here so the site can be rebuilt.  A site owner cannot apply them alone: changing a template needs an Administrator, so on this platform it is something a group asks the hosting team for.

It was worked out on a throwaway WordPress 7.1.5 in a container with the guide's 23 pages loaded, and looked at in one browser at a desktop and a phone width.

## Styles (Appearance, Editor, Styles)

1. **Typography:** choose the pairing **Literata & Fira Sans**.  Titles are in a serif, the text is in a sans.
2. **Typography, Text:** size 1.125 rem, appearance **Regular**, line height **1.6**.  The pairing sets the text light; at length that is hard to read.
3. **Typography, Headings:** appearance **Medium**.
4. **Colors, Palette:** one swatch changed.  **Accent 3** becomes **the site's colour**, and the links are set to it.  The colour is the institution's to give; with none given it is a gentle blue, `#3d6a96`.  The rest of the palette is the theme's own.
5. **Blocks, Site Title:** font **Literata**, appearance **Bold**, size 1.375 rem.
6. **Blocks, Heading:** margin above, 2.25 rem, so a section starts with air over it.  **Blocks, List Item:** margin above and below, 0.5 em.

## Templates

| Template in the editor | File | What it is |
|---|---|---|
| Header (a template part) | `header.html` | The theme's ordinary header in its section style **Style 4** (which is Accent 3, so the site's colour) with the text set to **Base**, white.  A **Site Logo** block, 76 pixels wide, sits before the site's name: it shows the logo the site has been given and draws nothing on a site with none.  **The menu is written here, as short labels in small capitals** (Navigation: size Small, letter case Uppercase, letter spacing 0.08 em, appearance Semi Bold, block spacing 30 pixels), because a row of page titles reads as a sentence.  Two of its items are folds, each holding a **Page List** set to one section's parent, so a page added to a section joins the menu by itself. |
| Pages | `page.html` | The header's band carries on down and holds three things: the **Breadcrumbs** block, the page's title in the serif, and the **Time to Read** block.  Links in the band are set to Base so the trail can be read.  Then the text on paper, in the theme's reading width. |
| Front Page | `front-page.html` | A **Cover** with no picture: a gradient from the site's colour down to the same colour at half its light, at least 46% of the screen tall.  On it, the title at up to 5 rem, the site's tagline in italic, and a **Search** block whose button is white, as the words on the cover are, so it shows on any colour the words do. |
| Footer (a template part) | `footer.html` | The section style **Style 1**, a warm off-white, in three **Columns**: the site's name, tagline, a Search block and any links the site gives; then, for each of the two sections, a **Navigation** block set vertical holding a Page List, which is a list of the section's pages with no bullets.  It is the map of the site.  The theme's own footer ships with eight links to pages a site does not have. |

**What of WordPress this shows, all of it as it comes:** a type pairing and a palette from the theme; section styles; a Cover with a gradient; fluid type that shrinks with the screen; the Navigation block with folds and its own phone menu; Page Lists that keep themselves up to date; Breadcrumbs; Time to Read; Search; Columns that stack on a phone; a Grid that needs no breakpoints.

**A template names a page by its number,** as it does when a person picks a parent in the editor, and the number differs from site to site.  `apply.php` looks up the two sections (`site-pages`, `how-it-works`) and writes their numbers in.  A site without one of them gets no fold and no list for it.  The menu's four plain links are the guide's own addresses.

**One colour carries the whole design,** and it is not this example's to choose.  The header, the band, the cover, the links, the rule above each card and the footer's button all take it from the one swatch.  Give it to `apply.php` as a further argument written `"colour=#1f4e79"` (`color=` is read the same).  White words sit on it and it is the links' colour on a white page, so a colour that measures under 4.5 to 1 against white is refused with a sentence, before anything is written.

## Topic cards (Styles, Additional CSS)

A page that would otherwise be a wall of cards can show only their titles.  In the source this is `> [!TOPICS]` in place of `> [!CARDS]`; the converter makes each card a **Details** block, with the title as what shows and the words inside, and puts the class `is-topics` on the grid around them (Advanced, Additional CSS class(es), as a person would type it).

- **A tap or a key** opens a topic as any Details block opens.  This part needs no CSS at all.
- **A mouse opens it by pointing.**  The words drop below the card, over whatever follows, so nothing on the page moves while the pointer crosses the grid.  This is the CSS, in `apply.php`, and it only applies where the device has a fine pointer.
- **The title shows a plus,** which turns to a cross when the topic is open, and keyboard focus gets a ring in the site's colour.
- **A browser without `::details-content`** (anything older than about 2025) ignores the pointing and keeps the click.

The words are in the page, open or closed, so search and screen readers find all of them.

## The ways in, as cards (drawn; the converter does not write them yet)

A guide's front page opens with a short list of "if you are here for this, go there".  In the stock design it is a bulleted list, and it is the most useful thing on the page.  Here each item is a card: a Group in **Style 1** with a 3-pixel rule in the site's colour above it, holding the item's opening words as a heading (1.25 rem) and the rest as a paragraph.  The cards sit in a Grid with a least column width of 16 rem, set to wide: four across on a desktop, one on a phone, with no setting for either.

A person makes that in the editor in a minute.  The guide's pages are written as Markdown and converted, so the converter has to be told which list is the ways in.  Until it is, the list is a list.

## Applying it by command

    wp eval-file apply.php /path/to/this/folder

- It writes the styles and the four templates in the places the editor saves them.  It adds no code to the site, and a person can change any of it in the editor afterwards.
- It reads every file before it writes anything, and stops with nothing changed on a site that runs another theme.
- Running it again puts the design back as it is here; the editor keeps the earlier versions of each template.
- **The footer's links are yours to give,** each as a further argument written `"Words=https://address"`.  The folder holds no address of anyone's.  Give them every time: a run without them takes the line away, and a run without the colour puts the gentle blue back.
- **The logo is the site's own.**  The header has a place for one and this folder holds none.  Set it as any site's logo is set (Settings, General, or the Site Logo block); `apply.php` neither sets nor clears it.  A mark drawn to be read small does better here than a detailed crest.
- **The menu is part of the header here, so it is written too.**  It does not touch a page's words, the logo or any setting.

## What is not here

- **The section's other pages beside the text.**  A page shows its trail and the footer maps the site, but nothing beside the text lists the pages next to it.
- **A header that stays at the top while the page scrolls.**  The setting exists, and inside a template part it does nothing.
- **What only a page's own blocks can show:** an Accordion, Tabs, a Details fold, a pull quote, a table with stripes.  The theme and this WordPress have all of them.  They belong in the pages, and the pages are written as Markdown; see the cards, next.
- **A place drawn for video.**  Short clips are coming under each heading of the editor's page.  They will sit in the reading width like any block; nothing has been drawn around them.
- **A second browser.**  It has been seen in one, on WordPress 7.1 and on 7.2 with Twenty Twenty-Five 1.6, where it draws the same.
