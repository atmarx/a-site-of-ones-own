# sooo-link-previews: link previews

**In one line:** when someone pastes a page's address into a chat, an email or a post, it shows a title, a sentence and a picture, with nothing for the owner to fill in.

| | |
|---|---|
| Slug | `sooo-link-previews` |
| Size | About 230 lines of PHP |
| Script | None |

## Problem

A group's page gets shared: in a Slack channel, a student's email, a social post, a program officer's note.  With no Open Graph tags the link arrives as a bare address, or as a gray box with the wrong picture, or the site's logo cropped.  Nobody on a research site is going to fill in a preview field on every page, so the previews stay bad.  The information is already on the page: its title, its one sentence, its hero.

## What a visitor sees

Nothing on the page.  On someone else's screen, a shared link shows:

- the page's title (the group's name on Home);
- the page's one sentence, or its excerpt, trimmed to about 200 characters at a word boundary;
- a wide picture: the page's featured image if it has one, else the first picture of the front page's hero.

## What the site owner sees

Nothing to fill in.  Two small things:

- **Site Health, Info tab**, a section `Link previews` with one line: `Printing link preview tags.` or `Stepping aside: Yoast SEO is printing them.`
- To improve a page's preview, the owner uses what WordPress already has: the **Excerpt** box and the **Featured image**.  The plugin's readme says so; the plugin adds no field.

## Settings

None.  One filter for developers, `sooo_link_previews_enabled`, defaults to true.

## Data stored

- One transient, `sooo_link_previews_hero`: the front page's first hero picture (an attachment ID), refreshed when the front page is saved.
- No options, no post meta.
- **Uninstall removes** the transient.

## How it's built

```
sooo-link-previews/
  sooo-link-previews.php      header, hooks                          ~35
  includes/tags.php           wp_head callback, the meta tags         ~90
  includes/sentence.php       excerpt or lead sentence                ~45
  includes/picture.php        featured image, else hero image         ~50
  includes/yield.php          known SEO plugins, the filter           ~25
  uninstall.php, readme.txt
```

- **Hook:** `wp_head`, priority 5.  Singular posts and pages, and the front page.  Not archives, search or 404.
- **Tags printed:** `og:type` (`website` on the front page, `article` on posts), `og:title`, `og:description`, `og:url` (the canonical address), `og:site_name`, `og:locale`, `og:image` with width and height, `og:image:alt` if the picture has alt text; `twitter:card` (`summary_large_image` with a picture, else `summary`), `twitter:title`, `twitter:description`, `twitter:image`.
- **The sentence, in order:** the post's excerpt if one is written; else the page's lead paragraph; else the first paragraph's plain text.  Tags stripped, entities decoded, whitespace folded, then trimmed.
- **The picture, in order:** the page's featured image; else, from the front page's content, the Cover block's own picture (its attachment ID), else the first Image inside it.  Only pictures in this site's Media Library are used, never an address typed in.  Size: the closest to 1200 wide.  If none: no image tags, and the card type is `summary`.
- **Stepping aside:** if any known SEO plugin is active, or a filter says so, print nothing.  See Open questions for the list.
- **Never printed for:** a password-protected post (title only, no sentence or picture, since the excerpt would leak the protected text), a draft, a private post.

## Accessibility

This plugin prints no visible interface, so most criteria don't apply.  What it touches:

- **1.1.1:** `og:image:alt` carries the picture's alt text when it has one.  A hero picture is decorative and has empty alt, so the tag is left out; it isn't filled with a guess.
- **2.4.2:** it never changes the page's `<title>`.
- **3.1.1:** `og:locale` follows the site's language.

## Privacy and security

- **Reads:** the post, its excerpt and thumbnail, the front page's content, the Media Library.
- **Writes:** one transient.  **Sends:** nothing.  The tags make *other* services fetch the picture from this site when someone shares a link; that's their request, not ours.
- **No capability** needed on the front end; nothing is accepted from the visitor.
- **Output:** `esc_attr` for every content value and `esc_url` for every address.

## Acceptance tests

1. A page with an excerpt prints `og:description` equal to it.
2. A page without one prints its lead paragraph; with neither, its first paragraph; each at 200 characters or fewer, ending on a whole word.
3. A page with a featured image prints that image with width and height.
4. A page without one prints the front page hero's first picture.
5. A site whose front page has no Cover prints no image tags and `twitter:card` is `summary`.
6. A password-protected post prints a title and no description or image.
7. A draft, private post, archive, search page and 404 print no tags.
8. A title containing `"` and `<b>` comes out escaped in the attribute; the document `<title>` is untouched.
9. With each known SEO plugin's marker defined, nothing is printed; with the filter returning false, nothing is printed.
10. A hero picture whose address is on another host is ignored.
11. Saving the front page refreshes the transient; the new hero's picture is used.
12. The Site Health info line matches the behavior in test 9.
13. No request leaves the server during a page render (assert with a blocked HTTP layer).
14. The facebook, X, Slack and iMessage debuggers show a card for a staging URL: **manual**, noted as such.

## Out of scope

- Per-page overrides, an SEO score, a sitemap, `robots` rules, structured data.
- Generating pictures or cropping them.
- Archives and the posts page.

## Open questions

1. **Builder to verify:** how the Hogarth converter marks `[!LEAD]` in saved content.  I've assumed a paragraph with a CSS class (`lead`?).  If it's something else, the second step in "the sentence" changes.
2. **Builder to verify:** the right "already printing" markers for Yoast SEO, Rank Math, All in One SEO, SEOPress, The SEO Framework and Jetpack's Open Graph module.  I know the constants as `WPSEO_VERSION`, `RANK_MATH_VERSION`, `AIOSEO_VERSION`, `SEOPRESS_VERSION` and `THE_SEO_FRAMEWORK_VERSION` only from memory; check each against the current release.
