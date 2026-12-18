# First sites: from an empty host to a main site and a directory

The templates build a host.  The [runbook](runbook.md) covers the everyday jobs on a host that is already a service.  This page is the hour in between: a host that has just passed its template's verification, and nothing on it yet.

It ends with three sites that belong to the hosting team, and none that belong to anybody else:

- **the guide**, which the nightly update tries first;
- **the main site**, the institution's own front page for the service or for its research;
- **the directory**, the list of every site on the host.

Build those before the first research group arrives.  Everything a group's site depends on gets exercised on sites where the only people inconvenienced are you.

## Before you start

- The host passed its template's verification, and you have set the panel's password and second factor.  One line of that verification fails until backups are pointed somewhere; that is expected here and is on the list in section 7.
- Three names reach the host: one for the guide, one for the main site, one for the directory.  With certificates held on the host, each name must resolve publicly before its site is created, because that is when the certificate is requested.
- You know four things: who holds the certificates ([host or front door](certificates-and-front-doors.md)), which networks your editors work from, your campus's own outbound addresses, and the hosting team's email address.

The examples use `guide.example.edu`, `research.example.edu` and `sites.example.edu`.

## 1. Put the tooling on the host

From a checkout of this repository on your own machine:

```bash
tar --exclude='__pycache__' --exclude='tests' -czf platform.tgz platform
scp platform.tgz admin@HOST:
```

On the host:

```bash
sudo mkdir -p /opt/research-web-hosting
sudo tar -C /opt/research-web-hosting --strip-components=1 -xzf platform.tgz
sudo chown -R root:root /opt/research-web-hosting
sudo chmod -R a+rX,go-w /opt/research-web-hosting
```

The last two lines are not tidiness.  These programs run as root every night, so anyone who can write to that directory is root.

Updating the tooling later is the same six commands, followed by `host-prepare` with no options.

## 2. Prepare the host

```bash
sudo /opt/research-web-hosting/bin/host-prepare --tls host \
     --support-email webhosting@example.edu \
     --admin-networks 192.0.2.0/24,198.51.100.0/24 \
     --never-ban 192.0.2.10 \
     --site-limit 2G
```

- **`--tls`** is `host` when this machine holds the certificates, `edge` with `--front-door ADDRESS` when a proxy in front of it does.
- **`--support-email`** is where each site's support account sends its notices.  Make it an address nobody can sign in with at your sign-in service: a shared mailbox or a list, not a person's own.  That account is an Administrator on every site.  A sign-in under its address is refused at the site, and you would rather it never came.
- **`--admin-networks`** limits the sign-in page and the dashboard, on every site, to the networks you list.  Include the one you are sitting on.  Leave it off and they are reachable from anywhere, and `launch-check` and `last-night` go on saying so.
- **`--never-ban`** lists addresses that are never shut out for failed sign-ins.  A whole building can arrive from one address.
- **`--site-limit`** is how much disk a new site may use, in megabytes or with a `G`.  Choose your own number; `launch-check` holds the host "not ready" until there is one, because a rebuilt host would otherwise give sites whatever the control panel starts with.
- **`--os-updates on`** makes the host patch itself nightly and restart in a weekly window.  Add it unless something outside the host already does this, such as a cloud provider's update service.

It remembers what it was told; later runs need no options.  Read what it prints.  It names the things that will be silent until you set them up, and section 7 is that list.

## 3. The guide

The guide is the first site because it is the one you can afford to break.  The nightly update tries one site before all the others and stops if that site no longer answers.  Make that site one your own team reads.

On your own machine, turn the guide's pages into something WordPress can load, and copy the result over:

```bash
python3 platform/bin/md2blocks.py guide /tmp/guide-build --words ~/our-overlay/guide/words.json
scp -r /tmp/guide-build admin@HOST:/tmp/
```

`guide/words.json` is where your overlay says what the guide cannot know: what you call the desk, how to reach your team, how long an answer takes, what people call your sign-in page, and where a group clones each Zensical skin's starter from (see the runbook, "Starters for sites built from files").  The build stops at one you have not filled in.  Without `--words` the guide still builds, and says each of them as a phrase in brackets.

On the host:

```bash
sudo /opt/research-web-hosting/bin/new-site --domain guide.example.edu \
     --user guide --title "Website Guide" --content /tmp/guide-build --public
sudo /opt/research-web-hosting/bin/host-prepare --canary guide.example.edu
```

The guide as shipped names no institution.  When a later release improves it, build it again with the same words file and load it again: a page nobody edited on the site takes the release's words, and a page someone did edit is kept.  [The runbook](runbook.md#take-a-releases-guide) says what to do when a release changes a page you edited.

## 4. The main site

From here on, use the one command.  It asks plain questions, shows the exact command it is about to run, and runs nothing until you say so:

```bash
sudo sites
```

Choose "Add a site".  Give it the address, an account name such as `research_main`, the title, and your own campus address as the owner.  Say no to starter pages; those are a research group's pages.  When it finishes it prints the command that makes the owner a link to choose a password.

The site starts out asking search engines to stay away, like every new site.  When it is ready, launch it the way you will launch a group's: the last choice in `sites`, "Launch a site".  Owners cannot do that themselves, so it is always the hosting team's hand on the switch.

Do not make this site the canary.  It is the one you least want to be the first to meet a bad update.

## 5. The directory

The directory is a site with no WordPress in it: a folder of pages the host writes.

```bash
sudo /opt/research-web-hosting/bin/new-site --kind static \
     --domain sites.example.edu --user directory --title "Research Sites"
sudo cp /opt/research-web-hosting/directory.example.json /etc/research-web-hosting-directory.json
sudoedit /etc/research-web-hosting-directory.json
sudo /opt/research-web-hosting/bin/host-prepare --directory-site sites.example.edu
sudo /opt/research-web-hosting/bin/refresh-directory
```

The settings file holds the directory's title, a sentence of introduction, the address of the guide, and your units: the short name each unit's sites carry in their account names, and the name to print for it.  A site's account is named for its unit and its group, `chem_alpha` for the Alpha group in Chemistry, and that first part is how the directory knows where to list it.

Put the hosting team's own sites under `exclude` in that file: the guide and the main site, by address.  They are not research groups.  Left in, the main site is listed under a unit named for the first half of its account, and the guide is reported on every rebuild as belonging to no unit.  The guide still gets its link, from the `guide` line.

Nothing is typed into the directory.  It lists a site once that site has been launched, and it is rebuilt every hour and whenever a site is created, renamed or removed.  On a new host it is correctly empty.

## 6. Your units, before the first research group's site

Until now a site's unit has been whatever its account name says, and nothing checks it.  That is fine for three sites of your own.  It is not fine once research groups arrive: `chme_alpha` would quietly become a unit called `chme` that nobody looks after.  So tell the host what your units are.

If your institution keeps a list of its units, read it in, dry first:

```bash
sudo /opt/research-web-hosting/bin/site-tree --load units.yaml --dry-run
sudo /opt/research-web-hosting/bin/site-tree --load units.yaml
```

`/opt/research-web-hosting/units.example.yaml` shows the shape.  With no list to hand, make the nodes one at a time; the [runbook](runbook.md) has both ways.

Two things follow at once, and both are meant.

- **The main site needs a place.**  Its account, `research_main`, names a unit that is not one of yours, and `launch-check` will say so.  It is the hosting team's own, so put it at the top: `sudo site-tree --place research.example.edu --under top`.
- **From here on, `new-site` refuses a unit it does not know**, before it makes anything.  A site of your own with no unit in its account name, as the guide and the directory have, now needs `--under top` to say that is where it belongs.  `sites` asks which unit when it has to.

`sudo site-tree` shows the tree with every site in its place.

## 7. Look, and then wait a night

```bash
sudo sites                                                   # "See what is here"
sudo /opt/research-web-hosting/bin/site-enforce --all --check
sudo /opt/research-web-hosting/bin/last-night
```

`last-night` is the morning check: each of the host's own jobs, whether it worked, and the report the nightly update wrote.  Read it the morning after.  A host has not earned a research group's site until it has been through one night with nobody watching.

Before the first site that is not yours, settle the things that are silent by default.  One command says which are still open:

```bash
sudo /opt/research-web-hosting/bin/launch-check
```

It prints a line for each, `ready` or `NOT READY`, and what to do about the second kind.  It changes nothing.  It cannot open a link or restore a backup, and says so where that matters.  The list it works through:

- **Who hears about a failed nightly job.**  Nobody, until `/etc/research-web-hosting-notify` exists (see `notify.example` in the platform directory) or `host-prepare --metrics-from` points a monitoring system at the host.
- **Known vulnerabilities.**  Not checked until the host has a feed key of its own: `vulnerability-feed --status` says what is missing.
- **Backups.**  The template's nightly backup has to be pointed somewhere off the host, and one restore from that copy has to have been done.  A backup nobody has restored from is a hope.  If you choose encrypted backups, a site at a time (`BACKUP_RESTIC`; the template's notes say how), the host makes their one key and a person has to copy it off before it counts: `backup-key mint` prints a recovery sheet and waits.  Until someone confirms the copy, every night's backup ends as a failure and `launch-check` refuses the host, because that key exists nowhere else.
- **Terms.**  Nobody is asked to accept anything at sign-in until `/etc/research-web-hosting-terms.json` names your terms of use and privacy notice (see `terms.example.json` in the platform directory).  Publish both pages first; the guide's site is a natural home for them.  [Publishing your terms](publishing-your-terms.md) is the checklist for getting from the templates to pages you can publish.  From then on each person accepts at their first sign-in and once a year.
- **Mail.**  No site sends any (the host refuses every account but root a mail connection out), and the platform sends its own only if you name a relay (`host-prepare --mail-relay`, then `send-mail --check`).  A password reset email will never arrive; on a site that uses passwords, a person gets a link to choose one from the hosting team: `site-sso DOMAIN --password-link EMAIL`.  **Contact forms work without it:** each message is kept on the site, under Messages in the owner's dashboard, and the visitor is thanked.  Nothing tells an owner a message has arrived except their own dashboard, so say that to each group when you hand a site over.  A site made before the catalog carried the plugin that keeps messages shows its visitors an error instead, and `launch-check` names any such site.
- **Sign-in.**  Sites start on passwords.  [Identity and access](identity-and-access.md) describes connecting them to campus sign-in, after which a new site never has a day with passwords on.

Then the first group's site is "Add a site" again, with starter pages this time.

## What this has been through

Every tool on this page has been run on the reference host, and that host carries exactly this arrangement: the guide as the canary, a directory that is a static site, and the rest added one at a time.  A second host has been rebuilt from backups with the same tooling.  Not every line here has been typed exactly as written, with these options together.

The page has been followed once from top to bottom on an empty host, by the one who wrote it, with a front door holding the certificates.  Every step ran as printed.  It turned up two things, both since put right: a freshly installed host called itself "degraded" over a unit the panel's installer had already deleted, and the hosting team's own sites showed up in the directory as if they were research groups.  That host was then restarted and came back with all three sites answering.  It was then destroyed, made again, and taken through the template's bootstrap and this page a second time with the fixes in place: ten minutes from starting the bootstrap to three sites answering, about six of them the bootstrap.

It was followed a third time on an empty host after the tree of units, the disk limit and the upload limit were added, from the template and this page as they stood: about five minutes for the bootstrap, and under five more from the tooling to three sites answering.  The units were read in from the example list, the main site was placed at the top, a research group's site was made through `sites` with its starter pages, and a mistyped unit and a site with no unit were each refused with nothing made.  Every new site had its disk limit and its upload limit from the start.  Backups on that host had not yet run when this was written.

It was followed a fourth time with certificates held on the host: an empty VM, three names that resolved publicly, and a path from the internet to its port 80 for the authority's challenge and nothing else.  About nine minutes for the bootstrap.  The guide, the main site and the directory each got a certificate from Let's Encrypt as `new-site` made them, the first within three minutes of the tooling going on, and each was trusted when asked for with checking on.  Sections 4 and 6 were shortened: the main site was made with `new-site` and not through `sites`, and no list of units was read in.  What that run found was not on this page but after it: a site restored from a backup came back without the certificates above its own.  `site-enforce` now finds and repairs that; see [a second host](a-second-host.md).

It has not been followed by someone who did not write the tools.  That person should expect to find a step that is less plain than it looked, and should say so.
