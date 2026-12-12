# System security plan

This is the document to hand the systems team on the day they are asked to help run a host.  It says what the system is, what it is made of, who can reach what, and what gets patched when, by what and by whom.

It is the short form.  The long form is the [Security Lens](../security/docs/index.md): each control with its number, what enforces it, how it was tested and where it stops.  This page names the control family beside each section so a reader can go there for the detail.  The drawings come from [The system, drawn](architecture.md).

Anything marked *planned* is decided and not built.  Anything in a box marked **Yours** is a blank for the institution's own copy of this page, kept with its overlay, not here.

## 1. The system

| | |
|---|---|
| **Name** | A Site of One's Own: research-group web hosting |
| **Purpose** | Each research group gets a public website the group runs.  The host keeps every site patched, backed up and watched without asking the group to |
| **What is hosted** | Public research-group sites, either WordPress from one supported stack and one catalog of themes and plugins, or a folder of plain files with no PHP and no database |
| **What is not** | Anything private, embargoed or regulated.  Student records.  Accounts for the public.  Anything that needs software outside the catalog |
| **Platform release** | **Yours:** the tag the institution's fork is held at |
| **System owner** | **Yours** |
| **Security contact** | **Yours** |
| **Hosting team** | **Yours:** the named people who hold root on the host |
| **Plan last reviewed** | **Yours** |

### What it holds, and a suggested rating

The content is public by intent, so most of what matters here is that it stays *right* and stays *up*, not that it stays secret.

| What | Confidentiality | Integrity | Availability |
|---|---|---|---|
| Sites' pages and uploads | Low: public by intent | Moderate: it speaks under the institution's name | Low to moderate |
| Sites' account lists: campus email, role, campus identity | Moderate | Moderate | Low |
| Contact-form messages, without the writer's address or browser | Moderate | Low | Low |

**Suggested overall: Moderate.**  The secrets (each site's sign-in secret, the database passwords, the backup key, the credential that registers sites) are not an information type of their own.  They protect the rows above, and they are guarded accordingly: root-only files, one per purpose.  The backup key is the one that cannot be lost.

That is a suggestion for the institution's own categorisation, not a finding of it.  The design assumes the top row stays true; if a group's content stops being public by intent, it belongs on a different platform (Lens: [System description](../security/docs/system-description.md), A-1).

## 2. The machines and the boundary

```mermaid
flowchart LR
    visitor(["A visitor's browser"])
    team(["The hosting team"])
    door{{"Front door<br/>optional, yours"}}

    subgraph yours["Machines this platform asks you for"]
        host["Hosting VM<br/>every site, the desk, the directory"]
        signin["Sign-in VM<br/>the sign-in service"]
        watcher["Watcher VM<br/>planned"]
    end

    campus[("Campus identity provider")]
    relay["Mail relay"]
    count["Page-view counting service<br/>optional"]
    store[("Backup storage")]
    world["Package mirrors, the WordPress directory,<br/>the certificate authority, a vulnerability feed"]
    logs["Log collector<br/>optional"]

    visitor -->|"HTTPS"| door
    door -->|"HTTPS, and only the front door may"| host
    visitor -.->|"HTTPS, where there is no front door"| host
    visitor -->|"the sign-in pages"| signin
    signin -->|"one registration"| campus
    host -->|"HTTPS: finish a sign-in, register a site"| signin
    team -->|"SSH and the panel, from named networks"| host
    host -->|"mail, as root only"| relay
    host -->|"page views, the web server only"| count
    host -->|"backups, encrypted first"| store
    host -->|"updates and certificates"| world
    host -.->|"signals"| logs
    host -.->|"asks, with a token"| watcher
    watcher -.->|"reads public pages as a visitor would"| door
```

**Inside the boundary** this plan covers: the hosting VM and everything on it, including the platform's tools, its scheduled jobs and the rules file in every WordPress site.  **Outside it, and relied on:** everything else in the drawing.  What each outside service is trusted for, and what it could do if it were wrong, is the Lens's [dependency register](../security/docs/dependencies.md).

### Components

| Component | Where | What it is | Reference host | **Yours:** version in service |
|---|---|---|---|---|
| Operating system | Hosting VM | Rocky Linux | 10 | |
| Web server | Hosting VM | Nginx, one server block per site, an unknown name refused | From the distribution | |
| PHP | Hosting VM | PHP-FPM, one pool of workers per site, running as that site's account | From the distribution | |
| Database | Hosting VM | MariaDB, one database and one user per site | From the distribution | |
| Control panel | Hosting VM | Virtualmin: creates sites, sets their limits, makes and restores each site's backup archive | From its own repository | |
| The platform | Hosting VM, `/opt/research-web-hosting` | This project's tools, timers and Nginx rules, installed from the institution's fork | — | the fork's tag |
| WordPress, themes, plugins | Each WordPress site | Core and the catalog only.  Nobody installs anything from a dashboard | Current release, nightly | |
| Brute-force shut-out | Hosting VM | fail2ban, reading every site's access log as one | From the distribution | |
| Backup engine | Hosting VM | restic, one encrypted repository per site | From EPEL | |
| Task metrics | Hosting VM | The Prometheus node exporter on 9100, with the nightly jobs' last run and last success added, answering one named address | From the distribution | |
| Sign-in service | Sign-in VM | Keycloak, brokering the campus identity provider.  One client and one secret per site | — | |
| Watcher *(planned)* | Watcher VM | Docker; outside checks and front-page pictures.  Takes HTTPS from the hosting VM's address only | — | |

### Inside the hosting VM

```mermaid
flowchart TB
    in(["Requests on 443"])

    subgraph host["The hosting VM"]
        nginx["Web server<br/>one block per site, and an unknown name is refused"]

        subgraph wp["A WordPress site: one Unix account"]
            pool["Its own pool of PHP workers"]
            home["Its home: WordPress, uploads, its settings file"]
            rules["The platform's rules file<br/>root's, and the site cannot change it"]
        end

        subgraph files["A site of files: one Unix account"]
            plain["Its home: files only, no PHP, no database"]
        end

        db[("Database engine<br/>one database and one user per site")]

        root["Root only<br/>the platform's tools and scheduled jobs,<br/>the control panel, the settings, the tree,<br/>the holds, the backup key, the logs"]
    end

    in --> nginx
    nginx --> pool
    nginx --> plain
    rules -.->|"loaded on every request"| pool
    pool --> home
    pool --> db
    root -->|"acts as the site's own account,<br/>never by path"| home
    root -->|"replaces files as that account"| plain
```

The wall between sites is the operating system's own accounts, not WordPress.  A site's code runs as that site's account with that site's database user and can read nothing of its neighbour's.  This is a shared-kernel design on purpose: it is what makes one host cheap to run for many sites, and it means **a kernel or PHP flaw is a flaw between every site on the host.**  That is why patching the host is the first thing on the calendar below (Lens: [ISO](../security/docs/per-site-isolation.md), [ROOT](../security/docs/root-and-a-sites-files.md)).

## 3. Network

**Into the hosting VM:**

| Port | From | For |
|---|---|---|
| 443 | Anyone, or the front door alone where there is one (`WEB_SOURCE_CIDRS`, set when the VM is built) | The sites |
| 80 | The same | Certificate checks and the redirect to 443.  Where the host holds its own certificates it must stay open |
| 22 | The administrator networks set when the VM is built (`ADMIN_SOURCE_CIDRS`, IPv4 only) | The hosting team |
| 10000 | The same networks | The control panel |
| 9100 | The one address named for monitoring | Task metrics |

**Within 443: every site's sign-in page and dashboard.**  `host-prepare --admin-networks` limits them to named networks, on every site at once; the public pages are untouched.  **The default is `any`: out of the box, every dashboard on the host can be reached from anywhere.**  While it is, `launch-check` and the end of `host-prepare` say so as a warning, and `last-night` repeats it each morning; it stops nothing, because a campus with no VPN may choose it.  Turning it on means editors need the campus network or its VPN.  Behind a front door, the list is only as good as the front door's word about who the visitor is.

**Out of the hosting VM:** the sign-in service, the mail relay (root only; no site can open a mail port at all), the counting service (the web server only), backup storage, the certificate authority, package mirrors, the WordPress directory and a vulnerability feed.  The full list, which account opens each, and what happens when each is unreachable, is in [The system, drawn](architecture.md#what-the-host-reaches-out-to) (Lens: [OUT](../security/docs/what-leaves-the-host.md), [NAME](../security/docs/names-certificates-front-door.md)).

**Not here:** there is no web application firewall.  Sign-in and contact-form sends are rate-limited per visitor across the whole host, and fail2ban refuses an address on every site for a day after twenty failed sign-ins in an hour, counted across all sites together.

**Yours:** the host's addresses, the administrator networks, the networks named for dashboards (or the decision to leave them `any`), the front door's name and address, the monitoring address.

## 4. Who can do what

| Who | Signs in with | Reaches |
|---|---|---|
| A site's people | The campus sign-in, through Keycloak | Their own site's dashboard, with the role that site gave them, from the networks named for dashboards (anywhere, by default).  No passwords, no reset form, no application passwords on a connected site |
| People who look after sites (units, desks) | The campus sign-in | The desk, which is itself a site.  What they ask for there is carried out by root from a file, after root checks its own lists |
| The hosting team | Named accounts over SSH, from named networks | The host, as root.  Never through a site |
| Machines | One secret each | One thing each: [the table](architecture.md#what-the-machines-hold) |

**Root on the host is not defended against.**  It can act on every site and open every backup.  There is no management plugin on any site and no key that reaches all of them through the web, which is the trade: the one door that matters is the host's own administrative access, and guarding it is the institution's (Lens: [SIGN](../security/docs/signing-in.md), [GOV](../security/docs/governance-and-audit.md), [Who may decide what](../security/docs/authority.md)).

**Yours:** who holds root, how their second factor works, and the process that removes them.

## 5. Patching and maintenance

This is the section the systems team will live in.  The host patches itself on a schedule; people read what it did and do the parts it cannot.

### What the host does on its own

Times are the host's local time and each is a default.  The backup's time is set when the VM is built; the rest at `host-prepare`.  The nightly patch and the backup start up to 10 and 30 minutes late on purpose, so read each time as "about".

| When | Job | What it patches or checks |
|---|---|---|
| Nightly 02:10 | `host-patch --nightly` | Every installed package with a security advisory, the kernel included.  Nothing restarts except PHP-FPM, when PHP was replaced, because its packages do not restart it themselves.  What else needs a restart (the kernel, Nginx after an OpenSSL fix) waits for Sunday.  **Off until `host-prepare --os-updates on`** |
| Nightly 03:17 | The backup | Every site's archive, encrypted, to its own repository off the host, once `BACKUP_RESTIC` names off-host storage |
| Nightly 04:10 | `site-enforce --all` | Puts back anything on any site that has drifted from how the platform wants it: permissions, the rules file, Nginx rules, certificates |
| Nightly 04:40 | `fleet-update` | WordPress core, plugins and themes: a canary site first, the rest only if it comes through.  Checks every installed version against the vulnerability feed.  Then the night's report |
| Sunday 05:30 | `host-patch --weekly` | The maintenance window.  A full update from repositories that never mark security fixes (the control panel's is one), a count of everything else waiting, and a reboot only if one is owed.  Waits up to half an hour for a running backup or update first.  **If the host is down at that moment, the window is skipped until the next week** |
| After every boot | `host-patch --after-boot` | Four minutes in: no failed units, every site answering |
| Hourly | `desk-refresh`, `refresh-directory` | The desk's lists and the public directory |
| Four times an hour | `site-publish --all` | Fetches each site of files whose build has changed |

A job that fails tells the address the host was given at `host-prepare`.  **Out of the box that is nobody**, and `launch-check` reports the host as not ready until it is set.  The metrics exporter gives the same news to a monitoring system: a run newer than the last success is a failure, and no success in a day is a job that has stopped (Lens: [RUL-15](../security/docs/platform-rules.md), [WATCH](../security/docs/watching-the-house.md)).

**One owner for patching.**  If the systems team already patches RHEL-family hosts with its own tooling, leave `--os-updates` off and put this host on that calendar instead.  Never both: two things patching one host is how a reboot happens at noon.  Everything else in the table runs either way.

`sudo host-patch --status` shows what is waiting, and whether a restart is owed.

### What people do

| Cadence | Who | What | Why it cannot be left to the host |
|---|---|---|---|
| **Every working day** | Whoever is on duty | `sudo last-night`: one screen saying how the night's patch, backup, check and update went, and anything to look at | A job that fails quietly stops patching every site, and no site will say so |
| **Every Monday** | The hosting team | Read the window's result with `sudo host-patch --status`: did it reboot, did everything come back, what is still waiting that the host only counted | The host applies security fixes and the window's sources.  Everything else waits for a person |
| **When the vulnerability feed names something** | The hosting team | The nightly report lists any installed plugin or theme with a published flaw.  Update it, or switch it off on every site with `fleet-block`, the same day | The host reports; deciding to take a feature away from every site is a person's call |
| **When a kernel, glibc or OpenSSL fix is urgent** | The hosting team | The nightly job has already installed it; what is owed is the restart.  Check `sudo host-patch --status`, then reboot in an agreed window, or `systemctl restart nginx` for an OpenSSL fix alone.  Don't wait for Sunday | One kernel serves every site.  A flaw in it is a path from one site to the next |
| **When the platform has a new release** | The hosting team, and whoever reads code | Read the difference between the fork's current tag and the new one, then move the tag and run `host-prepare` | The institution runs what it read, not what arrived (Lens: [CODE](../security/docs/trusting-the-code.md)) |
| **When a held theme or plugin has a release waiting** | Whoever reads code | Read the changed PHP before letting it through.  The procedure is in the [dependency register](../security/docs/dependencies.md#how-far-the-catalog-has-been-read) | A held entry only moves when somebody has read the change |
| **After any restore** | Whoever restored | `sudo site-enforce --all`, then check the site answers | A restored site can come back without its whole certificate until the night's check |
| **Once a year, about an hour** | The system owner and one of the hosting team | The [yearly four](runbook.md#once-a-year): compare the backup key's check code with the envelope; restore one site from the paper alone; find the sites nobody is looking after; read `launch-check` as if for the first time | Nothing on the host reminds anybody.  Put it on a calendar the day the host goes into service |

**Yours:** the on-duty rota, the agreed out-of-window reboot process, and who reads code.

## 6. Backup and recovery

Every night each site's archive is encrypted on the host and sent to a repository of its own on storage off the host, once `BACKUP_RESTIC` names that storage, which `launch-check` asks for.  Until then the backup is the older way: a full copy of every site, every night, to a folder or over SFTP, which the platform does not encrypt.  The storage holds sealed boxes: whoever runs it can delete them and cannot read them.

- **One key opens every backup.**  It is made on the host and a person carries a copy off on paper.  It is the one secret no pipeline delivers.  Lose it and the backups are noise.
- **A restore needs two things that are not on the host:** the backups and the key.  `backup-fetch` brings a site's newest backup back; the control panel restores it; `site-enforce` puts it back the way the platform wants it.
- **A whole host is rebuilt the same way,** site by site, onto an empty VM.  The steps, and how long they took the one time they were run, are in the [template notes](../templates/proxmox/README.md#rebuilding-a-host-from-its-backups).
- **There is no second live copy.**  When the hosting VM is down, every site is down until it is back or rebuilt.  [A second host, kept cold](a-second-host.md) makes the rebuild a routine for an institution that wants a shorter outage.

Lens: [BAK](../security/docs/backups.md).

**Yours:** where the storage is, who holds the paper key and where, the recovery time the institution expects, and the date of the last restore from paper.

## 7. Watching, and when something goes wrong

**What the host writes down.**  Every change that affects how safe a site is (a plugin switched on, an Administrator appearing, a site held) goes to one log as a signal with no names in it, and to a root-only file with the accounts involved, kept thirty days.  Signals can be shipped to the institution's log collector; whether they are, and who sees them there, is the institution's call.  What each signal means and what an ordinary week looks like is in [The host's signals](signals.md).  The platform keeps no record of what anybody wrote, edited or read.

**The levers, when something is wrong:**

| Something is wrong with | Do this | Takes |
|---|---|---|
| One site saying something it must not | `site-hold`: the site goes out of view with one sentence saying why, and its own people still sign in and see it as it is, to put it right | One command.  `--release` when it is right |
| One site broken into | `site-hold --closed`: Nginx alone answers every request with "temporarily unavailable", owners included.  Only the certificate check still gets through | One command |
| One plugin or theme, on every site | `fleet-block`: switched off on every site on the next page view, including sites made later, and its files refused by Nginx.  Nothing is deleted | One command.  `--lift` when a fixed release is in |
| One person | Remove them by name from each site they are on.  Leaving the institution removes nobody | Per site |
| One site's sign-in secret | Replace the site's client secret at the sign-in service and write the new one into the site.  **There is no one command for this yet** | By hand |
| The host | Rebuild from backups onto a fresh VM (section 6) | The rebuild time |

Lens: [VIEW](../security/docs/taking-a-site-out-of-view.md), [WATCH](../security/docs/watching-the-house.md).

**Yours:** where an incident is reported, who decides to hold a site, and how the institution's own incident process is told.

## 8. Faults found, and where they are written down

Each section above names the Lens page behind it.  Every fault found in those controls is in the [findings register](../security/docs/findings.md), never removed, with the commit that closed it and how the closing was checked.  A host held at an earlier tag than a finding's fix still has that fault.

## 9. What the institution has to do

The platform cannot do these for itself.  Each one left undone means a control does not hold, and in most cases nothing on any site will say so.  The full list, with which control fails without each, is [What the adopter has to do](../security/docs/adopter-responsibilities.md).  The ones that fall to a systems team:

- **Guard root:** named people, named networks, a second factor.
- **Make the support address one nobody can sign in with:** a shared mailbox or a list, never a person's own.  Every site's hosting-team Administrator carries it.
- **Decide whether dashboards are reachable from anywhere.**  Out of the box they are; `host-prepare --admin-networks` changes that.
- **Patch past what the host does:** anything the weekly window only counted, and urgent kernel fixes out of window.
- **Give the host an address to tell,** and have somebody read it, every working day.
- **Put the backup key somewhere that is not the host,** confirm it, and restore from it once a year.
- **Write down what a rebuild needs that the key sheet does not carry:** addresses, the sign-in registration, the overlay's location.
- **Name as a front door only a proxy the institution controls.**
- **Read the code** before moving the fork's tag.
- **Decide whether signals are shipped anywhere,** and ask the log shipper what it does with a line it cannot send.

## 10. Known limits and open items

Where the design stops is said where it applies: root not defended against in section 4, the shared kernel in section 2, no web application firewall in section 3, no second live host in section 6.  What follows are the three things decided or built and not yet proven.  The full list of limits is [Limits, and what is not built](../security/docs/what-we-dont-claim.md).

| Item | State | What it means for the systems team |
|---|---|---|
| The outside watcher | *Planned* | Until it exists, nothing looks at a site from outside the host: no external uptime, certificate or domain-expiry checks.  The institution's own monitoring should cover the sites' names until then |
| PHP-FPM's restart after a PHP update | Built, not yet seen on a real update | Watch the first night a PHP update arrives |
| The weekly window's own reboot | Built, not yet needed | Watch the first Sunday one is owed |

**Yours:** the institution's own plan of action for any of these it will not accept.

## Read next

- [The system, drawn](architecture.md): every drawing this page uses, and the sign-in sequences.
- [Running the host](running-the-host.md): the night shift in more detail.
- [The runbook](runbook.md): the everyday jobs at the keyboard.
- [The Security Lens](../security/docs/index.md): the record this page summarises.
