# ISO · One site from another

**State** built · **Checked against** `91a0a92` · 7 December 2026

## Objective

One site's files, settings, database, running code and visitors' sessions are kept from every other site's, including when that site has been broken into.

## Controls

| ID | Control | What puts it back |
|---|---|---|
| ISO-1 | **Its own account.**  Each site has its own system account and its own home.  Nothing of one site's is owned by, or writable by, another | The nightly check |
| ISO-2 | **Its own PHP workers.**  A site's code runs as that site's account and no other.  Workers start when a request arrives, a few per site, so one busy or hostile site cannot take the whole machine's share | The nightly check |
| ISO-3 | **Its own database and database user.**  The user's rights stop at that one database | Set when the site is made |
| ISO-4 | **A settings file only its owner can read.**  The file holding a site's database password is readable by that site's account and by nobody else | The nightly check |
| ISO-5 | **The web server serves a site only what is inside that site's own folder.**  One site cannot arrange for the web server to fetch another site's file on its behalf | Host-wide setting; the readiness check reads it |
| ISO-6 | **No answer for a name the host does not know.**  A stray address pointed at the host is refused, where it would otherwise get the first site in the list | Host-wide setting |
| ISO-7 | **No scheduled jobs.**  Only root may keep them.  A site's account is refused | Host-wide setting |
| ISO-8 | **A site that is only files.**  A group that builds its pages elsewhere gets a site with no PHP and no database at all | Chosen when the site is made |
| ISO-9 | **Its own disk limit,** counting its files and its database together, where the host has been given one | Set when the site is made, from the host's one setting.  A host given none sets none |
| ISO-10 | **A nightly comparison.**  Once a night a job compares every site with how the platform wants it and puts back what has moved.  Run by hand, it reports and changes nothing | A timer; whether it ran is reported ([WATCH-7](watching-the-house.md)) |

Several of ISO-1 to ISO-4 are settings that a restore from backup, or a default reasserting itself, can quietly undo.  ISO-10 exists for that.

## Tests

*How to read the table.*  **Stood as** is where the test was made from: P-1 a stranger; P-2 an owner of one site; P-3 code inside one site; P-4 one site's account, at a shell; P-5 someone with a desk account; P-6 whoever holds the backups' storage; P-7 a service the host relies on; P-8 root; P-9 a proposer; P-10 a newcomer at an open door ([all ten](system-description.md#where-an-attacker-stands)).  **Run** means somebody did it and looked at what happened.  **Read** means the code was read and nothing was executed, which is the weaker claim.  "The builder" is the AI agent that wrote the control, and "the finder" the AI agent whose job is to break it ([how it was assessed](assessment.md)).

| Test | Stood as | How | Result |
|---|---|---|---|
| Read another site's settings file, home, uploads and temporary files; write into its web root; query its database with the first site's credentials | P-4 | Run | Every one refused |
| Read another site's files, list its home, pull its code out of PHP's shared cache | P-3 | Run | All refused |
| Ask the web server, from inside one site, for a file in another site's folder | P-3 | Run | Refused |
| Ask the host for a name that is not a site | P-1 | Run | Connection refused |
| Three throwaway sites each filled to its disk limit, one at a time, and the nightly update run on each | The hosting team | Run, by the building agent | The full site kept answering and so did its neighbour.  Uploads were refused.  The update failed, left every file matching its release, and the night's report said so.  With the limit raised, the next run brought the site up to date |

## Limits

- **ISO-L1.  This is separate accounts on one operating system.**  It is not a kernel boundary per site.  A broken-into site can still run commands as its own account, see that other accounts and processes exist, learn every site's name, and make outbound web connections.
- **ISO-L2.  The next step needs a second flaw,** in the kernel or in something running as root.  Patching the host is what stands in the way, and it is the same exposure any shared host has.
- **ISO-L3.  A site at its limit stops being patched.**  It stays whole and answering, and unpatched, until somebody raises the limit or the owners remove something.  The nightly report says so before the limit is reached.  Somebody has to read it.
- **ISO-L4.  A whole disk filling,** as opposed to one site's limit, has not been tried.  Nor has a site that exhausts the database engine.
- **ISO-L5.  Not tried at size.**  Eight sites is not a campus.

## Where to look

`platform/bin/new-site`, `site-enforce`, `host-prepare`, `launch-check`; `platform/nginx/`.  Tests: `test_new_site.py`, `test_nginx_rules.py`, `test_nginx_site_include.py`, `test_launch_check.py`.
