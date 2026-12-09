# BAK · Backups and the one key

**State** built · **Checked against** `acb6fa8` · 8 December 2026

## Objective

A backup of a website is the website: every account, every password in scrambled form, the database password in the clear.  A host's backups are that for every site at once, kept on a machine the hosting team may not run.  One site's backups are kept from another's, the backups are kept from whoever runs their storage, the key is kept from the backups it opens, and a host can be rebuilt from them.

## Controls

| ID | Control |
|---|---|
| BAK-1 | **A repository per site.**  Each site's backups are kept apart, named for the site.  One site's can be opened, kept, handed over or thrown away without touching anyone else's, and a damaged repository costs one site |
| BAK-2 | **Encrypted before they leave.**  Whoever runs the storage holds sealed boxes.  They can delete them.  They cannot read them or alter them unnoticed |
| BAK-3 | **One key, made by the host and chosen by nobody.**  Each repository's password is worked out from that key and the site's address every time it is wanted, and stored nowhere.  A password that leaked would open one site's backups and say nothing about the next |
| BAK-4 | **The key is kept out of the backups.**  The file is named so that the sweep of the platform's settings into the backup does not carry it |
| BAK-5 | **A key nobody has copied off the host is treated as a failure.**  Making the key prints a recovery sheet and waits for a person.  Until someone confirms the copy, every night's backup still runs, and ends as a failure saying why |
| BAK-6 | **No password on a command line.**  And the backup tool never reads a site's folder itself: it is pointed at a staging folder only root can enter, one site at a time, emptied before the next |
| BAK-7 | **A fetched backup lands only where root alone can write.**  The tool that fetches refuses a folder if anything on the way to it is a link, belongs to anyone but root, or can be written by anyone else, and makes nothing before it has checked |
| BAK-8 | **The night's backup leaves a record of how each site stands,** which the desk shows: backed up, late, or not backed up.  A record dated at a time that has not come is not believed |
| BAK-9 | **The list of holds and the platform's settings ride in the backup** ([VIEW-6](taking-a-site-out-of-view.md)) |
| BAK-10 | **Fetching a backup writes nothing where the backups are kept.**  A second host can be given storage it may only read, and still fetch and verify |

## Tests

*How to read the table.*  **Stood as** is where the test was made from: P-1 a stranger; P-2 an owner of one site; P-3 code inside one site; P-4 one site's account, at a shell; P-5 someone with a desk account; P-6 whoever holds the backups' storage; P-7 a service the host relies on; P-8 root; P-9 a proposer; P-10 a newcomer at an open door ([all ten](system-description.md#where-an-attacker-stands)).  **Run** means somebody did it and looked at what happened.  **Read** means the code was read and nothing was executed, which is the weaker claim.  "The builder" is the AI agent that wrote the control, and "the finder" the AI agent whose job is to break it ([how it was assessed](assessment.md)).

| Test | Stood as | How | Result |
|---|---|---|---|
| A site with a page and a picture added is deleted outright, fetched back, restored and put right | The hosting team | Run, by the agent that built the backups | Database, accounts and page identical; every file in its home but one lock file |
| **A whole host rebuilt on an empty machine** from the per-site repositories and the recovery sheet, with the settings file gone | The hosting team | Run, by the same agent, with a person typing the key in from the sheet | Three sites and the host's settings.  Every file in each web folder matched the old host by checksum but for one set-aside copy a restore is known to leave; six database tables per site, the accounts, the plugin list, the certificate served and each front page's answer matched.  The steps took under seven minutes.  From key typed in to every site answering: about two |
| The key handling, the staging folder and the restore path, read for the mistakes this platform has made before | P-4, P-6 | Read | Key and passwords held.  The restore path did not: [F-11](findings.md) |
| After that change: a fetch into a folder in a site's home, into a deeper one written with dots, and through a link | P-4 | Run, by the building agent | Each refused, with nothing made |
| The failure states produced on purpose: no key, a key nobody had copied, an attempt to make a second key | The hosting team | Run | Each said what was wrong in a sentence and refused |

## Limits

- **BAK-L1.  Root on the host holds the key.**  Whoever has root there can open every site's backups.  The separation protects backups where they are kept, not from the host that made them.
- **BAK-L2.  The confirmation in BAK-5 is a ceremony, not a proof.**  It asks for one piece of the key, chosen by chance, which only the sheet shows.  The sheet has just been shown on the same screen, so it says a person looked, and not that a copy left the machine.  The rebuild above is the only proof there is that a sheet works, and it proves it for that sheet.
- **BAK-L3.  Nobody has signed in to a restored site.**  Accounts and tables matched.
- **BAK-L4.  The rebuild was of three sites, with the old host still standing beside it.**  More sites, a host that is really gone, and cloud storage as the destination are untried.
- **BAK-L5.  The sheet is not everything a rebuild needs.**  With the settings file gone, a person had to know five things, and only one of them, where the backups are, is on the sheet.  The other four are the host's name, the administrator's account, the administrators' networks and the data disk's path.  The rebuild notes say so.
- **BAK-L6.  Whoever holds the storage can roll it back** to an older state, or delete it.  Nothing here would notice a rollback.
- **BAK-L7.  The control panel still makes each archive,** reading each site's home as root ([ROOT-L2](root-and-a-sites-files.md)).
- **BAK-L8.  Pruning over months is untried.**
- **BAK-L9.  Whatever a site removed is still in its backups** until those age out.  That includes a visitor's message a site was promised to forget.
- **BAK-L10.  A restored site is not yet the site that was backed up, in one respect the platform knows of:** it can come back served without the certificates above its own.  [NAME-9](names-certificates-front-door.md) looks for that after every restore and nightly.
- **BAK-L11.  BAK-10 was run against storage that refuses every write, not with an account that can really only read,** and not on a night another host prunes the same repository.

Findings against this family: [F-11, F-18](findings.md).

## Where to look

`platform/bin/backup-sites`, `backup-key`, `backup-fetch`, `site_backups.py`; `templates/proxmox/README.md` for the rebuild notes.  Tests: `test_backup_tools.py`, `test_site_backups.py`, `test_backup_templates.py`.
