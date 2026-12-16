# ROOT · Root and a site's files

**State** built · **Checked against** `acb6fa8` · 8 December 2026

## Objective

Jobs running as root go into every site's folder every night.  Each of those folders belongs to an account that might, that night, belong to an intruder.  Nothing a site's account can arrange inside its own folder, a link where a file should be, a pipe, a device, a file too big to read, a name chosen to be misread, reaches the host or another site through one of those jobs.

## Controls

| ID | Control |
|---|---|
| ROOT-1 | **Root never acts on a site by path.**  A path is a string of names, and the site's account owns the names.  Root goes down from the account's home one name at a time, refusing links, and then acts on the thing it has open, not on the name it used to get there.  Permissions are set on the open file |
| ROOT-2 | **A rules folder the site made is never adopted.**  If it turns out to be a link, or to belong to the site, it is moved aside with a date on it, nothing is deleted, a fresh folder is made, and the nightly report says so |
| ROOT-3 | **The rules file is written whole or not at all,** as a new file inside a folder that has been checked to be root's, and moved into place.  A write cut short leaves the old file and a reported failure |
| ROOT-4 | **Root reads warily.**  Ordinary files only.  Never a pipe or a device, and nothing over a fixed size.  A file swapped for any of those counts as changed |
| ROOT-5 | **Nothing a site says about itself is used unchecked.**  A plugin's name and version are read from files the site owns, so anything but a plain name and a plain version is refused before it goes into a request, and is not printed where it would read as the host's own words ([GOV-7](governance-and-audit.md)) |
| ROOT-6 | **A site does not get to say which site it is.**  The host works that out from which account wrote the line |
| ROOT-7 | **A site's own commands run as the site.**  When the host needs WordPress to do something, it runs WordPress as that site's account, never as root |
| ROOT-8 | **No secret on a command line.**  Every account on the host can read the list of running commands |
| ROOT-9 | **Two kernel settings** stop an account making a hard link to a file it does not own.  The platform sets them and refuses to go on if they are off |
| ROOT-10 | **A site built from files is fetched by the host, never pushed to it.**  The group leaves its build as one archive at an address; the host asks on a timer.  Only public addresses are fetched from.  The archive is read whole before anything is written, and may hold no PHP file.  The fetch and the unpacking run as the site's own account.  Root keeps its own clock on the fetch and holds no lock across it.  The address is never on a command line (ROOT-8).  What is kept and shown about a failure is one of the host's own sentences |
| ROOT-11 | **Which sites are files is root's record, not the folder's.**  The nightly tools ask the host's record, so a site of files cannot make itself look like WordPress to them by what it unpacks |
| ROOT-12 | **The host's own settings say only what each one can say.**  Every setting the host keeps has a shape: a site's name, an address, networks that are not the whole internet, a number, or plain words with no quote, sign or bracket in them.  The preparing tool checks each one, wherever it came from, before it does anything, and writes each back inside single quotes.  The command that lays an institution's own folder of settings holds each line to the same shape first, takes no link and no file with a second name, and never lays a secret or a file the host keeps for itself.  Whoever can write that folder can change what the host does, so it is kept like the list of people allowed to act as root |
| ROOT-13 | **An example is placed in a folder of a site, and its archive meets ROOT-10's refusals.**  A finished site as plain files goes under `/examples/` on a site with WordPress, never on a site of files.  It is read whole before anything is written, may hold no PHP file and nothing whose name begins with a dot, and is unpacked by the site's own account, down from the site's folder one name at a time, following no link.  Root writes nothing in the site.  The site is looked up before anything is made in its name.  Only an archive the hosting team built itself is placed, because its scripts run as the site it is placed on (ROOT-L7) |
| ROOT-14 | **The examples build changes only a site it made, and runs only code nobody but root could have changed.**  It marks the site it makes, and refuses any existing site without that mark before a theme is switched or a page replaced.  It does not start unless its own folder, every folder above it, the platform's tools it runs and the folder of pictures are root's and nobody else can write to them.  Each picture is opened without following a link and copied from what was opened.  The finished site is read back by an ordinary account, never by root |

## Tests

*How to read the table.*  **Stood as** is where the test was made from: P-1 a stranger; P-2 an owner of one site; P-3 code inside one site; P-4 one site's account, at a shell; P-5 someone with a desk account; P-6 whoever holds the backups' storage; P-7 a service the host relies on; P-8 root; P-9 a proposer; P-10 a newcomer at an open door ([all ten](system-description.md#where-an-attacker-stands)).  **Run** means somebody did it and looked at what happened.  **Read** means the code was read and nothing was executed, which is the weaker claim.  "The builder" is the AI agent that wrote the control, and "the finder" the AI agent whose job is to break it ([how it was assessed](assessment.md)).

| Test | Stood as | How | Result |
|---|---|---|---|
| With the nightly job holding a site's folder open, the folder's name is swapped for a link to one of root's folders, and the job carries on | P-4 | Run, in a scratch harness against the real functions | The write landed in the original folder.  Nothing went through the link |
| A throwaway site swaps its settings file for a link to a file of root's, and its rules folder for a link to a folder of root's; the nightly check is then run for real | P-4 | Run, on the reference host | Root's file and folder untouched, down to their permissions |
| A site's uploads folder replaced by a link, and a take-away copy asked for | P-4 | Run, against the copy tool's own walk | Refused; the link is reported as a finding |
| A group-writable folder of root's with a file a site planted in it | P-4 | Run | Tightened, content replaced, the planted file never followed |
| Three lines planted in the host's journal: one written by root, one from a site claiming to be another site, one naming an event that does not exist | P-4 | Run | The first and third dropped.  The second filed under the site that really wrote it |
| The whole-or-nothing write in ROOT-3 | — | Read, by the attacking agent | Holds: a new file, made in a folder checked to be root's, written until all of it is taken, removed on any failure, then moved.  One limit: ROOT-L5 |
| Every tool that runs as root, read for any act on a site's folder by path | — | Read, three times | None left, except as ROOT-L1 says |
| ROOT-10 and ROOT-11, against a hostile build server: an archive holding a settings file with PHP in it; a header long enough to leave both sides waiting; the address read from the list of running commands by another site's account; the server's words on the desk | P-7; P-4 on another site | Run, by the attacking agent, in a throwaway container with no network.  Run again after the change | All four worked before `9b087e5` (F-23 to F-26).  After it: refused, timed out without holding anything else, not there to read, one fixed sentence |
| ROOT-13: the command that places an example, and the tool that saves a site as plain files, read for anything a site's answers or its account could steer | P-4; P-7 | Read, by the attacking agent | Holds.  One fault: a lock file named after whatever was typed, made before the site was looked up ([F-37](findings.md)) |
| ROOT-13: eleven examples placed on one site and opened in a browser, every request watched, each contact form filled in and sent | P-1 | Run, by the builder, on the reference host, not signed in | No request left the copy's own folder; the addresses a script builds do not depend on being signed in.  A header that cut the pages off from the site's origin was tried and broke a theme's light and dark switch, so it is not used (ROOT-L7) |
| ROOT-14: the examples build, read for what root does with a site's name, a picture and its own code | P-8, mistyping; P-4 | Read, by the attacking agent | Three faults ([F-38 to F-40](findings.md)), closed in `f1a80b9` and read again |

## Limits

- **ROOT-L1.  Two tools still write by path,** into the folder of the site that holds the directory of sites.  That account is the platform's own and nobody's site.  The assumption is written down, not enforced.
- **ROOT-L2.  The control panel makes each site's backup archive itself, as root.**  How it treats what it finds in a site's folder has not been gone over the way the platform's own tools have.
- **ROOT-L3.  A tool that is run by hand is only as careful as the folder it is pointed at.**  The tools that write secrets check where they are writing ([BAK-7](backups.md)).
- **ROOT-L4.  Every new tool that runs as root can make this mistake again.**  The rule is short.  Keeping to it is a matter of review, and a test for each tool.
- **ROOT-L5.  The new file in ROOT-3 is not forced to disk before it is moved into place.**  A host that lost power at that moment could come back with a short rules file on one site, until the next nightly check, which compares its length and rewrites it.
- **ROOT-L7.  An example's scripts run as the site it is placed on.**  A page under `/examples/` shares its origin with that site's dashboard, so a script in it can act as anyone signed in there who opens it.  Only archives the hosting team built itself are placed, and the command's help says so.  That is a rule, not a mechanism.
- **ROOT-L6.  ROOT-10 has been attacked in a container, not on a host.**  How much memory a small archive entry that unpacks very large can take differed widely between two versions of the language the tool is written in; which a given host has was not checked.

Findings against this family: [F-02, F-03, F-37 to F-40](findings.md).

## Where to look

`platform/bin/tenant_files.py`, `site-files`, `site-enforce`, `site-export`, `house-check`, `event-collect`, `host-prepare`, `site-examples`, `site-save`, `examples/wordpress/build`.  Tests: `test_tenant_files.py`, `test_site_export.py`, `test_house_check.py`, `test_event_collect.py`, `test_site_examples.py`, `test_example_build.py`.
