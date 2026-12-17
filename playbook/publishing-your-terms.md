# Publishing Your Terms and Privacy Notice

The platform will not ask anyone to accept anything until a file on the host names two published pages.  This page is the work between the [two templates](terms-of-use-template.md) and [that file](first-sites.md): what to fill in, what to delete, what to check on a live host, and who has to say yes.

The templates are drafts to adapt, not documents to publish as they stand.  Published as they stand, they would contain square brackets and promises about features your deployment may not have.  Not legal advice; your counsel reads the result.

## 1. Fill in every bracket

`grep '\[' playbook/terms-of-use-template.md playbook/privacy-notice-template.md` finds them.  Each is a decision, and most have an owner:

| What | Who decides |
|---|---|
| Institution and service names, contact address, effective date | Service owner |
| Retention periods: logs, page counts, backups, hold records, the change record | Service owner, with counsel |
| Notice periods: non-emergency holds, ownerless sites, closure | Service owner |
| Maintenance window and the recovery target | Service owner and hosting team |
| Warranty and liability language | Counsel |
| Copyright agent, takedown procedure | Counsel |
| Student-information policy, accessibility standard (the [card](../questions/q-rules-accessibility-standard.md) has what we read in the rule, and a recommendation) | Counsel |
| Your rights section of the privacy notice | Counsel; it is the most jurisdiction-dependent page in the set |

The same decisions are the open cards in [`questions/`](../questions/), one question per card, so a meeting can walk them one at a time.

## The meeting: which questions come first

There are 48 cards in [`questions/`](../questions/).  Not all of them stand between you and the first sign-in.  Three people can settle what does in one sitting: counsel, the service owner, and someone from the security office.  Card ids are in `questions/q-<category>-<slug>.md`.  For what finished answers look like, read [a worked example](worked-example-northwinds.md): one fictional university's answers to the 16 and the 15, and what it put in each bracket of the two templates.

**Must be answered before the pages can be published (16).**  Four are lookups: a named document, a named person, or a number someone already knows.

| Who | Cards |
|---|---|
| Counsel | warranty language; records requests; rights requests; copyright agent *(lookup)*; accessibility standard *(lookup)*; content ownership and the acceptable-use policy *(two lookups: name the documents)* |
| Counsel and service owner | who may name students and show photos; who reviews a request to host restricted data |
| Service owner | the three notice periods (a non-emergency hold, an ownerless site, a closed site's grace); whether owners may embed outside content |
| Hosting team and service owner | how long page-view counts are kept; the counter's salt period; how long contact-form messages are kept |

**Read aloud and agree, or change (15).**  Each has a written recommendation; the meeting only says yes or edits it.  The security office's yes on *which events go to it* is the one that matters most.

*delegate binding by click-through; the acceptance record; the signal tiers; backup retention; the access-log number; the thirty-day change record; the maintenance window; unsupported plugins; a departed delegate's name; a student's takedown; the hold record; how a visitor learns the group's site is the group's voice; whether the owner's name goes on the directory's card; whether named unit staff see the names of the people on a site; how long the record of who named whom is kept.*

**Waits until the feature exists (17).**  None of it applies to a first cohort of research-group sites.  Do not publish language for these until they are built: the eleven student-listing cards, the five who-can-see-a-site cards, and the owner who can no longer act.  Do not hold the launch for them.

## 2. Delete what is not true yet

Each of these is marked **(planned)** or **(proposed)** in the templates.  A notice that promises more than the host does is worse than a short one.

- The terms paragraphs on who can see a site, outside collaborators, and student listings, until those features exist.
- The privacy notice's section on sites limited to certain viewers.
- The bullets on outbound connections, mail volume and content counts, until they are built.
- Anything else marked **(planned)**.  When an item ships, put it back and change the date at the top.

## 3. Check the facts on your own host

None of these can be read from the repository.

1. **Access-log retention.**  Read the rotation policy on the deployed host.  The reference host keeps about five to six weeks.
2. **The contact form.**  Submit a test and look at what is stored with the message: it should be the name, address and words typed, and no network address or browser name.  Then check the host has been told your retention number with `host-prepare --messages-kept`; until it is, nothing is ever removed and the notice must not print a number.
3. **The page-view counter.**  If you run one: its retention, and who has an account on it.
4. **Your sign-in mode.**  The notice describes campus sign-in.  If a site still uses local passwords, say that instead.
5. **Embeds.**  Look at your sites for videos, maps and surveys from other providers.  Check the publications plugin's settings for outside citation badges too.
6. **Where your signals go.**  The platform writes them to the host's system log under a fixed name.  Whether your security office sees them depends on whether you pointed a log shipper at that name.  Say which in the notice.
7. **How long backups really last.**  Read `BACKUP_RETENTION_DAYS` on the host; 0 keeps everything.  Final copies of removed sites are not pruned at all, so decide who deletes them and when.
8. **What a visitor is told.**  Visitors never accept the terms, so the line that a group's site is written by the group has to be where they are.  Set the bar's `notice` on the host to your institution's wording (a default: "A research group's own site.  Its pages are written by the group.") and link it to the directory's [page about these sites](directory-notice-template.md), which says the rest.  Publish that page the same way as the other two, and link it from the directory's foot; nobody accepts it, so it is not named in the terms file.  Check both links on a live site.  Once the terms file is on, the bar also carries "Terms" and "Privacy" at the right, small, as text: they come from the same file, so they cannot point somewhere the sign-in page does not.  Check those two as well, on a site and on the directory.
9. **People pages.**  If your catalog carries Labmates, keep the privacy notice's section on being listed on a People page, check what it says against the version on your host, and name the contact page that removals go to.  If it does not, delete the section.
10. **Listings added for an owner.**  If your host lists sites hosted elsewhere and lets staff add one for an owner, check that the owner's message and the confirmation page say what is kept and checked (the domain lookup, the certificate dates, a picture of the home page), because that confirmation is where the owner agrees to it.  Keep or delete the privacy notice's section on being listed for you to match.

11. **The accessibility statement.**  Optional under the federal rule, and we think worth having.  Fill in [the template](accessibility-statement-template.md), and delete the claims you have not checked on your host: it says what the platform's own checks covered and no more.  Publish it like the others, and put its address in the bar's file as `accessibility`; the bar then shows "Accessibility" beside "Terms" and "Privacy".  Nobody accepts it, so it is not in the terms file.  Name a person who answers a report of a barrier, and a number of working days; a statement that promises a reply nobody sends is worse than none.

## 4. Get the approvals, then publish

Counsel reads it.  The service owner approves every number.  Privacy officer or equivalent signs the notice, if you have one.  Record who approved what in the [decision register](governance-and-launch-gates.md), not in the page.

Publish both pages somewhere stable that needs no sign-in: the guide's site is a natural home.  Put their addresses, a version label, and the number of days before people are asked again into `/etc/research-web-hosting-terms.json` (see `terms.example.json` in the platform directory).  From then on, everyone with an account accepts both at first sign-in, on each new version, and once a year.

## 5. When to change the version

Changing the version asks everyone to accept again.  Do it when the change alters what you ask of people or what you do with their data: a new kind of record, a longer retention, a new party who sees something, a changed rule.  Do not do it for typos, links, or reworded sentences that mean the same.  If you ask for every correction, people learn to click through without reading, which defeats the point of asking.

Keep every published version, with its date, where you can find it.  The platform records which version a person accepted; only your archive can tell you what that version said.
