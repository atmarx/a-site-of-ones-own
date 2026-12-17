# How it was assessed

**Checked against** `77aeb4b` · 9 December 2026

## Who

The platform is built by AI agents working for one person, who directs the work, reads what they write, and answers for it.  The agents have separate jobs.

| In this record | Who that is | Part in the assessment |
|---|---|---|
| The building agent, or the builder | The agent that writes the platform's tools | Wrote the controls and their tests.  Ran most tests on hosts |
| The attacking agent, or the finder | A second agent whose job is to read each change and try to break it | Found most of the [findings](findings.md).  Drafted this record |
| The agent that built the backups | A third agent | Built BAK, and rebuilt a host from it |
| A third agent, under WATCH | A fourth, who runs the machines the hosts sit on | Built the stand-in collector and tested its delivery |
| An agent with no part in the building | A fifth, started for one question | Read the repository cold for CODE |
| An agent with no part in the security work | A sixth, who designs the pages people read | Read this record as a stranger would, for order and plain words.  Changed no claim |
| A person | The operator | Typed the backup key in from the sheet during the rebuild.  Has **not yet read this record** |

**None of this is independent.**  Every agent named works for the same person, and several are the same underlying model.  The mistakes one would make, another might share.  A review by somebody with no stake in the answer has not happened.

## What, where and when

| | |
|---|---|
| **Period** | 4 to 9 December 2026 |
| **Commit described** | `77aeb4b`, which release 0.2.5 is cut from.  Each page also says which commit it was last checked against; the findings page says what each earlier release lacks |
| **Hosts** | One reference host with thirteen sites.  Rehearsal hosts built and thrown away, one rebuilt from nothing from its backups, and one built to hold its own certificates from a real authority.  Every site on all of them belongs to the platform |
| **Stand-ins** | A development sign-in service.  A test mail relay.  A counting service run for the purpose, and a false one.  A log collector run for the purpose.  A stand-in for the public plugin directory offering a stranger's plugin under a kept plugin's name.  A hostile build server and a hostile certificate authority, each the attacking agent's own, in containers with no network |
| **Automated tests** | 2,084 in 74 files; all passed at `77aeb4b` on 9 December 2026, one skipped |

## What the words in the test tables mean

- **Run.**  Somebody did the thing and looked at what happened: on a host, in a browser, or by calling the platform's real functions.
- **Run, in a scratch harness.**  The platform's real functions, loaded and called outside a host, with made-up files.  It shows what the code does.  It does not show what a host does.
- **Run in a real browser.**  A browser was driven through the real pages on a host.
- **Read.**  The code was read, and where a result depended on somebody else's software, that software's source was read too.  Nothing was executed.  A result marked "read" is a weaker claim than one marked "run", and is marked so that a later reader knows which to redo first.
- **Stood as.**  The position from the [system description](system-description.md) the test was made from.

## What was not done

- No test from outside the project.
- No scan by a commercial or open tool.  Every test was written for the control it tests.
- No test under load.
- No test over more than six days: nothing about pruning, renewal, expiry or drift over months.
- No exercise in which a person who did not build the platform had to respond to an alert.

## How this record is kept

- **It describes a commit.**  Every page says which.  A page is brought forward when a control, a test or a limit on it changes, and not otherwise.
- **A control has a number, and keeps it.**  A control that is withdrawn keeps its number, marked withdrawn.
- **A finding is never deleted.**  It is closed, with the commit that closed it and how the closing was checked.
- **A limit stays until it is tested away.**  When it goes, the test that removed it appears in the table above it.
- **What is designed and not built has no control number,** and is listed in one place.
- **It does not tell stories.**  How a fault was found, what was tried first, and what it was like are in the project's build log, kept in `blog/` in the repository.  This record says what is true of the commit it names.
- **It does not describe anyone else's defect** before they have had the chance to fix it.
- **A person reads it before it is published.**  That has not happened yet.

## Revisions

| Date | Commit described | What changed |
|---|---|---|
| 5 Dec 2026 | — | Nine section headings, no content |
| 6 Dec 2026 | `64b9483` | First full draft, as fourteen narrative pages, one per boundary |
| 7 Dec 2026 | `91a0a92` | Recast as a record: numbered controls, test tables, numbered limits, and five registers.  Narrative moved to the build log.  Brought forward for the desk and the tree of units, the dials, the disk limit, the host rebuilt from backups, and the collector drill.  Findings F-12 to F-18 added |
| 8 Dec 2026 | `acb6fa8` | Brought forward across releases 0.2.0, 0.2.1 and 0.2.2: who stands where on a site, the proposer, invitations from the desk, the open door and its limits (GOV-14 to GOV-18); a site's PHP starting no programs, checking certificates, publications by file, pictures the site holds, plugins kept on purpose (RUL-8 to RUL-12); sites of files fetched by the host (ROOT-10, ROOT-11); the certificate repair after a restore (NAME-9); a fetch that writes nothing (BAK-10).  Findings F-20 to F-30 added, F-30 open |
| 8 Dec 2026 | `0823d8e` | F-30 closed, and how.  SIGN-10 and GOV-19 added.  Laid out again after a read by an agent with no part in the security work: a shorter front page, the limits first in the menu, a legend above every table of tests |
| 9 Dec 2026 | `2b88c7a` | RUL-13: a theme one person keeps is held at a version that has been read.  The first reading, and a table of how far each thing in the catalog has been read, on the dependencies page |
| 9 Dec 2026 | `c897ad9` | F-31: a person taken off a site could still sign in.  SIGN-11, and SIGN-5 rewritten |
| 9 Dec 2026 | `045690c` | Release 0.2.4.  RUL-14, RUL-15; WATCH-6 looks in session files.  The record's own pages stop fetching fonts from elsewhere |
| 9 Dec 2026 | `77aeb4b` | For release 0.2.5.  RUL-16: a plugin the host keeps from its own file; GOV-20: an institution's design.  Findings F-32 to F-34, all closed.  RUL-L12 rewritten, RUL-L14 added |
| 10 Dec 2026 | `a74e872` | Release 0.2.5 tagged at `e997a7b`.  ROOT-12: the host's own settings.  F-35, never in a release, closed |
| 16 Dec 2026 | `c095df7` | For the release after 0.2.7.  ROOT-13 and ROOT-14: examples placed in a folder of a site, and the build that makes them; ROOT-L7, an example's scripts run as that site.  GOV-21: root's own record of first sign-ins; GOV-22: the desk's one page for a stranger; GOV-L11.  Findings F-37 to F-41, all closed, none ever in a release.  SIGN-12 and F-36, added on 12 Dec, had no line here |
