# The Publications Page

For colleagues, reviewers, and serious prospective students, the publications page is the proof of life: it shows the group produces.  Your site keeps the list itself, using the teachPress plugin, and once the first import is done, maintaining it takes minutes a semester.

## Where the list comes from

You almost certainly already have your publication list in a citation manager — Zotero, EndNote, Mendeley, or a Google Scholar profile.  Every one of them can export a **BibTeX file**: a plain text format for reference lists that the academic world has used for decades.

The workflow is: export the BibTeX file from wherever your references live, import it into teachPress, done.  In the dashboard's menu teachPress appears as **Publications**, and the import is under **Import/Export**.  The plugin formats everything into a list grouped by year, and it handles hundreds of entries without complaint.  The first import is the big one; after that, you only add what is new.

## Where the list appears

Your Publications page already carries the list.  Near the top of that page in the editor is a short line in square brackets, `[tplist]`.  That line *is* the list: wherever it sits, visitors see your papers, newest first and grouped by year, each with a BibTeX link and a link to the paper where you gave one.  Leave the line as it is and write around it.

Until the first import, the page says that no publications matched.  That is the list being empty, not the page being broken.

To show the list somewhere else as well, add a **Shortcode** block to that page and type `[tplist]` into it.  If you would like visitors to be able to narrow the list by year, type or author, type `[tpcloud show_user_filter="0"]` in place of `[tplist]`; it is the same list with three menus above it.  (Without the last part there is a fourth menu, which lists people with accounts on your site and is of no use to a visitor.)

One thing to know before you rely on those menus: **everything you import is public.**  A list can be set to show one author or one year, but a visitor can widen it again from the address bar.  Narrowing a list tidies a page; it does not hide a paper.  If something should not be seen, do not import it.

## Keeping it current

Two approaches, both fine:

- Add each paper as it is accepted, using the plugin's entry form — a two-minute job while the good news is fresh.
- Or do a bulk import once a semester from a fresh BibTeX export.

Pick whichever ritual you will actually keep, and put it on the calendar.  The publications page is the first place a savvy visitor checks for signs of life.

## Link to the papers

Every published paper has a **DOI** — a Digital Object Identifier, the permanent link that publishers assign so a paper can always be found even if a journal's website reorganizes.  Include it for each entry; teachPress displays it as a link.

Where your publishing agreement allows, also link a freely readable copy — many universities run a repository for exactly this, and your library can tell you what you are allowed to post.  A visitor who cannot get past a paywall is a reader lost for no reason.

## Why the list lives on your site

It is tempting to have the page pull automatically from a Google Scholar profile or someone's citation-manager account.  We recommend against it, and here is the lifecycle problem in one sentence: automatic feeds are tied to a person's account, and they break when that person graduates, leaves, or loses interest.

Your publication list should outlive every current member of your group — including, eventually, the software fashions of 2026.  The way to guarantee that is to keep the list on your own site, in a format as old and boring and reliable as BibTeX.  Boring is a feature.

## On your site

Your Publications page already exists as a draft, and the list is already on it.  What it needs is papers.

1. **Keep `[tplist]`.**  It is the one line in square brackets on this page that you do not delete, because it is the list.  Delete the two notes under it.
2. **Bring your papers in.**  In the dashboard, open **Publications**, then **Import/Export**.  If you exported a BibTeX file from your citation manager, leave **Select an import type** on **BibTeX**, choose the file or paste the entries into the box, and click **Import**.  If you would rather just list your DOIs, choose **crossref.org (DOI)**, paste them into the **DOI** box with a space between each one, and click **Import**: the details come from the publishers' records.  Either way, the next screen lists what arrived, under **Imported Publications**.
3. **Check them.**  Open **Publications**, then the first **Publications** under it: the screen is headed **All publications**.  Click a title to correct it, then click **Save**.  Publishers' records sometimes arrive with names in capitals.  (The **Your publications** screen is a personal bookmark list.  It stays empty until you add to it, and it is not what your page shows.)
4. **Link the free copy.**  In a paper's form, paste the address of a copy anyone can read into **URL/Files**, one address per line, and click **Save**.  Visitors find it under **Links**, beside the DOI.
5. **Preview, then Publish.**  The list on the page fills in as you import, newest first.

To take a paper off, tick its box on **All publications**, choose **Delete** under **Bulk actions**, click **OK**, and click **Delete** to confirm.  For a once-a-semester import, tick **Update existing publications** before you click **Import**, so the papers already on your list are refreshed from the new file.
