# A Worked Example: How One Institution Answered

The [meeting list](publishing-your-terms.md#the-meeting-which-questions-come-first) names 16 questions that stand between a host and its first published terms, and 11 more with a written recommendation.  This page shows what finished answers look like.

**Northwinds is a fictional university.**  These answers were drafted by the person playing its compliance officer, so that a real institution can see the shape of a good answer, including the ones that say "we have no such policy."  **They are not legal advice, and none of them is a rule for your institution.**  Copying a fictional university's immunity sentence into your own terms would be a mistake.

Two marks appear on each answer.  **S** means the drafter would stand behind it as the example.  **C** means counsel should check it before anyone publishes anything like it.  Where the true answer was "Northwinds has not decided," the draft says so and names who must.  A gap named is better than a policy invented.

## Who Northwinds is

A Pennsylvania state-related university, treated as a Commonwealth instrumentality.  Three answers below (records requests, accessibility, warranty) turn on that.  If your institution is private, or in another state, those three change and the rest probably do not.

## The 16 questions that must be answered

| # | Question | Northwinds' answer | |
|---|---|---|---|
| 1 | Warranty and liability | Provided "as is" and "as available."  No promise of uptime or fitness for a purpose.  Nothing in the terms waives any immunity or defense of the University or the Commonwealth, and nothing agrees to indemnify.  Governing law is Pennsylvania.  An existing rule sends any indemnification or non-Pennsylvania venue clause to University Counsel before signature. | **C**: whether the immunity sentence is accurate for a state-related institution |
| 2 | Records requests and legal holds | Published content is already public.  Drafts, logs, contact messages and backups are institutional records and reachable by a records request.  Pennsylvania's Right-to-Know Law reaches state-related institutions only in part; Counsel confirms which part.  A legal hold is a written instruction from University Counsel, countersigned, and suspends backup expiry for the named site from the hold date.  **Gap:** Northwinds has no institutional records retention schedule, so the 30-day backup and 12-month message numbers are service numbers, not schedule entries.  Hosting can pin a site's backups on Counsel's instruction; a receipt for the hold itself (matter, both signatures, snapshot hash) is a feature the platform does not have. | **C** |
| 3 | "What do you hold about me?" | The Privacy Officer receives the request; the hosting team pulls the data.  Acknowledge in 5 business days, answer in 30 calendar days, extendable once by 30 with notice.  A student's education-record request follows FERPA's own clock.  Northwinds answers anyone who asks and promises no rights beyond what applicable law gives.  It does not claim a comprehensive state consumer-privacy statute reaches it; which laws reach visitors from elsewhere is Counsel's call. | **C**: which laws, for visitors from elsewhere |
| 4 | Copyright agent and takedown | **Role:** the University Counsel office, as designated agent.  A real institution registers a role-based address in the Copyright Office's directory under DMCA §512(c)(2) and renews it every three years.  **Northwinds is fictional and has no registration.**  The page should say what a real institution registers, not pretend one was made.  Takedown: notice, prompt removal, counter-notice path, repeat-infringer policy. | **S** on process; **C** on the citation |
| 5 | Accessibility standard | As a Commonwealth instrumentality, an ADA Title II entity.  The Department of Justice's web-accessibility rule (28 CFR Part 35, subpart H) sets WCAG 2.1 AA.  Its interim final rule of April 20, 2026 (91 FR 20902) moved the dates: April 26, 2027 for entities of 50,000 people or more, April 26, 2028 for the rest and for special district governments.  **We read those dates in the rule's own text on 2026-12-17.**  A suit by the National Federation of the Blind (D. Md., filed May 21, 2026) asks the court to put the old dates back; we found no ruling, so check before you print a date.  Northwinds' own target is WCAG 2.2 AA, stricter than the rule, and it applies to every lab site with no carve-out for being small.  Never audited, so the page says "target," not "conformant." | **S**; dates **C** |
| 6 | Who owns site content and the name | **Northwinds has no standalone IP policy for website content or domain names.**  The nearest are its open-source licensing and IP policy (software) and its technology-transfer office.  What it adopts: authors keep copyright in their scholarly writing and photographs and license the group to publish them; software and anything made on institutional resources follows the IP policy.  **The web address belongs to the University, never to a person.**  If a lab moves, the address stays with the department or its successor and Northwinds redirects. | **C**: needs a real IP policy behind it |
| 7 | Which acceptable-use policy to link | The Research Platform Acceptable Use Policy, linked, with no content list repeated in the terms.  **Gap:** there is no university-wide IT acceptable-use policy, and that one is scoped to research computing.  Security Operations with Counsel must decide whether to write one. | **S**, as an interim |
| 8 | Whose rule decides a student's name or photo | FERPA plus the Registrar's directory-information policy.  **Gap:** the Registrar's suppression list is known to exist, but its policy text was not available to the drafter; the Registrar supplies it.  Until then Northwinds adopts consent-first: the owner gets the student's own written or emailed consent before posting a name or photo, records it, and honors withdrawal.  A suppressed student may still choose to appear.  Owners never see the suppression list. | **C** |
| 9 | Who reviews a request to host restricted data | The Research Compliance office, by the institution's classification table.  The test: *would you publish this on the open web?*  If not, it does not belong on a web host.  A lab site holds Low-classified data only.  Medium goes to the institution's other research platform; High is on hold; Restricted routes to Research Security; human-subjects data also goes to Privacy.  Decision in 5 business days, and silence is a no. | **S** |
| 10 | Notice before a non-emergency hold | 14 days' written notice to the owner and the department head, with a reminder at day 7.  Owners can still sign in during the hold. | **S**; a number the service owner can change |
| 11 | Notice before an ownerless site is retired | 90 days from the departure date, with notices at 90, 60 and 30 days to the department head, who may name a successor.  The site stays up with a banner.  Northwinds' departure workflow covers storage, not sites, so this is new. | **S** |
| 12 | Grace period and redirect after closure | The checked final backup is kept 90 days.  The old address redirects to the department page for 12 months and is not reissued in that time, so a stale name cannot be taken over.  A legal hold overrides all of it. | **S**; hosting should confirm the storage cost of 90 days |
| 13 | Outside content that tracks visitors | Allow and disclose, with a forbidden list.  Allowed: privacy-preserving embeds (click-to-load, no-cookie variants) with a one-line note on the page.  Forbidden: advertising and cross-site trackers, session replay.  Anything collecting from human subjects goes through Privacy. | **S** |
| 14 | How long page-view counts are kept | Per-visitor hashes are discarded when the salt period rolls over.  Aggregate tallies are kept 24 months, then deleted.  Owners see their own site; hosting administrators see all; nobody else gets a site-by-site view. | **S** |
| 15 | The counter's salt period | Monthly. | **S** |
| 16 | How long contact-form messages are kept | 12 months, then deleted.  One addition: if a site uses the form to recruit for a study, the study's own protocol retention governs, through Privacy.  A hold overrides both. | **S** |

## The 11 recommendations: yes, or an edit

| Card | Northwinds' answer |
|---|---|
| Delegate binding | Yes, click-through; Counsel still confirms it is enough for non-employees.  **Edit:** an outside collaborator needs a named faculty sponsor, who is accountable for them. |
| Acceptance record | Yes: latest only, deleted with the account.  If Counsel expects to prove what a person agreed to in a given year, add history; the drafter does not expect that for lab sites. |
| Signal tiers | Yes, and every role change is reported, a student maintainer included.  **Security Operations has to agree to the tiers**; the compliance office cannot answer for that desk.  The notice must say whether a log shipper is actually pointed at the signal name. |
| Backup retention | Yes, 30 days.  **Add** to the notice: removal is immediate on the live site, and the backup copy ages out within 30 days. |
| Access-log retention | About six weeks, as built (weekly rotation, five kept).  State the real number after hosting reads the live rotation policy. |
| Thirty-day change record | Yes, 30 days, opened only for an incident. |
| Maintenance window | Yes.  Sunday early morning, Eastern.  Planned work gets 3 days' email notice; emergency work is reserved. |
| Unsupported plugins | Yes, no, with a fast route to ask. |
| A departed delegate's name | Yes, the name stays unless the person asks.  Removal follows the takedown clock. |
| A student's takedown | Yes, without asking why.  **5 business days.** |
| The hold record | Keep 7 years after release, matching the institution's seven-year choice (a Northwinds policy, not a legal floor).  The owner may read their own site's entries, except entries tied to an open investigation, which are withheld until it closes.  **C** |

## What stayed open, on purpose

Three answers are Counsel's and the drafter refused to invent them: how far the Right-to-Know Law reaches (question 2), which privacy laws reach visitors from outside the state (question 3), and whether the university needs an acceptable-use policy of its own (question 7).  A real institution has the same three questions, and they are the ones to bring a lawyer.

## What this example does not do

It answers the questions.  It does not fill in the two [templates](privacy-notice-template.md) sentence by sentence, and it settles nothing about the student-listing or who-can-see-a-site cards, which wait for features that do not exist yet.  Use it to see the shape of an answer, then write your own.
