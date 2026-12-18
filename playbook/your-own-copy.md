# Your own copy: a pinned fork, an overlay, and where the secrets go

This repository is generic on purpose.  It names no institution, and nothing in it has to change for yours to use it.  Everything that makes a host *yours* is a small set of plain files that live somewhere else.

That separation is worth protecting.  Nobody at your institution can review a platform.  They can review forty lines of settings that say which networks reach the dashboard, what the directory is called, and which terms people accept.

## Three places, and what goes in each

| Place | Who can see it | What lives there |
|---|---|---|
| **Upstream** | everyone | This repository.  Generic, and released as tags. |
| **Your fork** | your institution | An unmodified copy of upstream, held at one tag.  It exists so that your hosts are built from something you hold, and so that moving to a newer release is a decision someone made on a day you can name. |
| **Your overlay** | your hosting team | A private repository of settings: everything on this page that is not a secret. |
| **Your secret store** | a pipeline, and very few people | The handful of values that open something.  Never in the fork, never in the overlay. |

Keep the fork unmodified.  The moment it carries a local change, every upgrade becomes a merge.  If the platform needs to behave differently for you, that is either a setting, in which case it belongs in the overlay, or a change everyone would want, in which case send it upstream.

## What the overlay holds

**Start from the skeleton.**  [`templates/overlay`](../templates/overlay/README.md) is an overlay with nothing of anyone's in it: the folders, the settings file with every setting named, and the platform's example files where yours go.  Copy it out into a private repository of your own and fill it in.  One command, [`overlay-apply`](../platform/bin/overlay-apply), lays it on a host; the same command with `--check` says where a host differs from it and changes nothing.

Settings for building the host:

| File | What it says |
|---|---|
| The bootstrap settings (`bootstrap.env` for a VM you bring, the parameters file for Azure) | The host's own name, the administrator account, the networks that may reach SSH and the panel, the data disk, where backups go. |

Settings the platform reads on the host.  Each is a file under `/etc`; the examples are in [`platform/`](../platform/README.md).

| File on the host | What it says | Written by |
|---|---|---|
| `research-web-hosting-platform.conf` | Who holds the certificates, the front door's address, the networks that reach the dashboard, addresses never shut out, the support address, which site the nightly update tries first, which site holds the directory, where your page-view counting service is, the mail relay the platform sends through and the address it sends from, how many days a site keeps what visitors send to its contact form, whether the host patches itself and when. | `host-prepare`, from its options.  It can also be laid down as a file. |
| `research-web-hosting-directory.json` | The directory's title and introduction, your units and their names, the sites to leave out. | you |
| `research-web-hosting-bar.json` | The line across the top of every site: its label and links. | you |
| `research-web-hosting-terms.json` | The terms of use and privacy notice people accept at sign-in, their version, and the short introduction to watch. | you |
| `research-web-hosting-analytics.json` | Each site's identifier in your page-view counting service. | you |
| `research-web-hosting-dials.json` | What the desk's dials are called and what each state means in your words: how long without an edit is too long, and the dials your own checking tools fill. | you |
| `research-web-hosting-design.json` | Your institution's brand colors, as the host kept them from your DESIGN.md. | `host-prepare --design`, from the DESIGN.md in your overlay |

One more file is yours and lives nowhere on the host: **the list of your units**.  It is read in with `site-tree --load` and not kept; the tree it makes is.  Keep the list in the overlay, have the pipeline run `site-tree --load` after `host-prepare`, and a change to your units is a change to that one file.  If the institution already publishes such a list for another system, the overlay can fetch that one: `platform/units.example.yaml` gives the shape, and fields this does not know are not read.

**Your DESIGN.md.**  If your brand office keeps one, put it in the overlay and give it to the host:

```bash
sudo host-prepare --design /path/to/overlay/DESIGN.md      # or: --design none
sudo design-read /path/to/overlay/DESIGN.md --check       # what would be kept, changing nothing
```

The host reads it once and keeps only what passes, and says what it kept and what it did not.  Kept: the design's name, and seven brand colors (`primary`, `on-primary`, `secondary`, `tertiary`, `surface`, `on-surface`, `outline-variant`) with the same seven under `dark`.  Each has to be a color written as `#` and six digits, and words have to be readable on their ground, 4.5 to 1.  `primary` is measured twice: under `on-primary`, as a button, and on `surface`, because the desk draws its links in it.  Not taken: `error` and `warning`, which stay the host's so that "on hold" always looks like "on hold"; a surface those cannot be read on; and type, spacing, corners and components, which the desk keeps its own for now.  A named font would be either files your overlay brings or a call to someone else's server from every visitor's browser, and the platform makes no such call.

The desk wears what was kept.  The line across the top of every site and the guide's design do not read it yet: give the guide's design your color by hand (`"color=#16294a"`).  A logo is not taken yet either.  `launch-check` says which design the host wears and from which file.

And the words:

- **The guide's facts.**  The guide names no institution.  Where only you can say something, a page has a phrase in brackets: what the desk is called, how to reach your team, how long an answer takes, what people call your sign-in page, where a group clones each Zensical starter from.  Say each once, in the overlay's `guide/words.json`, and give that file to `md2blocks --words` when you build the guide.  Your pages then say your facts and are still the release's pages, so the next release's guide loads over them with nothing to bring together.  Editing a page on the site is for what the release could not have known to leave a place for: your office hours, your own photographs.
- **Your terms of use and privacy notice**, adapted from the [templates](terms-of-use-template.md).
- **The pin.**  One line naming the upstream tag your hosts are built from.

## What goes in the secret store

| Secret | Where it ends up on the host |
|---|---|
| The key your pipeline uses to reach the host | nowhere on the host; its public half is in the administrator's `authorized_keys` |
| The sign-in service's registrar secret | `/etc/research-web-hosting-identity.conf`, readable by root only |
| The vulnerability feed's key | `/etc/research-web-hosting-vulnerability-feed.conf`, readable by root only |
| The host's account at your page-view counting service, if you run one | `/etc/research-web-hosting-counting.conf`, readable by root only.  An ordinary account, not an administrator's. |
| A chat webhook's address, if failures are reported that way | inside `/etc/research-web-hosting-notify`, owned by root, mode 0700.  Root runs this file when a job fails, so nothing but root may be able to write it. |

Three rules for the pipeline that puts them there:

- **Write a secret into its file; never pass it as an option.**  Anything on a command line can be read from the process list by every account on the host, and every site is an account.
- **Never print one.**  Mask them in the pipeline's log, and do not echo a file to check it arrived.  Check its size and its owner.
- **Root only, from the first moment.**  Set the mode before the content, not after.

The best secrets are the ones that never exist anywhere else.  The key the host signs in to its backup store with, each site's own sign-in secret and each site's database password are made on the host and never leave it.  Leave them out of the store.

### The one secret no pipeline delivers

If the host's backups are restic repositories (`BACKUP_RESTIC`), they are encrypted with one key, and that key is not in the secret store either.  Nobody chooses it and nothing delivers it:

- **The host makes it.**  `backup-key mint`, once, on a new host.  It lives in `/etc/rwh-backup.key`, readable by root, and deliberately outside the `research-web-hosting*` files a backup sweeps up: a key kept inside the backups it opens is no use on the day it is needed.
- **A person copies it off.**  Making the key prints a recovery sheet and waits: the key, where the backups are, how to reach them.  On paper and on a flash drive, in one envelope, in a safe, with the key's check written on the outside so the envelope can be compared with the host once a year without opening it.  The flash drive is a convenience; everything on it is on the paper.  If your institution also keeps a copy somewhere else, such as a password manager, that is one more place to compare and one more place to guard.  Until someone confirms the copy, every night's backup ends as a failure that says why.
- **A rebuilt host is given it back by hand.**  `backup-key install`, from the sheet.

That is on purpose.  A pipeline that could deliver the key is one more place it could leak from, and a lost pipeline would lock you out of your own backups.  The envelope is the copy that does not depend on anything else still working.

## What the host keeps for itself

Some files under `/etc` look like settings and are not yours to write:

- `research-web-hosting-held.json` — which sites are on hold, and why.
- `research-web-hosting-blocked.json` — which plugins and themes are switched off everywhere.
- `research-web-hosting-tree.json` — how your units nest, which site was placed where by hand, and who is named on each part.  It decides what each person on the desk is shown.  The nesting comes from your list of units; the placing and the people are said on the host and are in no other file.

Those are decisions people made on the host, recorded by the tools that carried them out.  They are not in the overlay; putting them there would undo the last hold the next time the pipeline ran.  They are in the nightly backup, with every other `research-web-hosting*` file from `/etc`, which is how a rebuilt host gets them back.

One of them matters to the order you rebuild in.  A host with no tree file shows every site to everyone with a desk account, because that is what a host that never made a tree does.  So on a rebuilt host, put the settings back from the backup before you give anyone a way in to the desk, and run `sudo site-tree` to see that the tree came back with them.  A host that loses the file while its desk is in use is a different case and is caught: the desk was writing a list for each person, finds those lists and no tree, and stops with every list as it was until the file is back.

Note what that means: the backup contains the secrets in the table above.  Whoever can read the backups can read them.  With restic that is whoever holds the key on the recovery sheet, and nobody who merely reaches the storage.

## Putting it on a host

1. Build the host from the fork, with the overlay's bootstrap settings.
2. Put the tooling on it from the fork, as [First sites](first-sites.md) describes.
3. Put the overlay on the host and run `sudo overlay-apply OVERLAY`.  It checks every file before laying any, lays the settings into `/etc`, runs `host-prepare` with no settings on its command line, reads your units in, and reports on your kept plugins.
4. Put the secrets in place, from your secret store.  `overlay-apply` never lays one, and refuses an overlay that holds one.

`overlay-apply` is written to be run again: a host already as the overlay says is told so and left alone.  It takes its own copy of the overlay's files first, refuses a link, and refuses a file that anyone but root or the person who ran `sudo` could change.  The settings file is read by root as shell, so it takes only plain `NAME=value` lines whose names `host-prepare` knows, each saying only what that setting can say.  `host-prepare` checks every setting again itself.

**Who can write the overlay can change the host.**  Not everything: no line of it is run, and a setting can only say what that setting can say.  But the settings decide which networks reach the dashboard, where mail goes and which site carries the desk.  Give the repository the same care as the host's own `sudo` list: few people can push to it, and a change is read by a second person before it is applied.

By hand, step 3 is: lay the overlay's files into `/etc`, then run `host-prepare` with no options.  That is how a host was rebuilt from its backups: the settings went back into `/etc`, `host-prepare` ran with nothing on its command line, and the host came up as it had been.  The first time, when there is no settings file yet, run `host-prepare` once with its options and copy the file it writes into the overlay.

**The test that an overlay is whole** is to build a second host from it alone and compare the two.  That has not been done yet; see below.

## Moving the pin

1. Read what changed between your tag and the new one, in [the list of releases](../CHANGELOG.md).  Each entry says what to run afterwards and what has to be done by hand.
2. Move the fork to the new tag.
3. On a staging host first: put the new tooling on, run `host-prepare` with no options, then `site-enforce --all`.
4. Leave it a night.  In the morning, `last-night`.
5. **Prove a restore.  Every time.**  Keep one test site on the staging host for this.  Remove it, restore it from last night's backup, run `site-enforce` on it, look at it in a browser.  An upgrade that has not restored anything has not been tested where it matters, and the day you learn a release broke your restores should not be the day you need one.  It is the step people skip when the upgrade is small and the hour is late, which is why it is written as a step.
6. Then the same on the real host.
7. Load the release's guide pages, then build the examples again and place them, both as [the runbook](runbook.md) says.  A placed example is a saved copy of the day it was built: that day's words and design, that day's version of its theme, the host's bar as it was, and news dated from that day.  Nothing on the host renews it; only a build does.

`host-prepare` and `site-enforce` are written to be run again and to bring a host and its sites to where the new release says they should be.  The template's bootstrap is not: it installs once and refuses a second run.  A release that changes the bootstrap says so, and says what to do by hand on a host that already exists.

## What is not here yet

Said plainly, so nobody plans around something that does not exist:

- **A host built from an overlay alone.**  `overlay-apply` has been run against a host that was prepared by hand, to bring an overlay level with it.  Nobody has yet built a new host from nothing but a fork and an overlay.
- **Icons and a logo from the overlay.**  The skeleton has a place for your icons.  Nothing reads it yet.
- **Bringing an edited guide page and a release's together for you.**  A page you edited on the site is kept, and when a release changes that same page the loader says so and, with `--diff`, shows what the release changed since you took it.  A person then takes the release's page, keeps the site's, or has the page with both written: the loader hands over the three versions as files and takes the merged page back, and [a page of instructions](for-an-agent-merging-a-guide-page.md) is there for an agent of yours to write it from.  No tool here folds the two together on its own, and nothing an agent writes is loaded without a person.  The fewer pages you edit, the less there is of this: say your facts in `guide/words.json` and most pages stay the release's.
- **Your own pages in the guide.**  A page you add on the site is yours and the loader never touches it.  Nothing yet builds pages of your own from markdown kept in the overlay, beside the release's.
- **Your sites as a list.**  Sites are made by command and remembered by the host and its backups.  Nothing builds a host's sites from a file in the overlay.
- **Changing the catalog or the starter pages from the overlay.**  Both live in the tooling.  A different catalog today means a change to the fork, which this page has just told you not to make.  Tell upstream what you needed.
- **A reference pipeline.**  The order of steps above is proven by hand.  Nobody has published the pipeline that runs them, or the step that puts the overlay on the host.
- **One command that proves a restore.**  Step 5 of moving the pin is still several commands: fetch last night's copy of the test site (`backup-fetch`, where the backups are restic repositories; it prints the next command), restore it with the control panel's own restore, then `site-enforce`.  The template's notes on [rebuilding a host from its backups](../templates/proxmox/README.md#rebuilding-a-host-from-its-backups) give them in order.
