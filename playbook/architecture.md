# The system, drawn

This page is for the people who will help run a host: where each thing lives, what talks to what, how a person gets signed in, and what stops working when one piece is down.  It is a map.  The argument for why each wall is where it is belongs to the [security record](../security/docs/index.md), and each drawing below says which page of it to read.

Anything marked *planned* is decided and not built.

## The machines

A deployment is three machines of your own and a handful of services you already have.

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

| Machine | What runs on it | Who may reach it | What it holds that matters |
|---|---|---|---|
| **Hosting VM** | The web server, PHP, the database engine, the control panel, the platform's tools and timers.  Every site, including the desk, the directory and the guide, which are ordinary sites | Visitors on 443 (or the front door alone, where there is one).  The hosting team on 22 and the panel's port, from named networks | Every site's files and database.  Each site's own sign-in secret.  The backup key.  The credential that registers a site with the sign-in service |
| **Sign-in VM** | The sign-in service.  Built and tested with Keycloak in this seat | Every browser that signs in.  The hosting VM | Its signing keys, and one secret per site.  Whoever holds this machine can sign in as anyone who has an account on a site |
| **Watcher VM** *(planned)* | A small service that looks at sites from outside: is it up, its certificate, its domain's expiry, a picture of its front page | The hosting VM's address only | A token per host.  No credential to anything |

Three rules about the machines that are easy to break by accident:

- **A browser never runs on the hosting VM.**  The only thing that opens pages a site's owner wrote is the watcher, and that is why it is a machine of its own.
- **The watcher and the sign-in service never share a kernel.**  One is the likeliest thing to be broken out of; the other holds the keys to every site.  Not a container beside it, either.
- **The watcher never calls a host and holds no way in to one.**  The host asks; the watcher answers.

Read next: [What the platform relies on](../security/docs/dependencies.md), [Names, certificates and the front door](../security/docs/names-certificates-front-door.md), [Certificates: who holds them](certificates-and-front-doors.md).

## Inside the hosting VM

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

What keeps one site from another is the operating system's own accounts: a site's code runs as that site's account, with that site's database user, and can read nothing of its neighbour's.  Nothing about that boundary depends on WordPress or on a plugin behaving.

Where things are on disk:

| What | Where | Whose |
|---|---|---|
| The tools | `/opt/research-web-hosting/bin` | root |
| The host's settings | `/etc/research-web-hosting-platform.conf` | root |
| The credential that registers a site with the sign-in service | `/etc/research-web-hosting-identity.conf` | root alone |
| The tree of units and who looks after each | `/etc/research-web-hosting-tree.json` | root |
| The list of holds | `/etc/research-web-hosting-held.json` | root |
| Signals and the record of who changed what | `/var/log/research-web-hosting/` | root |
| What the desk may show, and what it asks for | `/var/lib/research-web-hosting-desk/` | the desk site's account reads its lists and leaves its requests; root writes the one and reads the other |
| A site | `/home/ACCOUNT/` | that site's account |

Read next: [Keeping each site to itself](../security/docs/per-site-isolation.md), [Root and a site's files](../security/docs/root-and-a-sites-files.md), [Running the host](running-the-host.md).

## Signing in

There are four ways to be somebody on this system, and they do not overlap.

| Who | Signs in with | To what |
|---|---|---|
| A site's people | The campus sign-in | Their own site's dashboard, with the role that site gave them |
| Anyone who looks after sites | The campus sign-in | The desk, which is a site; there they are a reader, and the desk's lists decide what they see |
| The hosting team | Their own named account, over SSH, from named networks | The host, as root.  Never through a site |
| A machine | A secret of its own (the table at the end of this section) | One thing each |

### A person signs in to a site

```mermaid
sequenceDiagram
    autonumber
    actor P as A person
    participant S as The site
    participant K as Sign-in service
    participant C as Campus identity provider

    P->>S: Opens the sign-in page
    S-->>P: Sends them to the sign-in service
    P->>K: Arrives, and the request names the site
    K-->>P: Sends them on to the campus
    P->>C: Signs in the campus way, second factor included
    C-->>K: This is that person
    K-->>P: Back to the site, carrying a one-time code
    P->>S: Hands the code over
    S->>K: Swaps the code for who it is, with the site's own secret
    K-->>S: Campus identity, email address, whether the address is vouched for
    Note over S: Is there an account with this address?<br/>Is it tied to this identity, or to none yet?<br/>Does it have a role?
    alt all three
        S-->>P: Signed in, with that account's role
    else any one fails
        S-->>P: One sentence saying so, and no session
    end
```

What to hold on to:

- **The sign-in service says who.  The site says whether.**  Signing in never creates an account, and no group anywhere grants anything.
- **Each site is its own client with its own secret.**  A break-in at one site yields that site's secret and nobody else's.
- **Step 9 is the hosting VM calling the sign-in VM.**  If that path is shut, every sign-in fails at the last step with the campus page having worked.
- **There are no passwords** on a connected site: no form, no reset, no application passwords.

### From the desk into a site

```mermaid
sequenceDiagram
    actor P as A person
    participant D as The desk
    participant S as One of their sites
    participant K as Sign-in service

    P->>D: Already signed in, presses "Open its dashboard"
    D-->>P: A plain link to that site's sign-in page, marked as coming from the desk
    P->>S: Follows it
    S-->>P: Starts the ordinary sign-in at once, without showing the button
    P->>K: Arrives with the session from signing in to the desk
    K-->>P: Back to the site with a one-time code, no questions asked
    P->>S: Hands the code over
    Note over S: The same three checks as any sign-in
    S-->>P: That site's dashboard
```

The desk hands over nothing.  The link carries no token and names no destination.  The click feels like one sign-in because the sign-in service remembers the person, and a person the site has no account for is turned away exactly as if they had typed the address.

### A request from the desk

People on the desk have no shell.  What they ask for is carried out by root, from a file.

```mermaid
flowchart LR
    person(["A signed-in person"]) -->|"asks: a hold, an invitation,<br/>a new site, a publish"| desk["The desk site,<br/>as its own account"]
    desk -->|"writes one small file"| box[("The requests folder")]
    box -->|"wakes"| job["The desk job, as root"]
    lists[("The tree, each site's access record,<br/>the holds, hourly limits")] -->|"may this person ask this?"| job
    job -->|"the same tools the<br/>hosting team runs"| site["The site"]
    job -->|"what happened"| out[("Results the desk shows")]
    job -->|"who, what, when"| log[("The host's record")]
```

Root does not take the desk's word for what a person may do: it checks the name against its own lists and its own limits.  It does take the desk's word for who is asking.  A desk that has been broken into can therefore ask as anyone, for the things a desk can ask for, at the rate the limits allow.  That is a known limit and the reason the list of things a desk can ask for is short.

### The hosting team

SSH and the control panel answer only on the networks the host was told about.  Work on a site is done from the host, with one command per job, as root acting as the site's own account.  There is no management plugin on any site and no key that reaches all of them through the web.  The price is that root on the host can do anything to every site, so the people who have it, the networks they come from and their second factor are yours to arrange.

### What the machines hold

| Secret | Lives | Opens |
|---|---|---|
| A site's sign-in secret | That site's settings file, readable by that site's account | Finishing a sign-in for that one site |
| The registration credential | One root-only file on the hosting VM | Registering and withdrawing sites at the sign-in service, and nothing else there |
| The backup key | One root-only file, and a paper copy off the host | Every site's backups |
| The watcher's token *(planned)* | The hosting VM | Asking the watcher to look at an address |
| Certificates' private keys | The hosting VM, or the front door, never both | Answering for a site's name |

Read next: [Signing in](../security/docs/signing-in.md), [Who may decide what](../security/docs/authority.md), [Identity and access](identity-and-access.md), [the desk, in the runbook](runbook.md#the-desk-for-people-without-a-shell).

## What the host reaches out to

The hosting VM starts every one of these.  Nothing in this table starts a connection to it, except the front door and the hosting team.

| To | From which account | Why | If it is unreachable |
|---|---|---|---|
| The sign-in service | Each site's account; root | Finishing a sign-in; registering a new site | Nobody can sign in to any site or to the desk.  Public pages are untouched.  A new site cannot be connected |
| The campus identity provider | Nobody on the host; the sign-in service does | | Sign-in fails at the campus page.  An emergency account kept in the sign-in service still works |
| The mail relay | Root only; a site cannot open a mail port at all | The platform's own notices | Notices do not arrive.  Nothing else changes |
| The counting service | The web server only | Passing on page-view reports | No figures.  Pages load as before |
| Backup storage | Root | The night's backups | The night's backup fails and says so.  Yesterday's is still there |
| The certificate authority | Root | New and renewed certificates, where the host holds them | A new site has no certificate.  Existing ones last until they expire |
| The WordPress directory, package mirrors, a vulnerability feed | Root | Updates, and knowing what has a published hole | The night's update reports a failure.  Sites keep running what they have |
| Where a site of files publishes its build | Root | Fetching the finished site, four times an hour | That site stays as it was |
| The watcher *(planned)* | Root | Outside checks and thumbnails | No fresh checks or pictures.  Sites are untouched |
| The log collector | The host's logging | Signals, with no names in them | Signals stay in the host's own log |

And the two that matter most:

| If this is down | Then |
|---|---|
| **The front door**, where there is one | Every site is unreachable.  The host is fine |
| **The hosting VM** | Every site is down until it is back or rebuilt.  There is no second live copy by design; see [A second host, kept cold](a-second-host.md) |

Read next: [What leaves the host](../security/docs/what-leaves-the-host.md).

## The clock

Times are the host's, and each is a default.

| When | Job | What it does |
|---|---|---|
| 02:10 | `host-patch --nightly` | Security updates to the operating system, web server, PHP and database.  No restart of the host.  Only where the host patches itself (`host-prepare --os-updates on`) |
| 03:17 | The backup | The control panel makes each site's archive.  Each goes, encrypted, to a repository of its own off the host |
| 04:10 | `site-enforce --all` | Compares every site with how the platform wants it and puts back what has drifted |
| 04:40 | `fleet-update` | A canary site first, then the rest: WordPress, plugins and themes.  Then the night's report on every site |
| Sunday 05:30 | `host-patch --weekly` | The maintenance window: updates from sources that never mark their security fixes, a count of what else is waiting, and a restart only if one is owed |
| After any boot | `host-patch --after-boot` | Checks that the host came back in working order |
| Hourly | `desk-refresh`, `refresh-directory` | Rebuilds what the desk shows each person, and the public directory |
| Four times an hour | `site-publish --all` | Fetches each site of files whose build has changed |
| When asked | The desk job | Carries out a request the moment its file appears |
| Always | The signal collector | Files what sites say has changed about their own safety |

When one of these ends in failure, the host tells the address it was given.  Out of the box it was given none, and nobody is told: [Running the host](running-the-host.md#who-gets-told) is where to set it, and `launch-check` reports a host as not ready until it is.

The morning's reading is one command, `last-night`.

Read next: [Watching the house](../security/docs/watching-the-house.md), [The host's signals](signals.md).

## How a host is built and changed

```mermaid
flowchart LR
    up["Upstream<br/>public, released as tags"] -->|"copy, unmodified"| fork["Your fork<br/>held at one tag"]
    fork -->|"installed"| opt["/opt/research-web-hosting"]
    overlay["Your overlay<br/>private: settings, design, map, units"] -->|"overlay-apply"| etc["The host's settings"]
    secrets["Your secret store"] -->|"a pipeline, or a person"| rootfiles["Root-only files"]
    etc --> prepare["host-prepare"]
    opt --> prepare
    prepare --> ready["Timers, firewall rules,<br/>the web server's shared rules"]
    made["The backup key<br/>made on the host"] -->|"copied off by a person, on paper"| safe["Somewhere that is not the host"]
```

- **A change to how the host behaves is a change to the overlay,** applied with `overlay-apply`.  Not an edit under `/etc`.  Whoever can write the overlay can change the host, so guard it like the host.
- **A change to the platform is moving the fork's tag,** on a day someone chose.
- **The backup key is the one secret no pipeline delivers.**  It is made on the host and a person carries a copy off.

Read next: [Your own copy](your-own-copy.md), [First sites](first-sites.md), [Trusting the code](../security/docs/trusting-the-code.md).

## Backups, and the way back

Every night:

```mermaid
flowchart LR
    site["Each site"] -->|"the control panel's archive"| stage["A staging folder<br/>only root can enter"]
    stage -->|"encrypted with a password worked out<br/>from the key and the site's name"| repo[("One repository per site,<br/>off the host")]
```

Coming back:

```mermaid
flowchart LR
    repo[("The repositories")] -->|"backup-fetch"| land["A folder only<br/>root can write"]
    land -->|"the control panel's restore"| again["The site, on this host<br/>or a new one"]
    again -->|"site-enforce"| right["Put back the way the platform<br/>wants it, certificates checked"]
```

- **The storage holds sealed boxes.**  Whoever runs it can delete them.  They cannot read them.
- **A restore needs two things that are not on the host:** the backups and the key.  Lose the key and the backups are noise.
- **Sign-in comes back with the site.**  Each site's secret is in its own settings file, the names do not change, and the sign-in service sees the same sites.
- **A whole host is rebuilt the same way,** site by site, onto an empty VM.  [A second host, kept cold](a-second-host.md) turns that rebuild into a routine.

Read next: [Backups](../security/docs/backups.md), [the yearly check, in the runbook](runbook.md#once-a-year).

## Planned, and yours

**The watcher VM is planned.**  It is drawn above with dotted lines.  Until it exists, nothing looks at a site from outside the host, and the directory has no pictures of front pages.

**Your own names are yours to add.**  This page draws the platform.  The addresses, the front door's name and who to ring for the sign-in service belong in a copy of this drawing kept with your overlay, not here.
