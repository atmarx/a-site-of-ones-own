# Terms of Use — Template

The agreement between a hosting team and the people who own and edit research group sites: what the service gives, what it asks in return, and what happens at the edges — a site that breaks the rules, an owner who leaves, a site nobody wants anymore.

Same warning as the [privacy notice](privacy-notice-template.md): this is a draft from people who run the platform, not legal advice.  Counsel adapts it.  Text outside `[square brackets]` follows the [service offering](service-offering.md) and what the platform actually does; bracketed text is yours to supply, and `grep '\['` finds all of it.  Lines marked **(verify)** are things the repository cannot know about your deployment.

The principle behind the draft: **the rules should be the ones a faculty member would write for themselves** if they were running the service.  Short, specific about the things that go wrong, and clear that a hold is a fix-it step, not a punishment.

Checked against the platform: 2026-12-05.

---

## Terms of Use for [Service Name]

**Who these terms are from:** [Institution Name], through [hosting team name].  **In effect since:** [date].  **Questions:** [contact].

### 1. What this is

[Service Name] runs websites for research groups on shared infrastructure.  Each site gets its own address, its own certificate, nightly off-site backups, and central software updates.  It is shared hosting on a single machine: sites are kept apart from one another, but this is not a dedicated server, and it is not built to stay up through a hardware failure.  After a failure the service is restored from backups; the target is [RTO — decide and state it, or say "no promise"].

It is **not** for regulated or restricted research data — human-subjects data, controlled-access datasets, protected health information, export-controlled material.  Hosting any of that here needs a separate written review first.  If you are unsure what category your data falls in, ask before you publish, not after.

**Whose words these are.**  A group's site is written by the group, by its owner and the delegates the owner has chosen, and not by [Institution Name]'s communications or marketing staff.  What a site says, including any view it expresses, is the group's and not the institution's.  The institution does not read a site's pages before they are published.  It can act on them afterwards through a hold (section 6).  Owners do not present a site as the institution's own voice, and do not use the institution's name or marks in a way that suggests it is.  **(Visitors never see these terms, because only people with accounts accept them.  The sentence a visitor needs, "A research group's own site.  Its pages are written by the group.", belongs in the site bar and on the directory's [page about these sites](directory-notice-template.md), which the bar links to; see [publishing your terms](publishing-your-terms.md).  These terms carry the owner's duty and the institution's reservation of its right to act.)**

### 2. Who may have a site

A site has one **owner**: a current faculty or staff member of [Institution Name], who is accountable for it.  Students, postdocs, and outside collaborators can edit a site as **delegates**, but only because an owner added them.  The owner can add and remove delegates at any time [by adding them to a group — **(verify)** describe your actual mechanism].

Owners are responsible for what their delegates publish.  Choose delegates the way you would choose who speaks for your lab.

**Who can see a site.**  An owner chooses whether a site is public, limited to campus networks, or limited to signed-in people, and can narrow the choice at any moment.  Widening to public is a deliberate act.  A "campus networks only" setting keeps casual outsiders away; it is a convenience, not a security control, because guest wifi, visitors and shared addresses can look like campus.  It is never a reason to put restricted data here.  **(proposed — the visibility setting is not built; delete this paragraph until it is.)**

**Outside collaborators.**  An owner may admit a collaborator from another institution through the federated sign-in, by adding them to the site's group.  They are bound by these terms the same way anyone with an account is: by accepting them at first sign-in, and again each year and whenever the terms change.  Their name and email come from their own institution, and their access ends when that account does.  The owner answers for who they have admitted.  **(proposed — not built.)**

**Student listings.**  If the institution offers students a listing on their department's page, it is a separate arrangement with its own short terms, because the owner there is a student, not faculty or staff.  It rests on the student's own informed choice, a revocable license to display the work, and a lapse twelve months after the last sign-in.  [Write those terms once counsel has settled the open questions on student listings.]

**Accepting these terms.**  Everyone with an account accepts these terms and the privacy notice before the dashboard opens: the first time they sign in, whenever a new version is published, and once a year.  Until they have, they cannot use the dashboard or the editor; public pages are unaffected.  Accepting is per site.  [Counsel: confirm that a click-through at sign-in is enough to bind employees, students and outside collaborators alike.]

### 3. What owners agree to

- **Keep the site yours.**  The owner answers for the site's content and its upkeep.  A site with no responsive owner can be put on hold and retired (see section 7).
- **Do not publish what you do not have the right to publish.**  That includes photographs you did not take or license, other people's text, and other people's data.  The faculty guide's [images page](../guide/how-it-works/images-and-media.md) says how to avoid the usual mistakes.
- **People in photographs and on pages.**  Ask before you publish a photo or personal details of anyone, and take particular care with students.  Whether a student's name, image, or work may appear is decided by [the institution's policy on student information — cite it; counsel checks how student education-record law applies to a lab page].  A student who asks to be taken down is taken down promptly, and the owner does not need to ask why.  [State the turnaround.]
- **Accessibility.**  Pages should be usable by people with disabilities: alt text on every image, headings in order, links that say where they go.  [Name the standard the institution answers to and the date it applies from, in one sentence — counsel supplies both; see [the card](../questions/q-rules-accessibility-standard.md).]  If a page is hard to use, tell [contact for barriers — the institution's own ADA coordinator or accessibility office, if it has one], and a person will answer in [number] working days.  The accessibility checker built into the editor is there to help; see the guide's [accessibility page](../guide/how-it-works/accessibility.md).
- **Do not collect data you have not told people about.**  A form that gathers more than a contact message, an embedded survey, a map or video from another provider — each can collect information about visitors.  Say so on the page.  The platform's own data practices are in the [privacy notice](privacy-notice-template.md).
- **Do not do what a shared host cannot allow.**  No bulk mail, no running network services, no cryptocurrency mining, no long-running computation, no attempts to reach other people's sites or the host itself.
- **Use what is supported.**  Themes and plugins come from the [catalog](catalog.md).  The team can add one on request when there is a real need; installing your own outside the catalog is not permitted **(proposed — the platform flags such plugins in its nightly report but does not block them; confirm the policy you want)**, because every unsupported plugin is a hole in a machine shared with everyone else.  Premium themes and page builders are not supported.
- **Tell us.**  If you think a site has been compromised, or you have left, or a delegate has, say so.  [Contact.]

### 4. What the service agrees to

- Keep the host patched, the sites updated, and the backups running.
- Watch the platform for compromise, and **not** watch the people on it.  The [privacy notice](privacy-notice-template.md) says exactly what is observed.
- Tell owners before planned disruptive maintenance.  Planned work happens [overnight on weekends — **(verify)** your actual window].  Emergency work does not wait for a window, and the team reserves the right to do it.
- Tell owners, with a reason they can read, whenever a site is put on hold.

The service is offered as is.  [Counsel supplies the warranty disclaimer and limitation language your institution uses; this draft deliberately leaves it blank.]

### 5. Copyright and takedown

If someone believes material on a site infringes their copyright, they send notice to [the institution's designated agent — **counsel: confirm the designation exists and is current; in the US it must be registered with the Copyright Office for the institution to claim the statutory safe harbor**].  The team removes or disables the material promptly, tells the owner, and handles any counter-notice under [the institution's procedure].  An owner who is the subject of repeated notices can lose the site.

Material the owner wrote, or has the right to use, is the owner's.  [State plainly who owns research content, site design, and the site's name — usually the institution's intellectual-property policy answers this; cite it rather than restating it.]

### 6. Putting a site on hold

The team can put a site on hold when it appears compromised, is distributing something harmful, is abusive, or has no owner who responds.  A hold replaces the public site with a short notice and a reason.  **Owners can still sign in and fix the problem.**  Nothing is deleted.  When the cause is fixed, the hold is released.

[Decide whether a site that presents itself as the institution's official voice is a ground for a hold.  This draft does not add one, and does not make the institution's disagreement with what a group says a ground.  A hold for that reason would contradict the statement above that the institution does not review pages, and counsel should say how it sits with academic freedom and, at a public institution, with free-speech law.]

For an active security or abuse incident the team can do this immediately and without notice.  For anything else it will [tell the owner first and wait N days — decide].

### 7. When an owner leaves, or a site is no longer wanted

- **The owner leaves the institution.**  The site must pass to another eligible owner.  The team asks [N days before the departure or, if it learns later, as soon as it learns].  If no one takes it, the site is [put on hold, then retired] after [notice period — decide].
- **A delegate leaves.**  Their campus account closes and their access ends on its own.  Their name stays on what they wrote unless they ask otherwise.  **(verify against your deployment's sign-in mode; with local accounts, offboarding is a manual step.)**
- **A site is closed.**  The team makes a final backup, removes the site, and keeps the backup for [N days] so that a mistake can be undone.  The address can [redirect to a successor page for N months / return an error].  After the backup expires, the content is gone for good.
- **A death or an extended absence.**  [Decide how the institution treats a site whose owner can no longer act.  This is rare and human; write it before you need it.]

### 8. Changes

[How and when these terms change; how owners are notified; what continued use means.]

---

## Notes for the person adapting this

**What this draft leaves for counsel.**  The warranty and liability language; the copyright agent; student-record law; how accessibility law applies to your institution; open-records and legal-hold handling of site content and backups; whether any of this binds delegates who are not employees (a postdoc is; a collaborator at another university may not be), and what click-through or sponsorship step makes it bind them.

**What it leaves for your service owner.**  Every number: notice periods, retention, the maintenance window, the turnaround on a takedown.  The [governance page](governance-and-launch-gates.md) lists these as launch gates for a reason.  Fill them in and record who approved them.

**What is deliberately not in it.**  A long list of prohibited content.  The service-offering rules about shared hosting are specific because the risks are specific; a general list of prohibitions is usually a copy of the institution's existing acceptable-use policy, and it is better to point at that than to restate it.  [Link your acceptable-use policy here and delete this note.]
