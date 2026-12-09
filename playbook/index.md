# The Operator's Playbook

The [faculty guide](../guide/index.md) is one half of A Site of One's Own — the half your researchers read.  This playbook is the other half: what the campus team decides, deploys, and promises so those faculty sites have somewhere solid to live.

It descends from a real deployment at a US university, de-identified for publication.  The technical details are kept intact; the institutional specifics are yours to fill in.  Treat it as a working starting point from people who have run this, not as compliance advice.

One honest note before you build: you can also buy this.  There are commercial services that will run an institutional version of essentially this model: an annual fee, your own virtual machine, their management layer, and years of experience behind it.  If you can get that budget approved, that is the proven path, and this playbook will still help you understand exactly what you're buying.  This project exists for the other outcome: the year the line item didn't survive, and your team decided to take the onus on itself.

## The case for a central service

The budget math here is strange, and worth naming before you make the pitch you will inevitably have to make.  Nobody blinks when a research group spends a few hundred dollars a year on hosting; forty groups doing it separately is invisible.  A single central line item for the same capability gets scrutinized — even at an entirely reasonable price.  And the corollary, familiar to anyone who has run this gauntlet: the same service built from an existing cloud subscription and staff time requires no purchase order at all.  Spend shaped like consumption and salary is invisible; spend shaped like a signature is not.  If you argue this service on hosting cost alone, you will lose to the invisible status quo every time.

Because the savings were never in the hosting.  They are in everything each group no longer has to do alone: choosing a platform, learning it, securing it, backing it up, and remembering it exists after the one student who ran it graduates.  Done well centrally, dozens of small, badly-maintained wheels become one well-maintained one — and even the wheel is not the point.  The value shows up as a consistent institutional presence instead of a patchwork of expired certificates and abandoned themes; as researchers who feel supported instead of left to fend for themselves; and as lab websites that help principal investigators recruit graduate students competitively in their fields — because a prospective student comparing labs sees the website before the science.

The cost of the platform is real and visible.  The value is larger, but only if the service is delivered well — which is precisely what the launch gates below are for.

## The pieces

- **[Service offering](service-offering.md)** — the service design: who can request a site, what the service includes and pointedly does not, hostname and DNS policy, certificates, responsibilities, lifecycle, and the decisions a service owner must approve before launch.  This is the document you adapt into your institution's own service description.
- **[Governance and launch gates](governance-and-launch-gates.md)** — the gap between "deployed" and "open for business": the decision register, the site inventory, backup proof, monitoring, runbooks, and the evidence your governance process will want back.
- **[Certificates: who holds them](certificates-and-front-doors.md)** — the two supported arrangements: each site's certificate on the host itself, or a reverse proxy in front holding them all.  Which one you use is decided by what your network allows, and the platform is told once, when the host is prepared.
- **[Running the host](running-the-host.md)** — what is enforced on every site from outside WordPress, the three jobs that run each night, who gets told when one fails (by default, nobody), the levers for a bad day, and what sharing one machine does and does not protect against.
- **[A second host, kept cold](a-second-host.md)** — for an institution with a second VM to spare: one name that carries every site, a second host rebuilt from the backups on a schedule so the restore is proven each time, the steps of falling back, and which of them have been rehearsed.
- **[Your own copy](your-own-copy.md)** — how an institution takes this without changing it: a fork held at one tag, a private overlay of settings, and the few secrets that belong in neither.  Which file says what, which are secrets, and how the pin moves.
- **[First sites](first-sites.md)** — the hour between a host that has passed verification and a host with something on it: putting the tooling on, then the guide, the main site and the directory, in that order and for stated reasons.
- **[The host's signals, for the people watching them](signals.md)** — every line the host writes when something changes how safe a site is: what it means, what an ordinary week looks like, which of the platform's own routines look the same, and the first move.  Written for a security team that has never seen the platform, with starter queries beside the Azure template.
- **[The runbook](runbook.md)** — the everyday jobs, for the person at the keyboard: one command that asks plain questions, shows the exact command it is about to run, and asks before running it.  Adding a site, adding and removing people, renaming, putting a site on hold, removing one.  No Virtualmin panel.
- **[The catalog](catalog.md)** — the supported themes and plugins, the bar an entry has to clear, which entries are on watch and why, and the roles we recommend for the people in a research group.  The same list is kept as data for the provisioning tools.
- **[Identity and access](identity-and-access.md)** — optional campus sign-in.  Signing in proves who someone is; each site keeps its own list of who may edit it; changes to that list are made where the platform can record them.  One command connects a site and switches its passwords off.  Built and tested against a stand-in campus, not yet a real one.
- **[Publishing your terms](publishing-your-terms.md)** — the work between the two templates and the file that asks people to accept them: what to fill in, what to delete, what to check on a live host, who has to approve.
- **[A worked example](worked-example-northwinds.md)** — one fictional university's answers to the questions the two templates raise, including where it says it has no policy.  Not advice; the shape of a good answer.
- **[Privacy notice](privacy-notice-template.md) and [terms of use](terms-of-use-template.md)** — drafts to adapt, written against what the platform actually collects and does.  Bracketed text is yours to fill; lines marked *planned* describe things not yet built.  Not legal advice; counsel reads them before anyone publishes.  A third, shorter page, [about the directory](directory-notice-template.md), is for the public who read the directory: whose words the sites are, and what is collected.
- **[Azure reference implementation](../templates/azure/README.md)** — a complete deployable template: Bicep, guarded first-boot bootstrap, backup and disk-growth tooling, deployment and verification scripts, and the [host specification](../templates/azure/host-specification.md) that serves as its architecture document and acceptance contract.

## The shape of the platform

One cloud VM running Virtualmin GPL (the open-source web hosting control panel) with Nginx, PHP-FPM, and MariaDB.  Each research site is a Virtualmin virtual server: its own Unix account, home directory, PHP-FPM pool, and database.  Sites get explicit DNS records (no wildcards), Let's Encrypt certificates, nightly off-host backups, and platform patching.  WordPress sites are managed from the host itself: tooling there updates every site nightly, keeps an inventory, and can switch a plugin off everywhere, with nothing installed on the sites and no separate dashboard to guard.

The design deliberately favors a small, understandable system over a high-availability platform: one VM, explicit names, boring components, guarded automation, and recovery through backups rather than redundancy.  For a fleet of research group brochure sites, that trade is the right one — and it is a trade, stated honestly in the documents rather than discovered during an outage.

Azure is the first reference implementation because that is where this was first built.  The service design is provider-agnostic; a Proxmox, OpenStack, or bare-metal implementation of the same contract would slot in beside it under `templates/`.  Contributions welcome.

## Where to start

Read the service offering to decide if this is the service you want to run.  Read the host specification to see exactly what you would be operating.  Then work the launch gates — they are the difference between hosting websites and running a service.
