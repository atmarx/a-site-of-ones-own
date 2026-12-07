# Research Web Hosting Service Offering

Status: Draft for discussion  
Version: 0.1  
Last updated: 2026-12-05  
Service owner: Research Web Hosting

## 1. Service Summary

Research Web Hosting provides a managed home for public websites that support university research. The service is intended for project, lab, center, instrument,
conference, and research-outreach sites that need conventional Linux web
hosting but do not justify a separately operated server.

Each site is created as a Virtualmin virtual server on a shared Azure Linux
host, and is one of two kinds:

- **A WordPress site**, built from the service's supported catalog of themes
  and plugins, with updates applied centrally by the hosting team.
- **A static site**, a folder of files with nothing running behind it, for a
  group that builds its pages elsewhere or already has them.

Sites receive HTTPS, their own account on the host, platform patching,
monitoring, and off-host backups.

The service does not host other server-side applications: custom PHP, other
content management systems, or a group's own code against its own database.
That is a decision about what one shared host can safely carry (Section 2.1),
not an oversight. A group that needs one hosts it on another platform and
links to it from its site here.

This is shared hosting on a single virtual machine. It is not a high-availability
application platform, a managed application-development service, or an
appropriate default for regulated or restricted research data.

## 2. Who Can Request a Site

Any current university faculty or staff member may request a site on behalf of an active research activity. A research computing or IT staff member may
also submit a request for the responsible research group.

Students, external collaborators, and affiliates may administer or contribute
to a site, but their request must be sponsored by a current university faculty or staff member.

Every site must have:

- An accountable service owner who is a current university faculty or staff member.
- A technical or content contact who can respond to security, maintenance, and
  renewal notices.
- A stated research purpose and an appropriate data classification.
- An agreed hostname and a plan for keeping the site's content current.

Requests are subject to a lightweight suitability, security, naming, and
capacity review. A request is not automatically approved merely because the
requester is eligible.

The following are not the intended use of this service:

- Personal home pages, course assignments, or general departmental websites
  without a research purpose.
- Commercial hosting or sites primarily operated for an outside organization.
- Sites containing regulated, restricted, export-controlled, or
  otherwise sensitive data unless separately reviewed and approved.
- High-availability, high-traffic, compute-intensive, or strong-isolation
  workloads.
- Anything requiring root access, containers, a custom network perimeter, or
  software beyond the two kinds of site described in Section 1.

### 2.1 Eligibility is the architectural control

The exclusions above are not housekeeping. They are what makes the shared-host
design sound.

Every site on this service shares one virtual machine, one web server, and one
database engine. Each site still has its own Unix account, document root,
PHP-FPM pool, and database with scoped grants. That is operating-system
tenancy: real, enforced, and adequate for what is hosted here. It is not a
kernel boundary per site, and it is not "no isolation" either. The trade is
made knowingly, and it rests on three claims about the service:

- **The content is public by intent.** These are research-group websites, not
  research systems. Isolation is a control bought in proportion to what it
  protects, and here it would protect material the service exists to publish.
- **The workloads are alike.** A container or a database engine per site earns
  its cost when tenants differ in runtime, dependencies, or lifecycle, or when
  the hosting contract promises separation. Sites here run one supported stack,
  so there is little for stronger isolation to separate.
- **Cost per site is a design constraint.** One host is materially cheaper to
  run, patch, and back up than an environment and a database engine per site.
  For a service an institution is meant to afford, that is the point of the
  design and not a side effect of it.

Because the architecture rests on those claims, the claims are the trigger for
revisiting it. If the service is asked to host any of the following, the
question is whether the architecture still fits, not whether an exception can
be granted:

- Anything that is not a public site: an intranet, a pre-publication dataset,
  or an application whose purpose is to collect or process personal data.
- A tenant whose content is embargoed, regulated, or export-controlled.
- Workloads that stop being alike: bespoke runtimes, or per-site software
  outside the supported set.

The separate review named above should normally end by directing such a
workload to another platform (see Section 9), not by bolting it onto this one.

## 3. What the Service Includes

The baseline offering includes:

- One Virtualmin virtual server per independently managed site.
- A separate Unix account, home directory, logs, and quotas, and for a
  WordPress site its own PHP-FPM pool and its own MariaDB database.
- Nginx hosting for the two kinds of site: WordPress from the supported
  catalog, and static files. A static site runs no PHP and has no database.
- A managed service hostname, a bring-your-own domain, or both.
- A Let's Encrypt certificate, issued using ACME HTTP-01, for every approved
  public hostname.
- For a WordPress site, editing through WordPress itself, with accounts for
  the people the owner names. Owners do not receive shell or file access to a
  WordPress site, and cannot install plugins or themes from the dashboard.
- For a static site, a way to put its files in place from approved networks.
  How those files arrive is still being settled; see the platform notes.
- Operating-system, Virtualmin, Nginx, PHP, and MariaDB maintenance by the
  hosting team.
- Nightly off-host backups and documented restoration procedures. Retention,
  recovery-point, and recovery-time commitments remain to be approved before
  production launch.
- Platform health and backup monitoring.
- For WordPress sites: a supported catalog of themes and plugins, and
  WordPress, plugin, and theme updates applied centrally by the hosting team
  (see Section 3.1).

The baseline does not include:

- Website design, content creation, application development, or routine CMS
  content administration.
- Server-side applications other than catalog WordPress, or themes and
  plugins outside the supported catalog.
- Scheduled jobs, outbound integrations, or databases for a group's own use.
- Domain registration fees or ownership of a requester's external domain.
- Authoritative DNS service on the Virtualmin host.
- Email boxes, email relaying, mailing lists, or DNS mail records.
- FTP, shell root access, dedicated IP addresses, or dedicated virtual
  machines.
- A web application firewall, automatic failover, or zero-downtime
  maintenance.

### 3.1 WordPress fleet management

WordPress sites are managed from the host itself. The hosting team's tooling
runs on the host as each site's own Unix account, below WordPress's sign-in.
Nothing is installed on a site to make it manageable: there is no management
plugin, no separate dashboard to host and guard, and no connection key that
reaches every site at once. The tooling is in this repository under
[`platform/`](../platform/README.md), and
[Running the Host](running-the-host.md) explains the arrangement and what it
costs.

Sites on this service cannot install or update code from the WordPress
dashboard. Themes and plugins come from the [supported catalog](catalog.md),
and the host applies updates. That makes the nightly job the only thing that
patches a site, so its health is a service commitment and not a convenience.

Each night the host:

- Applies minor WordPress releases and every plugin and theme update, one site
  at a time, starting with a site the hosting team owns. A site that answered
  before its update and does not answer after it stops the run. Major
  WordPress versions are scheduled by a person.
- Records an inventory of every site: versions, who holds the Administrator
  role, anything installed that is not in the catalog, and anything
  WordPress.org has withdrawn or that has gone a year without a release.
- Looks at each site's files from outside the site, for program code among
  the uploads and for changes to WordPress's own files.
- Puts each site's platform rules back if they have drifted.
- Checks installed versions against a vulnerability feed, when the adopting
  institution has supplied a key for one.

The hosting team can also switch a named plugin or theme off on every site at
once, reversibly, and can put a single site behind a holding page while its
owners still sign in to fix it.

The management plane is therefore the host's own administrative access, and
it is protected the way the host is: approved networks, named administrators,
and multi-factor authentication. Two consequences are accepted knowingly:

- A person with root on the host can act on every site. The administrator
  roster and its review are controls on the whole fleet, not only on the
  server.
- A site's files belong to that site's account, and that account may one day
  be under someone else's control. The tooling treats everything inside a site
  as untrusted input, and the platform notes say what that has been tested
  against.

## 4. Hostnames and Domains

### 4.1 Managed service hostname

Yes, the service should offer a hostname by default. The final parent domain
requires institutional DNS approval; an illustrative format is:

```text
<short-name>.sites.research.example.edu
```

The hosting team assigns the short name, avoids reserved or confusing names,
and records it in the service inventory. A managed hostname gives every site a
usable institutional address even when the research group does not own a
domain.

### 4.2 Bring-your-own domain

A requester may instead, or additionally, use a domain or subdomain controlled
by the research group or its DNS provider. Examples include:

```text
example.org
www.example.org
project.department.example.edu
```

The domain owner remains responsible for registration and for authorizing DNS
changes. Each approved name must resolve publicly to the service's static IPv4
address before HTTPS is issued and the site goes live. The hosting team will
provide the required record value and verify DNS, HTTP, and HTTPS.

One name is designated as the canonical hostname. Additional approved names are
normally configured as aliases that redirect to the canonical hostname instead
of serving duplicate URLs.

### 4.3 Explicit DNS for each site

Release 1 will not request or depend on wildcard DNS. Every managed service
hostname, bring-your-own hostname, and site alias requires an explicit public
DNS record as part of onboarding or migration. The normal record is:

```text
<approved-fqdn>.  A  <service-static-ipv4>
```

The DNS record is requested only after the name and site have been approved.
This makes the DNS change an intentional control point, provides a record of
each active name, and avoids sending arbitrary names in a service namespace to
the shared host. DNS records must be removed or redirected through the approved
retirement process when a site is decommissioned.

- Only inventoried and approved names are configured in Virtualmin.
- Requests with an unknown `Host` header are rejected or sent to a neutral
  service page; they must never fall through to another research site.
- The service inventory is the source of truth for assigned, reserved, and
  retired names.

### 4.4 Certificates

Let's Encrypt using ACME HTTP-01 is the standard certificate mechanism. The
hosting team requests a certificate through Virtualmin only after every
approved hostname resolves to the service and TCP 80 is publicly reachable.
Virtualmin then manages renewal for the configured site.

An institutional certificate service may exist at your university, but it is not the baseline for this shared service because the hosting team will not have ACME credentials with
certificate authority across the many institutional and externally managed DNS
names that sites may bring. HTTP-01 validates control through the individual
public website instead and therefore works consistently across those DNS
boundaries. An institutional certificate would require a documented exception,
including who owns issuance and renewal.

HTTP-01 cannot issue wildcard certificates, which is consistent with the
explicit per-site DNS and certificate model.

## 5. Why Sites Use Hostnames, Not URL Directories

The supported unit of hosting is a hostname, for example:

```text
lab-a.sites.research.example.edu
```

The service will not provision independent sites as URL paths such as:

```text
sites.research.example.edu/lab-a
```

Virtualmin does use a directory structure on disk. A top-level virtual server
normally stores content in `/home/<owner>/public_html`, and its sub-servers can
be stored below `/home/<owner>/domains/<hostname>/public_html`. That filesystem
layout does not make the sites URL-path based; Nginx still selects them by
hostname.

A path may be used by one site owner to organize the pages of the same site.
It is not offered as an independently owned or supported site: everything
below one hostname shares that site's identity, certificate, quota, access
controls, and failure boundary.

### 5.1 Migrating legacy path-based sites

A common legacy pattern -- one IIS server publishing many group sites as URL paths -- is a migration case rather
than a reason to reproduce path-based tenancy in Virtualmin:

```text
https://research.eng.example.edu/<department-slug>/<group-slug>/
```

Each independently managed group site should receive a new canonical FQDN, for
example:

```text
https://<group-slug>.sites.research.example.edu/
```

The legacy path should then issue an HTTP `301 Moved Permanently` redirect to
the new hostname. Redirect rules should preserve the remainder of a deep link
and its query string where practical, so that, for example:

```text
https://research.eng.example.edu/dept-a/group-b/publications/item.html
```

redirects to:

```text
https://group-b.sites.research.example.edu/publications/item.html
```

The transition should work as follows:

1. Inventory every legacy path, owner, canonical target, and content status.
2. Create and validate the new hostname-based Virtualmin site.
3. Test the old-to-new mapping with a temporary redirect before making it
   permanent.
4. Enable the `301` redirect only after content, deep links, and HTTPS have
   been verified.
5. Retain DNS and a valid certificate for `research.eng.example.edu` for as long
   as the compatibility redirects are promised.

During an incremental migration, `research.eng.example.edu` can continue to
point to IIS and IIS can redirect each completed path. DNS cannot send different
URL paths on the same hostname to different servers. When IIS is retired, the
whole legacy hostname can move to a service-owned, redirect-only Nginx virtual
server on this host (or to another lightweight redirect service) containing the
complete path-to-hostname map.

Serving the migrated sites as directories within one parent website would
leave them sharing that website's ownership and operational boundary. It is
therefore not the supported migration target. The redirect-only
legacy virtual server is a compatibility layer, not a collection of independent
path-based tenants.

## 6. Request and Onboarding Process

A request should capture:

- Site title, purpose, sponsoring research activity, and expected lifetime.
- Accountable service owner and technical/content contacts.
- Requested managed short name and any bring-your-own names.
- Data classification and whether users submit or store data.
- Which kind of site is wanted, WordPress or static, and the expected storage
  and traffic.
- Requested site administrators and their university identities.
- Desired launch date and any migration source.

The hosting team will:

1. Review suitability, data classification, capacity, and naming.
   Nothing here is self-service: a site exists because the hosting team
   made it, in answer to a request.
2. Confirm that the communications office of the group's school or unit
   knows the site is coming, where your institution has one. The desk gives
   that office its own view of every site, who is on each, and when each
   was last edited.
3. Confirm the canonical hostname, aliases, DNS owner, and certificate names.
4. Create the site with the platform's tooling, as the approved kind and
   with the approved quota.
5. Coordinate the explicit DNS record and verify public resolution.
6. Issue HTTPS, provide site-scoped access, and complete a functional check.
7. Add the owner, hostnames, DNS details, backup state, and lifecycle dates to
   the service inventory.

## 7. Responsibilities

| Area | Research Web Hosting | Site owner |
| --- | --- | --- |
| Infrastructure | Operate Azure VM, storage, network controls, and backups. | Provide funding or approval if a request needs exceptional capacity. |
| Platform | Patch and maintain the OS and baseline hosting stack. | Use only approved site-level software and report compatibility needs. |
| Application | Provide site-scoped runtime and access. For WordPress sites, maintain the supported catalog and apply WordPress, plugin, and theme updates centrally. | Maintain content and the site's accounts. Choose themes and plugins from the catalog. For a static site, maintain the files it is made of. |
| Security | Harden and monitor the host; respond to platform incidents. | Protect credentials, remove stale administrators, remediate vulnerable site code, and report incidents promptly. |
| DNS and TLS | Provide DNS targets, coordinate the managed namespace, and automate certificate renewal. | Maintain domain registration and authorize records for bring-your-own domains. |
| Data | Back up supported site files, databases, and Virtualmin configuration. | Classify data, avoid unapproved sensitive data, and confirm a restored site reads as it should. |
| Lifecycle | Send review and retirement notices and preserve approved recovery points. | Keep contacts current, participate in periodic review, and approve renewal or retirement. |

## 8. Availability, Maintenance, and Recovery

The first release runs on one Azure VM and has no automatic failover. Planned
maintenance and an unexpected VM, disk, region, or application failure can make
sites unavailable. The pilot should therefore be described as best effort
until an uptime target, support hours, escalation path, recovery point objective
(RPO), and recovery time objective (RTO) are approved.

The hosting team will announce planned disruptive maintenance when practical,
monitor platform and backup health, and restore supported files and databases
from the available recovery points. Checking that a restored site reads as it
should remains a shared effort with the site owner.

## 9. Security and Acceptable Use

- Sites are public by default. Authentication requirements must be reviewed
  before onboarding.
- The host must not store regulated or restricted research data without a
  separate review and written approval.
- The hosting team applies WordPress, plugin, and theme updates. Site owners
  must remove accounts that are no longer needed, and content and files they
  no longer stand behind.
- A compromised, abusive, materially vulnerable, or ownerless site may be
  isolated or suspended to protect the shared service.
- Sites must not send bulk mail, operate network services, mine cryptocurrency,
  or perform unrelated long-running computation.
- Shared hosting provides process and account separation, not the isolation of
  a dedicated VM. Higher-risk workloads will be directed to another platform.

## 10. Lifecycle and Retirement

Site ownership and need should be reviewed at least annually. A site must be
transferred to a new eligible service owner when the current owner leaves the university. If no owner accepts responsibility, the site will be retired after
notice.

The final policy must define notice periods, archival duration, domain and
redirect handling, and when backups are permanently deleted. Emergency
suspension for an active security or abuse incident does not require the normal
retirement notice period.

## 11. Current Decisions and Remaining Approvals

| Question | Current proposal |
| --- | --- |
| Who can request? | University faculty or staff for a sponsored research activity; students and external collaborators require a faculty/staff sponsor. |
| Will the service offer hostnames? | Yes. Every site can receive a name below a dedicated institutional service namespace. |
| Are bring-your-own domains supported? | Yes, with explicit owner-authorized DNS pointing each approved name to the service. |
| Wildcard or explicit DNS? | Explicit public DNS record for every managed hostname, bring-your-own hostname, and alias. No wildcard DNS is planned for release 1. |
| How are certificates issued? | Let's Encrypt through Virtualmin using ACME HTTP-01 after explicit DNS resolves to the service. An institutional certificate service is not the baseline because service-wide ACME authority is not available across all possible DNS zones. |
| Does every site still need an FQDN? | Yes. Every site is hostname-based, and every approved hostname or alias must have its own DNS record before activation. |
| Are independently managed path-based sites offered? | No. URL paths may be components of one site, not separate service tenants. Legacy path trees may be retained as redirect-only compatibility endpoints. |
| How are WordPress sites managed centrally? | From the host itself. Tooling on the host updates every site nightly, records an inventory, and can switch a plugin or theme off everywhere. Nothing is installed on the sites for this and there is no separate dashboard. |

Before production launch, the service owner must still approve:

- The exact managed parent domain.
- The request form, review authority, support channel, and escalation path.
- Default storage, database, administrator, and bandwidth limits.
- The supported PHP version for the WordPress fleet and how it is moved forward.
- Authority to apply centralized WordPress updates and to switch a plugin or
  theme off across all sites, the supported catalog and who may change it,
  and where the nightly report and its alerts are sent.
- Site-administrator network access and authentication requirements.
- Backup retention, RPO, RTO, uptime language, and maintenance notice periods.
- Annual review, suspension, archival, and final-deletion timelines.

## 12. Technical References

- [Virtualmin: How to Create Virtual Servers](https://www.virtualmin.com/docs/getting-started/how-to-create-virtual-servers/)
- [Virtualmin: `create-domain`](https://www.virtualmin.com/docs/development/api-programs/create-domain/)
- [Virtualmin: Uploading and Editing Website Data](https://www.virtualmin.com/docs/server-components/uploading-and-editing-website-data/)
- [Platform tooling](../platform/README.md)
- [Running the Host](running-the-host.md)
- [Supported catalog](catalog.md)
- [Azure Virtualmin Research Web Host Specification](../templates/azure/host-specification.md)
