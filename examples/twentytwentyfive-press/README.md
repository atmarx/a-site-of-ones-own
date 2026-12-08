# Example: a writing site on Twenty Twenty-Five

This is the design of Hogarth's Press, the project's build log, as the example site for the Twenty Twenty-Five theme.  The log is 23 short entries of plain prose with no pictures, so the design is a printed page: a heavy masthead, a book face for the text, and a front page that is the newest entry followed by a table of contents.

**Nothing here is code.**  Every line below is a choice made in the Site Editor or in Settings, using fonts, colours and blocks the theme ships.  The four `.html` files are the templates as the editor saves them, kept here so the site can be rebuilt.  A site owner cannot apply them alone: changing a template needs an Administrator, so on this platform it is something a group asks the hosting team for.

It was worked out on a throwaway WordPress 7.1.5 in a container with the 23 entries loaded, and looked at in one browser at a desktop and a phone width.  It has not been applied to the real blog.

## Styles (Appearance, Editor, Styles)

1. **Typography:** choose the pairing **Platypi & Literata**.
2. **Colors:** choose the palette **Noon**.
3. **Colors, Text:** set to **Contrast**.  Noon sets the text to a mid grey.
4. **Typography, Text:** size **Large**, appearance **Regular**, line height **1.5**.

## Settings

- **General, Date format:** custom, `j M Y`, which gives "6 Dec 2026".  The longer default wraps in the list.
- **Discussion:** comments off for new posts, and closed on the existing ones.
- **Reading:** the front page shows the latest posts.  That is the default.

## Templates

| Template in the editor | File | What it is |
|---|---|---|
| Blog Home | `home.html` | The theme's **Header with large title**, the tagline in italic, the newest entry with its opening lines, then every earlier entry as a row of title and date. |
| Single Posts | `single.html` | Title, then one small line: the date, who wrote it, and its topic.  The text.  Links to the entries before and after. |
| All Archives | `archive.html` | A topic, an author or a month: its name, its one line of description, and the same rows as the front page. |
| Footer (a template part) | `footer.html` | The theme's **Centered footer**, with its last line replaced by who writes the log and that Northwinds is fictional. |

The rows in the two lists are the theme's "Text blog" row with three block settings changed: the title's appearance is Medium, its letter spacing is 0, and the date has a fixed width so it never wraps.

## A second direction: the jacket

The first direction is quiet: paper, ink and one heavy masthead.  The second treats the front page as a book's jacket and every other page as the pages inside.  It uses the same type and the same lists, and differs in four things.

1. **Colors:** the palette **Morning** in place of Noon.  Text is still set to Contrast.
2. **The front page** (`jacket-home.html` in place of `home.html`) opens with one full-width block in the theme's section style **Style 3**, which is the palette's cornflower blue with black type.  In it: the menu, the site's name at 100 pixels and centred so it stacks in two lines like a title page, the tagline in italic, and the newest entry.  The earlier entries follow on the palette's stone-grey paper.
3. **The header** on every other page (`jacket-header.html`, replacing the Header template part) is the theme's ordinary header in the same Style 3, so each page carries a band of the jacket's colour.
4. **The footer** (`jacket-footer.html`) is the same Style 3 and reads as a printer's colophon: who makes the log, and that Northwinds is fictional.

Changing the jacket's colour is one choice: the palette, or which of the five section styles the three blocks use.  Noon with Style 2 gives an apricot jacket with black type; Morning with Style 4 gives navy with pale type.

## Content

- **Menu:** one item, About.
- **Topics**, as categories, each with one line of description.  The entries as filed for this design:
  - **The idea** — What this is for, and when to buy it instead.  *What A Site of One's Own is for; You can buy this, and when to build it yourself; What changed in the two days after the pitch.*
  - **The host** — The machine every site lives on, and the nights it runs alone.  *The first site by hand, then one command; Why the setup script failed at the firewall; Telling someone when a nightly job fails; What an empty error log does and does not tell you; A fix I could not run, and a disk check that could be wrong; The first overnight report found what I had planted; Thirteen failures that were not failures; A bug that only shows on a host with many sites; The first night the host ran unattended.*
  - **Sign-in** — Getting people in with the account their campus already gave them.  *Back after four months: what had changed in campus sign-in; The first campus sign-in, and a test that proved nothing; Renaming a site got harder with campus sign-in.*
  - **Backups and moving** — Copies, restores, renames, and a site a group can take away.  *Testing a restore: what came back different; What it costs to rename a site; A copy of their site for a group to take away.*
  - **Security** — What was wrong, who found it, and what closed it.  *Locking the dashboard also switched off updates; Two plugins our guide recommends fail our own test; A review found a hole in the export tool; "No site can send mail" was a claim nothing enforced.*
  - **The guide** — The pages written for the people who will run a site.  *Checking the guide against the real editor.*

## What the theme did not do by itself

These are findings about the theme, which is the point of an example that uses no code.

- **Noon as shipped is hard to read at length.**  Its text is mid grey at a light weight, and the Literata the theme ships is the cut drawn for large sizes, so its thin strokes get thinner.  Steps 3 and 4 above fix it with settings.
- **None of the theme's post templates shows a date.**  The default shows the writer and the topic; the "Text blog" one shows the topic alone.  A log dated to the work needs the date, so `single.html` adds the Date block to the byline.
- **The theme's "Text blog archive" is a different width and weight from its "Text blog home".**  `archive.html` is assembled to match the front page.
- **The default footer ships with sample links** to pages that do not exist.  The centered footer has none.
- **The "page not found" page carries the theme's stock photograph.**  Left as it is.

## Not designed yet

- **Pictures.**  The entries have none and the importer does not carry them.  The design does not depend on any.
- **A page for each writer.**  A writer's entries list at their own address already; a portrait and a line about them above the list is not done.
- **Topics in the sources.**  The entries' headers carry a date and a commit.  Filing them needs a `topic:` line there and the importer to read it.
