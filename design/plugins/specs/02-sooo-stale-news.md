# sooo-stale-news: the stale-news guard

**In one line:** if the newest post is old, the home page's News section steps out of sight, and the owner gets one email saying why and how to bring it back.

| | |
|---|---|
| Slug | `sooo-stale-news` |
| Size | About 220 lines of PHP |
| Script | None, front end or editor |

## Problem

A News section whose top item says March two years ago tells a prospective student, a reviewer, a program officer: this group has gone quiet.  Often it hasn't; nobody posted.  The owner doesn't see it, because they know the group is busy, and the sentence "the lab has been inactive" is never written by anyone, only inferred by every visitor.  An empty-looking page is better than a dated one, and an owner who's told once can fix it in five minutes.

## What a visitor sees

- **News is fresh:** the section, as built.
- **News is stale:** no section.  The page is built to close up: the band above meets the band below.  No "No news" message, no placeholder.
- The section's HTML isn't sent at all, so nothing is hidden-but-present for a screen reader to find.

## What the site owner sees

**One email**, to the site's admin address, the first time the section goes stale.  Plain text.

> **Subject:** `The News section on your home page is hidden`
>
> The newest post on EXAMPLE SITE is from September 2025, more than 12 months ago.  So the News section on your home page is hidden for now.  An old date at the top of News can make a group look inactive.
>
> To bring it back, publish a post.  It can be short: a paper, a talk, a new student.  The section comes back by itself as soon as the post is published.
>
> To change how old is too old, or to turn this off, go to Settings, News guard: ADDRESS
>
> This is the only email about it.  You won't get another unless the section hides again.

**A settings screen**, Settings, **News guard**, one field:

- `Hide the News section when the newest post is older than [12] months.`  Help text: `Use 0 to never hide it.`
- Under it, a plain status line: `The newest post is from September 2025.  The News section is hidden.` or `... is showing.`

No admin notice, no dashboard widget.

## Settings

| Setting | Default |
|---|---|
| Months before News hides | 12 (0 = never) |

The section is found by a **CSS class**, `sooo-news-section`, on the Group block that holds it (Block settings, Advanced, Additional CSS class).  The platform's home page carries it already.  Not a setting; a fixed contract.

## Data stored

- Option `sooo_stale_news`: `months`, and `notified_for` (the date of the newest post at the time of the last email, or empty).
- A daily WP-Cron event, `sooo_stale_news_daily`.
- **Uninstall removes** the option and the event.

## How it's built

```
sooo-stale-news/
  sooo-stale-news.php          header, hooks, activation/deactivation   ~50
  includes/status.php          newest post, age, stale yes/no           ~60
  includes/hide.php            render_block filter                      ~30
  includes/mail.php            daily check, the one email               ~50
  includes/settings.php        one field, status line                   ~60
  includes/commands.php        wp sooo stale-news status                ~25
  uninstall.php, readme.txt
```

- **Newest post:** the latest published `post` by publish date, one `get_posts` query returning one ID.  No transient: it's one cheap query, and the answer must change the moment a post publishes.
- **Hiding:** a `render_block` filter for `core/group`; if its `className` contains `sooo-news-section` and the status is stale, return an empty string.  Runs on the front end only; the editor always shows the section.
- **Email:** the daily event calls `sooo_stale_news_status()`.  If stale, the front page's content contains the marker class, and `notified_for` differs from the newest post's date, send with `wp_mail()` and store `notified_for`.  If not stale, clear it, so the next episode mails again.  A site with no marked section never gets the email.
- **For the nightly host report:** expose the data two ways, so the host picks whichever suits it.
  - **Function:** `sooo_stale_news_status()` returns `array( 'hidden' => bool, 'newest_post' => 'YYYY-MM-DD'|null, 'months' => int, 'emailed_for' => 'YYYY-MM-DD'|null )`.
  - **WP-CLI:** `wp sooo stale-news status --format=json` prints that array.  This is what I'd have the report call.  It's the same route Labmates' commands use.

## Accessibility

- **1.3.1, 2.4.6:** removing a whole band can't leave an orphan heading or an empty landmark, since the section leaves as one Group.  Test that the page's heading order still goes down one level at a time.
- **2.4.1, 2.4.3:** nothing removed is focusable after the cut; Tab order is unchanged elsewhere.
- **Email:** plain text, no images, no links hidden behind words; the address is printed in full.
- Nothing else of ours reaches the page.

## Privacy and security

- **Reads:** published post dates; the admin address; the front page's content (for the marker).
- **Writes:** its option.  **Sends:** one email through the site's own mailer, to its own admin address.  Nothing to any other server.
- **Capability:** `edit_others_pages` for the settings screen; settings saved through the Settings API, nonce included.  The CLI command needs shell access.
- **Input:** months as an integer from 0 to 120.  **Output:** `esc_html`/`esc_attr`; the email is plain text with the site name and dates only.

## Acceptance tests

1. Newest post 13 months old, default setting: the front end has no element with the class `sooo-news-section`, and the response body doesn't contain the section's heading text.
2. Newest post 11 months old: the section is present.
3. Publishing a new post makes the section reappear on the very next request.
4. Setting 0: the section stays at any age; no email.
5. Setting 24 with a 13-month-old post: shown.
6. Running the daily event on a stale site sends exactly one email with the subject above; running it again sends none.
7. After the section comes back and goes stale again, one more email is sent.
8. A site whose front page has no marked section sends no email.
9. The editor shows the section whatever the age.
10. `wp sooo stale-news status --format=json` returns the four keys, with `hidden` matching the front end.
11. A non-numeric or negative months value is refused; a post without the nonce fails.
12. Hidden state: axe-core finds zero violations on Home; heading levels still descend by one.
13. Uninstall removes the option and clears the event (`wp cron event list` doesn't show it).

## Out of scope

- Hiding News anywhere but the home page's marked section.
- Deleting or archiving old posts.
- Reminders, repeated emails, a dashboard badge.
- Counting posts by category.

## Open questions

1. **For xram:** is the site's `admin_email` the owner on our hosts?  If a platform address sits there instead (a desk mailbox), the email goes to the wrong person.  The alternative is mailing the author of the last post, which is a guess about who still works there.
2. **Builder to verify:** that a marked Group inside the home template (not only inside page content) passes through the same `render_block` filter on every theme we support, since the example's News band lives in `home.html`.
