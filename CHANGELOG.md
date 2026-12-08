# Releases

Each release is a tag.  If you run [your own copy](playbook/your-own-copy.md), this is the page to read before you move your pin.

Every entry answers the same four questions: what is in it, what to run on a host after taking it, what has to be done by hand on a host that already exists, and what is not proven.

## After 0.1.0 — on `main`, not yet tagged

What has landed since the tag.  If you pin to a commit and not a tag, this is what you get beyond 0.1.0.

**What is in it**

- **The tracker every counted page runs is the host's own copy.**  In 0.1.0 the script was passed through from the counting service on every request, so a service that had been taken over could change what visitors saw on every site.  The host now keeps a copy on its own disk and serves that; nothing the service answers is run as code.  `counting-sites` says when the service's script differs from the host's and never takes the new one by itself, and `launch-check` reports it.
- **The outbound rule looks only at the packet that opens a connection**, so it can no longer catch replies on a host visitors reach directly.
- **The contact form's limits hold however many messages arrive together**, and an IPv6 address is counted by its network.  In 0.1.0 a burst could slip past both counts.
- **A fetched backup lands only where root alone can write.**  `backup-fetch --to` refuses a folder with anything above it that is not root's alone, so a restore typed into a site's own home cannot hand that site another site's passwords.
- **The backup key's copy is confirmed with a piece of the key.**  The recovery sheet asks for one group from the key itself, chosen by chance, where it used to ask for a check that other commands also print.
- **A take-away copy leaves visitors' messages behind.**  What strangers sent through the contact form is not the group's to carry off; the copy's read-me says the messages stayed and where to read them.
- **A shut-out is a line a security team can be sent.**  When an address is shut out for failing to sign in, the host's signal log says so, with the number of tries and without the address; the address stays in the root-only audit log under the same id.
- **A guide for whoever watches the host's signals** (`playbook/signals.md`): each of the sixteen lines, what is ordinary, the platform's own lookalikes and the first move, with a starter query for each alert in `templates/azure/queries/`.  The queries have not been run against a workspace.
- **The starter Publications page carries the list,** as the starter Contact page carries its form, and the guide says how the list gets onto any other page.  Until now neither said, and a group that imported its papers had nothing showing them.
- **A site's title may have a colon in it.**  The control panel refuses one in its own note about a site, so `new-site --title "The Example Lab: Catalysis"` stopped before making anything.  The panel's note now loses the colon and the site keeps it.
- **A tended roster counts as a tended site.**  The list of sites longest left alone (`list-sites --stale`) looked only at pages and posts, so a group that kept its people page current and touched nothing else read as neglected.  The catalog now names the kinds of content a plugin keeps for itself, and those count too.  A visitor's kept message never does.  Not yet run on a host.
- **The night says when a site is too near its disk limit to be updated.**  A site at its limit keeps answering, and its neighbours and the database server notice nothing, but WordPress cannot unpack a new release and the update fails; the site stays whole on its old version.  Nothing said so until the failure.  The nightly report now has a "look at" line for any site with less than about 200 MB left, and the runbook says what to do about it.  Tried on the reference host with a throwaway site: at its limit, and with 4 MB to spare, the update failed and every file still matched its release; with the limit raised and nothing else touched, the next run updated it.  A site's database counts toward its limit.
- **The desk shows each person the sites under them.**  A new command, `site-tree`, keeps a tree of units: nodes at any depth, a site placed under one, people named on one.  Someone named on a node sees, on the desk, every site beneath it and nothing else, and can ask for a hold only there.  The host makes the cut: once anyone is named it stops writing one list for the page and writes a file per desk account.  With nobody named the desk behaves as it did.  `new-site` takes `--under`; a rename carries a site's place and removing the site removes it.
- **The desk says what the night found.**  Each site's row carries space used against its limit and the nightly report's lines about it, in three weights.  Anything that reads like a break-in, anything a site wrote in its own error log, and the reason an update failed are counted and never copied to where the desk can read: people named on `top` are told how many and to run `last-night` at the host, and everyone else is told the hosting team is looking.
- **The desk says how each site's backup stands**: backed up, late, or not backed up, from the record the nightly backup now leaves.  A host that keeps no record says nothing.
- **An entry given a new title reaches the site.**  `import-posts` compared an entry's words with what the site held and nothing else, so a retitled entry kept its old title for good.  It now compares the title too.
- **The desk's lines are sorted into dials, and an institution can add its own.**  Every line on a site's row names the dial it belongs to (Security, Backups, Updates, The site itself), and the head of the page counts what needs someone on each.  A settings file, `/etc/research-web-hosting-dials.json`, lets an institution name further dials in its own words: Content freshness, from a number of days it chooses, and any dial its existing tools can fill by leaving one small file a night (a state, a number and perhaps a link for each site, and no words).  The platform ships no checker and names none.  A host with no settings file shows the same lines as before, each now with its dial.
- **An institution's own list of its units is read in, not typed.**  `site-tree --load FILE` makes the tree's nodes match a list the institution already keeps, in YAML or JSON: an id, a short code, a name and a parent for each unit, and nothing else read.  `--dry-run` first.  One fault in the list and nothing changes.  Nodes the list lacks, staff and placed sites are left alone.  `units.example.yaml` shows the shape.
- **A unit comes from the tree, not from a typing mistake.**  Once the tree has nodes, `new-site` refuses an account whose unit is not one of them, before making anything, unless `--under` says where the site goes; `--under top` is for the hosting team's own.  `sites` asks which unit.  Until now `chme_lab` quietly made a unit called `chme` that nobody looked after.
- **A new site's disk limit is the platform's own setting.**  `host-prepare --site-limit 2G` is remembered with the other settings and given to every site `new-site` makes, then read back.  Before, the limit was whatever the control panel's plan said, set by hand on one host and not on the next one built.
- **`launch-check` asks about the limit, the tree and the desk**: no limit set, a site in a unit that is not a node, a tree file that does not read whole, and an Administrator on the desk who is not the hosting team are each "not ready".
- **A static site given `--under` is placed.**  It was made and left where its account name put it; the option was read and never acted on.  Found by making one on the reference host.
- **A site's own names are not printed in the host's voice.**  A plugin's or theme's name is a folder's name, and a site names its folders; one called "is safe.  Your session has expired: sign in again at ..." was printed in a line that people who look after the site from elsewhere read on the desk.  The nightly report now prints a name only in the shape of one (lowercase letters, digits, hyphens), or when the hosting team wrote it in the catalog; anything else is "one whose folder name is not a plain one".  A version is printed only in the shape of a version.  In the part of the report that only root reads, a file's or folder's name keeps to its own line whatever characters it holds, and an odd folder name is in quotes as the site's word.  From a review, and from making such a folder on the reference host.
- **A build log can have more than one writer.**  An entry's header may carry `author: NAME`, and `import-posts` credits the entry to that account; a change of name alone now reaches the site, as a change of title does.  A writer with no account stops the import before anything is changed.
- **A site's owners can upload a photograph.**  The largest upload was whatever PHP starts with, 2 MB, so a picture from a phone was refused.  It is now the platform's own setting, 25 MB unless `host-prepare --upload-limit` says otherwise, given to each new site, restored nightly by `site-enforce`, and pinned so nothing on a site can raise it.  Found by the first person to write the guide's steps from the screen.
- **A new site's contact form is addressed to its owner.**  The form's plugin addresses its first form to the site's admin address, which on this platform is the hosting team's, so every group's messages would have come to the hosting team once a host could send mail.  `new-site --owner` now addresses a form still as the plugin made it to the owner, and says so in its summary.  A site made with no owner, and every site made before this, is unchanged: an owner can set the address in the form's Mail tab.  Proven on the reference host on two throwaway sites.
- **A proposer: someone who drafts and suggests and cannot publish.**  A role of the platform's own, written in its rules and so on every site: drafts pages and posts, edits drafts, uploads, sends for review.  It has no right to edit what is already published, because WordPress has no "suggest a change" for a live page: tried on a real site, a person who may edit published pages and may not publish makes a live page's change public with a plain save.  `site-sso DOMAIN --grant EMAIL --role proposer` lets someone in as one.  Proven on the reference host as a real proposer and a real Editor against a live page and a draft; a stored role widened by hand gave the proposer nothing and was put back on the next request.
- **What visitors send through a site's contact form is for those who may publish.**  It was for anyone who may edit pages, which a proposer may.  `site-enforce --all` gives every site the new rules; on the reference host that read "10 things put right", one for each WordPress site.
- **A record of who stands where on each site, and the command that changes it** (`site-access`, `site_access.py`): owner, approver, proposer, kept by root.  Each change is made on the site and then written down, or not at all.  `new-site --owner` writes the owner; removing or renaming a site carries its people with it.  Everyone on record gets a reader's account on the desk.  `--check` compares the record with the accounts each site really has.  Nothing on the desk reads the record yet.
- **The desk's list carries what the new page will draw.**  A reading for every dial on every site (fine, look, needs, or none: a dial nobody read is no longer the same as one that is fine); space used and allowed as numbers; each site's people from the record of who stands where, never from the site's own list of users, with addresses given only to the site's owner and the hosting team; who the page was cut for.  **Every person on record is shown the sites they stand on.**  Once anyone is on record there is a list per account and none for everyone; where nobody is named on the tree the desk's Editors still see every site, and a reader sees only their own.  The page that draws all this is not built; today's page shows people as a name and a level.
- **The dash: the desk as its own page.**  A desk site's front door is now a page drawn from the design in `design/dash/`: a researcher's own sites, a college's outline, or the whole tree, each from the list the host cut for that person.  Signing in lands on it.  The stylesheet, script and theme a host serves are the design's own files (a test holds them identical), written into the page from a folder only root writes.  A host without those files is as it was, and the list under Sites in the dashboard is there either way.  **From it a site's owner invites someone as an approver or a proposer, and takes someone off:** the page writes down who asked, the host checks its own record that they own the site and carries it out through `site-access`, and whoever asked is shown what became of it, refusals with their reason.  A hold's release is asked from it; a hold, which needs a reason, from the list under Sites.  Reviewed before anyone used it, and three things changed: a site that could not be changed has its own words kept at the host and the page told one fixed sentence; no name for a person is taken from a request, and a name on the desk is not its holder's to change; the limits (twenty invitations, forty takings off an hour) are for the whole host, because the host cannot check who was signed in to the desk.  **A college's welcome is not connected** and says so when pressed.  The map is not on it yet.  Seen on the reference host by signing in as two people through the campus sign-in.
- **`host-prepare --owners-may-invite`** names the address endings a site's owner may invite.  With none named, only the owner's own.
- **A site made again under a removed site's name is not compared with the old one.**  The nightly look at each site's files remembers its settings file, and went on remembering a removed site's until the next night; a new site of the same name made before then was reported as changed by nobody the platform knew.  `remove-site` now has it forgotten.
- **A dial's links start where the settings say, and the settings have to say it whole.**  A `link_prefix` with no slash after its host matched addresses on somebody else's host.  Such a prefix now shows no links and the people on `top` are told.  From a review.
- **A time that has not come yet is not believed**, in a dial's reading or in the backup record.  From a review.
- **A desk that loses its tree file stops**, where it used to read "no file" as "nobody was ever named" and show everyone everything.  From a review.
- **Nothing on the desk site can set an account's address**, and a tree file that cannot be read stops the desk without opening it.  Both come from a review of the first version, in which a look-only account could take the address of someone the tree named and be shown their sites, and one lost comma showed everyone everything.  If you took `7d6526d`, take this.
- **The platform's rules file is written whole or not at all.**  The tool that puts it into a site did not check how much of a write was taken, so a disk that filled partway could have left a cut-short file that every page of the site loads.  It now writes all of it, and on any failure removes what it started and leaves the file that was there.  On the reference host a rules file made 2 MB longer went whole into a site filled to its limit: the platform's own files are not stopped by a site's limit.
- **A take-away copy can be read without WordPress.**  `site-export` now puts a `pages/` folder in the zip: every page and post as an HTML file and a Markdown file, drawn as a visitor was given it, with pictures and links between pages pointing inside the copy, and `index.html` listing them.  Drafts and private pages say so in their names.  Nothing the site draws is copied as it came; each page is rebuilt from a short list of plain elements, so no script, frame or form is in the copy.  `content.xml` is unchanged and is still the way back into a WordPress.
- **The nightly backup leaves a record of how each site stands.**  `backup-sites` writes `/var/lib/research-web-hosting/backup-status.json`, root's alone: for every site and for the host's own settings, when it was last tried, when it was last sent and checked, and how much is kept.  It is there for a page to show an owner whether their site is backed up; nothing reads it yet.  It also carries the date a rebuild from the backups was last rehearsed, which is whatever a person has written in `/etc/research-web-hosting-restore-proven`, and nothing until someone has.

**After taking it**

The same three commands as any release, and the restore of one test site:

```bash
sudo /opt/research-web-hosting/bin/host-prepare
sudo /opt/research-web-hosting/bin/site-enforce --all
sudo /opt/research-web-hosting/bin/launch-check
```

`site-enforce --all` will report "the largest upload was not 25 MB" on every WordPress site the first time, and fix it.  That is the new limit arriving.

`launch-check` will say "not ready" on a host that has no disk limit set, until you set one: `sudo host-prepare --site-limit 2G`, or your own number.  Sites already there keep the limit they have.  If your tree of units has nodes, it also lists any site whose unit is not one of them; place each with `site-tree --place`.

On a host with a desk, the new page and the new lists arrive together the next time `desk-refresh` runs, which is within the hour, or at once if you run it.  Nothing about who sees what changes until you name someone with `site-tree --staff`; name your own team on `top` first.

`host-prepare` takes the tracker's first copy from the counting service if page views are on, and restarts the sign-in limit's service once so that it files shut-outs as signals.  Until it has been run, a host passes the tracker through as 0.1.0 did.

**Not proven**

- A photograph of 20 MB or more going through the editor and being resized.  The limit was read back through the web server on one site; whether PHP's memory is enough to make the smaller sizes of a very large picture has not been tried.
- A list of units larger than one institution's 29, a list in JSON on a host, and a host whose Python cannot read YAML.  The last two are covered by tests only.  A host built from the bring-your-own-VM template could read YAML as it came.
- `--site-limit unlimited`.  A numbered limit has been given and read back on the reference host and on a host built from nothing.
- A dial filled by a real checking tool.  The readings on the reference host were written by hand in the shape a tool would leave.
- The desk's cut, with a security finding in the night's report.  That its words reach no file the desk can read is covered by tests; on the reference host the only line the night produced was a disk limit, which everyone concerned is meant to see.
- The desk's backup line in a browser, and from a record the nightly job wrote unattended.  It was read from a real record left by runs started by hand on a rebuilt host, and at later clock times to see it turn late and then missing.
- The rule that holds a desk account's address, against the dashboard's profile form and against an Administrator editing someone else.  It was tried through the REST API as a look-only account.  The other two pass through the same filter in WordPress's source and were not run.
- The desk's outline at the size of a real institution.  It was seen with nine sites under seven nodes.  It is plain HTML that opens and closes without script; nobody has looked at it with four hundred sites.
- A desk account whose address has a capital letter outside A to Z.  The host and the page lower-case an address differently for such letters, so that person would be shown nothing.  Not tried.
- The readable pages in a take-away copy, opened by a person.  They were made on a rehearsal host from ten real pages and a post, and read as text; nobody has opened one in a browser or a Markdown editor, on any machine.  Not tried: a site with hundreds of pages (each is drawn in turn, so a copy takes longer), a page that never finishes drawing (the limit is fifteen minutes a run), a roster or a publications list with real entries in it, a theme other than Twenty Twenty-Five, and text that reads right to left.
- The backup record, read by anything.  It was written on a rehearsal host by three real runs, one of them failing, and each time said what had happened.  No page shows it, and the nightly job itself was not left to write it: the runs were started by hand, to a throwaway place.  Asking restic how much each repository holds took about a second and a half a site over SFTP; a hundred sites was not tried.
- The 200 MB in the disk-limit warning.  It is twice the size of WordPress itself, a margin and not a measurement: an update was seen to fail with nothing free and with 4 MB free, and was not tried at sizes in between.  A whole disk that fills, as opposed to one site's limit, was not tried at all.
- Host logs sent to a Log Analytics workspace from the Azure template.  It is one optional setting, off unless a workspace is named, and it sends sign-ins and sudo, daemon warnings and the platform's own event lines, never web access logs.  It follows Microsoft's documentation and has been neither compiled nor deployed.
- The tracker served from the host's own disk, on a host visitors reach directly.  It runs on the reference host and a rehearsal host, both behind a front door: on the first a visit in a real browser was still counted after the change; on the second a stand-in service offering a different script was ignored by every site and reported by `counting-sites`.  A host prepared before this change passes the script through from the service until `host-prepare` is run on it again.
- The outbound rule on a host that visitors reach directly.  It now looks only at the packet that opens a connection; that was loaded and tried on a rehearsal host behind a front door.
- The contact form's limits under a real burst from many networks at once; they were tried on a rehearsal host from one machine.
- The list of sites longest left alone, with a plugin's own kind of content counted, on a site whose roster has real entries.  On the reference host a throwaway roster entry moved a site's date and a throwaway kept message did not; both were then removed.

## 0.1.0 — 7 December 2026

The first release.  It is the first point at which everything below has run together on a host for a night with nobody watching.

Where that stands: the reference host has been through two nights alone, on 6 and 7 December 2026.  On both, security updates, the backup to another machine, putting each site's rules back and the update of every site ran from their timers and worked; the weekly window ran on the Sunday; and the morning check asked for nobody.  The second night was on this release's tooling, with page views switched on.  The tag is on the commit that host ran, plus a corrected comment and two documents.

**What is in it**

- **Two templates** that build a host: Azure, and any VM you bring (`templates/`).
- **The platform tooling** (`platform/`).  A site's whole life by command: create, add people, launch, rename, hold, export, remove.  WordPress sites from a supported catalog, and static sites.
- **The night shift.**  The host patches itself, backs every site up to another machine, puts each site's rules back, updates every site one at a time, and looks at each site's files from outside the site.  One command in the morning says how it went.
- **The rules every site carries** and no dashboard can switch off, including acceptance of your terms at sign-in.
- **Smaller backups.**  The command-line tool that manages WordPress no longer keeps its downloads in each site's home.  Measured on a rehearsal host, that was 45 MB of a 183 MB site.  The two commands under "After taking it" clear what an existing host has gathered.
- **Backups a site at a time, with restic,** if you choose them (`BACKUP_RESTIC`): each site in an encrypted repository of its own, only what changed sent each night, one key the host makes and a person copies off onto a recovery sheet.  The control panel still makes and restores each backup.  The older way, a full copy of everything every night, is still there and is still what the Azure template uses.
- **Campus sign-in**, optional, with passwords switched off on a connected site.
- **Mail from the platform itself**, through one relay you name, to the domains you list.  Sites are given no way to send, and the host refuses any account but root a mail connection out, so a site that has been broken into cannot use your relay either.
- **Page views, counted by your own service** if you run one, reported through the site that was visited so the service never faces the public.  The figures are the visitors' word: nothing checks that a report came from the site it names.
- **A contact form that works without mail.**  Its messages are kept on the site, and the site's owners read them in their dashboard.  Nothing else about a sender is kept: the form's companion plugin would build an address book, and record the sender's network address and browser beside each message, and the rules stop both.  You say how long messages are kept (`host-prepare --messages-kept DAYS`), and the nightly update removes older ones; until you do, they stay until an owner deletes them.
- **Two read-only checks:** `launch-check`, for whether a host is ready for somebody else's site, and `last-night`.
- **The playbook and the faculty guide.**

**After taking it**

On a host that already runs an earlier commit of the tooling:

```bash
sudo /opt/research-web-hosting/bin/host-prepare
sudo /opt/research-web-hosting/bin/site-enforce --all
sudo /opt/research-web-hosting/bin/launch-check
```

Then restore one test site from a backup and throw it away, as [moving the pin](playbook/your-own-copy.md#moving-the-pin) says.  That holds for every release, including the ones that say nothing about backups.

**By hand, on a host bootstrapped before this release**

The bootstrap installs once and is not run again.  A host built from an earlier copy of a template does not have:

- **The guest firewall as now written.**  Hosts built before the panel's version 8 were given a different firewall, and the panel's upgrade replaces it with a profile that opens more than this service uses.  Compare what is loaded against the table in the template's bootstrap.  `host-prepare --metrics-from` needs the new table and will say so.
- **The backup job's name, on a host built from the Azure template.**  It was `virtualmin-blob-backup` there and `virtualmin-offhost-backup` everywhere else, and the tooling only ever looked for the second.  On such a host the morning read called the backup "not switched on", a failed backup told nobody, and the weekly restart did not wait for it.  The template now uses the one name.  An older host has to be rebuilt, or have its two unit files renamed and `host-prepare` run again.
- **The backup script's newer half.**  Copy the template's backup script over the installed one; it now carries the platform's own settings files.  That copy is also what lets a host move to restic later: set `BACKUP_RESTIC` in `/etc/research-web-hosting.conf` and empty the other backup settings, `dnf install restic`, then `backup-key mint`.

And on any WordPress site made before this release, once, as the site's own account:

- `wp plugin install flamingo --activate`, so the contact form's messages are kept.  Until then its visitors are shown an error, and `launch-check` names the site.
- `wp cap add editor use_teachpress`, so the site's owners can open the publications plugin.

With no real sites on it yet, rebuilding such a host from the current template is less work than converging it.  The Azure template's notes say how.

**Not proven**

- The Azure template has not been deployed since its bootstrap changed.  The bring-your-own-VM template has, on five empty machines, the last of them at the head of `main` with everything above in place: bootstrap, verification, first sites, units, limits.  Its backups had not yet run.
- Restic backups beyond one rehearsal host: a whole host rebuilt from them, Azure Blob as the place they are kept, pruning over months, and the recovery sheet in a person's hands.  One site was deleted and brought back from its repository, identical.
- Campus sign-in against a real campus identity provider.  Everything so far is against a stand-in.
- Certificates held on the host, with public names, on the new tooling.
- Mail.  No site on a host built from these templates can send any.  Contact forms keep their messages on the site instead, and nothing tells an owner a message has arrived except their own dashboard.  The platform's own sender has been proven against a mail sink and not against a real relay.
- That a counting service which has been taken over can do no more than spoil the counting.  It cannot be opened as a page under a site's name, and it can still write the script every counted page runs.
- Page-view counting at any size.  It works from end to end on two hosts against one running service: sites registered, a visitor's pages counted, a visitor from outside counted as themselves and not as the front door.  That is three page views.  Nothing yet reads a figure back for a site's owners.
- The rule that keeps site accounts from opening mail connections, on any firewall but the one these templates write.  It was proven on a rehearsal host, including across a restart of the firewall and a restart of the host.
- Spam through the contact form.  A site keeps at most five messages from one address in ten minutes and sixty in an hour altogether, by whichever of its three ways the form is reached; nothing filters what the messages say.  Someone with many addresses can spend a site's sixty, and its form then refuses everyone until the hour turns.  The site reports that to the host once, as a line in the signal log (`form_closed`); nothing reads that log aloud.
- A restart the host gives itself.  The reference host's first weekly window found nothing that owed one, so it stayed up.  A restart of the host has only ever been asked for by hand.
- Anyone who did not write the tools following the pages.
- More than a handful of sites on one host.  The largest any of this has run with is eight.  One fault that only a long list of sites would show was found by reading, and fixed; there may be others.
