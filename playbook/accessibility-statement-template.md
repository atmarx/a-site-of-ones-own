# Accessibility Statement — Template

One short page a host publishes about how usable its sites are for people with disabilities: what it aims for, what it has checked, what it has not, what is known not to work, and who to tell.  Nobody accepts it.  It is published beside the [terms of use](terms-of-use-template.md) and [privacy notice](privacy-notice-template.md) and linked from the site bar (see below).

The federal rule for public institutions does not require one.  We think a host that has gone to this trouble should say so, and say where it falls short, because a person who meets a barrier should not have to guess whether anyone knows.

Same warning as the others: a draft from people who run the platform, not legal advice.  Text outside `[square brackets]` follows what the platform does and what we checked; bracketed text is yours to supply; lines marked **(verify)** are things the repository cannot know about your deployment.  Counsel reads it before it is published, because a published statement is a representation.

Checked against the platform: 2026-12-17, from [the audit of that day](../design/audits/2026-12-17-accessibility.md).  **What the audit covered is the guide's theme, the desk and one theme's example, in one browser, by machine and keyboard, with no screen reader.**  Since then the other six theme examples and the four Zensical skins have passed the same six checks, but as designs on throwaway copies; the examples as built on a host have not been checked again.  The statement below says what was checked.  Where your host runs other themes, and until each has been through the same checks on your host, delete the claim for it or keep it in "not yet checked."

Where it goes: the page's address in the site bar's file, as `"accessibility"` (see `bar.example.json`).  It then appears beside "Terms" and "Privacy" on every site and on the directory.  The bar's link is the *same place on every page*, which is also what WCAG 2.2 asks of a help link (3.2.6).  It counts as help only because the statement carries a way to reach a person; if you take the contact out of the page, take the claim out too.

---

## Accessibility at [Service Name]

**From:** [Institution Name], through [hosting team name].  **Last reviewed:** [date].  **To tell us about a barrier:** [contact].

### The short version

We build the sites we host to **WCAG 2.2, level AA**.  [Institution Name] [is held to / has chosen] **WCAG 2.1 AA** [and the date it applies from: counsel supplies both; see [the question](../questions/q-rules-accessibility-standard.md)], and 2.2 AA contains it.  We call that our *target*, not our *result*: nobody has audited every page of every site, and the pages a group writes are the group's.

If something on a site is hard or impossible for you to use, tell [contact].  A person will answer within [number] working days.  You do not have to say what is wrong in technical words.

### What we do

- **The software we set up** is checked, not just built.  Pages of the guide's site (five so far; the other twenty use the same template, but their own tables and folded sections have not each been run), the desk (the page where people manage their sites) and [the directory **(verify)**] have been run through an automated checker, then walked with a keyboard alone, then looked at at phone width and with text spacing widened and with motion turned off.  A page counts as passing only when each of those does, and the machine alone has passed pages the keyboard check failed.
- **Keyboard and focus.**  Everything works without a mouse, in a sensible order, and what has focus can always be seen.
- **Color and size.**  Text and the edges of controls meet the minimum contrast.  Buttons and links are at least 24 by 24 pixels or spaced so they can be pressed.  Pages reflow to a phone's width without scrolling sideways.
- **Motion.**  Nothing flashes.  Anything that moves for more than five seconds has a way to stop it, and nothing moves for a person whose device asks for less motion.
- **The editor checks as people write.**  A checker built into the editor flags a missing image description, a heading out of order or a link that says "click here," in plain English, while the page is being written.  The guide's [accessibility page](../guide/how-it-works/accessibility.md) teaches the four habits that cover most of it.
- **Our own mistakes are written down.**  [The audit](../design/audits/2026-12-17-accessibility.md) found faults in our own work on the day it was run, such as focus rings nobody could see on a dark header, and fixed each one before saying so.  Its first line says what it did not look at.

### What we have not checked

- **A screen reader, in use.**  The names and roles we say are right come from the browser's own description of the page, not from listening to NVDA, JAWS or VoiceOver.  **We have not had anyone who relies on a screen reader use these sites.**  [If your institution has done this, say so and when.]
- **Other browsers.**  The checks ran in one browser.  Firefox and Safari are [not yet checked **(verify)**].
- **Windows high-contrast mode.**
- **Text-only zoom to 200 percent.**  What we did check is reflow at 320 pixels wide, which is the 400-percent case: nothing scrolls sideways.
- **Dark variations of the WordPress themes.**  The Zensical skins were checked light and dark; the WordPress ones in light only.
- **Every theme.**  [List the themes your host offers that have been through the checks, and say that the rest have not **(verify)**.]
- **Pages groups write.**  We cannot read every page, and we do not.

### Known problems

[List what is true on your host today.  An empty list is a claim: write "none known" only if someone has looked.  What we know of in the platform:]

- **A hero picture that moves** (a slow drift behind a heading) has a "Pause" control, and honors a device's request for less motion.  [If a group has set up one of another kind, it may not **(verify)**.]
- **Contact forms** come from a plugin.  We have checked that its fields do not scroll sideways at phone width; we have **not** checked its error messages with a screen reader, and its "sending" spinner still spins when a device asks for less motion.
- **The search button on a Zensical site, at phone width,** cannot be reached with a keyboard.  The fault is upstream, in the tool that builds those sites, and has not been reported yet.  A host that offers the file-built sites has it today.
- **The publications list** comes from a plugin and raises alerts of its own, such as links that open a new tab without saying so (see [what is not built yet](../guide/not-built-yet.md)).
- **Video, maps and surveys from other services** are not ours to fix.  A group is asked to put captions on video and a transcript with audio.  A site that embeds one may have a barrier we did not make and cannot repair.
- **Documents.**  A PDF a group uploads, such as a poster or a paper, is only as accessible as the file it was made from.  A flyer saved as one picture has no text for a screen reader at all.

### What people who run a site can do

Four habits cover most of it: give every image a description, use headings in order, make links say where they go, and keep text readable against its background.  Do not put words only inside a picture.  The guide's page says how.  Write to [contact] if you want help making a page, or a document, usable.

### If you are not satisfied

If you have told us and the problem was not fixed, or you did not get an answer, write to [the institution's ADA or accessibility coordinator, with address **(verify)**] or use [the institution's complaint process, with a link **(verify)**].  [Counsel supplies anything about external complaints, such as to a federal civil-rights office.]

### How this was prepared

We checked our own work against the standard, as above.  **A drafting assistant (an AI) helped write the checks, ran them, and drafted this page; people read it and are responsible for it.**  [Name who in [Institution Name] reviewed it.]  It was not prepared by an outside auditor.  [If an audit has been done, link it and say who did it and when.]

### Changes

[How changes are announced, and where earlier versions are kept.  Review at least [once a year / each time a theme or the desk changes in a way that shows].]
