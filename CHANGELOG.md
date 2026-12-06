# Releases

Each release is a tag.  If you run [your own copy](playbook/your-own-copy.md), this is the page to read before you move your pin.

Every entry answers the same four questions: what is in it, what to run on a host after taking it, what has to be done by hand on a host that already exists, and what is not proven.

## 0.1.0 — not yet tagged

The first release.  It is the first point at which everything below has run together on a host for a night with nobody watching.

**What is in it**

- **Two templates** that build a host: Azure, and any VM you bring (`templates/`).
- **The platform tooling** (`platform/`).  A site's whole life by command: create, add people, launch, rename, hold, export, remove.  WordPress sites from a supported catalog, and static sites.
- **The night shift.**  The host patches itself, backs every site up to another machine, puts each site's rules back, updates every site one at a time, and looks at each site's files from outside the site.  One command in the morning says how it went.
- **The rules every site carries** and no dashboard can switch off, including acceptance of your terms at sign-in.
- **Campus sign-in**, optional, with passwords switched off on a connected site.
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
- **The backup script's newer half.**  Copy the template's backup script over the installed one; it now carries the platform's own settings files.

With no real sites on it yet, rebuilding such a host from the current template is less work than converging it.  The Azure template's notes say how.

**Not proven**

- The Azure template has not been deployed since its bootstrap changed.  The bring-your-own-VM template has, on four empty machines.
- Campus sign-in against a real campus identity provider.  Everything so far is against a stand-in.
- Certificates held on the host, with public names, on the new tooling.
- A host that cannot send mail cannot deliver a contact form, and no host built from these templates can send mail.  `launch-check` says so.
- Anyone who did not write the tools following the pages.
