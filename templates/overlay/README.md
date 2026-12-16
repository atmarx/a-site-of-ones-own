# An overlay, to copy out and fill in

This folder is the shape of an overlay: your institution's private repository of settings.  [Your own copy](../../playbook/your-own-copy.md) says why there is one and what never goes in it.

**Copy this folder out into a repository of your own, and keep that repository private.**  Do not fill it in here: this repository names no institution, and a fork that carries yours has to be merged at every release.

```bash
cp -r templates/overlay ~/our-overlay && cd ~/our-overlay && git init
```

## What is in it

| Here | What it is | What reads it |
|---|---|---|
| `PIN` | One line: the release your hosts are built from. | `overlay-apply`, which says when a host runs another |
| `bootstrap/` | The settings a host is built with, before any of the platform's tools are on it. | you, when you build a host from a template |
| `etc/research-web-hosting-platform.conf` | The host's settings. | `host-prepare` |
| `etc/research-web-hosting-bar.json` | The line across the top of every site. | every site |
| `etc/research-web-hosting-directory.json` | The directory's title and introduction, and your units' names. | the directory |
| `etc/research-web-hosting-terms.json` | The terms and privacy notice people accept at sign-in. | every site |
| `etc/research-web-hosting-analytics.json` | Each site's identifier at your page-view counting service. | every site |
| `etc/research-web-hosting-dials.json` | What the desk's dials are called, in your words. | the desk |
| `etc/research-web-hosting-kept.json` | The plugins this host keeps that are not in the catalog, and why. | the nightly update |
| `kept/SLUG.zip` | The package of a plugin you keep from a file, for every new site. | `kept-plugins`, `new-site` |
| `brand/DESIGN.md` | Your institution's design, if your brand office keeps one. | `design-read` |
| `brand/refusal-page.html` | The page someone off your network is shown. | `host-prepare --refusal-page` |
| `guide/words.json` | What only your institution can say in the guide: what the desk is called, how to reach your team, how long an answer takes. | `md2blocks --words`, when you build the guide |
| `brand/icons/` | Your institution's icons.  A place for them; this release does not read them yet. | nothing yet |
| `map/hierloom.js` | The map of your units the desk draws, if you bring one. | `host-prepare --map` |
| `units.yaml` | Your institution's own list of its units. | `site-tree --load` |

Every one is optional.  Delete what you do not use: a file that is not there is not laid, and the host keeps what it has.  The JSON files here are the platform's examples, word for word; each says inside what it is for.

**Until you have filled it in, nothing is laid.**  The settings file has `REPLACE_WITH_` where your own values go, and `overlay-apply` lays nothing from an overlay that still has one.

## Putting it on a host

Put the folder on the host, as yourself, somewhere only you can write.  A file or folder that your group or anyone else could change is refused, which is how a checkout comes on some machines: `chmod -R go-w ~/our-overlay` puts a copy right.  Then:

```bash
sudo /opt/research-web-hosting/bin/overlay-apply ~/our-overlay --check    # where the host differs; changes nothing
sudo /opt/research-web-hosting/bin/overlay-apply ~/our-overlay            # lay it, and prepare the host
```

It is written to be run again.  A host that is already as the overlay says is told so and left alone.

What it does, and what it refuses, is at the top of [`platform/bin/overlay-apply`](../../platform/bin/overlay-apply).  In short: it checks every file before laying any, lays what differs into `/etc`, runs `host-prepare` when a setting, the design, the page or the map changed, reads your units in, and reports on your kept plugins.

## What never goes in here

- **A secret.**  The sign-in service's secret, the counting account, the vulnerability feed's key, the failure notice's script, the backup key.  `overlay-apply` refuses an overlay that holds one, by name.  They come from your secret store, after the overlay is laid.
- **What the host decides for itself.**  Which sites are on hold, what is switched off, the tree, who may do what on a site.  Those are in the host's backups.
- **Your sites.**  Sites are made by command and remembered by the host and its backups.

## Starting from a host you already run

1. On the host: `sudo overlay-apply ~/our-overlay --check`.  It names every setting the host has that your overlay does not.
2. Copy `/etc/research-web-hosting-platform.conf` over the one here and take out its `MAP_SHA256` line.
3. Copy the host's own `/etc/research-web-hosting-{bar,directory,terms,analytics,dials,kept}.json` over the examples, and delete the examples you have no file for.
4. Run the check again until it says nothing differs.  From then on, change the overlay and apply it; do not edit `/etc` by hand.

The test that an overlay is whole is to build a second host from it alone and compare the two.
