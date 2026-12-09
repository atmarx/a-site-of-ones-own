# System description

**State** built · **Checked against** `acb6fa8` · 8 December 2026

## Purpose

A Site of One's Own is a package an institution installs on a host of its own to give each research group a website the group runs, and to keep those sites patched, backed up and watched without asking the group to do it.

It has two aims.  The host does what is the same on every site.  The people who own a site are shown what is theirs to do.  [Who may decide what](authority.md) says where the line between those falls.

## What is hosted

Public websites of research groups, and nothing else: either WordPress from one supported stack and one catalog of themes and plugins, or a folder of plain files with no PHP and no database.

## What the design assumes

Every site shares one virtual machine, one web server and one database engine.  That is a trade, and it holds only while three things are true.

| | Assumption | If it stops being true |
|---|---|---|
| A-1 | The content is public by intent | A site that is not public, or content that is embargoed or regulated, belongs on a different platform |
| A-2 | The sites are alike: one stack, one catalog, or plain files | Software outside the supported set is a reason to host elsewhere, not to grant an exception |
| A-3 | Cost per site matters: one host is cheaper to run, patch and back up than an environment per site | A different budget buys a different boundary; this record does not describe one |

## The parts

**Inside the boundary this record describes:**

- one host: a virtual machine, its web server, its database engine, and one pool of PHP workers per site
- the control panel that creates sites, sets their limits and makes and restores their backup archives
- the platform's own tools, kept in one root-owned folder, and the nightly jobs that run them
- one rules file in every WordPress site, owned by root, and the web server's shared rules
- the desk: one ordinary site on the host where people who look after sites see theirs and may ask for a hold

**Outside it, and relied on** ([What the platform relies on](dependencies.md)):

- the campus sign-in service
- the institution's mail relay
- a page-view counting service, where the institution runs one
- a front door the institution runs, where it chooses to have one
- the storage the backups are kept on
- whatever the institution uses to collect logs

## What is held, and about whom

| What | Where | Who can read it | How long |
|---|---|---|---|
| A site's pages and uploads | The site's own home and database | The public | While the site exists |
| A site's accounts: campus email address, role, campus identity | The site's database | The site, and root | Until removed by name |
| A site's database password | Its settings file | That site's account, and root | While the site exists |
| Messages sent through a contact form, without the writer's network address or browser | The site's database | The site's owners | The host's stated number of days, where one is set |
| Signals: what changed and on which site, with no names | The host's log, under one name | Root, and whoever the institution ships them to | The log's own keeping |
| Kept lines: the same, with the accounts involved | A root-only file | Root | Thirty days |
| The list of holds: site, reason, who asked, when | A root-only file | Root; the reason is shown to the site's own people | Until released |
| The desk's lists: each site, who runs it, how it stands | A folder only the desk site's account reads | Each person named on the tree, for the sites under them | Rewritten at each refresh |
| Who accepted which version of the terms, and when | Beside their account | The site, and root | While the account exists |
| Backups of all of the above | Storage off the host, encrypted before leaving | Whoever holds the one key | As the institution sets |

The platform keeps no record of what anybody wrote, edited or read.  [WATCH](watching-the-house.md) says how that is held to.

## Where an attacker stands

Each control is tested from one or more of these positions.  They are the positions tests were actually made from.

| | Position | What they have |
|---|---|---|
| P-1 | A stranger | A browser, any address they care to claim, no account |
| P-2 | An owner of one site | An Editor's account on their own site, through the campus sign-in |
| P-3 | Code inside one site | Whatever a broken-into plugin can do: it runs as that site's own account |
| P-4 | One site's account, at a shell | That account's files and its database password |
| P-5 | Someone with a desk account | A look-only or Editor account on the desk site |
| P-6 | Whoever holds the backups' storage | The stored backups, and the ability to delete them |
| P-7 | A service the host relies on | The sign-in service, the mail relay or the page-view counter, wrong or taken over |
| P-8 | Root on the host | Everything |
| P-9 | A proposer on one site | An account that drafts and cannot publish, through the campus sign-in |
| P-10 | A newcomer at an open door | A reader's account on the desk, given at first sign-in to anyone the sign-in service knows |

**P-8 is not defended against.**  The platform is managed from the host itself, as root, and never through a site's own sign-in.  There is no management plugin on any site and no key that reaches all of them through the web.  The price is that root on the host can act on every site and open every backup, so the host's own administrative access is the thing to guard: named people, approved networks, a second factor.  That is the adopter's to arrange; see [What the adopter has to do](adopter-responsibilities.md).

## What was assessed

One reference host with thirteen sites and a handful of rehearsal hosts, every site on them the platform's own, between 4 and 8 December 2026.  [How it was assessed](assessment.md) has the detail.
