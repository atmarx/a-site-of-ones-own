# sooo-pdf-nudge: the PDF nudge

**In one line:** upload a PDF, get one dismissible note that untagged PDFs are hard for screen readers and a page might serve better.  Advice only.

| | |
|---|---|
| Slug | `sooo-pdf-nudge` |
| Size | About 200 lines (PHP 150, JS 50) |
| Front-end script | None.  A small editor script for the live note. |

## Problem

Groups put papers, posters, CVs and syllabi on the web as PDFs, and most are scans or exports with no tags: a screen reader reads them as nothing, or as a jumble.  Visitors who can't read them have no way to say so, and the owner never learns.  Telling the owner at the moment of upload, in one calm sentence, costs nothing and changes what some of them do next.  A blocking rule would be hated and worked around.

## What a visitor sees

Nothing.

## What the site owner sees

After uploading a PDF, a note, in the Media Library, on the attachment's edit screen, and in the block editor:

> **A PDF can be hard to read with a screen reader.**
> PDFs that weren't made with tags often read as nothing at all.  Could this be a page instead?  A page also works better on a phone and is easier to find.
> [How to make a PDF accessible] [Dismiss]

- The link, `How to make a PDF accessible`, goes to the address in Settings.  With no address, the link isn't there at all.
- **Dismiss** removes the note for good, for every PDF uploaded so far.  The next PDF brings it back once.
- Several PDFs uploaded together show one note.
- It never blocks the upload, never asks for an answer, and never appears for other file types.

**Settings**, **PDF nudge**: one field, `Address of your accessibility page`, help text `Leave empty for no link.`

## Settings

| Setting | Default |
|---|---|
| Address of the accessibility page | empty (no link) |

## Data stored

- Option `sooo_pdf_nudge_url`.
- User meta `sooo_pdf_nudge_pending`: the IDs of PDFs this user uploaded and hasn't dismissed (kept to the latest 20).
- **Uninstall removes** the option and that user meta for every user.

## How it's built

```
sooo-pdf-nudge/
  sooo-pdf-nudge.php           header, hooks                            ~35
  includes/pending.php         add_attachment: mark a PDF upload        ~35
  includes/notice.php          admin_notices on three screens, dismiss  ~70
  includes/settings.php        one field                                ~40
  src/editor-note.js           live note when a PDF is added in the editor  ~50
  uninstall.php, readme.txt
```

- **Server side (the sure part):** on `add_attachment`, if the file's MIME type is `application/pdf` and a user is signed in, add the ID to that user's pending list.  On `admin_notices`, show the note on `upload.php`, the attachment edit screen, and the post and page editors, if the list isn't empty.  `Dismiss` is a link carrying a nonce to an `admin-post.php` action; it clears the list and sends the user back.  Works with no script.
- **Why a script anyway:** an upload in the editor or the media modal doesn't reload the page, so the server note would only appear on the next load.  A small editor script creates the same note through the editor's notices store, with the same words and links, when a PDF finishes uploading.  Without it the note shows next load.  How the script detects the upload is an open question.
- **No other notices.**  Nothing about reviews, plugins, upgrades or the plugin itself.

## Accessibility

- **4.1.3:** the editor note is announced by the editor's own notices region; the server note uses WordPress's standard notice markup.
- **2.4.4:** the link's words say where it goes.
- **2.1.1, 2.4.7:** Dismiss is a real link or button; it's reachable, shows WordPress's focus ring, and is at least 24 px.
- **1.4.1:** the note is words, not color.
- **3.3.7:** the note is shown once per upload and doesn't ask the owner to repeat anything.
- **2.2.1:** nothing times out; the note stays until dismissed.

## Privacy and security

- **Reads:** the uploaded file's MIME type only; never its contents.
- **Writes:** the option, and the user's own meta.  **Sends:** nothing.
- **Capability:** the note is shown to users with `upload_files`; the setting needs `edit_others_pages`.  Dismiss is for the signed-in user's own list.
- **Nonce** on Dismiss and on the settings form.  The address is checked with `esc_url_raw` to `http` or `https` on save, and `esc_url` on output.
- **Why this isn't a nag:** it's triggered by the owner's own action, shown once, dismissible for good, never recurring, and it carries no sales text.  The directory's guidance on admin notices turns on those points; the builder should re-read it before submission.

## Acceptance tests

1. Upload a PDF in Media, Add New: the next media screen shows the note with the exact heading and text above.
2. Upload a JPEG, a DOCX: no note.
3. Upload a PDF inside the block editor: the note appears without a reload.  *(Depends on the open question.)*
4. With the address setting empty, the note has no link; with an address, the link's `href` is that address.
5. Dismiss clears the note on every screen, and a new PDF brings it back once.
6. Dismiss without the nonce, or by another user for someone else's list, does nothing.
7. Three PDFs uploaded in one go show one note.
8. A user without `upload_files` never sees it; one without `edit_others_pages` can't change the setting.
9. A `javascript:` address is refused at save.
10. The upload itself succeeds, with the note shown or not; the plugin cannot make an upload fail (force a fatal in the note code and confirm the file still uploads).
11. Keyboard: Tab reaches the link and Dismiss, each with a visible ring; Enter works on both.
12. axe-core on the three screens, zero violations.
13. Uninstall removes the option and every user's pending meta.

## Out of scope

- Checking whether the PDF is tagged (needs reading the file; we don't).
- Converting a PDF to a page, or any check of alt text.
- Blocking, quarantining or warning visitors.
- Notices on other file types.

## Open questions

1. **For xram:** which address goes in the setting by default?  The guide's accessibility page is the answer, but it's a deployment's address; the platform should set it per site, not the plugin.  Does the provisioner already know how to set a plugin option like this?
2. **Builder to verify:** the least brittle way to know a PDF finished uploading in the editor and in the media modal.  I'd try wrapping the block editor's `mediaUpload` setting and listening on the media model's `add` event, but both are from memory.  If neither holds, the plugin ships with the server-side note only and says so in its readme.
