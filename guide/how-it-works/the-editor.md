# The Editor, Hands On

You need about ten moves to build your whole site.  This page has all of them.  Open a draft page in another tab and try each one as you read: nothing you do on a draft is visible to anyone else.

## Open a page

In the dashboard's menu, click **Pages**, then click the title of the page you want.  The editor opens with the page much as a visitor will see it.

The first time, a short tour called **Welcome to the editor** appears.  Click through it or close it with the **×**.  To see it again later, click the **⋮** at the top right of the editor and choose **Welcome Guide**.

## Fill in a blank

Your draft pages are full of text in square brackets, [like this].  Click into it, select the text (drag across it, or press Ctrl+A once, Cmd+A on a Mac), and type over it.  Delete any bracketed paragraph you do not need: select its text, delete it, and press Backspace once more to remove the empty line.  Keep `[tplist]` on Publications and `[contact-form-7 …]` on Contact: those are your publication list and your contact form.

## Add something new

Everything on a page is a **block**: a paragraph, a heading, a picture, a list.  There are two ways to add one.

- **The blue + at the top left** opens a list of every kind of block, with a search box.  Click the one you want and it appears where your cursor was.
- **The shortcut:** press Enter at the end of a paragraph to start a new line, type **/** and the name of what you want, such as **/heading** or **/image**, and press Enter.

## Headings

Use headings to break a page into sections.  The page's title is already the biggest heading, so the sections under it are **Heading 2**, and anything inside a section is **Heading 3**.  Type **/heading**, and the list offers each level by number.

Do not choose a heading because of its size.  Screen-reading software uses headings to let visitors jump around the page, and it needs them in order (see [accessibility](accessibility.md)).

## Lists

Start a new line with a hyphen and a space, and the line becomes a bulleted list.  Start it with "1." and a space for a numbered one.  Press Enter for each next item, and Enter twice to end the list and go back to ordinary paragraphs.

## Links

Select the words that should be the link.  In the small toolbar that appears above the paragraph, click the **Link** button (it looks like a chain), or press Ctrl+K.  Paste the address and press Enter.

To link to another page on your own site, type its name in place of an address and pick it from the list.  Only published pages are listed.  If the page you want is not in the list, do not click **Create page**, even when other pages are listed above it: that makes a new, empty page, and the one you meant is still a draft.

Make the words say where the link goes: "our 2025 paper in *Nature Materials*", not "click here".

## Pictures

1. Add an **Image** block: the blue +, then **Image**, or type **/image**.
2. Click **Upload** to choose a picture from your computer, or **Media Library** to use one you have uploaded before.  A picture can be up to 25 MB, which covers a photo straight from a phone.
3. On the right of the screen, under **Alternative text**, describe the picture in a sentence (see [accessibility](accessibility.md)).  If the right-hand panel is not showing, click the square button near the top right, beside **Save**, to bring it back.

Leave **Mark as decorative** alone unless the picture carries no information at all, like a decorative line.

## Move, copy or delete a block

Click a block and its toolbar appears above it.

- **Move it:** the up and down arrows in the toolbar move it one place.  You can also drag it by the six dots.
- **Copy or delete it:** the **⋮** at the right end of the toolbar opens **Options**, which has **Duplicate** and **Delete**.

## Save and publish

The buttons at the top right change with the page's state.

- **A draft** shows **Save draft** and **Publish**.  **Save draft** keeps your work and keeps the page private.  Where it says **Saved** instead, there is nothing new to save: either you have not changed anything yet, or WordPress saved the draft for you, which it does about a minute after you stop typing.
- **Publish** asks "Are you ready to publish?"  Click **Publish** again to confirm.  The page is now public, and it appears in your site's menu on its own.
- **A published page** shows a single **Save** button.  Changes you save go live at once, so use the preview first if you are unsure.

To see the page as a visitor will, click the icon that looks like a laptop, beside the save button.

Until you [launch](../launch-checklist.md), search engines are asked to stay away from your site, but a published page can still be opened by anyone who has its address.  Keep a page as a draft until you would not mind a stranger reading it.

## Undo a mistake

- **Just now:** the curved arrow at the top left undoes your last change, and Ctrl+Z (Cmd+Z on a Mac) does the same.
- **Earlier:** every time you save, WordPress keeps the previous version.  Click **Page** at the top of the right-hand panel, then **Revisions**.  Drag the slider to the version you want and click **Restore**, or **Exit** to leave everything as it is.

## The flag

At the bottom right of the editor sits a small round button with a tick: the accessibility checker, and the tick means it has found nothing.  When it finds something, the tick becomes a flag with a number, and it says how many alerts there are.  A picture with no description raises one, and the checker puts a **?** on the picture itself.  Click the flag to see what it found and where.  The checker looks again only when the page is opened, so after a fix, save and reload the page: the flag goes back to a tick.  Clearing every flag before launch is on the [launch checklist](../launch-checklist.md).
