# The Host's Signals, for the People Watching Them

A host built from this playbook writes one line to its system log when something happens that changes how safe a site is.  This page is for whoever receives those lines: a security team, or the hosting team's own on-call person.  For each line it says what happened, what an ordinary week looks like, which of the platform's own routines produce the same line, and what to do first.

It is written so that a person who has never seen the platform can act on an alert at three in the morning.

## What a line looks like

```
research-web-hosting: signal {"event": "role_set", "id": "0123456789abcdef", "origin": "web", "role": "administrator", "site": "lab.unit.example.edu", "time": "2026-12-07T03:00:00Z", "was": "editor"}
```

- It is written under the name `research-web-hosting`, to the `local5` facility, at Notice.
- **`event`** is one of the nineteen below, and nothing else ever appears there.
- **`site`** is the site's address.  The host works it out from which account wrote the line; a site cannot write a line in another site's name.  Two events are about the whole host and carry no site.
- **`origin`** says who acted, and it does most of the work of telling ordinary from alarming:

| `origin` | Who | Read it as |
|---|---|---|
| `host` | A command run on the host, as the site's account | The hosting team's own tools, or the nightly update.  Ordinary. |
| `web` | Someone signed in to the site's dashboard | A person.  For most events below, nobody a site's owners know can do this from a dashboard, which is the point. |
| `check` | The host's nightly look at each site's files | The host saw it; the site was not asked. |
| `limit` | The sign-in limit | The host shut an address out. |

- **`id`** is how you ask for more.  See the next section.

## What is not in a line, and how to ask

A line never says who.  No account name, no address, no file name, and nothing anyone wrote, edited or read.

The host keeps a second copy of every line with those details: the accounts involved, the address that was shut out, the files that were found.  It is in `/var/log/research-web-hosting/audit.log`, readable by root only, never sent anywhere, and deleted after thirty days.

Both copies carry the same `id`.  So an investigation goes: you have a line and a reason; you give the hosting team the `id`; they open the kept copy on purpose and tell you what it says.  Thirty days is the window.  If you will need it longer, ask for it to be set aside before then.

## The one rule worth an alert on day one

**A site's owners cannot change roles, switch plugins or themes, or install anything from their dashboard.**  They are Editors, and the platform's rules switch installing off for everyone.  The hosting team does those things with commands on the host, which arrive as `origin: host`.

So any of these with `origin: web` means an Administrator did it by hand in a dashboard, which is either the hosting team doing something unusual or someone who should not be there:

`role_set` · `role_added` · `role_removed` · `account_deleted` · `plugin_on` · `plugin_off` · `theme_switched` · `code_changed`

Ask the hosting team first.  If nobody there did it, treat it as an intruder.

## The first move, when it is one

```
sudo site-hold DOMAIN --closed --reason "one sentence the site's owners can read"
```

A closed site answers nobody, its owners included, and depends on nothing but the web server.  Nothing is deleted and nothing in the site changes, so the evidence stays as it was; `site-hold DOMAIN --release` puts it back.  Close first and look second.  The [runbook](runbook.md) has the rest: delete nothing, tell whoever handles incidents, leave cleaning or restoring to them and the owners.

There is a gentler lever, a hold without `--closed`, where visitors get a holding page and the owners can still sign in.  It is for content, not for a break-in: a hold relies on the site's own WordPress behaving.

## Each signal

### A role set, added or removed: `role_set`, `role_added`, `role_removed`

- **Means:** an account on the site was given a role, lost one, or had it changed.  `role` is the new one; `was` is the old.  A new account shows up as a role being set.
- **Ordinary:** a handful a month per site, all `origin: host`: the hosting team adding or removing a person.  A burst on one site when it is first made.
- **The platform's own:** making a site, and adding or removing a person, both through the hosting team's command.  Always `origin: host`.
- **Look when:** `origin: web`, at all.  Or `role` is `administrator` from any origin and the hosting team did not expect it: owners are Editors, and the only Administrator on a site is the hosting team's own account.
- **First move:** ask the hosting team.  Unexplained, close the site.

### An account deleted: `account_deleted`

- **Means:** an account was removed from the site.  `was` is the roles it held.
- **Ordinary:** rare.  Someone left a research group.
- **The platform's own:** the hosting team removing a person, `origin: host`.
- **Look when:** `origin: web`, or the account that went was the hosting team's own (`was` is `administrator`).  Removing the administrator is how an intruder locks the hosting team out.
- **First move:** ask the hosting team.  Unexplained, close the site.

### A plugin switched on or off: `plugin_on`, `plugin_off`

- **Means:** a plugin already on the site was switched on or off.  `plugin` is its short name.
- **Ordinary:** a few when a site is made.  Afterwards almost never: the catalog's plugins are on from the start.
- **The platform's own:** making a site, `origin: host`.
- **Look when:** `origin: web`.  Or `plugin` is a name that is not in your catalog, from any origin.  Or `plugin_off` for whatever your institution relies on, such as the plugin that does campus sign-in.
- **First move:** ask the hosting team.  A plugin that is not in the catalog, switched on from a dashboard, is a closed site.

### The theme switched: `theme_switched`

- **Means:** the site changed to another installed theme.  `theme` is its short name.
- **Ordinary:** once or twice in a site's life, by request.
- **The platform's own:** the hosting team switching it for the owners, `origin: host`.
- **Look when:** `origin: web`, or a theme that is not in your catalog.
- **First move:** ask the hosting team.

### Code installed or updated: `code_changed`

- **Means:** WordPress installed or updated a plugin, a theme or itself.  `kind` says which and `action` says whether it was an install or an update.
- **Ordinary:** every night, in the hour of the nightly update, `origin: host`, on each site that had an update waiting.  This is the noisiest line by far and nearly all of it is the platform patching.
- **The platform's own:** the nightly update, and making a site.
- **Look when:** `origin: web`, ever.  Installing from a dashboard is switched off on every site, for everyone, so this should not be possible.  Or `origin: host` far outside the nightly hour on a day the hosting team was not working on that site.
- **First move:** `origin: web`: close the site.  Otherwise ask.

### Terms accepted: `terms_accepted`

- **Means:** a person accepted your terms of use and privacy notice at sign-in.  `version` is the version they accepted.
- **Ordinary:** once per person when they first sign in, once a year after, and everybody again when you publish a new version.
- **Look when:** never, as an alert.  It is a record: the count of these against a version is how you show the terms were put in front of people.
- **First move:** none.

### A contact form closed for the hour: `form_closed`

- **Means:** the site's contact form received its sixtieth message of the hour and is refusing more until the hour turns.  Said once for that hour.
- **Ordinary:** never, for a research group.  Sixty messages in an hour is a script.
- **Look when:** it repeats hour after hour on one site, or appears on several sites at once.
- **First move:** nothing urgent; the limit is doing its job and the site is otherwise unaffected.  Tell the site's owners that their kept messages for that hour are probably junk.  If it goes on for a day, the hosting team can take the form off the page.

### Someone taken off a site tried to sign in: `signin_refused_no_role`

- **Means:** a person with an account on the site and no role on it signed in at the campus sign-in and was turned away at the site, with no session.  Such an account is one whose owner was taken off the site after writing something there; the account is kept so that what they wrote keeps its author.
- **Ordinary:** once, from someone who had not heard they were taken off.
- **Look when:** it repeats from one person, or one person does it on several sites.
- **First move:** none for the host; they got nothing.  If it repeats, tell the site's owner who is trying.

### Someone signed in as the host's own account: `signin_refused_support_account`

- **Means:** a person signed in at the campus sign-in under the address the host's own account carries on every site (`host-prepare --support-email`), and was turned away at the site with no session.  That account is an Administrator, and the sign-in matches people to accounts by address.
- **Ordinary:** never.  The support address should be one nobody can sign in with.
- **Look when:** always.  Once is enough.
- **First move:** find out who holds a sign-in under the support address, at your sign-in service; the site cannot tell you.  Then either take that sign-in away or set a support address nobody can sign in with.  They got nothing: the site refused them.

### Scripts among the uploads: `scripts_in_uploads`

- **Means:** the nightly look found program files in the folder where a site keeps its pictures and documents.  `count` is how many.  The web server refuses to run anything there, so they do nothing where they are.
- **Ordinary:** never.  Nothing an owner can do through the dashboard puts one there.
- **The platform's own:** none.
- **First move:** close the site.  It is still the first thing most intruders leave, and it means something wrote where it should not have.

### WordPress's own files changed: `core_changed`

- **Means:** files of WordPress itself differ from what WordPress published for that version, or there are files among them it never shipped.  `count` is how many.
- **Ordinary:** never.
- **The platform's own:** none.  The nightly update replaces these files with published ones, which is not a difference.
- **First move:** close the site.  Closed, not on hold: a hold still serves WordPress's own folders.

### A plugin's files changed: `plugin_changed`

- **Means:** a plugin's files differ from the release it claims to be, or include files that release never had.
- **Ordinary:** never, for a plugin from the catalog.
- **The platform's own:** none.  A plugin that did not come from WordPress.org cannot be compared and is reported differently, in the nightly report and not as this line.
- **First move:** close the site.

### A folder that is a link: `linked_folder`

- **Means:** a folder that should be an ordinary folder inside the site is a link to somewhere else.  The host did not follow it.
- **Ordinary:** never.
- **The platform's own:** none.
- **First move:** close the site, and tell the hosting team before anyone runs a backup, a restore or a take-away copy of it.

### The settings file changed: `config_changed`

- **Means:** the site's settings file is not as it was at the last look, and none of the platform's tools changed it.
- **Ordinary:** never.  That file holds the site's database password and the switches that keep installing off.
- **The platform's own:** none that produce this line.  When the hosting team's tools change that file they tell the check so, and it stays quiet.
- **First move:** close the site.

### Code in a session file: `code_in_sessions`

- **Means:** the nightly look found PHP code inside the files where a site keeps what it remembers about a visitor.  `count` is how many.  Nothing runs those files, so the code does nothing where it is.  It is somebody's words, put where a second fault could run them.
- **Ordinary:** never.  A session holds a few names and numbers.
- **The platform's own:** none.
- **First move:** close the site.  Then ask how the words got there: each site's PHP is set to keep no note of an upload in a session, and the nightly rules check says whether that setting still holds.

### An address shut out of signing in: `address_shut_out`

- **Means:** one network address failed to sign in so many times, across all the sites together, that the host now refuses it everything for a day.  `count` is the number of failures that did it.  No site is named, because the failures are counted across every site, and no address is in the line.
- **Ordinary:** a few a week on a host whose sign-in pages face the internet; a person who has forgotten a password does not get this far.  None at all where sign-in is limited to campus networks, which makes any there interesting.
- **The platform's own:** none.
- **Look when:** many in an hour.  One address being shut out is the limit working; twenty is somebody working through a list from many addresses, and the question becomes whether any guess succeeded.  Put this beside sign-ins in your own identity provider's logs.
- **First move:** nothing on the host; it has already acted.  If you need the addresses, give the hosting team the ids.

## What a line cannot tell you

These are the limits, and a security team should hear them from us first.

- **A site that has been broken into can stop sending.**  Lines from a site are a tripwire for the ordinary case, where the change is the first thing an intruder does.  The nightly look at the files does not depend on the site, and is the other half.
- **A site can lie about itself.**  It cannot write as another site, cannot use an event that is not on this page, and cannot put a name or a sentence in a line.  It can send a true-looking line about itself that is false.
- **The nightly look is nightly.**  A file changed at noon is seen that night.
- **Silence is not a line.**  Nothing here says "this site has stopped reporting".  A host that has gone quiet shows in the nightly jobs' own results, which go to monitoring and not to this log.
- **Not said as a line today:** a site put on hold or released; a scheduled job or login key found in a site's account (that one is in the hosting team's nightly report, under "look at"); what the nightly check of each site's rules put right; the nightly jobs' results.
- **Nothing about what people do.**  Pages written, edited, published or read are not here and are not to be added.  The platform watches the house.

## Starter queries

If the lines go to a Log Analytics workspace, [`templates/azure/queries/`](../templates/azure/queries/) has one query per alert worth having, written against the standard `Syslog` table.  They follow Microsoft's documentation and **have not been run against a workspace**.  Anywhere else, the filter is the same idea: facility `local5`, the name `research-web-hosting`, then the JSON after the word `signal`.
