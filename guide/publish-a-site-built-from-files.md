# Publish a Site Built from Files

This page is for a group whose site is built from files: pages written as plain text and turned into a website by a site generator such as Zensical, MkDocs, Hugo or Jekyll.  If you write your pages in the browser, in WordPress, the rest of this guide is yours instead.

You build the site wherever you like: your own computer, a lab server, or a pipeline that runs when you push to a repository.  You leave the finished site as one zip file at a web address.  The host fetches it from there.  Nobody signs in to the host and nothing is copied to it; the host asks, and your server answers.

## Once, at the start

1. **Build the site.**  Your generator writes the finished site into a folder.  Zensical and MkDocs call it `site`, Hugo calls it `public`, Jekyll calls it `_site`.  It has `index.html` in it: that is your front page.
2. **Zip that folder.**  On a Mac, right-click it and choose **Compress**.  On Windows, right-click it and choose **Compress to ZIP file**.  From a terminal: `zip -r site.zip site`.  Zip the folder or its contents; the host accepts either.
3. **Put the zip at an address that starts with `https://`.**  Anywhere the public internet can reach will do: a web server your department runs, a release on a public repository, a pipeline's published files.
4. **Give the address to the hosting team**: [how to reach support].  They name it for your site, and the host fetches it once straight away.

Choose an address that will not change.  The host asks the same address every time.

## Every time after that

Build the site again, zip it again, and put the new zip at the same address, in place of the old one.  The host asks four times an hour, so your new version is live within a quarter of an hour.  When the zip has not changed, the host leaves your site alone.

## What the host will not take

The host reads the whole zip before it writes anything.  If one thing in it is refused, nothing is published and your site stays exactly as it was.  These are the refusals a group meets most often, and what to do about each:

- **"The archive has no index.html at its top."**  You zipped the wrong folder, or the folder above the one your generator builds.  Zip `site`, `public` or `_site` itself.
- **"What came back is not a zip archive."**  The address gave a web page, such as a sign-in page or a "not found" page, instead of the file.  Open the address in a private browser window: it should download the zip, with no sign-in.
- **"Only an https address."**  The address starts with `http://`.  Use the `https://` version.
- **"The host could not fetch from that address."**  The host fetches only by name, over https, from servers on the public internet.  Most often the zip is on a server only the campus network can reach, or the address has a typing slip in it.  Open the address in a private browser window from outside campus; if it does not download there, the host cannot reach it either.  The hosting team can see which it was.
- **"The archive has a PHP file in it."**  A site built from files runs no code here.  Leave PHP files out of the build.
- **"The archive contains a link."**  Some generators and some zip tools keep shortcuts (symbolic links) as shortcuts.  A published site is ordinary files and folders only.  Zip it again without them.
- **"Unpacked, the archive is larger than 1024 MB."**  The zip itself may be at most 200 MB, and 1 GB once unpacked.  A research group's site is nearly always far smaller; something large, such as data or video, has found its way into the build.  Large files belong in a data repository, with a link from your site.

A few things are left out quietly rather than refused.  Files and folders whose names begin with a dot, such as `.git` or `.DS_Store`, are never published.  The `__MACOSX` folder a Mac adds to every zip is ignored.

**When a new version does not appear** within a quarter of an hour, the host has kept a sentence saying why.  Ask the hosting team for it: [how to reach support].  It is almost always one of the above, and the fix is in what your build leaves at the address.

## Going back

The host keeps the version before the current one, but not where visitors can see it.  To go back, put the older zip at the address again.  If you build from a repository, that means building from the older commit.  There is no undo button; your own copies of the build are the history.

## If the address needs a token

An address anyone can download from is best, because a zip of your public site holds nothing secret.  If your server will only hand the zip over with a token in the address, the hosting team will keep it in a file only the host can read, and never show it on screen.  Send it to them privately, not in a shared ticket, and change the token if it is ever seen by anyone else.
