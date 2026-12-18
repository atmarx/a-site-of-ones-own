# Publish a Site Built from Files

This page is for a group whose site is built from files: pages written as plain text and turned into a website by a site generator such as Zensical, MkDocs, Hugo or Jekyll.  If you write your pages in the browser, in WordPress, the rest of this guide is yours instead.

You build the site on your own computer, zip the result, and drop the zip on your site's card.  That is the whole of it, and it needs nothing but a browser.  If a pipeline or a server of your own builds the site, the host can fetch each new version by itself instead; that way is further down this page.

## A look, if you use Zensical

If you have not started yet, Zensical is the generator we suggest, and we have four looks for it, called skins.  Each wears your institution's colors and type, and each name opens the same example site in that skin:

- **[Banner](/examples/zensical/banner/)**: a strong band across the top of the home page, with the group's name and who leads it.  The one to start from.  Its starter: [the banner starter].
- **[Paper](/examples/zensical/paper/)**: like a journal.  The name set large, one reading column, news in the margin.  For a group that writes.  Its starter: [the paper starter].
- **[Bench](/examples/zensical/bench/)**: like a facility's manual.  Key facts in a short list, the main tasks as plain panels, tables for instruments and rates.  For a core facility.  Its starter: [the bench starter].
- **[Atlas](/examples/zensical/atlas/)**: like a poster.  The name across the full width and big tiles for projects.  For a center or a collaborative.  Its starter: [the atlas starter].

A starter is the example you just looked at, as files of your own.  Clone it, and replace each line on its pages with what that line asks for: that is a basic site.  Its README says how to see it as you go.  Every skin reads the same pages, so changing skin later means swapping your `theme` folder for another starter's, and your pages stay as they are.  Any other generator works just as well; you bring your own look.

## Build it and zip it

1. **Build the site.**  Your generator writes the finished site into a folder.  Zensical and MkDocs call it `site`, Hugo calls it `public`, Jekyll calls it `_site`.  It has `index.html` in it: that is your front page.
2. **Zip that folder.**  On a Mac, right-click it and choose **Compress**.  On Windows, right-click it and choose **Compress to ZIP file**.  From a terminal: `zip -r site.zip site`.  Zip the folder or its contents; the host accepts either.

## Drop it on your site's card

1. **Sign in to [the dash]** with your university account.  Your site is there as a card that says **Built from files**.
2. **Drag the zip onto the box that says "Drop your site's zip here".**  Or press **Choose File** in the same box and pick it.  The card says the file's size back to you.  Nothing has been sent yet.
3. **Press "Publish it".**  The new version replaces everything on the site now, so the button is yours to press and a drop alone publishes nothing.

Within a minute or two the card says what became of it.  Either the new version is live, or the card gives one sentence saying why not, and your site is exactly as it was.

**Who can publish.**  The site's faculty member, and anyone they have invited as an approver.  They invite from the same card, under **Who has access**.

**How large.**  The box says the largest zip it takes.  A research group's site nearly always fits.  If yours does not, the hosting team can publish the zip for you: [how to reach support].  Or have the host fetch it, which takes a larger one.

## Every time after that

Build the site again, zip it again, and drop the new zip on the card.

## Or: have the host fetch it

This way suits a site that a pipeline builds when you push to a repository, or that a lab server builds on a schedule.  You leave the finished zip at a web address, and the host fetches it from there.  Nobody signs in to anything.

1. **Put the zip at an address that starts with `https://`.**  Anywhere the public internet can reach will do: a web server your department runs, a release on a public repository, a pipeline's published files.
2. **Give the address to the hosting team**: [how to reach support].  They name it for your site, and the host fetches it once straight away.

Choose an address that will not change.  The host asks the same address every time, four times an hour, so a new zip left there is live within a quarter of an hour.  When the zip has not changed, the host leaves your site alone.

A site is published one way or the other.  Once the host fetches yours, its card no longer takes a zip; it says where the site is fetched from, and when it last was.

**If the address needs a token.**  An address anyone can download from is best, because a zip of your public site holds nothing secret.  If your server will only hand the zip over with a token in the address, the hosting team will keep it in a file only the host can read, and never show it on screen.  Send it to them privately, not in a shared ticket, and change the token if it is ever seen by anyone else.

## What the host will not take

The host reads the whole zip before it writes anything.  If one thing in it is refused, nothing is published and your site stays exactly as it was.  These are the refusals a group meets most often, and what to do about each:

- **"The archive has no index.html at its top."**  You zipped the wrong folder, or the folder above the one your generator builds.  Zip `site`, `public` or `_site` itself.
- **"The archive has a PHP file in it."**  A site built from files runs no code here.  Leave PHP files out of the build.
- **"The archive contains a link."**  Some generators and some zip tools keep shortcuts (symbolic links) as shortcuts.  A published site is ordinary files and folders only.  Zip it again without them.
- **"Unpacked, the archive is larger than 1024 MB."**  Something large, such as data or video, has found its way into the build.  Large files belong in a data repository, with a link from your site.

Three more belong to a site the host fetches:

- **"What came back is not a zip archive."**  The address gave a web page, such as a sign-in page or a "not found" page, instead of the file.  Open the address in a private browser window: it should download the zip, with no sign-in.
- **"Only an https address."**  The address starts with `http://`.  Use the `https://` version.
- **"The host could not fetch from that address."**  The host fetches only by name, over https, from servers on the public internet.  Most often the zip is on a server only the campus network can reach, or the address has a typing slip in it.  Open the address in a private browser window from outside campus; if it does not download there, the host cannot reach it either.

A few things are left out quietly rather than refused.  Files and folders whose names begin with a dot, such as `.git` or `.DS_Store`, are never published.  The `__MACOSX` folder a Mac adds to every zip is ignored.

**When a new version does not appear,** look at your site's card.  It says what the host made of the last try, in one sentence.  It is almost always one of the above, and the fix is in the zip.  If the card says nothing, or you cannot tell what it means, ask the hosting team: [how to reach support].

## Going back

The host keeps the version before the current one, but not where visitors can see it.  To go back, publish the older zip again.  If you build from a repository, that means building from the older commit.  There is no undo button; your own copies of the build are the history.
