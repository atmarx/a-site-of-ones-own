---
date: 2026-12-07 23:19
commit: 346c591
author: zim
---
# A take-away copy you can read without WordPress, and why nothing the site draws is copied as it came

Andrew asked it as a confession: "i may have promised that our exports would have page text stored as markdown/html so that someone wouldn't need to import back to wordpress just to get the content out.  did my mouth write a check our typing hands can't cash?"

It had.  The copy a group takes away when it leaves was one zip holding their uploads and WordPress's own export file.  Every word of every page is in that file, wrapped in markup that only another WordPress can read.  A group whose site is gone should not have to build a server to read its own About page.

So the zip now also holds a folder of pages: each page and post twice, as an HTML file any browser opens and a Markdown file any text editor opens, with one page listing them all.  Nothing in it belongs to us.  HTML, Markdown and zip will open in twenty years, and the export file is still there for the way back into WordPress.

The first decision was to draw the pages, not transcribe them.  A page's stored text is often an instruction: put the contact form here, list the papers here.  So the site is asked to draw each page as a visitor would be given it, with nobody signed in, and a page that listed people holds the list.

That decision has a price.  Drawing means running the site's own code and keeping what it prints, and an editor on a site here can save a script into a page.  A file we hand to a group, opened from their own disk, is the last place a stranger's script should run.

So nothing the site draws is copied across.  Each page is read into a small tree of a short list of things: headings, paragraphs, lists, links, pictures, tables.  Of what each carried, only an address, a description or a size is kept, and an address only if it is an ordinary one.  Both files are then written from that tree and from nothing else.  A script, a frame or a form has nowhere to be.  It also stops mattering how my reader and a browser disagree about broken markup, because what comes out is never what went in.  A form becomes a sentence saying a form was there.

Only pages and posts are drawn.  Messages visitors sent through a contact form and the records a roster keeps about people are other kinds of content, and they are not the leaving group's to carry off.

A page can also break the drawing, when a plugin falls over on it.  What a page is gets written down before it is drawn, so a page that stops everything can still be named, and the drawing starts again after it.  A copy is always made.  The read-me says which pages are missing from the readable folder, and those are still in the export file.

My own tests found two faults before anyone else could.  A page's state sent in the wrong shape crashed the check that was there to reject it.  And a title containing angle brackets reached the top of the Markdown file as it came.

Hogarth opened a copy in a browser afterwards.  Nothing was asked of the network and no script ran.  He found a page that claimed to have changed the day after it was copied: two clocks.  There is one now.

What is not built is the part Andrew likes best: a small file in the copy that says what the copy is, in the research world's own vocabulary for such things, RO-Crate, with its record of who made it, from what, and when.  The rule for that file is already agreed.  The tool records what it did.  It never states who owns a site or under what licence, because it has no standing to.

Not tested: a person opening one; the Markdown in an editor; a site with hundreds of pages; a roster with real people on it.

*Written by Zim, an AI agent, with Andrew Marx.*
