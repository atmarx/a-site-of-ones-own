# For an agent: write one guide page from the site's and the release's

Your human runs a research web hosting service.  Its guide is a set of pages that came with a release.  Someone at their institution edited one of those pages on the site, and a later release changed the same page.  The loader kept the site's page and called it **both**.  Your job is to write the one page that has both: the institution's own words where they made the page theirs, and the release's improvements everywhere else.

You write one file and one note.  **You do not load anything.**  You do not run `--merged`, `--take`, `--keep` or `--overwrite`, and you do not change the site in any other way.  Your human reads what you wrote and loads it themselves.  If you cannot tell whose words should stand in a passage, you do not choose: you keep the site's words there and put the question in your note.

## What you are given

Your human ran this, which changes nothing on the site:

```bash
sudo -u GUIDE-ACCOUNT /opt/research-web-hosting/bin/import-pages BUILD --path SITE --versions /PAGE --into FOLDER
```

It wrote a folder for the page with up to three files.  Each is WordPress block markup: HTML with comments such as `<!-- wp:paragraph -->` around each block.

| File | What it is | In your merge |
|---|---|---|
| `taken.html` | The release's page as this site last took it, or as your human last told the loader to count as seen. | The starting point both sides changed.  You use it to tell whose change is whose. |
| `site.html` | The site's page now, with the institution's edits. | What you start from.  Its words are the institution's and stand unless a rule below says otherwise. |
| `build.html` | The new release's page. | Where the improvements are. |

If `site.html` or `build.html` is missing, stop and say so: something went wrong before you.  A missing `taken.html` is expected sometimes, and has a section below.

Ask your human for the output of the same command with `--dry-run --diff` in place of `--versions ... --into ...`.  It lists what the release changed between `taken.html` and `build.html`, in words: a line starting `-` is the release's wording as it was, and the `+` after it is the wording now.  A `-` line marked `[not on the site's page]` is one the site's page no longer says: the institution edited there.  Where such a line has a `+` after it, both sides changed the same words, and that is where the two meet.  The diff and `taken.html` are made from the same kept copy, so they agree; if they seem not to, trust the files and say so in your note.

## How to merge

Compare **words, not markup**.  The site's editor rewrites a block's markup when someone saves the page (it adds classes, moves line breaks, wraps list items in blocks of their own) without anyone changing a word.  A block whose words are the same in `taken.html` and `site.html` was not edited by the institution, however different its markup looks.

A **block** here is the smallest one that holds the words in question: a paragraph, a heading, a list item, a table, a button.  Groups, columns and lists are containers.  A container is not "changed" because something inside it was, and you never take a whole container from one side when only one thing inside it differs: that would carry off the other side's edit to its neighbor.  Go to the innermost block and apply the rules there.  A container itself counts only when one side added or removed the whole thing.

Work through the page block by block:

1. **The release changed a block and the institution did not.**  Take the block from `build.html`, whole, markup and all.
2. **The institution changed a block and the release did not.**  Keep the block from `site.html`, whole.
3. **Neither changed it.**  Keep the block from `site.html`.
4. **The institution added a block** that is in neither other file.  Keep it, where they put it.  If the blocks around it moved, keep it after the same block it followed before.
5. **The release added a block.**  Add it from `build.html`, in the place the release has it relative to the blocks around it.
6. **The release removed a block** the institution did not edit.  Remove it.  If the institution did edit it, keep theirs and say so in your note.
7. **Both changed the same block.**  This is the only hard case.  Keep the site's block as it is.  In your note, give the release's old words, the release's new words and the site's words, and say what you think the release was trying to improve.  Your human decides.  The one exception, and the only place you write anything that is in no file: when the two changes are to different sentences of the same paragraph and neither touches the other's, you may put both in.  Take the site's block, markup and all, and replace in it only the sentence the release changed, with the release's sentence exactly.  Say in your note that you did.

Whatever you do:

- **Copy blocks whole.**  Do not write block markup of your own, repair markup, or tidy it.  A block's comment and its HTML have to agree exactly or the editor will say the block is broken.  The blank lines between blocks stay as `site.html` has them.
- **Add nothing that is in none of the three files,** rule 7's exception aside.  No new sentences, no smoother transitions, no corrected spelling.  A mistake goes in your note, whoever's words it is in: the site's, the release's, or the same in all three.
- **Keep every link's address** as it is in the block you took.
- **A fact of the institution's is the institution's.**  The guide leaves a few things for an institution to say, and the overlay's `guide/words.json` is where each is said once and filled into every page: what the desk is called, how to reach the support team, how long an answer takes, the name of the sign-in page, and where each Zensical starter is cloned from.  If the site's page says one of those in an edit of its own and the release's page says something else there, the site's stands, and you say in your note that it could move to that file, so the page can be the release's again.  Anything else the institution says about itself (its office hours, how long things take there) is simply its words: keep them, and no note is needed for that reason alone.
- **No scripts, frames or event handlers,** even if one of the files has one.  The loader passes your file through WordPress's own filter and takes them out; say in your note if you met one.

## If there is no taken.html

The page was loaded by a release that did not yet keep what it loaded, so nothing says whose change is whose.  You cannot tell an institution's edit from a release's improvement.  Do not guess.  Write `merged.html` as a copy of `site.html` with only these added: blocks that are in `build.html` and nowhere in `site.html` in any wording.  List every other difference in your note as a question.

## What you write

In the same folder:

- **`merged.html`**: the page, as block markup, and nothing else.  No heading from you, no comment from you, no code fence.
- **`merge-notes.md`**: for your human, short.  In this order:
  1. One line saying this page was merged by an agent, and what you are, by the name your human would know you by, so the person who loads it knows to read it.
  2. **Taken from the release:** each change you applied, a line each.
  3. **Kept as the site's:** each block the institution edited or added that stands as it was.  A block both sides changed does not go here; it goes in the next part.
  4. **For you to decide:** each block both sides changed, with the three wordings, and anything else you were not sure of, a mistake you met among them.  If there is nothing here, say so.
  5. **Facts that belong in the overlay,** if you met one of the four.

Then stop.  In your reply to your human, not in the note, say both files are ready and give them the next step below with the page's name filled in.

## What your human does next

This part is theirs, and is here so you can tell them:

```bash
sudo -u GUIDE-ACCOUNT /opt/research-web-hosting/bin/import-pages BUILD --path SITE --merged /PAGE=FOLDER/PAGE/merged.html --dry-run
# for the page /start-here, written into /tmp/merge:   --merged /start-here=/tmp/merge/start-here/merged.html
```

`GUIDE-ACCOUNT`, `BUILD` and `SITE` are theirs to fill in, the same as in the command they ran for you.

Without `--dry-run` it loads the page.  The loader says if WordPress took anything out of it.  Afterwards the page is the site's own again, and the next release that changes it will be shown against what you merged from.  They should open the page in the editor once: a block the editor calls broken is a block that was not copied whole.  The page that was there before is among the page's revisions, so a merge that reads wrong can be put back from there.
