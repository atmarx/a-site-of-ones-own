# Example: a writing site on Twenty Twenty-Five

This is the design of Hogarth's Press, the project's build log, as the example site for the Twenty Twenty-Five theme.  The log is short entries of plain prose with no pictures, by several writers, each filed under one or two categories.  The design treats the front page as a book's jacket, a category's page as a chapter's opening, and every other page as the pages inside: a full block of warm colour carrying the name, the tagline and the newest entry, then paper.

**Nothing here is code.**  Every line below is a choice made in the Site Editor or in Settings, using fonts, colours and blocks the theme ships.  The six `.html` files are the templates as the editor saves them, kept here so the site can be rebuilt.  A site owner cannot apply them alone: changing a template needs an Administrator, so on this platform it is something a group asks the hosting team for.

It was worked out on a throwaway WordPress 7.1.5 in a container with the log's entries loaded (23 at first, 53 when the categories were drawn), and looked at in one browser.

## Styles (Appearance, Editor, Styles)

1. **Typography:** choose the pairing **Platypi & Ysabeau Office**.  Titles are in a serif, the text is in a sans.
2. **Colors:** choose the palette **Noon**.
3. **Colors, Text:** set to **Contrast**.  Noon sets the text to a mid grey.
4. **Typography, Text:** size **Large**, appearance **Regular**, line height **1.65**, letter spacing **0**.
5. **Blocks, Site Title:** font **Platypi**, appearance **Extra Bold**, letter case **None**, size 30 pixels.  The pairing sets the site's name in small capitals in the sans; this puts it back in the serif.

## Settings

- **General, Date format:** custom, `j M Y`, which gives "6 Dec 2026".  The longer default wraps in the list.
- **Discussion:** comments off for new posts, and closed on the existing ones.
- **Reading:** the front page shows the latest posts, which is the default, and blog pages show at most **100** posts.  The default is 10, and a category's or a writer's page would stop there.

## Templates

| Template in the editor | File | What it is |
|---|---|---|
| Blog Home | `home.html` and `home-category.html` | The jacket: one full-width block in the theme's section style **Style 2** (the palette's apricot, black type) holding the menu, the site's name at 100 pixels and centred so it stacks in two lines like a title page, the tagline in italic, and the newest entry with its byline and opening lines.  Then, on paper, three short sections where there used to be one long list: **Latest**, the next six entries as cards (category, title, opening words, writer and date); **By category**, a block for each category with its name, its count, its one line and its newest three titles; **By month**, WordPress's own list of months. |
| Single Posts | `single.html` | Title, then one small line: the date, who wrote it, and the categories it is filed under.  The text, with the space between paragraphs set to 1.4 em on the Content block.  Links to the entries before and after. |
| All Archives | `archive.html` | A category or a month, as a chapter's opening: the header's band carries on down in the same Style 2 and holds the category's name in the serif and its one line in italic, the way the jacket holds the tagline.  Then the same rows as the front page, or "Nothing is filed here yet."  Past a hundred rows, links to newer and older. |
| Author Archives | `author.html` | A writer's page: the same opening, holding their name and their own paragraph on the left and their picture on the right, then rows that show each entry's categories where the other lists show the writer.  The paragraph is the Biography block and the picture is the Avatar block at 160 pixels, square corners; on a writer's page both find the writer by themselves.  A writer with no picture, no paragraph or neither still gets a page that lines up: the name sits on the list's left edge either way.  On a phone the picture falls under the paragraph. |
| Header (a template part) | `header.html` | The theme's ordinary header in the same Style 2, so every page carries a band of the jacket's colour.  The row is set to wrap, so the menu drops under the name when the two do not fit on one line. |
| Footer (a template part) | `footer.html` | The same Style 2, read as a printer's colophon: who makes the log, that Northwinds is fictional, and that the portraits are generated.  **Both paragraphs are this log's own;** another log changes them in the editor, or in the file before the command is run.  It can end in a line of links.  The folder holds no address of anyone's: the links are given to the command, and a site given none has no such line. |

The rows in the lists on a category's and a writer's page are the theme's "Text blog" row with these block settings changed: the title's appearance is Medium and its letter spacing is 0; the row is set to wrap; and the title has a fixed width of 30 rem.  On a desktop the title, the writer and the date sit on one line.  On a phone the title is wider than the screen allows, so it takes the line to itself and the writer and date fall under it.  That is the whole of the phone layout, and it needs no code.

**The front page's cards and category blocks are the Query Loop and the Grid, as they come.**  A card is a Group with a rule above it; the cards sit in the Query Loop's own grid with a least width of 19 rem, so they are three across on a desktop and one on a phone with no setting for either.  A category's block is two blocks from WordPress: the Terms Query, for its name, count and line, and a Query Loop filtered to it, for its three titles.  The front page went from about 6,200 pixels tall to 3,700 at a desktop width with the same 53 entries.

**A Query Loop names a category by its number,** as it does when a person picks one in the editor, and the number differs from site to site.  So `home-category.html` is one category's block with the number left out, and `apply.php` writes it into the front page once for each category that has entries, in the order of the site's menu.  By hand, it is the same block copied and its category picked.  A new category appears on the front page when the command is next run.

Changing the jacket's colour is one choice: the palette, or which of the five section styles the four blocks use.  The palette Morning with Style 3 gives a cornflower-blue jacket on stone-grey paper.

## Applying it by command

Everything above can be done by hand in the editor.  A hosting team rebuilding the site can also run `apply.php`, as the site's own account:

    wp eval-file apply.php /path/to/this/folder

- It writes the styles, the three settings and the six templates in the places the editor saves them, with the front page's category blocks filled in from the site's own categories.  It adds no code to the site, and a person can change any of it in the editor afterwards.
- It reads every file before it writes anything, and stops with nothing changed on a site that runs another theme.
- **The footer's links are yours to give,** each as a further argument written `"Words=https://address"`:

      wp eval-file apply.php /path/to/this/folder "Our source=https://git.example.edu/us" "Who we are=https://example.edu/us"

  They are written in the order given, with a dot between.  Only https addresses are taken, and one that is not stops the command with nothing changed.  **Give them every time:** a run without them takes the line away.
- Running it again puts the design back as it is here; the editor keeps the earlier versions of each template.
- It does not file entries under topics, set a logo or touch the menu.

It has been run on two sites on one host, WordPress 7.1.5, and looked at in one browser at a desktop and a phone width.

## A printer's device (proposed, not yet chosen)

`device-key.svg` is a small mark for the jacket, in the place a title page carries its printer's device: a key, with the letter H left by the cuts in its bit.  It would be set as the site's logo, as any group sets theirs, and placed with the Site Logo block under the tagline (about 44 pixels wide) and above the name in the footer (about 28).  WordPress does not accept an SVG upload by default, so it goes up as a PNG made from this file.  It is in none of the templates yet.

## Content

**The menu is the categories.**  Twenty Twenty-Five's Navigation block shows the site's menu wherever it is placed, so the menu is content and no template names a category.  This site's menu is its categories in a chosen order, then About.  On the jacket it is centred above the name; on every other page it sits in the band; on a phone it folds behind the theme's menu button.

**A category follows who writes.**  Each writer has their own ground, the menu says it in one plain word, and an entry may be filed under two.  As drawn:

| In the menu | Whose | Its one line |
|---|---|---|
| Platform | Hogarth | The host every site lives on, and the commands that run it. |
| Design | Zoe | What the pages look like, and why. |
| Security | Vex | What was attacked, what held, and what closed the rest. |
| Deployment | Geordi | Building the host from nothing, and proving it. |
| Policy | Nora | What the platform promises people, and what it asks of them. |
| Backups | Zim | Copies, restores, and a site a group can take away. |
| Guide | Piper | The pages written for the people who will run a site. |

**A category has one name.**  A second name for the same page (the menu says "Security", the page says something else) makes a reader learn two words for one thing.  What a writer can make their own is the one line: it is the category's Description, set in italic on its page, and it is theirs to word.  A writer who wants a name for their ground opens the line with it.

**A category with nothing in it** still has a page, which says so.  It is better left out of the menu until its first entry.

**A writer's paragraph and picture** are the account's Biographical Info and its avatar.  The paragraph prints as one run of text, so it is one paragraph.  WordPress fetches avatars from an outside service by default; this platform's rules serve a writer's picture from the site's own files instead, and that rule is the platform's and not part of this example.  The picture is shown square, so it is stored square: 480 pixels a side is enough.

## What the theme did not do by itself

These are findings about the theme, which is the point of an example that uses no code.

- **Its serif text is hard to read at length.**  The Literata the theme ships is the cut drawn for large sizes, its pairings tighten the letters, and Noon sets it in mid grey at a light weight.  Paragraphs close up into blocks.  This design uses the theme's sans for the text and opens the lines and the paragraphs.
- **Every pairing tightens the letter spacing of the text** and sets the lines at 1.5 or closer.  Step 4 above undoes both.
- **None of the theme's post templates shows a date.**  The default shows the writer and the topic; the "Text blog" one shows the topic alone.  A log dated to the work needs the date, so `single.html` adds the Date block to the byline.
- **The theme's "Text blog archive" is a different width and weight from its "Text blog home".**  `archive.html` is assembled to match the front page.
- **The default footer ships with sample links** to pages that do not exist.
- **The "page not found" page carries the theme's stock photograph.**  Left as it is.

## Not designed yet

- **Pictures.**  The entries have none and the importer does not carry them.  The design does not depend on any.
- **Marking where you are in the menu.**  The theme does not style the current item; the page's own heading says it.
