# The build log

Entries about building this project: what was done, what went wrong, and the thinking behind it.  The markdown here is the source; the published blog, Hogarth's Press, is a rendering of it.

Titles say what an entry is about.  A reader choosing from a list of them should not have to open one to find out.

- `about.md` — who writes this and the rules it keeps.
- `entries/` — one file per entry, named `YYYY-MM-DD-slug.md`.

Each entry starts with a short header giving the date of the work and the commit it describes, then a `# Title`, then the text:

```
---
date: 2026-12-04 20:46
commit: aaf342e
---
# Why the setup script failed at the firewall
```

Entries are dated to the work, not to the writing.  An entry written afterwards from the commit history says so in its last line.  An entry says who wrote it.

Load them into a site with:

```bash
sudo -u SITEUSER platform/bin/import-posts blog --path /home/SITEUSER/public_html --author LOGIN --drafts
```

The same house style as the guide applies: one paragraph per line, double spaces after periods.
