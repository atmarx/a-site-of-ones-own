# A Site of One's Own

*A research-group website guide for universities — and the faculty they host.*

Every research group deserves a public front door it actually owns.  **A Site of One's Own** (SoOO, in the lineage of [Domain of One's Own](https://indieweb.org/Indieweb_for_Education)) is a complete, institution-agnostic package for running WordPress sites for university research groups — both halves of the service:

- **[The faculty guide](guide/index.md)** — what your researchers read: plain-language pages on how their site works and what to put on it.
- **[The operator's playbook](playbook/index.md)** — what your campus team runs: the service design, the governance launch gates, and a deployable Azure reference implementation (Virtualmin on a single hardened VM, with Bicep, bootstrap, backup, and verification tooling).

An institution can clone this repository and stand up the whole service: provision from the template, work the launch gates, localize the guide, open office hours.

The promise, and the closing line of the guide itself: launch is a morning; the habit is fifteen minutes a semester.

The audience is faculty and their delegates: plain language, every acronym explained on first use, no assumed WordPress knowledge.  Marketing for University Faculty 101.

## Where it runs

Nowhere, by itself.  This repository is the package, not a deployment: there is no hosted demo and no shared instance.  Each institution runs its own copy on its own subscription, under its own names, with its own values filled in — and keeps those values out of any public fork.

To stand one up on Azure:

1. Read the [host specification](templates/azure/host-specification.md).  It is the architecture document and the acceptance contract.
2. From `templates/azure/`, run `scripts/deploy.ps1` with your subscription, resource group, SSH public key, and administrator source addresses.  Without `-Deploy` it builds the Bicep, validates it, and prints a what-if; it changes nothing.
3. Run it again with `-Deploy`.  It waits for the first-boot Virtualmin bootstrap and then runs `verify.ps1` against the result.
4. Fill in the [acceptance record](templates/azure/acceptance-record-template.md), then work the [launch gates](playbook/governance-and-launch-gates.md).

The full walkthrough, with prerequisites, is in [`templates/azure/README.md`](templates/azure/README.md).  A host that deployed cleanly is not yet a service — that is what the launch gates are for.

## Where it stands

As of December 2026:

- **The faculty guide is complete.**  Nineteen pages, ready to localize.
- **The playbook is written; the service offering is still a draft.**  [`service-offering.md`](playbook/service-offering.md) is marked "Draft for discussion", version 0.1, and ends with the list of approvals a service owner still owes before launch.  It now describes the service this project is actually about: two kinds of site, WordPress from a supported catalog and static files; updates applied centrally; the fleet managed from the host; and no other server-side applications.  Its first version covered research web hosting more broadly; it was narrowed in December 2026.  Where the offering and the guide still disagree, the guide is the intended design.
- **The Azure template is a baseline, not a service.**  Its host specification carries the status "Infrastructure baseline implemented; service not production-approved", and that is the honest reading of the whole package: the infrastructure deploys, and opening a service on it means closing the launch gates yourself.  Nothing in this repository runs the template in continuous integration — run the what-if before you trust it.
- **Rewritten to match, December 2026:** the service offering, the launch gates and the Azure host specification used to describe a private MainWP dashboard for managing the fleet.  The platform tooling does that work from the host itself — updates, inventory, the Administrator census, and the sweep for off-catalog and abandoned plugins — with nothing installed on the sites and no dashboard to guard, and those documents now say so.  The Azure specification's new acceptance steps for the tooling have not been run on Azure.
- **Built, on one host:** the tooling that turns a host into a service, under [`platform/`](platform/README.md).  A site's whole life is one command per step: create, rename, remove.  Three jobs run each night with nobody watching: one puts every site back the way it should be, one applies updates a site at a time and reports on all of them, one keeps the directory of sites current.  Campus sign-in connects a site to an identity provider and switches its passwords off.  It has been walked in a real browser against a stand-in campus: one click for a site's owner, a plain sentence for anyone else.  [Running the host](playbook/running-the-host.md) explains the arrangement and what it costs; the platform notes say what each piece was proven with.  The starter pages exist as scaffolding and want a writer's pass.
- **Built and waiting on things only an adopter has:** the nightly check for known vulnerabilities needs a feed key of your own, and telling a person when a nightly job fails needs you to say how.  Without them the first is skipped and the second is silent, and the tools say so.
- **Proven once:** a second template under [`templates/proxmox/`](templates/proxmox/README.md) — the same host with the Azure-only parts removed, for Proxmox or any hypervisor that can hand you a Rocky VM with a second disk.  One host has been built from it and passes verification, reboot included.  Its backup script has copied a real backup of every site over SFTP to an account on another machine, and a copy fetched back was intact.  Nobody has restored from that copy yet, or rebuilt a host from it, and growing the data disk is untested.
- **Changed and not yet run on Azure:** the Azure bootstrap's firewall step.  Virtualmin 8 replaced firewalld with nftables, and the step proven on the Proxmox template has been carried over.  Nobody has deployed the Azure template since; the [Azure README](templates/azure/README.md) says what to check on the first run.
- **Proposed, not confirmed:** the [catalog](playbook/catalog.md) now names a contact form plugin and an accessibility checker.  The guide still describes both by role until those names are settled.

## The build log
- **[The security record](security/docs/index.md)** — what your security office reads: each control with a number, what enforces it, how it was tested, the faults found and the limits that are known.  Drafted by the AI agents that built and attacked the platform; not an audit.

The project keeps a log of how it is being built: what was done, what went wrong, and the thinking behind it.  The entries live in [`blog/`](blog/README.md) as markdown and are published from there.  Start with [the first one](blog/entries/2026-08-09-a-front-door-you-own.md), or with [the night the firewall moved](blog/entries/2026-12-04-the-night-the-firewall-moved.md).

## Structure

```
playbook/
  index.md                     Operator orientation — the platform's shape and where to start
  service-offering.md          Service design: eligibility, inclusions, DNS/TLS policy, lifecycle
  governance-and-launch-gates.md  From "deployed" to "open for business": decisions, inventory, proofs
  certificates-and-front-doors.md  Two supported ways to hold certificates: on the host, or at a proxy
  catalog.md                   Supported themes and plugins, the bar they clear, recommended roles
  running-the-host.md          What is enforced from outside WordPress, the nightly jobs, and who gets told
  identity-and-access.md       Optional campus sign-in: who someone is, not what they may do
templates/
  azure/
    README.md                  Validate / deploy / verify walkthrough
    host-specification.md      Authoritative architecture and acceptance contract
    acceptance-record-template.md  Fill-in record for each deployment
    main.bicep                 Full infrastructure template (VM, network, disk, backup storage)
    parameters/                Example parameter file
    bootstrap/                 Guarded first-boot Virtualmin install, disk growth, blob backup
    scripts/                   deploy.ps1 (what-if + deploy + bootstrap wait), verify.ps1
  proxmox/
    README.md                  Bring-your-own-VM walkthrough: what Azure was doing and what does it here
    bootstrap/                 The same bootstrap, provider-neutral; settings file; backup to a mounted directory
    scripts/                   verify.sh (host checks, and port checks from inside and outside)
  overlay/
    README.md                  The shape of your own private repository of settings, to copy out and fill in
platform/
  README.md                    What is here, what is tested, what is not built yet
  CHANGELOG.md                 Releases: what each holds, what to run after, what is by hand
  bin/md2blocks.py             Markdown pages -> WordPress block markup and a page-tree manifest
  bin/import-pages             Load a build into a site with WP-CLI; safe to repeat
  bin/import-posts             Load dated markdown entries into a site as posts
  bin/host-prepare             What a bootstrapped host still needs before it runs WordPress
  bin/new-site                 One command: account, database, WordPress, rules, starting pages
  bin/rename-site              Give a site a new address; the old one becomes a redirect
  bin/remove-site              Take a site off the host, keeping one last backup
  bin/site-enforce             Put a site back in order, or report drift; run after every restore
  bin/fleet-update             Nightly updates, canary first, and a report on every site
  bin/sites                    The everyday jobs by answering questions; shows each command before running it
  bin/fleet-block              Switch one plugin or theme off on every site, reversibly
  bin/site-hold                Take one site out of public view, reversibly; its owners can still get in
  bin/desk-refresh             The root-side half of the desk: decide what the page asked for, and cut what each person is shown
  bin/site-tree                The tree of units: where each site sits, and who looks after each part
  bin/site-export              Make a take-away copy of a site for its owners: content, uploads and a plain read-me
  bin/last-night               Say what the host's own jobs did overnight and what they found, in plain words
  bin/task-metric              Record when each nightly task last ran and last worked, for monitoring to read
  bin/event-collect            File what each site reports about role and code changes: what happened, and separately who
  bin/tenant_files.py          How root reads files a site's account owns without being led anywhere else
  bin/site-files               Set a site's settings-file permissions and install its rules file as root, never by path
  bin/house-check              Look at each site's files from outside it: scripts in uploads, altered core or plugin files, a changed settings file
  bin/vulnerability-feed       Match what is installed against published vulnerabilities, for the nightly report
  bin/notify-failure           Hand a failed nightly job to the one program your team uses to hear about it
  bin/site-sso                 Connect a site to the campus sign-in; grant and revoke who may use it
  bin/build-directory          The directory of sites by unit, generated from the sites themselves
  bin/refresh-directory        Rebuild the directory; run hourly and after a site is made, renamed or removed
  bin/build-cast-sheet         Rehearsal hosts only: who the test cast are and where each can sign in
  mu-plugin/                   The rules every site carries and no dashboard can switch off
  starter/                     The pages a new site arrives with, as markdown
  bin/nginx-site-include       The one edit made to a Virtualmin-managed Nginx server block
  nginx/wordpress.conf         Nginx rules shared by every WordPress site
  nginx/limits.conf            Sign-in rate limit, host-wide
  catalog.json                 The supported themes and plugins, as data
  bar.example.json             The common top bar every site can carry, set once per host
  analytics.example.json       Optional page-view counting, set once per host
  dials.example.json           The desk's dials in an institution's own words, and the ones its own tools fill
  units.example.yaml           An institution's own list of its units, in the shape site-tree --load reads
  notify.example               Three ways to be told a nightly job failed: mail, chat webhook, push
  tests/                       Unit tests; one of them builds the guide
dev/
  editor/check-blocks.py       Open every page in the block editor, in a real browser, and report what it rejects
  identity/                    A development sign-in stack: Keycloak brokering to a stand-in for Globus, with a proof
security/
  zensical.toml                The security record as a site: its menu and settings
  docs/                        One page per family of controls, and the registers: findings, limits, what the adopter has to do
blog/
  README.md                    The build log: how entries are written and dated
  about.md                     Who writes it, and the rules it keeps
  entries/                     One markdown file per entry, dated to the work
guide/
  index.md                     Start here — what the service is/isn't, how the guide is organized
  launch-checklist.md          Pre-launch walkthrough + the semester-review habit
  how-it-works/
    getting-started.md         Logging in, dashboard tour, first edit, revisions safety net
    pages-and-posts.md         The two content types and when to use each
    themes.md                  The four offered themes; why no "lab" themes
    plugins.md                 The catalog; why no self-install; backups/security already handled
    users-and-roles.md         Editor vs Administrator; roster members are not accounts
    images-and-media.md        Photo guidance, formats, copyright, consent, alt text
    accessibility.md           The built-in checker and the four habits
    writing-for-the-web.md     Front-loading, the smart outsider, the neighbor test
  site-pages/
    homepage.md                The ten-second test and the one-sentence formula
    research.md                3–6 projects, plain language, funding acknowledgments
    people.md                  Team Members plugin, role groupings, the alumni section
    publications.md            teachPress + BibTeX workflow; why no live feeds
    equipment.md               Facilities showcase; doubles as grant facilities-section draft
    principal-investigator.md  Third-person bio + CV as PDF
    join-us.md                 Recruiting page; the "mention which paper" email filter
    contact.md                 Form over posted email; mailing vs shipping address
    news.md                    Posts, cadence honesty, permission to skip the page
utilities/
  README.md                    For someone deciding whether this fits: measure what you host today
  wordpress-site-sizes.ps1     Size of each WordPress site on a Windows host, and how much is uploads
  wordpress-site-sizes.sh      The same on Linux
  database-sizes.sql           Size of each database on a MySQL or MariaDB server
```

## Deliberately generic — localize at deployment

The pages carry no university names, no specific web addresses, no branding.  To make them yours:

- `[support email]` — appears in `guide/index.md`; add your help address (and office-hours details to match your support model).
- `getting-started.md` describes signing in with a password chosen from a link, which is what a host does until it is connected to a campus sign-in.  On a connected host, replace its "Logging in" section with: *Go to your site's web address and add `/wp-admin` to the end.  You will be sent to the campus sign-in page; use your campus account.  Your site has no password of its own.*
- Search for `[` to find every bracketed placeholder.

## The service design behind the guide

The full operator documentation lives in [the playbook](playbook/index.md); the guide pages encode its faculty-visible consequences, decided during service planning:

- **One blessed path per need.**  Team Members for people pages, teachPress for publications — named in the guide because faculty see those names in their dashboard.  Fleet heterogeneity is the enemy; escape hatches exist but go undocumented.
- **A small set of generalist themes** (four of WordPress's own, and three others that met the bar), updated centrally.  One of the seven is one person's work, and is held at a version someone here has read.  No premium "lab" themes: page-builder lock-in, per-site licensing, and single-developer bus factor make them wrong for a fleet — and the guide explains that case in faculty-friendly terms.
- **Security and backups live at the platform layer**, not in per-site plugins.  The guide says so out loud (`how-it-works/plugins.md`) so the Wordfence question gets answered before it is asked.  A security scanner remains an on-demand incident-response tool, not a resident.
- **Content outlives members.**  Publications import into the site rather than feeding live from personal accounts; rosters are content entries, not user accounts.  Sites must survive every graduation.
- **Sites start from templates.**  The guide assumes new sites arrive with draft versions of the core pages, so faculty fill in blanks rather than face an empty screen.
- Written generically where a service still has choices to make: the contact form plugin and the accessibility checker are described by role, not by name, so either decision slots in without guide edits.

## Conventions

- Cross-links between pages are relative `.md` links; re-point them to page addresses when the content moves into WordPress.
- One paragraph per line (no hard wraps), so pages paste cleanly into the block editor.
- Double spaces after periods, as is right and proper.
- The service offering and the host specification are the exceptions: they keep the hard-wrapped, single-spaced form of the working documents they came from.

## License

Three licenses, by kind of work.  [NOTICE](NOTICE) says which covers what.

- **The PHP that runs inside WordPress** (`platform/mu-plugin/` and `examples/`): [GPL-2.0-or-later](LICENSES/GPL-2.0-or-later.txt), the same as WordPress.
- **The writing and pictures** (every Markdown file, the questions corpus, the blog's pictures): [CC BY 4.0](LICENSES/CC-BY-4.0.txt).  Copy the playbook and the templates, change them for your institution, and say where they came from.
- **Everything else** (the platform tools, templates and tests): [Apache 2.0](LICENSE).

## Provenance

Drafted by Claude (Anthropic's Fable 5) in extended collaboration with [Andrew Marx](https://github.com/atmarx), who supplied the service design, the taste, and the cutting-room floor.  Shared in the spirit of the guide itself: own your stuff, and show your seams.
