# Privacy Notice — Template

This is the notice a hosting team publishes about the research group sites it runs: what the platform collects, why, who can see it, and how long it is kept.  Adapt it, have your counsel read it, and publish it where visitors and site owners can find it — once the host's terms file is on, the platform's [top bar](../platform/README.md) links it, with the terms, from every site and the directory.

It is a draft from people who run this, not legal advice.  Nothing here was written by a lawyer, and what your institution owes — to students, to visitors, to the state — depends on where you are and what you are.  Counsel decides.  What this page can do is make sure counsel is reviewing what the platform *actually does*, rather than what a brochure says it does.

**How to read it.**  Everything outside square brackets describes what the platform as built in this repository does, and was checked against the code on the date below.  Everything inside `[square brackets]` is yours to supply.  Lines marked **(planned)** describe something ruled but not yet built; delete them until it is, or a notice will promise what the host does not do.  Lines marked **(verify)** are facts about your deployment that the repository cannot know.  `grep '\['` finds every placeholder.

Checked against the platform: 2026-12-05.

---

## Privacy Notice for [Service Name]

[Institution Name] runs websites for research groups on a shared hosting service.  This notice covers the service itself — the machines, the software, and the small team that looks after them.  It does not cover what a research group chooses to publish on its own site; the group's principal investigator is responsible for that, and for telling you if they collect anything beyond what is described here.

**Questions:** [privacy contact, address, and phone].  **In effect since:** [date].  **Replaces:** [earlier notice, or "none"].

### If you are visiting a site

**What the web server records.**  Every request to a site is written to that site's access log: your network address, the time, the page asked for, the browser's name, and the page you came from if it said.  The log exists to keep the service running and to refuse people who are attacking it.  It is kept for about [five to six weeks (verify — this is Virtualmin's own default, weekly rotation keeping five; the platform does not set it)] and is readable by the hosting team.  [Institution Name] does not use it to find out who you are.

**What the platform counts.**  A site may count page views with a self-hosted, cookieless counter.  It sets no cookie, and nothing follows you from one site to another.  It honors the browser's "Do Not Track" setting.  It does not count anyone who is signed in to the site.  It does not record sessions, keystrokes, mouse movement, or heatmaps; those features are turned off and kept off by the platform.  The counts go to the group that owns the site so they can see whether anyone reads it, and what their work reaches over the years.  They are not sent to anyone's security office.  [Delete this paragraph if the host has no counter.]

**What the platform sets and loads.**  Sites do not take comments, so no one is asked for a name or email to leave one.  The platform adds no advertising, no social-media buttons, and no third-party tracking code.  A site owner can embed outside material — a video, a map — and that material may do what its own provider says it does.  The platform does not stop this and the faculty guide does not yet address it.  **(verify)** Look at your own sites before you keep the sentence above it, and decide whether the terms should require owners to disclose embeds.  A publications list can also show citation badges from outside services (Altmetric, Dimensions, PlumX).  They are off unless someone switches them on; where they are on, your browser contacts those services.  **(verify — look at each site's publication settings, name the badges that are on, or delete these two sentences.)**

**Contact forms.**  A site may have a contact form.  What you type, with your name and email address, is kept in the site's own database so that the site's owners can read it in their dashboard; on a host that cannot send mail, that is the only copy.  Owners can delete messages sooner.  [Institution Name] deletes messages automatically after [12 months] **(verify — true only where the host has been told the same number, with `host-prepare --messages-kept`; where it has not, nothing is ever removed, so do not print a number)**.  No separate address book is built from the people who write in.  Nothing about your connection (your network address, your browser) is kept with the message **(verify — true of the platform's rules from version 20; check on your host by sending a test and looking at what was stored)**.  To slow abuse, the form counts attempts from one sender for ten minutes, under a scrambled value and not your address.  A deleted message stays in backups until they expire.  If the site also emails the form to the contact person, that mailbox is theirs and [Institution Name]'s mail policy covers it, not this notice.

**Refused addresses.**  If an address fails to sign in [twenty] times in an hour, across all sites together, every site on the host refuses it for a day.  The list is held on the host, by address and time, and expires on its own.

### If you sign in to a site

People who edit a site — the faculty member who owns it, and anyone they name as a maintainer, editor, or author — sign in with their [Institution Name] campus account.

**What the site receives.**  Your name, your campus email address, and a stable identifier that the campus sign-in service issues for you.  It does not receive your campus password; on a site connected to campus sign-in, the platform has switched off WordPress's own passwords entirely.  **(verify — this describes the optional [identity design](identity-and-access.md); if your deployment uses local WordPress accounts, say so here and describe those instead.)**

**What the site keeps about you.**  Besides your name and email, the site may keep the name you sign in with at [Institution Name] (on many campuses this is not your email address), so that your account can always be matched to you.  It also keeps, beside your account, which version of these documents you accepted and when.  Only the latest acceptance is kept: each year's replaces the last.  Each site keeps its own, so a person who works on three sites accepts three times.  The hosting team's own account is never asked.

**Correcting your details.**  You cannot change the email address on your account yourself, because it is how the platform knows the account is yours.  If it is wrong or has changed, ask [hosting team contact], who changes it.  The name shown on what you write is yours to set on your group's site.  **(verify — your host's release carries the rule that holds the address)**

**What is recorded about your role.**  The site records which role you hold: owner, editor, author, and so on.  Because a role is the way a site's safety can change, the platform reports every grant and removal of a role to [Institution Name]'s security office, including a student being made a maintainer.  **(planned)**

**Who sees your sign-ins.**  The campus sign-in service logs that you signed in, as it does for every other service you use, and [Institution Name]'s security office reads those logs under the rules that already apply to them.  The hosting platform adds nothing to that picture.

**What happens when you leave.**  When your campus account is closed, you can no longer sign in.  Your name remains on whatever you wrote, because the site's content belongs to the group and outlives its members.  A site owner can ask for your name to be taken off a page; see *What happens to a site when its owner leaves* in the [terms of use](terms-of-use-template.md).

### If you are listed on a group's People page

*(Delete this section on a host that does not carry the Labmates plugin.  A site still using another plugin for its People page is not described here.)*  A group may list its members on a People page.  Nobody listed needs a login, and the plugin never ties a person to one.  Written from the plugin's specification and code, not from a run on a host **(verify — check on your own host, with the version you have installed)**.

**What the page shows.**  A name, and whatever the group chose to add: a photo, a role, a sentence or two, links, the years someone joined and left, pronouns if they gave them.  An email address is stored only if one was entered and is shown only if switched on for that person.  The page loads nothing from another site and runs no script of the plugin's.  Everything held about a person is kept, shown or not, until they are deleted.

**Whether you agreed.**  Before someone is shown, an editor ticks that they agreed to be listed, and records how (in person, by email or in writing), the date and the editor's name.  That record is kept with the person and never shown.  It is the editor's statement; it is not a signature.  People a site was already showing before the plugin arrived are shown on a different record, "already listed here", which does **not** say they agreed, and the editors are told so.  The plugin does not know who is a student; the [terms](terms-of-use-template.md) say what is asked of owners about students.

**Photographs.**  When a photo is uploaded for someone, the notes a camera stores inside a JPEG (EXIF, XMP and IPTC, which is where a location is written) are cut out of the original and every size.  That cut also removes the photographer's credit from the file; the credit line stays in WordPress's own record of the picture.  **It is JPEG only:** a PNG, WebP or AVIF is left as it is, and the form says it could not be checked.  **A picture already in the media library is used as it is** and not cleaned.  A photo's file has its own address, which answers to anyone who has it until the file is deleted; taking a person off the page does not make it stop answering.

**Taking someone off.**  Every roster carries a line, "To be removed from this page, ask here", linking to [a contact page the group picks] **(verify — the editor is nudged until one is chosen)**.  *Remove* takes a person off every page, every plain copy of it and every page revision at once, and can be undone for 30 days **(verify — this is WordPress's own bin period; a host that sets `EMPTY_TRASH_DAYS` differently changes it)**; their photo's file stays on the server until then.  *Delete for good* is immediate, cannot be undone, and takes the photo uploaded for them unless it is used elsewhere or the editor keeps it.  A person who asks to be removed is given the second.  Someone brought in from the older Team Members plugin may still be in that plugin's data until the owners remove them there as well.  Where an old page held the roster as typed text from before the plugin, a different spelling of a name may survive; the plugin tells the editor which pages to check.

**What stays behind.**  Backups keep what a site held until they expire, as under *Backups* below.  A copy of the whole site taken away by its owner carries each person with it.  A person can ask the group's owners what is held about them; an editor can search by name, including those in the bin or not yet shown, and download what is held.

### If someone lists your site in the directory for you **(planned — delete until your host does this)**

**(What is built today: a listing added for someone else can be kept out of the directory until the hosting team records the owner's yes.  Not built: the message to the owner and the owner's answer on their own page, so today the hosting team tells them.  Keep this section only once the message is sent, or reword it to say the hosting team will tell you.)**

A member of [Institution Name]'s staff may add a site you run, one hosted on another service, to the research site directory.  If they name you as its owner, the host keeps your name and address, the site's address, who added it, which unit they did it for, and the date, and sends you one message.  The message says who added it, and asks you to answer *it's mine* or *not mine*.  It carries no link except to your own page on the desk, and shows the site's address only there, after you sign in.

Until you answer, the listing is not in the directory and nobody outside the hosting team, the person who added it and the unit's leads can see it.  **Not answering never counts as a yes.**  If you say *not mine*, the listing is removed and the person who added it is told.  If you do not answer within [30 days **(verify)**] it is dropped.  Either way, a short note stays that a message was sent, to which address, on what day, and how it ended, for [12 months **(decide)**], so that the host can say that you were asked and so that the same listing is not added over and over.  The note holds no more than that.

### If a site is limited to certain viewers

*(Proposed — the visibility setting is not built.  Delete this section until it is.)*  A site's owner can limit it to campus networks, or to signed-in people.  For a network limit, the web server compares your network address with a list of ranges the institution maintains; nothing else about you is checked.  For a sign-in limit, the sign-in service tells the site who you are, and the platform does not record which pages a signed-in person reads, does not count their views, and does not list or index the pages.  An outside collaborator who signs in has the name and email address their own institution supplies kept as a site account, for as long as their access lasts.

### What the hosting team watches — and what it does not

The platform is built to watch the house, not the people in it.  It looks at the state of a site to ask "is this site compromised?"; it does not keep a record of what each person did in order to ask "what was Dr. Selwick doing on Tuesday?"

- **Reported individually, as events:** a role granted, changed or removed (which is also how a new account shows up); an account deleted; a plugin switched on or off; the theme switched; code installed or updated.  An event says what happened and to which site, never who: the platform adds no name to a signal.  The platform writes these to the host's system log under a fixed name; they reach [Institution Name]'s security office only if the institution points its log shipper at that name **(verify — decide whether you do, and say so here)**.  A site that has been broken into can still tell lies about itself in the few words an event allows, so this is a tripwire for the ordinary case, not a guarantee.
- **Reported individually, from the host's own look at each site's files:** program code appearing in a site's uploads; WordPress's own or a plugin's files found altered; a changed settings file; a folder replaced by a link.  The host reads the files itself nightly and asks the site nothing.  An event says which site and which kind of finding, and the file name where the finding is about a file, never who.
- **Reported individually, not yet built:** a site's code opening new outbound connections; a sudden rise in outgoing mail.  **(planned — delete this bullet until they are.)**
- **Recorded as events too:** that someone accepted these documents, and which version, with no name.
- **Reported as counts only:** how much a site's content changed in an hour, compared with that site's own usual rate — "340 posts changed against a usual two."  No titles, no text, no names.  **(planned)**
- **Not reported at all:** what anyone read, which pages were visited, or what a visitor did.  The platform's tests fail if anyone adds a hook for it.

**A short-lived record stays on the host.**  So that an incident can be investigated, the host keeps a second copy of each event with the two accounts involved added: who changed what.  It is readable only by the hosting team's administrators, never leaves the host, and is deleted after [30 days].  It is opened only when an incident is being investigated.

**When a site is put on hold.**  The hosting team can switch a single site to a notice page — visitors see a short explanation and none of the site's own files; the owners can still sign in, see the site as it was, and fix the problem — when it appears compromised, abusive, or ownerless.  The hold carries a reason the owners can read.  Every hold, closure and release is also appended, with who asked and why, to a record only the hosting team's administrators can read.  Nothing prunes it, so decide how long it should live.

### Backups

Every night each site's files and database are copied to a storage account separate from the host.  Backups are kept for [30 days] and then deleted **(verify — print the host's own `BACKUP_RETENTION_DAYS`; set to 0 it keeps everything, and this sentence must then say so)**.  When a site is closed and removed, a final copy of it is kept for [period] **(nothing deletes these on its own; someone has to)**.  A backup contains everything the site contained, including the names and email addresses of people with accounts.  Content removed from a site on request stays in backups until they expire; it is not restored from them except to rebuild after a failure.

**Exports and backups name who made them.**  Each export, and each backup copy of a site, records who or what created it: the sign-in name of the person who asked, or the fixed name of the platform for the nightly backup.  The export is handed to the site's owners.  **(planned — not yet built; delete this paragraph until it is.)**

### Who can see what

| Who | What they can see |
|---|---|
| The group that owns the site | Its own content, its own user list, its own page-view counts |
| The hosting team's administrators | Everything on the host, because they run it.  They are [named roles, bound by (policy name)] |
| [Institution Name]'s security office | The campus sign-in logs, and the signals listed above |
| The campus's outside monitoring service, if any [vSOC or equivalent] | The signals the security office chooses to forward |
| Anyone else | Nothing, unless [Institution Name] is legally required to disclose it |

[Institution Name] does not sell this information and does not share it for advertising.

### Kept for how long

| Record | Kept for |
|---|---|
| Web server access logs | [About five to six weeks (verify)] |
| Refused-address list | One day, then it expires |
| Page-view totals (no per-visitor identifier) | [as long as the site exists, or a ceiling such as five years; decide].  The identifier that tells one visitor from another is discarded when the counter's salt period rolls over |
| Messages sent through a site's contact form | [12 months], then deleted by the nightly update; an owner may delete sooner.  Also sit in backups until they expire |
| Short-lived change record, including the line for each acceptance | [about 30 days] |
| Your latest acceptance of these documents, beside your account | As long as the account exists; deleted with it.  It also sits in backups until they expire |
| A person listed on a People page | While the group lists them.  *Remove* keeps the record 30 days, *Delete for good* ends it at once.  Also in backups until they expire |
| A directory listing waiting for its owner's answer **(planned)** | [30 days **(verify)**] if unanswered.  A note of the message and how it ended: [12 months **(decide)**] |
| Backups | [30 days] |
| A site's own content and user list | As long as the site exists; see the terms of use for closure |
| Hold records | [period — the platform never deletes them; decide] |

### Your choices and rights

[This section is the most jurisdiction-dependent in the template and the one counsel should write.  Things it usually has to address: how a person asks what is held about them, or to correct or remove it; whether student education-record law (in the US, FERPA) reaches anything the service holds, and how a student's directory-information opt-out applies to a lab page; any state or foreign privacy law that applies to visitors from those places; and whether the institution is a public body subject to open-records requests.]

### Changes to this notice

[How changes are announced, and where earlier versions are kept.]

---

## Notes for the person adapting this

**Three facts a reviewer should check on a live host before signing off.**  None of these can be settled from the repository.

1. *Access-log retention.*  Virtualmin rotates each site's logs on its own schedule.  On the reference host it is weekly, keeping five, so about five to six weeks.  Read the real rotation policy on your deployed host before you copy that number.
2. *What the contact form keeps, and for how long.*  The platform keeps each message in the site's database.  Submit a test form and look at what was stored with it (it should be the name, address and words typed, and nothing about the connection), then confirm the host has been given the retention number the notice prints.
3. *What the page-view counter keeps and for how long.*  The platform only tells a site which counter and which identifier to use.  Retention, and who can reach the counter's own dashboard, are set in the counter.

**Where this template does not reach.**  A group that builds its own forms, embeds outside services, collects survey responses, or holds data about research participants has left the data story told here.  The service offering already says the host [must not store regulated or restricted research data without separate review](service-offering.md); this notice assumes that rule holds.  If it is relaxed for any site, that site needs its own notice and its own review.

**Keep it true.**  The sentences marked **(planned)** or **(proposed)** are promises the platform has not yet kept.  The honest alternative to a notice that is slightly ahead of the build is one that is slightly behind it.  When a planned item ships, move it out of the bracket and change the date at the top.
