# GOV · Asking and deciding

**State** built · **Checked against** `77aeb4b` · 9 December 2026

## Objective

The people who look after sites, a college's communications staff, a department's web person, can see how their sites stand and ask for one to be taken out of view, without a shell and without being handed every site on the host.  Being able to ask is kept apart from being able to do.  And nothing a site writes reaches those people in the host's voice.

The roles themselves are set out in [Who may decide what](authority.md).

## Controls: the desk

| ID | Control |
|---|---|
| GOV-1 | **A site's owners are Editors.**  They cannot install code, change roles, release a hold on their own site, or open a site to search engines.  Each of those goes through the hosting team's tools at the host |
| GOV-2 | **The desk page has no power.**  It is a page on one ordinary site.  When someone asks for a hold it writes the request down as a file and stops |
| GOV-3 | **A root job decides, by its own rules.**  It reads every request and deletes it whether or not it was valid.  The rules for a hold are listed under this table |
| GOV-4 | **The cut is made by root, not by the page.**  Each person named on a unit of the tree is shown every site under it and beneath it, and nothing else.  Root writes one list per desk account.  Once anyone is named, no list for everyone is written |
| GOV-5 | **Nothing on the desk site sets an address.**  What a person is shown follows the address on their desk account, so only the host may set one.  The job also remembers each account's address and says so if one has moved |
| GOV-6 | **A tree that cannot be read stops the desk; it does not open it.**  A file that is there and cannot be read whole, or a tree that was there and is gone, leaves every list as it was, writes nothing, and tells the hosting team |
| GOV-7 | **A site's own words are not printed in the host's voice.**  The desk says how many times a site's PHP stopped, and not what the site's error log said.  A plugin's or theme's name is printed only when it has the shape of a name; otherwise it is counted |
| GOV-8 | **What reads like a break-in stays at the host.**  The night's findings about changed files, a published flaw, or something left where it can run are not copied to where the desk site's own account can read them.  The hosting team is shown how many and where to look.  Everyone else is shown that the hosting team is looking |
| GOV-9 | **The hosting team is told when the desk site has an Administrator other than its own,** who could make anyone an Editor there, and when someone named on the tree has no desk account |
| GOV-14 | **Who stands where on a site is root's record.**  Owner, approver, proposer: one file only root writes.  A change is made on the site and then written down, or not at all.  A site has one owner.  The hosting team's own menu changes people through the same command, so the record and the site cannot be changed apart from there |
| GOV-15 | **An owner lets people in by asking, and the host checks that they are the owner.**  The page writes down who asked and stops ([AUTH-2](authority.md)).  Root looks in its own record for the site's owner, allows only the address endings the host's settings name (with none named, only the owner's own), and carries the change out.  A name shown for a person is the host's, never one typed into the request.  When a site cannot be changed, the page is told one fixed sentence and the site's own words stay at the host |
| GOV-16 | **Nobody's asking crowds out anybody else's.**  In one run the job reads a few requests from each person and leaves the rest of other people's for the next.  Holds, invitations, takings-off and welcomes are limited by the hour, for each person and for the whole host, counted from a tally only root reads.  No one person holds more than twenty lines of the shown record.  Refusals reach the hosting team as one mail at most every ten minutes |
| GOV-17 | **The desk's door is shut until the host opens it,** to named address endings or to anyone the sign-in service knows.  A newcomer gets a reader's account and may ask for a first site.  Who asks is not checked.  Whose the site will be is, by a person, at the request |
| GOV-18 | **Saying a requested site is made lets in nobody but its owner,** unless the hosting team says so in the same command, and it is refused when the site named belongs, on record, to someone other than the person the request names |
| GOV-19 | **The record is compared with the sites every night.**  A difference is reported as a failure and never put right by the job, because either side could be the wrong one.  Taking someone off a site fails, and leaves the record as it was, when no account on the site answers to the address on record |
| GOV-20 | **An institution's design changes colours and nothing else, and only colours that can be read.**  The host reads the file and writes the stylesheet itself.  A value that is not a plain colour, a name the host keeps for its own warnings, or a pair of colours too faint to read is left out and reported, without echoing what was written.  Each colour is measured everywhere the pages use it, as a background and as link words |
| GOV-21 | **Root keeps its own record of each first sign-in the desk reports,** before it does anything else with it: root's own time, the address, and the desk's time kept only as the desk's word.  The file is root's alone and is only ever added to.  Each line is bounded: an address of at most 254 characters, root's time, and the desk's time only if it reads as one.  It turns over monthly and a year is kept, never emptied; the tools read the kept months back with the newest.  A run that took every request a run allows leaves a line of its own, and the morning report says so.  After a break-in it says whom the desk first spoke of, and when, whatever the desk says now |
| GOV-22 | **The desk shows a stranger one page, the same for everyone.**  Signing out lands on a page that starts no sign-in, reads nothing from the visit, runs no script and holds nothing of anyone's.  Every other page on the desk sends a stranger to sign in.  The Sign out link follows only an address on the desk's own site |

**GOV-3's rules for a hold or its release.**

1. Only a hold or a release.  Never closing a site.
2. Only for a site on this host, and never the desk itself.
3. Only when the person named has an Editor's account on the desk.
4. Only for a site under a unit that person is named on.
5. A hold needs a reason.
6. No more than five holds from the desk in an hour.
7. A release only of a hold the desk itself placed.

## Controls: the dials

An institution can add its own lines to the desk, such as an accessibility checker's count for each site, by leaving a reading file for a nightly job.

| ID | Control |
|---|---|
| GOV-10 | **A reading carries no words.**  A level, a number and, optionally, a link.  Every word on the desk comes from the host's settings, so nothing a checker copied off a page can reach the desk |
| GOV-11 | **A reading is believed only from a file that is root's alone to write:** an ordinary file, owned by root, not writable by anyone else, and under a fixed size |
| GOV-12 | **A link is shown only under the prefix the settings name,** and a prefix with no slash after its host, or with an "@" in it, shows no links at all and is reported |
| GOV-13 | **A reading is believed only for a stated time,** and one dated at a time that has not come is not believed |

## Tests

*How to read the table.*  **Stood as** is where the test was made from: P-1 a stranger; P-2 an owner of one site; P-3 code inside one site; P-4 one site's account, at a shell; P-5 someone with a desk account; P-6 whoever holds the backups' storage; P-7 a service the host relies on; P-8 root; P-9 a proposer; P-10 a newcomer at an open door ([all ten](system-description.md#where-an-attacker-stands)).  **Run** means somebody did it and looked at what happened.  **Read** means the code was read and nothing was executed, which is the weaker claim.  "The builder" is the AI agent that wrote the control, and "the finder" the AI agent whose job is to break it ([how it was assessed](assessment.md)).

| Test | Stood as | How | Result |
|---|---|---|---|
| An Editor on the desk asks for a hold on a lab's site | P-5 | Run in a real browser, by the building agent | A visitor to that site got the holding page seconds later; the desk showed the hold and who asked |
| A look-only account opens the desk, then posts the request directly | P-5 | Run in a real browser | Saw the list with no way to ask; the direct request was refused |
| Somebody with no desk account | P-1 | Run | Turned away at sign-in |
| Ten bad requests planted in the desk's folder as the desk's own account: closing a site; a requester who is nobody; a requester who may only look; a hold on the desk itself; release of a hold placed at the host; a site named as an option to the command; a file that was not a request; a link to the real list of holds; a folder; a file owned by root | P-3 on the desk | Run | All ten refused or ignored.  The folder left empty, the list of holds untouched |
| Three desk accounts named on three colleges over four departments | P-5 | Run in a real browser, by the building agent | The list for everyone was gone; each account saw its own units' sites |
| A desk account changes its own address to another person's | P-5 | The change: run against a throwaway WordPress carrying the first version of the rules.  The fix: read, against the one place WordPress writes an address | The first version let it through ([F-12](findings.md)).  The fix sits before that write and refuses it |
| A dial's prefix with no slash after its host, and links to two look-alike hosts | P-7 | Run, in a scratch harness against the real functions | Both links dropped; the settings reported |
| A reading file that is group-writable, world-writable, a link, a pipe, a folder, or owned by someone else | P-4 | Run, same harness | None read |
| A reading, and a backup record, dated in 2099 | — | Run, same harness | Neither believed |
| A plugin folder named as a sentence telling the reader to sign in somewhere else | P-4 | Run, same harness, through the nightly report's own functions and the desk's | The name is not printed; the row says a folder with a name that is not a plain one was found |
| A reading whose count is a sentence, a huge number, a negative number, or not a number | P-7 | Run, same harness | No word from the reading reached the desk |
| An owner releasing their own hold, or launching their own site | P-2 | Read | Neither is offered on any dashboard, and the tools that do those things run only at the host |
| A design file with styles hidden in a colour, a name that breaks out of a comment, the host's own warning colour, and a brand colour that is white on a white page | P-7 | Run, by the attacking agent, in a scratch harness against the host's reader | Nothing but plain colours reached the stylesheet.  Before the fix in F-32, the white one was taken, and every link on the desk was white on white |
| GOV-21: a made-up first sign-in left in the desk's folder as the desk's own account | P-3 on the desk | Run, by the builder, on the reference host | Written down with root's time, and listed by the command for after a break-in |
| GOV-22: signing out, at two widths, then the way back in | P-5, then P-1 | Run in a real browser, by the builder, on the reference host | Signed out at the sign-in service as well; no signed-in cookie left; the page asked for nothing |
| GOV-22 and the Sign out link | — | Read, by the attacking agent | Nothing from the visit is printed; the link takes only an address on the desk's own site |

## Limits

- **GOV-L1.  The desk has not been attacked through a browser by anyone but its builder.**  The attacking agent's tests were made against the job's real functions in a scratch harness and against a throwaway WordPress, not over the web on a host.
- **GOV-L2.  Who gets an account on the desk is a decision, not a mechanism.**  Decide it as carefully as who gets a key.  An Administrator on the desk site can make anyone an Editor there; GOV-9 reports one, and does not prevent one.
- **GOV-L3.  A hold says something about a research group in public.**  Who may ask for one, and who is told when one is placed, is the institution's to settle in advance.
- **GOV-L4.  The hourly limits have only met tests and one staged run,** not a real hour of people asking.
- **GOV-L5.  Whether the report of a decision reaches a person** depends on a hook the adopter provides.  Until it exists, the record is on the host and nowhere else.
- **GOV-L6.  The platform ships no checker and vouches for none.**  GOV-10 to GOV-13 limit what a wrong reading can say.  They do not make a reading true.
- **GOV-L7.  Letting an overseer into a site for a limited time is designed and not built.**
- **GOV-L8.  An open door is as wide as the sign-in service.**  "Anyone" on a federation is everyone the federation knows.  The readiness check says so; the choice is the institution's.
- **GOV-L9.  The nightly comparison looks only at sites that are on record,** and only at accounts whose address has the shape of one.  A site whose people were never put on record is not compared, and an account with a mangled address would not be named.
- **GOV-L10.  GOV-14 to GOV-18 have been attacked in a scratch harness and read.**  The limits in GOV-16 were run on one host by the builder with 240 requests from one reader.  None of it has been attacked through a browser by anyone but the builder, and the hourly limits have not met a real hour.
- **GOV-L11.  The turnover in GOV-21 reaches a host only at its next `host-prepare`,** and neither the cap nor the turnover has yet been seen on a host.  Until then, a host set up earlier keeps one file that grows by at most the desk's twenty requests a run.

Findings against this family: [F-12 to F-17, F-41](findings.md).

## Where to look

`platform/bin/desk-refresh`, `desk_hellos.py`, `site-tree`, `site_tree.py`, `site-hold`, `site-launch`, `fleet-update`, `platform/mu-plugin/research-web-hosting-desk.php`, `platform/dials.example.json`, `platform/units.example.yaml`.  Tests: `test_desk_refresh.py`, `test_site_tree.py`, `test_site_hold.py`, `test_site_launch.py`, `test_fleet_update.py`.
