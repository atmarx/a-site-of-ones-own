# Running the Host: What Is Enforced, and Who Gets Told

At ten past four every morning, a job on the host walks every site and puts back whatever has moved.  Half an hour later another one applies the day's updates, one site at a time, and stops the moment a site that was answering no longer is.  Nobody in a research group knows either job exists.  That is the design, and this page is what it costs.

## The rules live outside WordPress

A faculty member who logs in sees WordPress, and only WordPress.  There is no management plugin on their site, no extra menu, no dashboard widget from the hosting team.  The common way to run many WordPress sites is to install an agent plugin on each one and drive them from a central console.  That works, and it puts a second way in on every site: the agent has to be able to do anything an administrator can, so a flaw in it is a flaw in all of them at once.

So the platform's rules are applied from the host instead, by tools that run as root beside the control panel and never through a site's own login.  The price is that nothing inside WordPress notices when a rule is undone.  A restore from backup, a helpful colleague with shell access, a control-panel default reasserting itself: any of them can quietly put a site back the way it shipped.  Something outside has to notice.  Most of this page is about what does.

## What every site carries

**Its own everything.**  Each site has its own system account, its own PHP workers running as that account, its own database and database user.  One site's code cannot read another's files or reach another's database.  This was tested from where an attacker would stand, inside one site's PHP, and the [platform notes](../platform/README.md) say exactly what was tried and the one thing that had to be fixed.

**One file it cannot switch off.**  A small plugin, owned by root and loaded before everything else, carries the rules that should not be a site owner's problem: no application passwords, no XML-RPC, no comments, no listing of account names to strangers, and on a site with campus sign-in, no passwords at all.  It cannot be deactivated from the dashboard, and the site's own account cannot rewrite it.

**No way to install code.**  Nobody adds a plugin or a theme from the dashboard, and nobody edits one.  What a site may run comes from the [catalog](catalog.md), installed by the hosting team.  This has a consequence that is easy to miss: forbidding code changes also switches off WordPress's own background updater.  **From that moment the host is the only thing patching these sites.**  If the nightly job stops, the fleet stops being patched, and no site will say so.

**The web server's rules.**  One shared set, attached to every site: no PHP in the uploads folder, no fetching of configuration files or stray database dumps, a limit on sign-in attempts counted across the whole host, and a refusal to serve anything for a name the host does not know.

## The night shift

Three jobs from the platform, each on a timer.

**The check** compares every site with how the platform wants it and repairs what it can: PHP workers set to start on demand, the web server rules attached, the configuration file readable by its owner alone, the rules plugin current and still root's, code changes still forbidden, and on a site with campus sign-in, the sign-in plugin still running, since otherwise nobody can get in.  Run by hand with `--check` it reports and changes nothing.  Run it after every restore.

**The update** goes one site at a time, a canary first.  It asks for the front page, applies minor WordPress releases and every plugin and theme update, and asks again.  A site that answered before and does not answer now stops the run: whatever broke it would break the rest.  Make the canary a site the hosting team owns.  Major WordPress versions wait for a person.

It then takes stock of every site, updated or not, and writes a report meant to be read:

- anything installed that is not in the catalog, or installed and not in use
- plugins the WordPress.org directory has closed, themes it has delisted, and anything a year without a release
- who is an Administrator, on every site
- fatal PHP errors in the last day, because the front page answering is not the same as the site working
- a scheduled job or a login key in a site's account, which nothing here puts there and an intruder would
- installed code with a published vulnerability, if you have given the host a feed to check against

**The directory** of sites is rebuilt every hour, since a site joins it when it is launched, and an Administrator can also change that setting from inside WordPress, where the platform cannot see.

**The host's own software** is a separate matter from WordPress's, and something has to patch it: the operating system, the web server, PHP, the database, the hosting panel.  If your cloud provider or configuration manager already does, leave this to them.  If nothing does, the platform will, when you turn it on:

- Every night, security updates are applied and nothing else.  A published hole in PHP or OpenSSL is closed by morning.  Nothing restarts.
- Once a week, in a window you choose (Sunday before dawn unless you say otherwise), the host restarts if anything updated since its last start needs that to take effect, a new kernel above all.  If nothing does, it stays up.
- In the same window, software from any source that does not say which of its updates are security fixes is updated in full.  The hosting panel's own repository is the usual one.  A rule of "security only" would otherwise skip it for ever without telling anyone.
- Updates that are not security fixes are counted, logged and left for a person.
- A few minutes after every start, the host checks that everything it should be running is running and that the canary site answers, and raises its hand if not.

Tell site owners the window exists.  And keep the right to patch outside it: a serious fix does not wait for Sunday, and nothing here stops a person applying one by hand at noon.

A fourth job, the nightly backup to somewhere that is not this machine, belongs to the [host template](../templates/proxmox/README.md) and raises its hand the same way when it fails.

## Who gets told

By default, nobody.  That is worth saying plainly, because it is the state a new host is in.

When a nightly job fails, or the update job finds something a person should look at, the host hands a subject line and a readable body to one program you provide.  What that program does is your team's business: mail, a chat webhook, a ticket.  Until it exists the failure is in the journal and nowhere else, and the tool that prepares the host says so every time it runs.  Set it up before the first real site, and test it by breaking something on purpose.

There is a second way, and if your campus runs a monitoring system it is the better one.  Give the host that system's address and each nightly job records two numbers where the monitoring can read them: when it last ran, and when it last worked.  From those a rule can tell a job that failed from a job that has silently stopped running, which no message sent on failure can ever do, because a job that never starts never fails.  The host holds no address to send anything to and no secret.  It states what happened in a neutral form, and where that goes — a pager, a ticket queue, a security team's workspace — is decided on your side of the line, by whoever owns that pipe.

## What the host notices about a site

The platform watches the house, not the people in it.  When a role changes on a site, an account is deleted, a plugin or theme is switched, or code is installed, the host records one line saying what happened and on which site.  It records nothing about what anyone wrote, edited or read.

That line carries no names.  A second copy, with the accounts involved, stays on the host where only root can read it and is deleted after thirty days; it exists for the day an incident has to be investigated, and is not for browsing.  If your security team wants the first kind of line, point your log shipper at it.  The platform sends it nowhere by itself, and what your security team may see is their decision and yours, not this repository's.

One of these deserves a rule of its own on day one.  Site owners cannot change roles, so the hosting team's tools are the only ordinary source of a role change, and those are marked as coming from the host.  A role change that came through a dashboard is either the hosting team doing something unusual or someone who should not be there.

All of that is the site telling the host, and a site that has been broken into can stop telling.  So once a night the host also looks for itself, at the files and nothing else: a script among the uploads, one of WordPress's own files or a plugin's changed or added to, a settings file that is not as it was yesterday.  It asks the site nothing.  What it finds goes in the nightly report until someone puts it right, and out once as the same kind of nameless line, marked as something the host saw.  It still does not read a page.

The host's own acts are said the same way.  When an address is shut out for failing to sign in too often, one line says that it happened and after how many tries.  The address is in the copy only root can read.

[What each line means, and what to do about it](signals.md) is written for the people who will be watching them.

## The levers

Each lever below is one command.  For the person who does not have the commands by heart there is a single one, `sudo sites`, that asks plain questions, shows the command it is about to run, and asks first; the [runbook](runbook.md) is written around it.

**Switching one thing off everywhere.**  The day a vulnerability is announced with no fix, one command stops a named plugin or theme from loading on every site and makes the web server refuse requests for its files.  Nothing is deleted, each site's own settings are untouched, and lifting the block puts everything back.  Site owners see why on their dashboard.

**Sites that are not WordPress.**  Some groups already build their pages elsewhere, with a documentation generator or by hand, and want only a place to put them.  One option on the same command makes a site that is a folder of files: its own address, certificate, account and backup, and no WordPress, PHP or database.  Every such site is one fewer thing to patch.  How a group's build gets its files onto the host is deliberately left to you; see the [platform notes](../platform/README.md).

**Taking one site out of view.**  When something is on a site that should not be, one command puts that site on hold.  Visitors get a holding page.  The site's own people can still sign in, are told why, and put it right; they cannot lift the hold themselves.  Nothing is deleted, and one command releases it.  For a site that has been broken into, or whose owners will not act, the same command closes it to everyone.  Decide in advance who may ask for a hold and who is told when one is placed: it is a small command with a large effect on somebody's standing.

**A page for the people who watch the sites.**  Communications or web staff are usually the first to hear that something is wrong on a site, and should not need a shell to act on it.  Name one WordPress site on the host as the desk and its dashboard gains a page listing sites, who runs each and when it was last edited, longest-neglected first, with the space each has used and what the night's check said about it.  Tell the host how your units nest and who looks after each, and every person on the desk sees the sites under their own part of that tree and no others: a college's communications lead sees the college, the hosting team sees everything.  Anyone with an account on that site may look; an Editor may ask for a hold.  The page only asks.  A job on the host decides, by rules the page cannot change, and reports what it did.  Decide who gets an account there as carefully as you would decide who gets a key.

**Seeing what is there.**  One command lists every site with its address, who can edit it and how they sign in.  Turned round, it lists every person and the sites they hold.  It reads Virtualmin and each site directly, so there is no spreadsheet to fall out of date.

**A site's whole life.**  Creating, renaming and removing a site are one command each.  Renaming keeps the old address as a redirect.  Removing makes a final backup first, checks it exists, and prints the two commands that bring the site back.

**Where the dashboard can be reached from.**  Given a list of networks, the host refuses the sign-in page and the dashboard of every site to anyone arriving from elsewhere, and says why in a sentence.  Readers notice nothing.  Editors need the campus network or its VPN, which is the cost: weigh it against who your editors are.  What it buys is narrower than it feels and still worth having.  Password guessing is already impossible on a site with campus sign-in.  What this closes is the larger class of flaw: code on the administrative side of WordPress or a plugin that can be reached without signing in.  From outside your networks it is no longer there to reach.  One file under the dashboard's address stays open, because WordPress itself routes signed-out visitors' requests through it; and the interface the editor uses to save pages is a different address that this does not cover.

**Who may sign in.**  On a host with campus sign-in, a site is connected to it as it is created, and people are added to and removed from a site by email address.  On a host without campus sign-in the same command adds a person and prints a one-time link for them to choose their own password, so nobody on the hosting team ever handles one.

## What sharing one machine means

Many sites on one host is a deliberate trade, and the service offering explains [why eligibility is the control](service-offering.md).  What holds, tested: one site cannot read another's files, configuration or database, cannot pull another's code out of PHP's shared cache, and cannot get the web server to fetch another's files for it.  What does not: a compromised site can still run whatever PHP it likes as its own account, see that other accounts exist, learn every site's name, and make outbound connections.  Getting from there to another site needs a second flaw, in the kernel or in something running as root.  That is what patching the host is for.

Several of the control panel's defaults were changed to get here, and a restore puts some of them back, which is the other reason the nightly check exists:

- its firewall profile, which opens mail, DNS, FTP, SSH and the panel to every address, is replaced by one that admits the web from anywhere and administration from named networks
- PHP workers start on demand, a few per site, not a standing pool each
- webmail redirects and CGI are off
- each site's configuration file is readable by its owner only, not its group
- the web server will not follow a link that leads outside a site's own files
- only root may keep scheduled jobs; a site's account is refused
- a site's PHP cannot start a program on the host: the functions that do are switched off in each site's pool, where the site cannot switch them back.  WordPress and everything in the catalog were searched and none needs them.  If you add a plugin that does, it will fail with "call to undefined function", and the answer is a different plugin.  This takes away the easy road from a web page to a program, not every road: code already running inside PHP has other, harder ways, which is why the list above is a list
- a site's PHP keeps no running note of an upload in a visitor's session file.  PHP can, under a name the visitor chooses, which lets a stranger put words of their own into a file on the host without the site's code running at all.  It is switched off in each site's pool like the functions above, and the nightly look at each site's files reports PHP code in a session file if any ever appears

**The platform does not ship a web application firewall.**  What it has is a rate limit, a host-wide ban for repeated failed sign-ins, and the rules above.  If your security office wants more, it belongs [in front of the host](certificates-and-front-doors.md), and it should run in detection-only mode first: generic rule sets are known for rejecting ordinary editor saves.

## What this has and has not been through

Proven on one host, in December 2026: every tool named here, run for real, including planting each problem the nightly jobs are meant to catch.  The [platform notes](../platform/README.md) give the evidence piece by piece.

The whole host has been rebuilt once on an empty machine from its off-host backup: 13 minutes from nothing to every site answering, sign-in included, for seven small sites.  The [steps and the clock](../templates/proxmox/README.md#rebuilding-a-host-from-its-backups) are written down.  That figure is the floor, not a promise: fetching and restoring grow with the size of the host, and the slowest step was a person approving a new backup key.

Not proven: an update that genuinely breaks a site, the vulnerability check against its real feed, any real way of sending an alert, the nightly backup running from its timer with nobody watching, and anything at size.  The reference host has seven sites.  A campus will have many more, and the first to run this at that size will learn things this page does not know.

## What you are accepting

A set of tools your team has to keep running, in place of a product someone else keeps running.  If the person who understands them leaves, the sites keep serving and stop being patched, which is the worst way for it to fail because it looks like success.  Write down who watches the nightly report.  Give that job to a role, not a person.

In exchange: nothing on any site that a research group did not put there, nothing between your sites and a vendor's console, and a host that, at ten past four tomorrow, will go round again and put things back.
