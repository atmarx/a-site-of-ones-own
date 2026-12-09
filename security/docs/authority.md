# Who may decide what

**State** built, except where a line says otherwise · **Checked against** `acb6fa8` · 8 December 2026

Every setting, button and nightly job on the platform is sorted by one question: who has the standing to say this.  There are three answers, and most of the controls in this record exist to stop one of the three speaking for another.

The idea is borrowed from work on research data, where it sorts the fields of a record by who is able to answer them.  It is stretched here, on purpose, to the running of a website.

## Three authorities

| Authority | What is theirs to say | How they say it |
|---|---|---|
| **The group** | What the site says, and who in the group writes it | Their own WordPress, as Editors |
| **The institution** | Whether a site may be seen today.  What everyone who signs in agrees to.  How long a stranger's message is kept.  What software a site may run.  Who looks after which units | The hosting team's tools at the host; the desk, for asking |
| **The computers** | Whatever can be worked out or checked without asking anyone: that patches are on, that the rules are in place, that a second copy exists, that one site cannot read another | Nightly jobs, which ask nobody |

## Two rules that keep them apart

**AUTH-1.  A job does not make a person's decision.**  No job decides that a site should be taken out of view.  A person does, with a reason, and both are written down.

**AUTH-2.  Asking is checked before it is done.**  When somebody asks for something through a web page, the page writes the request down and stops.  A job on the host checks that it is theirs to ask, by rules the page cannot change, before anything happens.

## Roles

| Role | Can | Cannot |
|---|---|---|
| **Visitor** | Read a site that is in view.  Send a message through its form | Anything else |
| **A site's owner** (Editor on their own site; one per site, on the host's record) | Write, edit, publish, upload.  Read messages sent to the site.  Ask, at the desk, for someone to be let in as an approver or a proposer, or taken off | Install or edit code.  Change anyone's role from the site itself.  Release a hold on their own site.  Open the site to search engines.  Add a name for the site |
| **An approver** (Editor on that site) | Write, edit, publish, upload.  Read messages sent to the site | Everything the owner cannot, and let anyone in or take anyone off |
| **A proposer** (a role of the platform's own) | Draft pages and posts, edit drafts, upload, send for review | Publish.  Edit anything already published.  Read messages sent to the site |
| **Desk reader** (any account on the desk site) | See their own sites and the sites under the units they are named on, and how each stands.  Ask for a site | Ask for a hold |
| **A newcomer** (anyone the sign-in service knows, on a host whose desk door has been opened) | Be given a reader's account on the desk at first sign-in.  Ask for a first site | See anyone's site.  Decide whose a site will be: the hosting team does, at the request |
| **Desk Editor** | The same, and ask for a hold, or for the release of a hold the desk placed, on those sites | Close a site.  Act on a site outside their units.  Release a hold placed at the host.  See what the night found that reads like a break-in |
| **The hosting team** (root on the host) | Everything | Nothing is withheld; see P-8 in the [system description](system-description.md) |
| **The nightly jobs** (root, on a timer) | Patch.  Put back what has moved.  Back up.  Look at each site's files.  Decide what the desk asked | Take a site out of view of their own accord |

Not built: a second person who may let people in on the owner's behalf, and any way for an overseer to be let into a site for a limited time.  Both are listed under [what is not built](what-we-dont-claim.md).

## What each decision leaves behind

| Decision | Record | Kept |
|---|---|---|
| A hold placed or released | One root-only list: which site, why, who asked, when | Rides in the backup; a held site stays held through a restore |
| What the desk asked, and what was decided | Shown on the desk to those shown the site, and reported the way a failed job is | On the host |
| Somebody accepted the terms | The version and the time, beside their account.  A signal with no name; a root-only line with the account | The line, thirty days |
| A role changed, an account removed, code changed | A signal with no name, and a root-only line with the accounts | The line, thirty days |
| Somebody was named on, or taken off, a unit of the tree | One logged change at the host | The host's log |
| Somebody was let in to a site, made its owner, or taken off | The host's record of who stands where, and one logged line saying who asked | On the host; carried with the site through a rename, removed with it |
| Somebody asked for a site, and what became of it | The request, kept by root.  Shown to whoever asked | On the host |
| Somebody confirmed copying the backup key | Who and when.  Never the key | On the host; not restored by a rebuild |

## Limits

- **AUTH-L1.  Root leaves no record of its own.**  A person with root can act on every site, and what they did is in the host's ordinary logs and nowhere else.  The platform adds no second pair of eyes.
- **AUTH-L2.  Who is given which role is a decision, not a mechanism.**  The platform enforces what a desk Editor may ask.  It does not decide who should be one.
- **AUTH-L3.  Leaving the institution removes nobody.**  Who may edit a site is the site's own list.  Somebody has to take a name off it.
