# Platform tooling

What turns a bootstrapped host into a service: the scripts and data that create sites, fill them, and keep them in order.  The templates under [`templates/`](../templates/) build the building; this directory furnishes it.

It is being built in the open, one piece at a time.  What is here works and is tested; what is not here yet is listed so nobody goes looking.

## Here now

- **`bin/md2blocks.py`** — turns a directory of markdown pages into WordPress block markup, plus a manifest of the page tree.  It is how the [faculty guide](../guide/index.md) becomes a site, and how a new site gets its starter pages.  Markdown stays the source of truth; the site is a rendering.

  ```bash
  python3 platform/bin/md2blocks.py guide /tmp/guide-build
  ```

  Every construct becomes the block a person would have made by hand, so a generated page opens in the editor as ordinary paragraphs, headings, lists, quotes and tables.  Links between pages are rewritten to site addresses, a link to a page that does not exist stops the build, and so does any markdown the converter does not understand — it names the file and line instead of guessing.  It uses the Python standard library only, because the web host should not need a package manager to publish a page.

  **Checked as far as the server can check.**  On a live WordPress 7.1 site, every one of the guide's pages parses into core blocks with nothing left outside a block.  What the server cannot tell you is whether the editor accepts each block without a "this block contains unexpected content" warning; that takes a person opening the pages in the editor, and it has not been done yet.

- **`bin/import-pages`** — loads a build into a site with WP-CLI, run as the site's own Unix user.  Pages are recognised on later runs by a marker stored with them, so importing twice updates instead of duplicating.  A page somebody has edited on the site since the last import is left alone and reported; `--overwrite` is for when the markdown is the source of truth.  `--dry-run` reports and changes nothing.

  ```bash
  sudo -u SITEUSER platform/bin/import-pages /tmp/guide-build --path /home/SITEUSER/public_html --dry-run
  ```

- **`bin/import-posts`** — the same idea for dated entries: a folder of markdown files named `YYYY-MM-DD-slug.md`, each with a short header giving the date of the work, becomes posts carrying those dates.  It is how the project's own [build log](../blog/README.md) is published, and how a group could keep its news as files if it wanted to.  `--drafts` loads new entries unpublished, for someone to read first.

- **`bin/nginx-site-include`** — adds one `include` line to a site's Nginx server block.  Virtualmin writes those blocks and has no command for adding an Nginx directive, so this is the single edit the platform makes to them.  It tests the result with `nginx -t` and restores the file if Nginx objects.  Virtualmin leaves the line in place when it later rewrites the block.

- **`nginx/wordpress.conf`** — the file that line points at, installed on the host as `/etc/nginx/research-web-hosting/wordpress.conf`.  Pretty permalinks, no execution of anything uploaded, no XML-RPC, no serving the configuration file, dotfiles, or database dumps and archives left in a web root.  One file for every site, so a rule changes once.

- **`nginx/limits.conf`** — host-wide rules, installed into Nginx's `conf.d`.  It slows password guessing: sign-in attempts are counted per visitor across the whole host, ten at once, then one every six seconds, and the rest are refused with a 429.  Nothing else is counted, so an editor at work never meets it.  It also counts contact form sends per visitor, five at once and then one every ten seconds, in all three spellings of the form's address that WordPress answers to.  A site keeps what its form is sent, so this is what stops one script filling a site's database.  It is not a spam filter.

  Persistent offenders are shut out by fail2ban, which reads every site's access log as one: twenty failed or refused sign-ins in an hour, counted across all sites together, and the address is refused by every site on the host for a day.  A guess spread thinly over many sites is still counted as one visitor guessing.  The shut-out is applied by Nginx from a list fail2ban keeps, not by the firewall, so it works the same whether visitors arrive directly or through a front door.  `host-prepare --never-ban` exempts your own campus addresses, where a whole building can share one.

  The same file closes the classic shared-hosting trick of one site planting a link to another site's file and asking the web server to fetch it.  The web server is in every site's group, so without this it will.

  **Limiting where the dashboard can be reached from.**  `host-prepare --admin-networks 10.20.0.0/16,192.0.2.0/24` makes every site refuse its sign-in page and dashboard to anyone arriving from elsewhere, with a sentence saying to connect to the VPN.  `--admin-networks any` takes it off, and off is the default.  `admin-ajax.php` stays open: it sits under `/wp-admin/` but it is how WordPress serves signed-out visitors' requests from a page, and the campus sign-in returns through it.  `/wp-json/`, where the editor saves, is not covered.  Behind a front door the list is checked against the address the front door reports.

  Proven on the reference host, behind its front door: with a list that left out the machine asking, the sign-in page, the dashboard and `wp-login.php/anything` answered 403 with the sentence on every site, while the front page, `admin-ajax.php` and `/wp-json/` answered as before.  Forged `X-Forwarded-For`, `X-Real-IP` and `Forwarded` headers naming an allowed address were still refused.  With the real list, an owner signed in through the campus sign-in in a browser.  A network that is not one is refused before anything is written.

  This is not a web application firewall, and the platform does not ship one.  The engine that would run a rule set under Nginx is not packaged for Rocky Linux 10, and a firewall built from source is a second thing to keep patched on a host whose virtue is being boring.  A real one belongs in front of the host; see [Certificates: who holds them](../playbook/certificates-and-front-doors.md).

- **`catalog.json`** — the supported themes and plugins as data.  An entry also says what the tools need to know about it: which permission its owners need (`owners_need`), and which kinds of content it keeps that count as the site being edited (`content_types`).  The [catalog page](../playbook/catalog.md) is its human-readable twin, and a test keeps them in agreement.

- **`bin/host-prepare`** — run once on a bootstrapped host, and again after updating this directory.  Installs the three PHP extensions WordPress expects and a minimal Virtualmin host lacks, WP-CLI at a pinned and checksummed version, and the Nginx rules.  WP-CLI is installed beside the tools, and the `wp` command is a few lines that run it with its download cache switched off: left on, every site's home gathered a copy of each archive it had ever fetched, about a quarter of the site by size, and every backup carried it.  `site-enforce` clears what is already there.  It also makes the host refuse requests for names that are not sites: without that, Nginx hands any stray name to the first site on the address, and somebody's lab answers for a stranger's domain.  `--front-door` names a reverse proxy to trust for the visitor's real address.

  `--counting http://ADDRESS:PORT` tells the host where its own page-view counting service is.  An address and not a name: the web server looks a name up once, as it starts, and a host that came up before its name service would start with no sites at all.  Every site, WordPress or plain files, then answers `/_count/script.js` and `/_count/api/send`.  The first is the tracker, served from a file on the host; the second is passed to the service, and nothing else of the service's is reachable through a site.  No cookie is passed along, so a signed-in editor's session never leaves the site, and the service is told the visitor's address as the web server settled it, not as a header claims.  What the service answers to a report is served under the site's own name, so it does not get to say what kind of thing its answer is: it is always data, and cannot be opened as a page.  **The tracker is not the service's to write.**  Every counted page runs it, so whoever writes it writes into every page of every site.  It is a copy on the host's own disk (`/usr/local/lib/research-web-hosting/counting-script.js`), taken from the service once with its checksum written down, and replaced only when a person asks (`counting-sites --take-tracker`).  Nothing the service answers is ever run as code, and a site's pages load whether or not the service is up.  What is left to a service that has been taken over is the figures, and the copy a person takes from it afterwards.  Proven by pointing a host at a stand-in that offered a different script and a header widening its reach: every site went on serving the host's copy, byte for byte, with neither.  Reports are slowed per address, and a site on hold answers neither address.  A site's own code cannot reach the service at all; only the web server's account can.  **The figures are the visitors' word.**  A report says which site it is for, and nothing checks that it came from there, so a count answers "is anybody reading this" and must never decide anything.  The address is checked before it is written into the web server's configuration.  A site is counted once `/etc/research-web-hosting-analytics.json` gives it an identifier and names the script as `/_count/script.js`; WordPress sites get the tag from the rules every site carries, and a site of plain files adds it to its own pages.  `counting-sites` registers sites with the service and keeps the tracker.

  `--messages-kept DAYS` says how long a site keeps what visitors send to its contact form.  The nightly update then removes older messages from every site, from the inbox, the spam folder and the bin, and the report says how many went.  Thirty days or more, so that a slip cannot mean "yesterday"; `forever`, which is how a host starts, removes nothing.  The number belongs to the host and not to a site, because it is a promise the hosting team makes in the privacy notice.  A look by hand (`fleet-update --report-only`) counts what is old and removes nothing, and nothing is removed from a site that has just stopped answering.  Proven on a throwaway site with a thirty-day limit: of four messages, the two older than thirty days went (one of them from the spam folder), the two newer stayed, and an old news post was left alone.

  `--mail-relay HOST:PORT --mail-from ADDRESS` names the one mail relay the platform itself may send through, and the one address everything comes from.  `--mail-domains` lists the domains it may write to; anything else is refused before it is sent.  Only the platform's own tools, as root, can use it (`send-mail`).  Sites are given no way to send, and that alone would stop nothing: a relay that trusts this host's address trusts every site's code, which runs on it.  So `host-prepare` loads a rule on the way out of the host, whether or not there is a relay: no account but root may open a connection to a mail port.  It looks only at the packet that opens a connection, so this host's answers to a visitor whose own connection happens to come from one of those port numbers are left alone.  It is a firewall table of its own with a unit of its own, so a mistake in it cannot stop the host's firewall loading, and it comes back when the firewall is restarted.  `launch-check` says whether it is loaded.  Proven as a site's own account: before the rule, a message sent straight to the relay as a made-up sender landed; after it, the connection is refused, and the platform's own sender still works.  The rule was there again after the firewall was restarted, and after the host was.  PHP's own `mail()` was tried as a site's account too: a host built from these templates has no local mail software, so it fails at once and nothing queues.  A host that does have a local mail server has not been tried; its deliveries would be refused by the same rule and would sit in its queue.  Plain SMTP, with no encryption and no sign-in to the relay, which suits an institution's own relay on its own network and nothing else yet.

- **`bin/host-patch`** — keeps the host's own software patched, for a host nothing outside patches.  Off until `host-prepare --os-updates on`.  Security updates every night with no restart; once a week, in a window (`--reboot-window`, Sunday 05:30 unless told otherwise), everything from repositories that publish no security advisories, then a restart if and only if one is owed.  It waits up to half an hour for a running backup or site update before restarting.  Four minutes after any start it checks that no unit failed and the canary site answers.  All three raise their hand through the notify hook when they fail.  `--status` says what is waiting.

  Why the weekly full update for some repositories: on the reference host PHP, Nginx, MariaDB and OpenSSL come from repositories that mark their security fixes, and the hosting panel's does not.  "Security only" would never have updated the panel, silently.

  Proven on the reference host: switched on, each part run by hand with nothing waiting (no updates, no restart owed, so none happened); a window time systemd cannot read refused before anything was written; the self-check failing, with the unit named, when one unit was deliberately failed.  Then the host was restarted, and four minutes later the self-check ran on its own and passed, with every site answering and nothing out of place.  Not proven: a night with real updates to apply, and a restart made by the weekly window itself, since nothing has needed one yet.

- **`bin/counting-sites`** — gives each site its entry in the host's page-view counting service, and writes the identifiers into `/etc/research-web-hosting-analytics.json`, which is what switches a site's tag on.  It signs in with an ordinary account of the host's own (`/etc/research-web-hosting-counting.conf`, root only), lists that account's websites, creates one for each site that has none, and adds them to the file.  It never changes an entry already there, so a renamed site keeps its history, and it never removes anything from the service.  The hosting team's desk is left out.  `--check` says what it would do; `--list` says what is counted.  It also keeps the tracker: the first copy is taken without being asked (by `host-prepare` too, when the host has none), and every run after that only compares.  When the service's tracker differs from the host's, as it will after the service is upgraded, it prints both checksums and changes nothing; `--take-tracker` is a person saying the change was theirs.  It cannot tell a good script from a bad one, only a script from an error page, so the checksum it prints is worth comparing with the release you installed.  `launch-check` asks the same question each time it is run and says so in a line, so a service that has started answering something else is seen by whoever next looks; nothing compares it by night yet.  Its password goes to the service as the service was named: over plain HTTP with no encryption where that is an `http://` address, which suits a counting service on your own network beside the host and nothing else yet.  Proven against a running service on two hosts: ten sites registered between them, a second run that found nothing to do, and then pages opened in a real browser as a visitor.  The service counted them (two views, one visitor), the browser asked no other host for anything and was left holding no cookie, and a visitor who reached a public site from outside was counted under their own address and not the front door's.  A first try with an automated browser's name was accepted and counted as nothing: the service ignores robots, which is worth knowing before you conclude it is broken.

- **`bin/send-mail`** — the one way mail leaves the host: a message from the platform itself, through the relay `host-prepare --mail-relay` named.  `send-mail --to ADDRESS --subject "..."` with the message on standard input; `send-mail --check` greets the relay and sends nothing.  Every message is marked as sent by a machine, and replies go to the support address.  It says plainly when the host has no relay, when a recipient is outside the domains the host may write to, and when the relay could not be reached or turned a message away, with a different exit code for each.  The first thing that uses it is the ready-made failure notice in `notify.example`.  Proven against a mail sink that keeps everything and delivers nothing: a check, a refusal, a message to two people, a failed job's notice, and a relay that was not there.  Not proven against a real relay.

- **`bin/new-site`** — one command from nothing to a working site: Unix account, home, database, PHP pool, Nginx block, WordPress, the platform's rules, the catalog's theme and plugins, and the starting pages.  About seventy seconds on a two-core host.

  ```bash
  sudo /opt/research-web-hosting/bin/new-site \
       --domain lab.unit.example.edu --user unit_lab --title "The Example Lab" \
       --content /tmp/starter-build --drafts
  ```

  It corrects Virtualmin's defaults as it goes — no `webmail.` and `admin.` redirects, no CGI, PHP workers started on demand instead of five idling per site.  The site's only account afterwards is a support administrator whose password nobody holds; the command ends by printing how to give the first person a login.  If it stops part-way it says where and removes nothing.

- **`bin/new-site --kind static`** and **`nginx/static.conf`** — a site that is a folder of files and nothing else, for a group that builds its pages somewhere else: a documentation generator, a slide deck, pages written by hand.

  ```
  sudo /opt/research-web-hosting/bin/new-site --kind static \
       --domain docs.unit.example.edu --user unit_docs --title "The Example Docs"
  ```

  It gets its own account, home, certificate, logs and place in the nightly backup, like any site.  It gets no database, no PHP and no WordPress, so there is nothing on it to patch and nobody to sign in.  The platform does not care what made the files.

  Its Nginx rules are short.  Files, then folders, then the page of that name, which covers both ways generators write addresses.  A generator's own `404.html` is used if there is one.  Nothing is listed.  A PHP script left in the folder is neither run nor handed out as text; with PHP off, the panel's own rule would serve it as text, and this one is read first.  Dotfiles are refused.  Archives, data files and scripts in other languages are served as files, because a site like this is often where a group publishes its data and its code.  Nothing runs, whatever it is.

  A static site shows a placeholder until the group's own `index.html` replaces it, and joins the directory of sites when it does.  It can be closed with `site-hold --closed`.  There is no half-way hold, because there is nobody to let in.  `site-enforce` attaches the same rules to every site that is not WordPress, the directory included, which is what lets those be closed too.

  **How the files arrive is not built.**  Today they get there the way anything gets into a site's folder: someone on the hosting team puts them there, or the site's account is given an SSH key and uses it from a network the host's firewall allows.  The firewall admits SSH only from the administrators' networks, so a build job on an outside service cannot push to the host as it stands.  Two ways forward are open, and choosing is a decision about your network as much as about this platform: a key that can only transfer files, for a build runner inside the allowed networks; or the host fetching a finished archive from an address the group names, which needs no way in at all.

  Proven on the reference host, through the front door: created with no database and PHP off; the placeholder served; then, with a group's files in place, the front page, a folder, a page asked for with and without `.html`, and an archive all served; a PHP file and a dotfile answered 404 and the generator's own not-found page was shown; a folder with no index was refused, not listed.  It joined the directory, left it when closed, answered 503 in plain text for every path while closed, and came back on release.  Removed with its final backup.

- **`bin/site-enforce`** — puts a site back the way the platform wants it, or with `--check` reports where it has drifted and changes nothing.  It covers the PHP worker settings, the webmail and CGI defaults, the Nginx rules, the permissions on `wp-config.php`, the platform rules file and who owns it, and the ban on installing code from the dashboard.  It only ever tightens, and never touches content, accounts, themes or plugins.

  ```bash
  sudo /opt/research-web-hosting/bin/site-enforce --all --check    # nightly: exits non-zero on drift
  sudo /opt/research-web-hosting/bin/site-enforce lab.unit.example.edu
  ```

  `host-prepare` installs a nightly timer that runs it across every site and fixes what it finds; `journalctl -u research-web-hosting-enforce` shows what had moved.  The rules live outside WordPress so that site owners see an ordinary dashboard, and the price of that is nothing inside WordPress notices when one is undone.  The timer is what notices.

  **Run it after every restore.**  A rehearsal showed why: restoring a site from a Virtualmin backup brings back its content, pages, database and Nginx rules, and silently undoes two things.  The PHP pool returns to Virtualmin's defaults, and the platform rules file comes back owned by the site's own account, which could then rewrite it.  `new-site` runs the check as its last step.

  It also keeps the host's list of failed services honest.  The control panel gives each site a small helper service for CGI, and stopping that helper always reports failure, so every site whose CGI is switched off, and every site removed, leaves a failed unit behind.  They do no harm, and they bury the real thing: a failed unit is how a broken nightly job shows itself.  The check clears them, the tools that create and remove sites clear their own, and the host template's verification fails if any unit is in a failed state.

- **`bin/fleet-update`** — updates every WordPress site and reports on all of them.  **This is the only thing that patches the fleet.**  Forbidding code changes from the dashboard also switches off WordPress's own background updater, so if this job stops running, the sites stop receiving security updates.  `host-prepare` installs it on a nightly timer.  It also says when a site has too little room left under its disk limit to be updated (less than about 200 MB), because that site would otherwise keep answering and quietly stop being patched.

  One site at a time, it notes whether the front page answers, applies minor WordPress releases and every plugin and theme update, and asks for the front page again.  A site that answered before and does not answer after is reported as broken and **no further sites are touched**.  The site named with `host-prepare --canary` goes first for that reason; make it one the hosting team owns.  Major WordPress versions are left for a person to schedule.

  It also takes stock every run, whether or not anything was updated: versions, who is an Administrator on each site, plugins and themes that are not in the catalog, plugins and themes that WordPress.org has closed or removed, any that have gone a year without a release, anything installed but not in use, and anything the hosting team has switched off.  Themes are asked about at WordPress.org directly, since WP-CLI reports that for plugins only.  The report is printed and kept as `fleet-report.txt` and `fleet-report.json` in `/var/lib/research-web-hosting`.  `--report-only` takes stock and changes nothing.  It exits non-zero when anything needs a person, which leaves the timer's unit failed; watch for that.

  Proven by planting two problems: a site with a plugin one release behind was updated, and a site with a plugin from outside the catalog was flagged, twice over, since that plugin had also gone more than a year without a release.

  It also reads each site's PHP error log for fatal errors in the last day.  The front page answering is not the same as the site working: an update can leave the homepage fine and the editor dead, and the health check would never know.  A site with fatal errors gets a line saying how many and which was commonest.  The log belongs to the site's account, so it is read without following links; a site cannot point the job at a file only root may read.  Proven by causing three real fatal errors on one site, and by planting a link to a root-only file where the log should be.

  And it looks in each site's account for two things nothing on this platform puts there: scheduled jobs and login keys.  Both are what an intruder plants so that removing the bad plugin does not remove them.  A site with either gets a line at the top of its concerns; the scheduled job's first line is quoted, a key never is.  `host-prepare` also restricts scheduled jobs to root, so a site's account is refused if it tries.  Proven by planting one of each as a site's account before the restriction, reading them in the report, and being refused afterwards.

  What it does not do yet: roll a bad update back.  Known vulnerabilities and telling someone are separate pieces, below.

- **`bin/fleet-block`** — switches one plugin or theme off on every site at once, without removing it.  This is for the day a vulnerability is announced and there is no fixed version yet.

  ```bash
  sudo /opt/research-web-hosting/bin/fleet-block plugin SLUG --reason "A sentence a site owner can read."
  sudo /opt/research-web-hosting/bin/fleet-block --lift plugin SLUG
  sudo /opt/research-web-hosting/bin/fleet-block --list
  ```

  Nothing is deleted and no site is edited.  One file on the host lists what is switched off.  The platform's rules on each site leave a listed plugin out when WordPress loads plugins, and stand a listed theme down for the default one; Nginx refuses every request for the listed code's own files, which matters because those files answer requests whether or not WordPress has the plugin switched on.  It takes effect on the next page view, on every site, including ones created later.  A site owner sees the plugin as inactive, with your reason, on their dashboard.  Each site's own record of what it had active is never touched, so lifting the block puts everything back exactly as it was.

  A blocked theme changes how a site looks until the block is lifted, which is why `new-site` keeps the catalog's default theme installed on every site as the fallback.  Proven both ways on the reference host: a plugin switched off across four sites and restored, and a site on another theme falling back to the default and returning.

- **`bin/rename-site`** — gives a site a new address and keeps the old one working.

  ```bash
  sudo /opt/research-web-hosting/bin/rename-site old.example.edu lab.unit.example.edu
  ```

  Virtualmin renames the site (web server, certificate, logs); WordPress is told its new address and every stored link and image address is rewritten; the platform's settings are re-checked; and the old address is kept as an alias that sends every path to the same path at the new one.  The site's account, home, database and content are untouched.  It can be run again after a failure, or on a finished rename, and changes nothing the second time.  `--drop-old-name` is for an address that was never public.

  Three things to know.  The redirect Virtualmin writes is a temporary one (302), so search engines are slow to notice the move.  WordPress's `guid` column is deliberately left alone: it is an identifier that only looks like an address, and feed readers rely on it never changing.  And fail2ban reads the renamed log file from the top, so an address with recent failed sign-ins can find itself shut out again; lift it with `fail2ban-client set research-web-hosting-login unbanip ADDRESS`.

  Proven on the reference host: four sites moved from temporary one-label names to `lab.unit` names in a few seconds each, and every old address still redirects path for path.

- **`bin/remove-site`** — takes a site off the host, keeping one last backup of it.

  ```bash
  sudo /opt/research-web-hosting/bin/remove-site lab.unit.example.edu --confirm lab.unit.example.edu
  ```

  The name is given twice because this cannot be undone except from the backup.  The final backup is made and checked before anything is deleted, and the summary prints the two commands that bring the site back.  Then the site's registration with campus sign-in is withdrawn, Virtualmin deletes the site with its account, database and any old addresses kept as redirects, and the directory is rebuilt.  It refuses to remove the site the nightly update tries first or the site that holds the directory, and it tells an old address apart from a site.

  Two things to know.  Final backups go under `/home/.virtualmin-data/removed-sites/` and nothing prunes them: how long a departed group's site is kept is a policy, and the playbook's service offering is where yours is written down.  And an old address is not in the backup; a site brought back answers at its current name only.

  Proven on the reference host: a site with an old address was removed, both names and the account were gone, the directory dropped it within seconds, and the site was then restored from its final backup with the printed commands and answered again.

- **`bin/event-collect`** and the "Signals" section of the platform's rules — the first part of watching the house and not the people in it.

  Each site writes a line to the host's journal when something changes how safe it is: a role set, added or removed (which is also how a new account shows up), an account deleted, a plugin switched on or off, the theme switched, code installed or updated.  Nothing about what anyone wrote, edited or read is sent, and a test fails if a hook for any of that is ever added.

  Every event is written twice.  The **signal** says what happened and not who: `{"event": "role_set", "role": "administrator", "was": "editor", "origin": "web", "site": "lab.unit.example.edu", ...}`.  The **kept line** is the same with the two accounts involved added.  `event-collect`, a small service running as root, reads both from the journal and files them:

  - `/var/log/research-web-hosting/signals.log`, and the same line to the system log under the name `research-web-hosting`.  That name is what a campus points its log shipper at, if it wants its security team to see these.  The platform sends them nowhere itself.
  - `/var/log/research-web-hosting/audit.log`, readable by root only.  It never leaves the host and is deleted after thirty days.

  The two share an `id`, so someone who has the signal can ask the hosting team for the kept line, and the hosting team can decide.

  A site does not say which site it is.  The journal records which account wrote each line, so the service looks the site up from that; one site cannot report as another, and a line from anything that is not a site's account is dropped.  Lines are also dropped unless they are one of the eight known events, and each value has to have the shape that value has: a role is a role's short name, a plugin a plugin's.  Nothing with a space or an "@" passes, so nothing shaped like a person's name or address gets into a signal by accident.  Any extra field is left behind.  The promise is that the platform adds no name to a signal.  A site that has been broken into can still tell lies about itself in the few words it is allowed.

  `origin` is `host` for a change made at the host's command line, where the hosting team's tools work, and `web` for one made through a dashboard.  Site owners here are Editors and cannot change roles, so a role change with origin `web` should almost never happen.  The nightly update shows up as `code_changed` from `host`, which is how to filter it out.

  Proven on the reference host.  A person added, promoted and removed with `site-sso` produced the expected events with origin `host`, names only in the root-only file.  A temporary administrator then changed someone's role through the dashboard in a real browser, and the signal said `web` while the kept line named both accounts.  Three planted lines were handled as intended: one written by root was dropped, one from a site's account claiming to be a different site was filed under the site that really wrote it with the claimed fields left behind, and one naming an unknown event was dropped.

  Not built: counting how much content changed, new outbound connections and mail volume.  And a site that has been broken into can stop sending or lie about itself; this is a tripwire for the ordinary case, not a guarantee.  `house-check`, next, is the half that does not depend on the site's word.

- **`bin/shut-out-signal`** — says on the same signal log that an address has been shut out of signing in.  fail2ban runs it, as root, beside the action that does the shutting out; it is not for a person.  The signal says that it happened and after how many failed tries (`{"event": "address_shut_out", "origin": "limit", "count": 20, ...}`), names no site because failures are counted across every site together, and carries no address.  The address goes in the root-only audit log under the same `id`.  A shut-out that fail2ban is only putting back after a restart is not said again, and nothing this does can stop a shut-out.  `host-prepare` wires it in, and restarts fail2ban once on a host prepared before it existed, because a reload does not give a running jail a new action.  Proven on a rehearsal host: twenty-two wrong passwords from one address produced one line with no address in it, one kept line with it, the same id on both, and still one line after fail2ban was restarted with the shut-out in place.

- **`bin/house-check`** — looks at each site's files from outside the site, for four things that should never be there.  It runs as root, reads the files themselves and asks the site nothing: no WP-CLI, no PHP, no database.  A site cannot answer falsely what it is never asked.

  ```
  sudo /opt/research-web-hosting/bin/house-check --all
  sudo /opt/research-web-hosting/bin/house-check DOMAIN
  ```

  - **Scripts among the uploads.**  The web server refuses to run anything there, so a script in uploads does nothing.  It is still the first thing most intruders leave.
  - **WordPress's own files changed or added to.**  Every core file is compared with the checksums WordPress.org publishes for the installed version, and anything in `wp-admin/` or `wp-includes/` that WordPress never shipped is reported.  Those two folders are also the only part of a site still served while it is on hold.  The checksums are fetched once per version and kept.
  - **A plugin's files changed or added to.**  Each plugin's version is read from its own header, and its files are compared with the checksums WordPress.org publishes for that release.  A plugin WordPress.org has no checksums for is listed in the report as not compared.  The folder name and version come from files the site's account owns and go into an address, so anything but a plain name and a plain version is refused before it gets there.
  - **A settings file, `wp-config.php`, that changed since the last look.**  Nothing in WordPress rewrites it.  `site-sso` does, and says so (`--accept`), handing over what the file looked like before it started; the change is accepted only if that matches what was remembered, so a tool run cannot paper over a change somebody else made first.

  It does not look at pages, posts, pictures or who wrote them.  Themes are not compared with anything: nobody publishes checksums for them, so the nightly report still knows a theme only by name and version.

  `fleet-update` runs it every night after the updates, so there is no extra timer and a finding fails the same nightly task monitoring already watches.  Each finding is said two ways.  A sentence in the nightly report, every night until it is put right.  And a signal, once, when it first appears or changes: the kind and a count, marked `"origin": "check"` to say the host saw it and the site did not say it.  The file names stay in the root-only record beside it, since a file name can be a person's name.  A report run by hand (`fleet-update --report-only`) signals nothing and remembers nothing.

  Because the site's account owns every file being read, root reads them warily: ordinary files only, never a pipe or a device, and nothing over 20 MB.  A core file swapped for any of those counts as changed.

  **And nothing is reached by path.**  The first version refused a link only on the last part of each path, which an adversarial review showed is not enough: the account can replace a whole folder, `wp-content/uploads` say, with a link to another site's files or to `/etc`, and a walk that starts there goes wherever it leads.  For this tool that meant another site's file names in the report.  For `site-export`, below, it meant another site's files in a zip.  Both now enter each site from its account's home, whose entry only root can change, and go down one name at a time, each opened relative to the folder above and refused if it is a link (`bin/tenant_files.py`).  A folder that turns out to be a link is not entered and is a finding of its own, `linked_folder`: nothing on this platform makes one, and it is how a site would hide a folder from this look.  A site whose entire folder has been swapped for a link stops looking like WordPress at all; it is still visited, and reported.

  Two things that walk cannot see, and what covers them.  The starting point itself is opened by path, so before any site is entered every folder above its account's home is checked to belong to root with nobody else able to write there; a home nested inside another account's folder is refused.  And a hard link looks like an ordinary file, so `host-prepare` switches on the kernel's own rule against an account hard-linking a file it could not already read (`fs.protected_hardlinks`, with `fs.protected_symlinks`) and stops if the kernel will not take it, where before the host simply inherited whatever the image shipped.  The review that found the hole went over the fix and could not get past it; both of these came from that second pass.

  Proven on the reference host.  Seven sites as built: nothing found, in under six seconds.  Then, on one lab's site, a script was put in uploads, a stray file in `wp-includes/`, a line added to a core file and a line to the settings file.  The first run reported all four and sent three signals; the second reported the three still there and sent none; a report-only run of the updater said the same sentences and sent none.  `--accept` with the wrong before-print was refused and with the right one was taken.  Putting the files back cleared it, at the cost of one more honest signal for the settings file changing back.  Plugins the same way: the five plugins the sites carry matched their releases on every site; a line added to one plugin's file and a file added to each of two were reported as three and signalled once.  And the guide's site was reconnected to campus sign-in, which renews its secret and so rewrites its settings file: the next look found nothing and sent nothing.  The link attack was then run for real: a throwaway site's account swapped its uploads for a link to another site's folder, and then its whole web root for a link to `/etc`.  Each time the check named the link, looked no further, and said nothing about what lay behind it.  Not proven: an unattended night with a finding in it, and a WordPress in a language other than English.

- **`bin/site-files`** and the second half of `bin/tenant_files.py` — how root *changes* things inside a site's folder.  After the review that found the export following a site's links, the older tools were gone over for the same mistake, and it was there in a worse form.  `site-enforce` runs as root every night, and it tidied each site with `chmod`, `chown` and `install` by path, inside folders the site's own account owns.  Those commands act on whatever a name points at.  A broken-into site could swap its settings file for a link and have the nightly job change the permissions of any file on the host; or swap its rules folder for a link and have the platform's rules file written into any folder, `/etc/sudoers.d` for one, which is enough to lock every administrator out.  The desk's hourly job had the same flaw with a plain overwrite.  None of it was ever used: every site on the reference host is the platform's own.

  Nothing changes a site by path now.  `site-enforce`, `new-site`, `site-sso` and `desk-refresh` go down from the account's home refusing links and act only on what they have open: permissions are set on the open file, and the rules file is written as a new file inside a folder that has been checked to be root's and then moved into place.  A rules folder that turns out to be a link, or that the site made itself, is never adopted, since whatever is in it is the site's.  It is moved aside as `wp-content/mu-plugins.set-aside.DATE`, nothing is deleted, and a fresh folder is made.  The nightly report says so.  The log and key files the nightly job reads, and the front page the directory reads, are entered the same way; a pipe left where one of those files should be would otherwise have stopped the job for good.

  One thing this does not change, and never claimed to: the rules folder sits inside `wp-content`, which the site's account owns, so that account can still move the whole folder away and run without the platform's rules until the nightly check puts them back.  That takes the ability to write files as the site, which is already a broken-into site, and it is why a hold has a closed state that does not depend on WordPress at all.

  Proven on the reference host by doing it: a throwaway site swapped its settings file for a link to a file of root's and its rules folder for a link to a folder of root's, and the nightly check was run.  Root's file and folder were untouched, down to their permissions; the link was moved aside; a fresh rules folder was made and the site answered.  Then each nightly unit was started by hand and all four worked.  Not gone over the same way: `build-directory` and `build-cast-sheet` write into the directory site's own folder by path, on the understanding that the directory's account is the platform's and nobody's site.

- **`bin/launch-check`** — says whether a host is ready for a site that belongs to somebody else.  A new host runs sites with a good deal left undone and says nothing about it: nobody told of a failed job, no terms to accept, no backup, no vulnerability feed.  This prints one line for each, `ready`, `NOT READY` with what to do, or `note` for a choice that is the adopter's to have made (an open dashboard, passwords, patching done from outside).  It reads settings and state and changes nothing.  It is also the last entry under "See what is here" in `sites`.

  Where backups are encrypted (`BACKUP_RESTIC`), it asks `backup-key status` whether the host has a key and whether anyone has confirmed copying it off, and refuses the host until someone has: the nightly job fails for the same reason, in a log nobody reads first.  It never reads the key.

  It also says when the host cannot send mail, which on a host built from these templates is always: there is no program to send with.  That is a note, not a refusal, as long as every site that has a contact form also keeps its messages (see the rules every site carries).  A site with the form and nothing to keep its messages fails in front of its visitor, and `launch-check` names it, from the nightly report's list of each site's plugins.  Before any night has run it cannot tell, and says so.  The platform has no mail relay to configure yet.

  Run on the reference host it found four things, all true: the host is marked as a rehearsal, no terms file, no feed key, and no support address ever set.  The last one nobody had noticed.  Its first run also showed a mistake of its own, since fixed: it read the patching setting in the form a person types and not the form `host-prepare` stores.  Not proven: a host on which every line says ready.  And it cannot tell a nightly report written by a run started by hand from one written on a night nobody was watching; it says so.

- **`bin/site-launch`** — opens one site to search engines and to the directory, or with `--withdraw` takes that back.  It exists because a site's owners are Editors and WordPress keeps that setting for Administrators: without it, launching a site meant someone on the hosting team typing a WordPress command from memory.  It runs WordPress as the site's own account, asks for the directory to be rebuilt, and says plainly that withdrawing hides nothing.  A static site has no such setting and is told so.

  Proven on the reference host on the guide's site: launched, launched again (no change, no error), withdrawn, and every site left asking search engines to stay away as before.  A static site and a name that is not on the host were each refused in a sentence.  Not proven: the choice typed through `sites` on the host, and what a search engine does with either answer.

- **`bin/site-export`** — makes a take-away copy of one site for the people it belongs to.  A site's owners are Editors and WordPress reserves its export for Administrators, so without this the people who wrote a site cannot take it with them.

  ```
  sudo /opt/research-web-hosting/bin/site-export DOMAIN
  ```

  One zip: `content.xml` (WordPress's own export format, everything including drafts), `uploads/`, `site.txt` (title, theme and plugins with versions) and `READ-ME-FIRST.txt`, which says in plain words what is there, what is not, and how to import it elsewhere.  A static site's copy is its files.  It never contains accounts, passwords, the settings file or a database dump.  The export is written down a pipe into a file only root can touch, and the uploads are read warily, since the site's account owns them: nothing through a link, nothing that is not an ordinary file, no scripts and no hidden files, each of which the read-me lists.

  **As first written, this tool could be made to hand one site's owners another site's files.**  It refused links file by file but started its walk at `wp-content/uploads` by path, and that folder is the site's to replace with a link.  A broken-into site could have pointed it at a neighbour's uploads, or at the system, and waited for the hosting team to make the copy.  An adversarial review found it the same day, before the tool had been used on anything but test sites.  It now enters the site from the account's home and refuses a link at every level (`bin/tenant_files.py`); a linked folder is left out and named in the read-me, and a site whose own folder is a link is refused outright.

  **Visitors' messages stay behind.**  Where a site keeps what its contact form is sent, WordPress would export those messages like pages, along with the address book the form's companion plugin keeps: other people's words, names and addresses, in a file that leaves the host.  The export is told to leave those kinds out, the finished file is looked through for them before it is kept, and the read-me tells the owners to read their messages in the dashboard.  Proven on a rehearsal host: a planted message and a planted address were in the copy before this and in neither place after, with an ordinary page still there; a site without the form's plugin, and a static site, export as before.

  The zip lands in `/var/lib/research-web-hosting/exports/`, readable by root only, because it holds drafts and private pages.  Handing it over and deleting it afterwards are a person's jobs.  It is choice 9 in `sites`.

  Proven on the reference host as a round trip: one lab's site was exported, the copy was imported into a brand-new WordPress with the stock importer, all eight pages arrived, and the published page's content was byte-for-byte the same.  The static directory site was copied too.  Then with a picture: a new site was given an image on a page, exported, and imported into a second new site.  The picture's file arrived byte-for-byte and the page arrived, still pointing at the old address as the read-me says it will.  **The media library did not come across.**  WordPress's importer only makes a library entry for a picture it can fetch from the old site, so the read-me now tells people to import while the old site is still running, and says plainly what is lost if it is not: the library entries and the descriptions written in them, though not the pictures.  Not proven: that fetch working, because on the reference host's private network WordPress refuses to fetch from its own neighbour; and data a plugin keeps in its own tables, which this does not carry and the read-me says so.  The link attack, run for real on a throwaway site: with its uploads swapped for a link to another site's folder, the zip held the content file, the notes, and not one file from the neighbour; with its web root swapped for a link to `/etc`, no zip was made.

- **`bin/backup-sites`**, **`bin/backup-key`**, **`bin/backup-fetch`** and `bin/site_backups.py` — backups a site at a time, encrypted, sending only what changed.  They are used when the host's settings name a place for [restic](https://restic.net/) to keep things (`BACKUP_RESTIC`); the nightly backup job hands over to `backup-sites` and everything else about that job is unchanged.

  ```bash
  sudo /opt/research-web-hosting/bin/backup-key mint              # a new host, once
  sudo /opt/research-web-hosting/bin/backup-fetch --list
  sudo /opt/research-web-hosting/bin/backup-fetch DOMAIN --to /home/.virtualmin-data/restore
  ```

  **Each site has a repository of its own**, named for the site, and one more, `_host`, carries the platform's files from `/etc`, the control panel's settings and the list of sites sent that night.  A site's backups can be opened, kept or thrown away without touching anyone else's, and a damaged repository costs one site.  The price is that nothing is shared between sites: measured on a rehearsal host, a WordPress site is about 38 MB at the far end the first night and well under 1 MB on a night when little changed.

  **The control panel still makes the backup, and still restores it.**  `backup-sites` has it write each site's archive uncompressed into a staging folder, one site at a time, and points restic at that folder and nowhere else.  It never reads a site's folder itself.  A site's old addresses go with the site.  WP-CLI's download cache and any page cache are left out.  Each repository is checked the night it is written; once a week it is pruned to `BACKUP_RETENTION_DAYS` and a sample of it is read back.  A site that fails is named and does not stop the others.

  **One key, made by the host and chosen by nobody.**  `backup-key mint` makes it and then waits for a person: it prints a recovery sheet with the key, where the backups are, what reaching them takes, and blanks for the two things it does not know, the administrator sign-in and where the bootstrap settings are kept.  Print it, put a copy on a flash drive, seal both in an envelope, keep the envelope in a safe, then type the one group of the key it asks for, read from your copy.  (It asks for part of the key because the check is shown elsewhere too; that proves a person had the sheet, not that an envelope was sealed.)  Until that is recorded the nightly backup runs and ends as a failure every night, saying why.  Each repository's password is worked out from the key and the site's address and stored nowhere.  The key file is `/etc/rwh-backup.key`, named so that the sweep of `/etc/research-web-hosting*` into the backup does not carry it.  `backup-key install` puts it back on a rebuilt host, from the sheet, and wants the check as well so a mistyped key is caught.

  What the separation does not do: root on the host holds the key, so whoever has root there can open every site's backups.  It protects the backups where they are kept.

  **Each night leaves a record of how every site stands**, for whatever shows that to a person: `/var/lib/research-web-hosting/backup-status.json`, root's alone, holding site addresses, times and sizes and nothing else.  For each site and for the host's own settings: when it was last tried (`last_attempt`); the last time it was sent and restic's check of its repository passed straight afterwards (`last_good`); whether every check the last run made of it passed (`checked`); and what its repository takes where it is kept, all its nights together (`kept_bytes`, `kept_backups`).  A site that fails tonight keeps the `last_good` it had, so a reader can tell "a night late" from "never".  A site no longer on the host is not in it.  A reader should take a record whose `written` is more than a day and a half old as nobody having been backed up since: a run that never starts writes nothing.

  The record also carries `restore_proven`, and that one the run does not find out.  It is the date in `/etc/research-web-hosting-restore-proven`, a single line such as `2026-12-07`, which a person writes after rehearsing a rebuild from these backups; it is `null` until someone has.  Nothing checks it.  It is a person's word, kept on the host so that "backed up" is not shown without "and it came back, on this day".  The file rides in the host's own backup with the platform's other settings, so a rebuilt host still has it.

  Seen on a rehearsal host with three sites: the record after a first night, after a second (two nights kept, the date carried), and after a run with no room to stage, in which every site kept the good night it had and said it had been tried and not checked.  Nothing reads the record yet.

  `backup-fetch` is the first half of a restore: it brings the newest backup of a site, of the host's settings, or of everything the host's list names into a root-only folder, exactly as the control panel wrote it, and prints the control panel's restore command.  It refuses a folder that has, anywhere above it, a link or a folder someone other than root owns or can write in, and names the one it means: whoever can change a folder above could put their own in its place and be handed every fetched site's passwords.  So a fetch never goes into a site's home.

  Proven on a rehearsal host, to an account locked to file transfer on another machine: three sites and the host's settings sent, each to its own repository; a second night; then one site with a page and a picture deleted outright, fetched, restored by the control panel and put right by `site-enforce`.  Its database tables, its accounts and its page came back identical, and so did every file in its home but the control panel's own lock file.  `site-enforce` sets the restored rules folder aside and installs its own, which leaves one extra folder in the site.  Not proven: a whole host rebuilt this way; Azure Blob as the place; the weekly pruning over months; more than three sites; the recovery sheet in a person's hands.  One thing the restore showed: the night after a site is restored, nearly all of it is sent again, because the control panel writes the restored files into its archive in a different order.

- **`bin/last-night`** — says what the host's own jobs did overnight and what they found, for the person who looks in the morning.  Each job in plain words (the host's security updates, the weekly window, the off-host copy, the rules check, the site updates and the look at their files): whether it worked, when, and when it runs next; a failed one comes with the command that shows why.  Then the nightly report itself, with its age, and a loud line if it is more than a day and a half old.  It changes nothing and exits 1 if anything needs a person, so it can be a morning check.  It is in `sites` under "See what is here".

  What systemd knows about a job is lost when the host restarts, so for the three jobs monitoring watches it falls back to the times `task-metric` recorded.

  A report run by hand (`fleet-update --report-only`) no longer replaces the nightly report on disk.  It did, which meant a look at noon erased the record of what was updated at night.

  Proven on the reference host: with a rehearsal report on disk it said so and exited 1; after the nightly update unit was started by hand it showed that job as worked, a report a minute old, seven sites and nobody needed, and exited 0.  Not seen yet: a morning after a real failure.

- **`bin/task-metric`** and `host-prepare --metrics-from ADDRESS` — how a monitoring system learns that a nightly task failed, or stopped running.

  ```
  sudo /opt/research-web-hosting/bin/host-prepare --metrics-from 192.0.2.10
  ```

  That installs the Prometheus node exporter from EPEL, lets that one address reach port 9100 through the guest firewall (now, and in the saved rules), and points the exporter at one directory of small files.  The exporter asks nobody who they are: whoever can reach the port can read everything it says about the machine.  The firewall rule is its whole protection, so on a host whose firewall the bootstrap did not set up, `host-prepare` refuses to switch it on.  The collector that lists every systemd unit is switched off, because that list is a map of the platform's own jobs and its backup schedule, and nothing here needs it.  The three nightly units each run `task-metric` as they stop, whatever the outcome, and it writes:

  ```
  rwh_task_last_run_timestamp_seconds{task="backup"} 1796482000
  rwh_task_last_success_timestamp_seconds{task="backup"} 1796482000
  ```

  The tasks are `update` (`research-web-hosting-update.service`), `check` (`research-web-hosting-enforce.service`) and `backup` (`virtualmin-offhost-backup.service`).  "Run" always moves; "success" moves only when the unit succeeded.  A run newer than the last success is a failure.  No success for a day is a task that has stopped.  The rules themselves belong to whoever runs the monitoring; the host only states what happened.

  Proven on the reference host: the exporter running, the port answering on the host and refused from an address that was not the one named, the nightly check run through its unit and its two numbers served by the exporter, and a faked failure leaving the success time alone.  The addresses fail2ban had shut out were still shut out afterwards, because the firewall is changed in place and never reloaded.  The monitoring side has since been proven too, against a Prometheus with two rules of the kind described: a failure faked with `task-metric check failure` raised an alert after the rule's five-minute wait, and `task-metric check success` cleared it.  A task that has never written a file at all is not caught by rules like these, because it has no numbers to compare; if that matters to you, add a rule that expects each task by name.

- **`bin/sites`** — the everyday jobs, by answering questions.  `host-prepare` links it to `/usr/sbin/sites`, so the person it is for types `sudo sites` and does not have to know where the tools are kept.

  ```
  sudo sites
  sudo sites --dry-run
  ```

  It lists eight jobs in plain words: see what is here, add a site, add or remove a person, rename, hold or release, remove, switch a plugin off everywhere, check every site.  Sites are picked from a numbered list, not typed.  For anything that changes something it shows the exact command and asks; the default answer is no.  `--dry-run` shows every command and runs none.

  It has no powers of its own and holds no rules: every check and refusal belongs to the tool it runs, so typing that tool's command by hand gives the same result.  A test reads every option it passes and confirms the tool it passes it to knows that option.  The [runbook](../playbook/runbook.md) is written around it.

  Proven on the reference host by typing the answers: a site added with starter pages and an owner (dry run first, which made nothing), an author added to it, the site held and released, a removal refused because the address typed the second time did not match, and the site removed with its final backup.  Not proven: with someone who has never seen the host.

- **`bin/site-hold`** — takes one site out of public view without removing anything.  This is for the day someone finds something on a site that should not be there, and the site's owners need time to put it right.

  ```
  sudo /opt/research-web-hosting/bin/site-hold DOMAIN --reason "A sentence the site's owners can read."
  sudo /opt/research-web-hosting/bin/site-hold DOMAIN --reason "..." --closed
  sudo /opt/research-web-hosting/bin/site-hold DOMAIN --release
  sudo /opt/research-web-hosting/bin/site-hold --list
  ```

  On hold, a visitor gets a holding page and a "try again later" answer, which is also what tells search engines to wait.  That goes for everything of the site's own: its pages, feeds and REST interface, what was uploaded to it, a loose file left in its web root, and the files of its themes and plugins, so what is installed there and at which version goes out of view too.  The site's own people sign in as usual and see all of it exactly as it is, pictures included; the reason is on every page of their dashboard and they cannot release the hold themselves.

  Two things do the work, and the split is deliberate.  Nginx cannot tell an owner from a visitor, and anything it could check, a visitor could forge.  So on a held site it serves nothing of the site's own by itself: every such request goes to WordPress.  The platform's rules there know who is really signed in.  A visitor gets the holding page.  For one of the site's own people, a request for a file is answered by naming an internal address, and Nginx then sends the file; that address cannot be asked for from outside, and scripts, backups and dotfiles are refused through it as they are everywhere else.  Only WordPress's own stylesheets and scripts are still served directly, because the sign-in page needs them before anyone has signed in, and they are the same on every site.  That is the one exception to "nothing of the site's own", and it has an edge: a file an intruder drops under `wp-admin/` or `wp-includes/` stays fetchable on a held site.  A hold is for content that should not be there.  For a site that has been broken into, use `--closed`.

  A hold depends on the site's own WordPress being in working order and its owners being willing.  Someone with the site's file access can undo the WordPress half.  `--closed` is for that case, and for a site that has been broken into: Nginx alone answers every request with "temporarily unavailable", the owners included, and the only thing still served is the certificate authority's check, so a site closed for a month does not come back with an expired certificate.

  One root-only file in `/etc` holds the list, with who asked and when, so it rides in the nightly backup and `host-prepare` puts it back into force on a rebuilt host.  Each held site can read its own reason and no other site's.  A held site leaves the directory, shows as `held` or `closed` in `list-sites`, cannot be renamed until it is released, and stays held through `site-enforce` and a restore.

  Proven on the reference host, through the front door.  With one lab's site on hold, a visitor got 503 for the front page, a page, the feed, the sitemap, the REST interface, an uploaded file, a loose file in the web root, a theme's stylesheet, two plugins' readme files and a file planted in the plugins folder, while the sign-in page and WordPress's own stylesheets still answered.  A forged sign-in cookie changed nothing, and the internal address answered 404 when asked for directly.  The other sites were untouched and the directory dropped the held one.  In a real browser the site's owner signed in with one click, read the reason on the dashboard, and saw the front page fully styled with nothing failing to load; the uploaded picture, the loose file and the planted file all came back to them.  What did not, even for the owner: a script in uploads, a dotfile, the settings file, a link pointing outside the site, and three attempts to climb out of the folder.  Another lab's owner was still turned away.  Closed, every path answered 503 as plain text, the sign-in page included, and the certificate check path did not.  A release was watched ten times a second: the stylesheet went from 503 straight to 200.

  An adversarial review of the first version found that a held site still served its themes' and plugins' files to anyone, which gave away what was installed and would have left an intruder's file in view; that is what moved those requests behind WordPress.  The same review tried the closed state, the off-network limit and the certificate path and did not get through.  Not proven: a hold carried across a real rebuild, and a site whose owners are working against the hold.

- **`bin/desk-refresh`** and **`mu-plugin/research-web-hosting-desk.php`** — the desk: a page where the people who look after sites see theirs, as an outline of the institution's units, each site with who runs it, when it was last edited, whether it is in view, the space it has used against its limit and what the night's check said about it, and can ask for a site to be put on hold.

  ```
  sudo /opt/research-web-hosting/bin/new-site --domain desk.sites.example.edu --user desk --title "The Desk" --plugins ""
  sudo /opt/research-web-hosting/bin/site-sso desk.sites.example.edu --grant someone@example.edu --role editor
  sudo /opt/research-web-hosting/bin/host-prepare --desk-site desk.sites.example.edu
  ```

  The desk is an ordinary WordPress site on the host, so nothing new signs anyone in: who may use it is that site's own list of accounts.  Any account there may look.  An Editor may ask for a hold.  The page appears as "Sites" in that site's dashboard and nowhere else; no other site carries the file.

  The page has no power.  It reads a list the host writes, as root, into a folder only the desk site's account can read, because the list names people.  When someone asks for a hold it writes the request down as a file and stops.  `desk-refresh` runs as root the moment a request appears (systemd watches the folder) and once an hour besides.  It deletes every request it finds, read or not, and decides each by its own rules:

  - only a hold or a release, never closing a site or anything else;
  - only for a site on this host, and never the desk itself;
  - only when the person named has an Editor or Administrator account on the desk;
  - once anyone is named on the tree of units (below), only for a site under a part of the tree that names that person, read from the host's own copy of the tree;
  - a hold needs a reason and a site not already held;
  - no more than five holds from the desk in an hour;
  - a release only of a hold the desk itself placed, and never of a closed site.

  What it decided is recorded where the page shows it, and reported through the same hook as a failed nightly job.  Until the tree names anyone that record is shown to everyone on the desk; after, each person is shown the requests about sites they are shown.  So the most that taking over the desk site buys is five reversible holds an hour, each one reported.

  Proven on the reference host, in a real browser.  An Editor on the desk opened the list, asked for a hold on a lab's site with a reason, and a visitor to that site got the holding page six seconds later; the page showed the hold and who asked.  The same person asked for its release and the site was back in three seconds.  A look-only account saw the list with no way to ask, and posting the request directly was refused.  Someone with no account on the desk was turned away at sign-in.  Then ten bad requests were planted in the folder as the desk's own account: closing a site, a requester who is nobody, a requester who may only look, a hold on the desk itself, release of a hold placed at the host, a site named `--all`, a file that was not a request, a link to the real list of holds, a folder, and a file owned by root.  All ten were refused or ignored, the folder was left empty, and the list of holds was untouched.  Not proven: the hourly limit against real requests (it is covered by tests), the hook actually telling anyone, and any of it with more than eight sites.  A hold takes about twenty seconds to show on the page at this size, most of it the directory of sites being rebuilt.

- **`bin/site-tree`** and `bin/site_tree.py` — the tree of units: where each site sits, and who looks after each part.  It is what turns the desk from one list for the web team into a page for anyone with sites under them: a college's communications person, a department's administrator, the hosting team.

  ```
  sudo /opt/research-web-hosting/bin/site-tree --node eng --name "College of Engineering"
  sudo /opt/research-web-hosting/bin/site-tree --node ece --name "Electrical and Computer Engineering" --under eng
  sudo /opt/research-web-hosting/bin/site-tree --staff pat@example.edu --on eng
  sudo /opt/research-web-hosting/bin/site-tree --staff webteam@example.edu --on top
  sudo /opt/research-web-hosting/bin/site-tree
  ```

  A node is any level that has people who look after the sites under it.  `top` is the whole host and is always there.  A site nobody has placed sits in the unit its account name starts with, which is where the directory already lists it, so a host with no tree file has a tree already: one level of units and nobody named.  `--place DOMAIN --under CODE` is for the site that belongs somewhere its account name does not say, and `new-site --under CODE` does the same as the site is made.  A rename carries the place over; removing the site removes it.

  Someone named on a node is shown, on the desk, every site under it and under every node beneath it, and nothing else: their outline starts at their own node, with the names of what is above it and no more.  Named on two nodes that are not one above the other, they get two outlines.  Being named gives nobody an account; the desk site's own accounts still decide who can sign in and who can ask (`site-sso DESK --grant`), and the address has to be the same in both places.

  **The cut is made by root, not by the page.**  Until anyone is named, the desk works as it did: one list, shown to every account on it.  The moment one person is named, `desk-refresh` stops writing that list.  It writes one file per desk account, holding only the parts of the tree that name that account's address, and removes the list for everyone, so the page is never handed more than its reader may see.  An account named nowhere gets an empty file.  The full list is kept where only root can read it.  The files sit in a folder the desk site's account can read, as the single list always did, so someone who takes over the desk site itself can still read all of them; what the cut removes is a page that is given everything and trusted to show a part.  A hold is checked the same way, against the host's own copy of the tree: three requests written straight into the folder as the desk's account, naming a real Editor and sites outside her part, were each refused.

  **What the night said, and what stays at the host.**  Each site's row carries the nightly report's lines about it: a failed update or a site that stopped answering needs someone; a disk limit nearly reached or a withdrawn plugin is to look at; what was updated is for information.  Three kinds of line are counted and never copied to where the desk can read:

  - what reads like a break-in, or would tell a reader how to cause one: a file that does not match what WordPress shipped, a published hole, something left where it can run.  People named on `top` are told how many and to run `last-night` at the host; everyone else sees "The hosting team is looking at something on this site."  The first version put the full text in the files of people on `top`; a review pointed out that a broken-into desk site could then read a list of what was open on every other site;
  - words a site wrote in its own error log.  A site that has been broken into chooses those words, and on this page they would be read as the host speaking.  The desk says how many times PHP stopped, and no more;
  - why an update failed, which is whatever the site's own code printed.

  The nightly job marks which lines are which; a report written before it did has every concern kept back until the next night.

  **How each site's backup stands.**  The nightly backup leaves a record (`backup-sites`, above), and each row on the desk says which of three things it shows: backed up, with the day and how many nights are kept; late, once the last good backup is more than a day and six hours old, or the latest run did not finish or check it; not backed up, after three nights without one or if there has never been one.  Nobody on the desk can mend a backup, so the last two say "The hosting team has been told", which is true because a site that fails fails the night's job.  A record that has not been renewed for a day and a half makes every site late: a run that never starts writes nothing, so the file goes stale and does not go wrong.  People named on `top` are told when the host's own settings are late.  The foot of the page gives the day a rebuild from backups was last rehearsed, which is a person's word written down at the host.  A host with no record says nothing about backups on any row.  The three nights is a starting value, set at the head of `desk-refresh`.

  **The dials: what each line on the desk is about, and an institution's own.**  Every line on a site's row belongs to a dial, named at the start of the line, and the head of the page counts, dial by dial, how many of the reader's sites need someone and how many want a look.  Four dials are the host's own and are always there: Security, Backups, Updates, and The site itself.  Everything else is the institution's.  It names its dials in `/etc/research-web-hosting-dials.json` ([`dials.example.json`](dials.example.json)), in the order it wants them, and says in its own words what each state means.  Two kinds can be added:

  - **Content freshness**, which the host works out from the day each site was last edited.  It is off until the settings say how many days are too many (`look_after_days`, `needs_after_days`), because that number is the institution's to choose.
  - **A dial something else fills**: accessibility, broken links, spelling, whatever the institution already has a tool for.  Whatever runs that tool leaves one file a night in `/var/lib/research-web-hosting/dials/`, named for the dial, root's alone:

    ```
    {"written": "2026-12-07T03:10:00Z",
     "sites": {"lab.unit.example.edu": {"level": "look", "count": 12, "link": "https://checker.example.edu/sites/41"}}}
    ```

    `level` is `fine`, `look` or `needs`; `count` is a number; `link` is optional.  **A reading carries no words.**  Every word on the desk comes from the settings, with `%d` replaced by the count, so nothing a checker copied off a page can reach the desk.  A link is shown only if it begins as the settings say that dial's links begin (`link_prefix`), and only over https.  A file that root does not own, or that anyone else could write, is not read.

  A reading older than the dial allows (`stale_after_hours`, two days unless said) says nothing about any site: not a stale alarm and not a stale all-clear.  The people named on `top` are told instead, as they are told when a dial has never had a reading, when a reading names sites this host does not have (counted, not named), and when something in the settings was left out.  Settings can rename the host's own dials and move them; they cannot remove one or change what it says.  A site's lines are cut per person with the rest of its row, and when a site has more to say than there is room for, what needs someone is kept and the least pressing is left off.

  The platform ships no checker and names none.  A host with no settings file shows its own four dials and reads nothing.  Not built: a dial per person (who has an account where), a reading that carries a date of its own for each site, and any way to fill a dial from the desk.

  **Nothing on the desk site sets an address.**  What a person is shown follows the address on their desk account, and WordPress lets any signed-in account change its own address through its REST API, at once and with no confirming mail.  On the first version a look-only account could take the address of someone the tree named who had no desk account yet, and be shown that person's sites.  The desk's own rules file now holds every save of an account to the address it already had and refuses new accounts, by any route but the command line, which is how `site-sso` makes and changes them.  `desk-refresh` also remembers each account's address and tells people on `top`, for two weeks, about any that moved.

  **A tree that cannot be read stops the desk; it does not open it.**  A file that is missing is a host with no tree.  A file that is there and cannot be read whole (one comma lost, a list of staff typed as a word) is a tree nobody can vouch for: `desk-refresh` refuses whatever was asked, leaves every list as last written, and fails, which reports it.  The first version read such a file as an empty tree and showed everyone everything.

  People named on `top` are also told, at the head of their page, when someone named on the tree has no desk account, and when the desk site has an Administrator other than the hosting team's own, who could make anyone an Editor there.  Give people Editor or Subscriber.

  The tree is `/etc/research-web-hosting-tree.json`, root-only because it names people.  Every change is written with the time and who ran the command to `/var/log/research-web-hosting/tree.log`, also root-only.  A tree file that cannot be read whole is never saved over: the command says what it could not read and stops.

  Proven on the reference host.  With three colleges made over four departments and nobody named, an Editor on the desk saw, in a real browser, all eight sites as one outline.  With three desk accounts named, the list for everyone was gone and three files had replaced it.  The same Editor, named on one college, then saw its two departments and their sites and nothing of the other colleges, the guide or the desk; a hold on a site of hers reached visitors in eight seconds and its release put the site back.  A look-only account named on one department saw that department, "Part of" its college, and no way to ask.  A throwaway site made with `new-site --under` appeared in the Editor's outline.  Brought to within 50 MB of its disk limit and the nightly program run by hand, its row said so on her page; the line was in the file cut for the hosting team's account and the site was absent from the third person's.  Renamed, it kept its place; removed, its place went with it.  With everyone taken off the tree again the per-person files went and the one list came back.

  The backup line was read from a real record on a rebuilt twin of the host, three sites whose last run had been cut short: each read "last backed up" with the day and that the latest run did not finish.  The same record read as if two days later made each late, and five days later not backed up.  On the reference host, which keeps no record yet, no row said anything about backups.  Not seen: the line on the page in a browser, or a record written by the nightly job on its own.

  After the review, on the same host: a look-only account asked the REST API to change its own address and got it, before the fix; after it, the same request left the address as it was.  An address moved from the command line was told to the account on `top` at the next run.  The tree file with one comma removed, and then with a list of staff typed as a word, each made `desk-refresh` fail with every list untouched and no list for everyone written, and made `site-tree` refuse a change.

  Not built: a site's own owners seeing this page for their sites, and the click from here into a site's dashboard.  Both need one identity across sites, which is the campus sign-in.  The public directory still groups by account name alone and does not read the tree.  The page is an outline in plain HTML; nothing draws the tree as a picture.

- **`bin/list-sites`** — shows what is on the host and changes nothing.  One line per site: address, account, whether it is on campus sign-in, whether it has been opened to search engines, space used, and a head count by role.  It also shows the day something published was last edited, and `--stale` puts the longest-untouched site first, which is the list of whom to write to.  A page or a post counts, and so does an entry of a kind a catalog plugin keeps for itself: the people plugin's roster is the case, named in its catalog entry as `content_types`, so a group that adds each new member on the day they arrive is not written to as if it had left its site alone.  Nothing else counts, so a visitor's kept contact message never makes a site look tended.  A plugin that keeps its content in tables of its own, as the publications plugin does, is not seen.  Give it an address, old or current, for one site in full with everybody on it.  `--people` turns it round: each person, and the sites they can edit and as what.  `--json` is for another program.  Nothing is kept in a list of its own: sites come from Virtualmin and people from each site's WordPress.  The hosting team's own account is left out of `--people`, and a site that has lost it is named.

  Proven on the reference host: seven sites listed, one of them not WordPress; a site asked for by its old address was answered with the site it leads to; five people listed against the sites they hold.

- **`bin/build-directory`** — builds the directory of sites: one static page listing every research group's site by unit, and a page per unit.  Nothing is typed into it.  The list comes from Virtualmin, and each site's name, one-line description and address come from that site's own WordPress settings, so a group that renames itself is renamed in the directory the next time it runs.  A site appears once its owners open it to search engines, which is what launching means here; `--include-unlisted` shows the rest, marked as in preparation, and is for a staging host.  A site's unit is the first part of its account name (`chem_alpha` is in `chem`), and [`directory.example.json`](directory.example.json) shows how to give units their proper names.  The output is plain HTML with no scripts and no login.

  ```bash
  sudo /opt/research-web-hosting/bin/build-directory \
       --output /home/directory/public_html --settings /etc/research-web-hosting-directory.json --owner directory
  ```

  The directory needs somewhere to live: a virtual server at the service's own name with no database and PHP switched off (`virtualmin modify-web --mode none`).  That is one `virtualmin create-domain` typed by hand today.  Tell the host which site it is with `host-prepare --directory-site DOMAIN`, and from then on `bin/refresh-directory` rebuilds it every hour and whenever a site is created, renamed or removed.  The hourly run is there because a site joins the directory when its owners open it to the public, and that happens inside WordPress where the platform cannot see it.

- **`bin/vulnerability-feed`** — checks what is installed against a feed of published vulnerabilities, so the nightly report can say which sites still carry a known hole after updates have run.  That is the list a person has to act on: either no fix is out yet, or an update did not go in.

  ```
  selwick.chem.example.edu
    look at   KNOWN HOLE in plugin some-forms 2.3.0: Some Forms <= 2.4.1 - Stored XSS (CVE-2026-0000, CVSS 8.8 high).  fixed in 2.4.2, which this site does not have
  ...
  Known vulnerabilities: checked against tonight's Wordfence Intelligence feed.
    plugin some-forms has a known hole on 14 site(s)
  ```

  Where no fixed version exists, the sentence ends with the `fleet-block` command that would switch the thing off everywhere.  The tool itself only reads; what to do is a person's decision.

  The feed is Wordfence Intelligence's vulnerability data feed, version 3.  It is free and needs an account and key of your own, kept in `/etc/research-web-hosting-vulnerability-feed.conf`, root-only.  **Read Wordfence's terms before you use it; they are yours to accept, not this project's**, and this project's authors were not able to read the current text when this was written.  The feed's copyright notices are kept with every match in the report's data.  Without the key nothing is checked, and the report says so every night in as many words.  The feed is fetched at most once a day and a slim copy kept, so a night when the download fails is still checked against yesterday's, and says how old it was; a copy more than a week old is not trusted.

  Versions are compared the way PHP's `version_compare` does, because that is what the feed's ranges are written for.  The tests hold 23 pairs with the answers PHP 8.3 itself gave.

  Proven on the reference host with a made-up feed naming two plugins the sites really have: every site carrying them was flagged, the unfixed one was offered the off-switch, the job exited asking for a person, and the summary counted sites.  **Not proven: the real feed.**  The record format was taken from Wordfence's own open-source command-line tool, not from a download, because nobody here holds a key yet.

- **`bin/notify-failure`** and **`notify.example`** — how a failed nightly job reaches a person.  The platform does not decide how your team hears bad news.  When the nightly update, the nightly check or the nightly backup ends in failure, systemd runs `notify-failure`, which hands a one-line subject and the details to one program you own: `/etc/research-web-hosting-notify`.  `notify.example` has three ready-made versions: mail, a chat webhook, and a plain-text push service.

  For the update job the details are its own report, which is written to be read.  For the others they are what the failed run printed, without the log noise.  If the program does not exist, nobody is told, the unit still shows as failed, and `host-prepare` says so every time it runs.  A broken way of sending bad news never becomes a second failure.

  Proven on the reference host with a hook that wrote to a file: an update run that needed a person and a check that could not repair a site each delivered a subject and a readable body.  Not proven: any real way of sending.

- **`bin/site-sso`** — connects a site to the campus sign-in, and says who may use it.  The host needs one root-only file, `/etc/research-web-hosting-identity.conf`, naming the sign-in service and the credential this tool registers sites with.

  ```bash
  sudo /opt/research-web-hosting/bin/site-sso lab.unit.example.edu
  sudo /opt/research-web-hosting/bin/site-sso lab.unit.example.edu --grant pi@example.edu --role editor --name "Full Name"
  sudo /opt/research-web-hosting/bin/site-sso lab.unit.example.edu --revoke former.student@example.edu
  ```

  Connecting registers the site with the sign-in service as its own client with its own secret, installs the sign-in plugin at the version the catalog requires, and writes the settings into the site's `wp-config.php` as constants, where no dashboard can change them.  From then on the platform's rules switch passwords off on that site: no password form, no reset by email.  On a host that has the file, `new-site` connects every new site before it finishes, so a site never has a day with passwords on.

  **Who may sign in is decided by the site, not by the sign-in service.**  The service only proves who someone is.  A person gets in if the site has an account carrying their campus email address, and gets that account's role.  Signing in never creates an account.  `--grant` makes one, with a password nobody holds.  The first sign-in ties the account to that person's campus identity, and only if the sign-in service vouches the address is verified; after that, a different identity arriving with the same address is refused, because addresses get reissued.  `--relink` forgets the tie when the change is legitimate.  `--revoke` removes the role and ends the sessions, and leaves what the person wrote under their name.

  This is deliberately the simplest rule that is safe: no group lookup, nothing to be out of date, and the list of who can edit a site is the list WordPress already shows its owner.  What it does not do is remove someone when they leave the university's groups; that still takes a `--revoke`.

  The secret never appears on a command line, where every account on the host could read it while the command runs.  It is handed to WP-CLI in the environment.

  `site-enforce` watches for the one way this goes wrong on its own: a connected site whose sign-in plugin has been switched off has no way in at all, because passwords stay off.  The nightly check switches it back on, and fails loudly if it cannot.

  Proven on the reference host against the [development identity stack](../dev/identity/README.md): the site's owner signed in with one click; a member of the cast with no account was turned away, as was the owner of another lab; a correct password was refused on the connected site and accepted on an unconnected one beside it; password reset was refused; an account whose recorded identity was swapped for a stranger's was refused until `--relink`; a revoked account signed in to a dashboard that refused it everything.  A throwaway site was then taken through its whole life on a host set up for sign-in: created already connected, with its owner able to sign in and a stranger turned away; renamed, after which the sign-in service knew the new address and had forgotten the old one and the owner still got in; repaired by the nightly check after its sign-in plugin was switched off; and removed, after which the sign-in service no longer knew it.

  Renaming needed a fix to get there.  The sign-in service knows a site by its address and will only send people back to that address, so a renamed site that is not registered again has no way in.  `rename-site` now does that as part of the rename.

  Then proven again with the sign-in service deployed on another machine behind a reverse proxy with https names, and in a real browser with [`dev/identity/prove-browser.py`](../dev/identity/prove-browser.py): five sites connected, each of four owners let in to their own with one click, and turned away from the others along with a member of the cast who has no account anywhere.

  **What a turned-away person sees** came out of that browser run.  The sign-in plugin printed an error code and whatever text was in the address; WordPress added "Invalid username, email address or incorrect password" and a link to reset one.  The platform plugin now says one plain sentence instead: the campus sign-in worked, this site has no account for you, ask its owners.  The words come from the plugin and never from the address, so nobody can make a link that puts their own sentence on a site's sign-in page.  A password posted to a connected site is answered with "This site does not use passwords."

  Not proven: a real campus sign-in in place of the stand-in.

  **On a site still on passwords,** `--grant` and `--revoke` work the same way, and a new person is given a link instead of a password: the one-time link WordPress would have emailed, printed for whoever is running the command to pass on.  The person chooses their own password and nobody on the hosting team ever sees it.  `--password-link EMAIL` makes another.  This is what a host with no campus sign-in and no outgoing mail needs; before it, a new account there had a random password nobody knew.

  The hosting team's own account is off limits to all of this.  The tool will not revoke it, change its role or hand out a link for it.

  Proven on the reference host: a throwaway person was added to a lab's site and their link opened the choose-a-password form, a made-up key did not, and the three refusals refused.  A second throwaway person then chose a password through their link, the password was the one stored, and the same link opened a second time said it was no longer valid.

- **`bin/build-cast-sheet`** — for a rehearsal host only: one page listing the test cast, the sites each of them can sign in to and as what, and a link to do it.  It is how a tester, a volunteer or an automated walkthrough gets in as somebody without asking anyone.

  ```bash
  sudo /opt/research-web-hosting/bin/host-prepare --staging
  sudo /opt/research-web-hosting/bin/build-cast-sheet \
       --cast /etc/research-web-hosting-cast.json --output /home/directory/public_html/cast --owner directory
  ```

  It refuses to run on a host that has not been marked with `host-prepare --staging`, because on a real host it would be a published list of who can edit what.  The cast file gives only names; which sites hold an account for each person is read from the sites themselves, so the page cannot promise an account that is not there.  It holds no passwords.  A site not yet on campus sign-in is shown as not ready, and a member of the cast with no account anywhere is shown as the person every site should turn away.  The page asks search engines to stay out and says at the top that everyone on it is fictional.

  Proven on the reference host: refused before the host was marked and wrote nothing; built afterwards; survives the directory being rebuilt beside it.  On a host with a directory site, `refresh-directory` rebuilds it along with the directory.

- **The terms, at sign-in** — part of the rules every site carries, switched on by one file on the host, `/etc/research-web-hosting-terms.json` (see `terms.example.json`).  It names the terms of use, the privacy notice, a version, and optionally a short introduction to watch.  While it exists, a person who signs in is shown both links and one button before the dashboard opens: the first time, whenever the version changes, and once a year.  Until they accept, the dashboard and the editor's own channel to the site both refuse them; the public pages do not.  What is kept is the version and the time, beside the account, in the site's own database; `list-sites DOMAIN` shows it.  The host's signal says an acceptance happened and to which version, with no name; the root-only audit line has the account.  Without the file nobody is asked anything, and `host-prepare` says so.  The hosting team's own account is never asked.

  Proven on the reference host with a throwaway Editor on one lab's site: not asked while there was no file; asked once there was, on the dashboard and on a page inside it; refused by the editor's channel with a plain reason; refused when the acceptance was sent as a link, or without the page's token; let in after pressing the button, with the record, the signal and the audit line each as described; asked again on a new version and again when the record was made a year old.  A file naming only one of the two documents switched it off.  Everything was then removed.  Not proven: a person doing it in a real browser, and a real year passing.

- **A person's campus sign-in name** — `site-sso DOMAIN --grant EMAIL --eppn NAME@CAMPUS` records the name a person signs in with beside their account, for the many campuses where that is not their email address.  `sites` asks for it when adding a person.  Accounts are still matched on the email address at sign-in; the name is recorded from the first real account so that no account ever has to be matched to its owner by hand later, and two accounts on one site cannot carry the same one.  `list-sites DOMAIN` shows it where it differs from the email.

- **`mu-plugin/research-web-hosting.php`** — the rules every site carries and no dashboard can switch off: no application passwords, no XML-RPC, no comments, and no listing of account names to strangers.  It also draws two optional things that are set once on the host and appear on every site.  **The common bar** is one quiet line across the top saying whose building this is, read from `/etc/research-web-hosting-bar.json` ([example](bar.example.json)); the directory carries the same bar.  It is drawn by the server, not by a script, and sits in the ordinary flow of the page, so it needs no reverse proxy to inject it and cannot collide with a theme's header.  **Page-view counting** reads `/etc/research-web-hosting-analytics.json` ([example](analytics.example.json)) and adds a self-hosted counter's tag to the sites that file lists, skipping anyone signed in.  With neither file present, neither appears.  It is installed owned by root, so a site's own PHP cannot rewrite the rules it runs under.  A site owner could still move the directory aside, which is why the nightly chores will check for it.

  It also takes three untrue things out of what a site's owner sees, each found by signing in as one in a real browser.  The Comments screen and its counter, on sites where comments are off.  The "WordPress Events and News" box, which is news about WordPress and sends the person's network address to wordpress.org to find events near them.  And, on a host that cannot send mail, the offer to reset a password by email: the link under the sign-in form says to ask the hosting team, and the reset form is not offered.  The link the hosting team makes for a person to choose a password still works; that was checked in the same browser.  Removing a screen from the menu is tidiness, not a lock: the empty Comments screen still answers at its address.

  And it makes the contact form work on a host that cannot send mail.  The catalog's form sends email and keeps nothing; its companion plugin keeps every message in the site's database.  The rules do seven things about that.  Where the host cannot send mail and the message will be kept, the form does not try to send, so the visitor is thanked instead of shown an error; a site with nothing to keep the message is left to fail honestly.  Editors, which is what a site's owners are, may read, bin and mark as spam the kept messages.  The plugin would also build an address book from everyone who wrote in and every account on the site, which binning a message does not empty; the rules stop it being kept at all.  The plugin would also record, beside each message, the writer's network address and the name of their browser, and show both to the site's owners; the rules take both out before the message is kept, and a message sent from a known address was then searched for in the site's database and not found.  The menu entry reads "Messages".  And the dashboard has a box saying how many messages have arrived since that person last looked, because nothing emails them.  And messages are counted where every way of sending one arrives.  The web server slows the form's usual address, and cannot see two others the form answers: a request whose route is in its body, and a plain post to any page that names the form.  So the rules count inside the form's own handling: five from one address in ten minutes, sixty for the whole site in an hour, and past either the message is refused and not kept.  Each count is one statement that adds one and answers the new total, so messages that arrive together are each counted: eighteen sent at once from one address left five.  An IPv6 address is counted by its network, the first half of it, because the other half is the sender's to change at will; someone with many networks still has many.  An address past its own limit adds nothing to the site's count.  The count for an address is filed in the site's database under a name made from the address with the site's own secret, which is kept in its settings file and not in the database; someone holding both can still work an address back from it, until WordPress's daily clean-up removes the row.  The windows are fixed, so around the turn of an hour up to twice that can pass.  A site whose form has closed for the hour reports it to the host once (`form_closed`, in the signal log), with nothing a visitor wrote in the line; the one request that crossed the ceiling is the one that says so.  All of it was proven on throwaway sites, including that markup typed into a subject line reaches the dashboard as text, and that a hundred and thirty-five messages sent in bursts, from one address, one IPv6 network and ninety more addresses, left exactly sixty kept and one line on the host.

- **`starter/`** — the pages a new site arrives with: a homepage, research, people, publications, equipment, the principal investigator, join us, and contact.  Each is a short set of bracketed prompts drawn from the [guide's](../guide/index.md) own advice for that page.  They are scaffolding, not prose; the words want a writer's pass.  `order.txt` sets the menu order.

## Installing on a host

Copy this directory to `/opt/research-web-hosting`, owned by root, and run `bin/host-prepare`.  Build the starter pages once with `bin/md2blocks.py starter /some/build/dir`, and hand that directory to `new-site`.

## What has been proven, and where

On one Proxmox guest, December 2026: five sites created (one by hand, four by `new-site`) and the directory that lists them, all answering through a reverse proxy with public certificates.  Then, as one site's Unix account, reaching for another's: its configuration file, its home, its uploads, its temporary files, a write into its web root, and a query against its database with the first site's own credentials.  Every one was refused.

The same was then tried from inside one site's PHP, which is where a compromised plugin would actually be standing: reading another site's files, listing its home, and pulling its PHP out of the shared code cache.  All refused.  **One thing was not refused:** a link planted in the first site's web root, pointing at a file in the second, fetched through the web server.  It returned the other site's file.  That is now closed for the whole host and the test repeats as refused.  It is recorded here because the shell-level test above had passed, and would have gone on passing.

What a compromised site can still do, by design of sharing one machine: run commands as its own account, see that other accounts and processes exist, read the web server's configuration and so learn every site's name, and make outbound connections.  Getting from there to another site's data, or to root, needs a flaw in the kernel or in a privileged program.  Patching is what stands in the way, and it is the same exposure any shared host has.  A host with tenants who must not share that risk is the trigger named in the service offering for using a different platform.

A site was also backed up with Virtualmin, deleted, and restored: its pages, a post written just before the backup, its permalinks and its Nginx rules all came back, and `site-enforce` put right what the restore undid.

The pages the tools generate were then opened in the block editor in a real browser, with [`dev/editor/check-blocks.py`](../dev/editor/check-blocks.py): the guide's 21 pages, a lab's 8 starter pages, and the build log's 7 entries and about page.  417 blocks, and the editor accepted every one.

The backup job has since copied every site to an account on another machine, and a whole host has been rebuilt from that copy on an empty VM: 13 minutes from nothing to every site answering, with an owner signing in on the rebuilt host in a real browser.  The steps and the clock are in the [Proxmox template notes](../templates/proxmox/README.md#rebuilding-a-host-from-its-backups).  Not yet proven: an update that actually breaks a site, and anything under load.

## Tests

```bash
python3 -m unittest discover -s platform/tests
```

One of the tests builds the guide in this repository, so a page that breaks the build is caught before it is published.

## Not here yet

- Images.  The converter records where each one goes; the importer does not upload them yet.
- Roles from campus groups.  Who may edit a site is the site's own account list, kept with `site-sso --grant` and `--revoke`.  Nothing yet reads a campus group and adds or removes people to match.
