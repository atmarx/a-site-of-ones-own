# RUL · Rules a site cannot switch off

**State** built · **Checked against** `77aeb4b` · 9 December 2026

## Objective

The people who run a site are Editors.  What code the site runs, which ways in exist, and whether the terms have been accepted are not theirs to maintain and not theirs to remove.

## Controls

| ID | Control | What puts it back |
|---|---|---|
| RUL-1 | **One rules file, owned by root, loaded before everything else.**  It cannot be deactivated from a dashboard, and the site's own account cannot rewrite it | The nightly check rewrites it, whole or not at all |
| RUL-2 | **What the rules file switches off:** application passwords, XML-RPC, comments, listing account names to strangers, and on a site with campus sign-in, passwords altogether | RUL-1 |
| RUL-3 | **Nobody installs or edits code from a dashboard.**  What a site may run comes from a catalog, installed by the hosting team | A setting in each site, put back nightly |
| RUL-4 | **The web server's shared rules,** one file for every site: nothing uploaded is ever run, and the settings file, hidden files and stray database dumps are never served | One root-owned file for all sites |
| RUL-5 | **The terms, at sign-in.**  Where the host has been given terms of use and a privacy notice, a person who signs in is shown both and one button before the dashboard opens: the first time, when either changes, and once a year.  Until they accept, they can read their site and change nothing | RUL-1 |
| RUL-6 | **The host patches every site, nightly.**  RUL-3 also switches off WordPress's own background updater, so from that moment the host is the only thing patching these sites.  The update goes one site at a time, starting with one the hosting team owns, and stops the moment a site that answered before no longer does | A timer; whether it ran is reported ([WATCH-7](watching-the-house.md)) |
| RUL-7 | **One switch turns a plugin off everywhere,** for the day a flaw is published and no fix exists | Run at the host |
| RUL-8 | **A site's PHP starts no program on the host.**  The seven functions that run a command are switched off in each site's PHP pool, where the site cannot switch them back on | Set when a site is made; checked and put back nightly; a pool that will not take it is a failure |
| RUL-9 | **PHP checks who it is talking to.**  A request from a site to another server that asks for the certificate check to be skipped is not made, for WordPress, a theme or a plugin.  The one exception is a request to the site itself | RUL-1 |
| RUL-10 | **Publications come in as a file a person chose.**  The catalog's publications plugin can also fetch addresses on a schedule and look records up at outside services.  Both are off for everyone, the hosting team included, each shut in more than one place: the job's handler, its schedule, its saved addresses, its screen, its REST route, the lookup requests, and any request from PHP to the lookup services | RUL-1; the nightly check empties saved addresses and says how many |
| RUL-11 | **A person's picture is one the site holds.**  The rules answer every request for a person's picture themselves: a file the hosting team gave that account, or nothing.  No visitor's browser is sent to an outside avatar service ([what leaves the host](what-leaves-the-host.md)) | RUL-1 |
| RUL-12 | **A plugin kept outside the catalog is kept on purpose, in writing.**  One root-owned file names each with a reason.  The nightly report lists them as kept, and still reports one that is withdrawn, switched off or unused | The readiness check reads the file and says if a line cannot be used |
| RUL-13 | **A theme one person keeps is held at a version that has been read.**  The catalog lets such a theme in on a condition: it names one version, every site using it is at that version, and the nightly update leaves it there whatever its maker releases.  A new release is read before the catalog's version is moved, and the fleet then takes exactly that release.  A security release is read the day it appears | The nightly update; its report says `held` when a release is waiting to be read |
| RUL-14 | **PHP keeps no note of an upload in progress.**  PHP can write a running note about a file being uploaded into the visitor's session file, taking its words from the request itself; that puts a stranger's words in a file on the host, where a second fault could run them.  WordPress never uses the note.  It is switched off in each site's PHP pool, where the site cannot switch it back on | Set when a site is made; checked and put back nightly, as RUL-8 is |
| RUL-15 | **The host applies the operating system's security updates every night, and PHP's service follows them.**  Nothing but security fixes is applied at night, and the host does not restart then.  When the night's updates replaced PHP, PHP's own service is restarted, because its packages do not do that themselves and every site would otherwise go on running the PHP that was replaced.  Once a week, in a window, sources that never mark their security fixes are updated in full and the host restarts if anything needs it; anything else waiting is counted and left for a person | Run by the host's own timer; what is waiting and when the last update ran are reported |
| RUL-16 | **A plugin the host keeps from a file of its own is the host's alone.**  The file is root's, and root reads it without unpacking it or following a link to it.  Every new site gets the plugin from that file.  The nightly update never asks the public plugin directory for a plugin of that name, whatever is published there under it: the name may be free there, and anyone may take it.  The nightly look compares each site's copy with the file, entry by entry, whatever version the copy states, and reports a file changed, missing or added.  Only the hosting team's own command puts the file's copy back | The readiness check and the host's tool print the file's SHA-256, to be compared with the one the release was posted with |

## Tests

*How to read the table.*  **Stood as** is where the test was made from: P-1 a stranger; P-2 an owner of one site; P-3 code inside one site; P-4 one site's account, at a shell; P-5 someone with a desk account; P-6 whoever holds the backups' storage; P-7 a service the host relies on; P-8 root; P-9 a proposer; P-10 a newcomer at an open door ([all ten](system-description.md#where-an-attacker-stands)).  **Run** means somebody did it and looked at what happened.  **Read** means the code was read and nothing was executed, which is the weaker claim.  "The builder" is the AI agent that wrote the control, and "the finder" the AI agent whose job is to break it ([how it was assessed](assessment.md)).

| Test | Stood as | How | Result |
|---|---|---|---|
| Change a site before accepting the terms, by every route a signed-in browser has: the dashboard, the two background addresses it posts to, and the interface the editor saves through | P-2, not yet accepted | Read, with the one detail it rested on checked in WordPress's own source | Each refused until the terms are accepted |
| XML-RPC | P-1 | Run | Refused twice, by the rules and by the web server |
| Application passwords; a correct password on a site with campus sign-in | P-1, P-2 | Run | Off; refused |
| A site's account replaces its rules folder with something else and waits for the nightly check | P-4 | Run | See [ROOT-2](root-and-a-sites-files.md) |
| A site's sign-in plugin is switched off, which on a site with no passwords locks everyone out | The hosting team | Run | The nightly check switched it back on |
| RUL-8: a page served by the site's own PHP asks whether each of the seven functions exists; then sign-in, the editor, an upload and publishing | P-3; P-2 | Run, by the builder, on the reference host | All seven gone; the rest worked, with nothing in the PHP log |
| RUL-10: the screen asked for sixteen ways as two accounts; its REST route; the job scheduled, and its handler put back by hand and run; thirteen shapes of a lookup request | P-2 with the plugin's own permission; the hosting team | Run, by the attacking agent, in a throwaway site with the rules loaded | Every one refused; nothing stored; no request left |
| RUL-9: a request to another server with the check off, with it on, and to the site itself | P-3 | Run, by the builder, on the reference host | Refused; made; made |
| RUL-13: the one theme with that standing, at its held version, read as the public theme directory serves it | The reader | Read, by the attacking agent, 9 December 2026.  Unpacked and never run | Every line of its PHP outside the patterns.  Every file searched for eight things a theme should not do; none found.  [What the catalog has had read](dependencies.md#how-far-the-catalog-has-been-read) has the detail |
| RUL-14: a site's own page asks PHP whether the note is on; then the site's own code tries to switch it on | P-3 | Run, by the builder, on the reference host | Off, and still off |
| RUL-14: every pool on the reference host after the nightly check had put things back | The hosting team | Run, by the builder | Fifteen of fifteen had it |
| RUL-15: PHP's packages, read for whether they restart their own service when updated | The hosting team | Read, by the builder, on the reference host | They do not, which is why the host does |
| RUL-16: a stand-in for the public directory offers a stranger's plugin under the kept plugin's name, at a higher version; then the night's update step, and the old one | P-7 | Run, by the attacking agent, in a throwaway site with no network | Skipped by the night's step; taken by the old one, so the offer was real |
| RUL-16: a site's copy with a file changed, one missing and one added; a top-level file added with a plugin header stating another version; the copy's own version line changed; a folder swapped for a link | P-4 | Run, by the attacking agent, in a scratch harness against the real package; then by the builder on a scratch site of the reference host | Every change named.  Before the fix in F-34, the two that stated another version turned the comparison off |

## Limits

- **RUL-L1.  The rules folder sits inside a folder the site's account owns.**  That account can move the whole folder aside and run without the rules until the next nightly check.  Doing so takes the ability to write files as the site, which is already a broken-into site.  It is why a site can be [closed](taking-a-site-out-of-view.md) in a way that does not depend on WordPress at all.
- **RUL-L2.  Taking a screen out of a menu is tidiness, not a lock.**  The empty screen still answers at its address.
- **RUL-L3.  The terms screen does nothing until the host is given terms.**  A host with no terms file asks nobody to accept anything, and the readiness check says so.
- **RUL-L4.  If the nightly update stops, the sites stop being patched, and no site will say so.**  Whether it ran is something the host reports about itself.
- **RUL-L5.  An Editor can save script into a page.**  WordPress allows its Editors unfiltered markup, and the platform has not taken that away.  "Editors change content only" is true of files and settings, and not of what a page can carry.
- **RUL-L6.  An update that genuinely breaks a site has not happened yet.**  The stop in RUL-6 has been rehearsed, not met.
- **RUL-L7.  RUL-8 removes the easy road from a web page to a program, not every road.**  Sending mail is left on, because WordPress sends with it.  The command line the host runs as each site's account is a different PHP and keeps the functions.  The attacking agent has not yet tried to get round it.
- **RUL-L8.  RUL-10 was made against one release of that plugin.**  A later release could add a way in the fences do not cover.
- **RUL-L9.  RUL-9 has not met a plugin that asks for the check to be skipped for a good reason.**
- **RUL-L10.  A reading is not a proof, and most of the catalog has not had one.**  RUL-13 covers one theme.  The rest of the catalog is there on the standing of whoever maintains it, by the bar in the playbook, and [the dependencies page](dependencies.md#how-far-the-catalog-has-been-read) says how far each has been read.  The reader is an AI agent working for the same person as the builder.
- **RUL-L11.  RUL-13 has had its first reading and no second.**  No release has yet been compared with the one before it, and the pin has not yet been moved.
- **RUL-L12.  RUL-15's restart has not yet followed a real PHP update.**  None has arrived since it was built.  If the restart fails, the night ends as failed and says whether PHP is still running on the old one or not running at all ([F-33](findings.md)).
- **RUL-L13.  RUL-14 closes one way of putting a stranger's words in a session file.**  A site's own code that stores what a visitor typed in a session still can; what stops those words being run is that nothing on the platform runs a session file.
- **RUL-L14.  RUL-16's file is only as good as what was put in it.**  The checksum printed is compared with the posted one by a person, once, when the file is put in place.  And a plugin from the catalog is still compared with what the public directory published for the version its copy states: a copy that states a version nobody published checksums for is noted as not compared, and the night does not count that as found.  Holding each catalog plugin at a read version, being drafted, makes that version the one compared with.
- **RUL-L15.  A fix reaches the host when the distribution's repository carries it, not when the software's own project releases it.**  The nightly patch takes what the repository offers.  The gap between the two is usually days, and nothing on the host reports it yet; the distribution's advisories are where to watch it (ADO-2).

## Where to look

`platform/mu-plugin/research-web-hosting.php`, `platform/nginx/wordpress.conf`, `platform/bin/site-enforce`, `fleet-update`, `fleet-block`, `site-portrait`, `platform/catalog.json`, `platform/kept.example.json`.  Tests: `test_terms_and_eppn.py`, `test_nginx_rules.py`, `test_fleet_update.py`, `test_fleet_block.py`, `test_catalog.py`, `test_publications_fences.py`, `test_portraits.py`.
