# The Catalog: Themes, Plugins, and Who Can Do What

A research group on this service does not choose from sixty thousand plugins.  It gets a short list that someone has read, and a team that keeps that list patched.  This page is the list, the bar an entry has to clear, and the roles we recommend for the people in a group.

The same list exists as data in [`platform/catalog.json`](../platform/catalog.json), which is what the provisioning tools read.  When the two disagree, the data file is what actually gets installed, so fix them together.

*Last checked against WordPress.org on 4 December 2026, on WordPress 7.1.  Version numbers on this page go stale; the review habit below is what keeps the page honest.*

## The bar

An entry earns its place by clearing all of these.  None of them is about features.

- **Someone will still be maintaining it in three years, or we can do without them.**  A company or a team; or something one person keeps that is small enough for us to read every release before the fleet takes it, and whose content survives leaving it.  One person's theme or plugin is held at a version and read, never updated on trust.  Counting heads answers the real question badly: what happens to us when the maintainer stops.  It is the same test the [guide](../guide/how-it-works/themes.md) explains to faculty, and the same one anyone adopting this platform should put to it.
- **It has shipped a release in the last six months** and declares itself tested against the WordPress version the fleet runs.  WordPress's own themes follow WordPress's release cycle: for them both rules are measured against the WordPress release they ship with, not the calendar.
- **Its security record shows fixes, promptly, with advisories.**  A history of vulnerabilities is not disqualifying; nearly everything popular has one.  Silent fixes and slow ones are.
- **It does not sell to faculty inside their own dashboard.**  A free edition that exists to advertise the paid one turns every login into a sales call.
- **It keeps working when nobody is watching.**  No account at a third party, no license key that expires, no content held anywhere but the site's own database.
- **It does one job the site actually needs.**  One blessed path per need.  Two plugins for the same job is two things to patch and a question at every office hour.

An entry that slips on one measure goes on **watch**.  An entry kept only because nothing better has been proven is **provisional**, and says what its weakness is.  The catalog is allowed to contain provisional entries.  It is not allowed to pretend they are sound.

## Themes

Seven generalist themes.  The first is the default a new site arrives with.

| Theme | Maintained by | Standing | Notes |
|---|---|---|---|
| **Twenty Twenty-Five** | WordPress.org | Supported, default | The core team's own theme.  It will be maintained for as long as WordPress is. |
| **Ipsum** | WordPress.org | Supported | The core team's newest, out with WordPress 7.2, which it needs. |
| **Twenty Twenty-Four** | WordPress.org | Supported | The core team's.  Serif headings over a sans text, and patterns for a team page and lists of posts. |
| **Twenty Twenty-Three** | WordPress.org | Supported | The core team's.  Ten style variations. |
| **Extendable** | Extendify | Supported | Released December 2026.  Nothing of its own in the dashboard; its fonts come with it. |
| **Ollie** | One developer | Reviewed | The best fit of the seven for a research group: patterns for a team page and for news.  One person has written nearly all of it, so it is held at one version and each release is read here before the fleet takes it.  See below. |
| **Kadence** | Nexcess | Watch | Released December 2026.  Offers its paid version and starter templates in the dashboard, to Administrators only.  Re-examined at the next review; if that reaches a site's own people, it leaves the list and its sites move to the default. |

**A theme with the standing "reviewed"** fails one measure of the bar, the one about who will be maintaining it in three years, and is let in on a condition that answers it.  The catalog names one version of it (`pin` in `catalog.json`).  The entry also says who read that version, when, and the sha256 of the file that was read (`read`); a held version nobody is recorded as having read is not installed.  Every site that uses it is at that version, and the nightly update leaves it there whatever its maker releases.  When a release appears, the nightly report says so, calmly, as `held`.  Someone then reads the whole change: any new hook, any new screen or menu in the dashboard, any request to another server, anything decoded or evaluated, any PHP in a pattern beyond printing words safely.  Only then is the version in the catalog moved, and the fleet takes exactly that release on the next night.  A security release is read the day it appears.  If the reading finds something that will not be shipped, or a year passes with no release, the theme goes to watch and then off the list.

**What a theme gets wrong as it comes.**  A theme is drawn for everyone, and some arrive with a page that is wrong for a research group: two of the core team's show a sample of someone else's site where a group's posts should be listed, and Extendable draws a page without its title.  In each case the theme ships a plain template that is right.  The catalog holds the pair (`templates` in `catalog.json`, with the reason beside it), and a site gets it put right when the theme goes on.  Look at a theme with a group's real pages before adding it, and add its pair with it.  Kadence lists only a site's first five pages in its menu until a menu is made for it; that is known and not yet put right.

A theme's stylesheet can be wrong in the same way.  Kadence, on a window 1,520 pixels wide or more, pulls a wide block that sits inside a full-width one off the left of the screen, which is how a front page's opening band is usually built.  The correction is a few lines of CSS that every site on that theme is given by the platform's own rules, with the reason beside the theme in the catalog (`styles_why`).  Nothing is saved on the site, so there is nothing for a group to lose or to undo.

**Left the list in December 2026:** Astra, which shows an offer of its paid version in the editor's sidebar to anyone who can edit a page; and GeneratePress, which had gone twelve months without a release.  No site was using either.  A site on a theme that leaves the list is moved to the default, and its owners are told first.

No premium themes and no page builders.  The reasons are in the guide, written for the people who will ask.

## Plugins on every site

| Need | Plugin | Maintained by | Standing |
|---|---|---|---|
| Accessibility checker | **Editoria11y** | Editoria11y LLC | Supported |
| Contact form | **Contact Form 7** | Rock Lobster Inc. | Supported |
| Keeps the form's messages on the site | **Flamingo** | Rock Lobster Inc. | Supported |
| People page | **Labmates** | This project | Supported |
| Publications list | **teachPress** | One developer | Provisional |

**Editoria11y** checks a page as its author works on it and explains each problem in plain words.  It was released in November 2026 and is tested against current WordPress.  Its install count is small, which we accept because its maintainers are an organization with the checker as their purpose, and because a checker that breaks takes no content with it.

**Contact Form 7** is the most widely installed form plugin there is, sells nothing, and stays aggressively current: its latest release requires WordPress 7.1 and PHP 8.3, which a patched fleet already has.  Its forms are written in a small markup language that no faculty member should have to learn, so the starter contact page arrives with the form already on it.

By itself it sends each message as email and keeps nothing, and a host built from these templates cannot send mail.  We confirmed what that means by submitting a form as a visitor would: *"There was an error trying to send your message."*  The group never hears.

**Flamingo** is the same maintainer's answer, and the reason the form works here.  It keeps every message in the site's own database.  Four things about it are the platform's doing and not the plugin's, each proven on a running site:

- **Where the host cannot send mail, the form does not try**, and the visitor is thanked.  Only where Flamingo is there to keep the message.  A site with the form and nothing to keep its messages is left to show the error, because thanking someone for a message that went nowhere is worse.  The day the host can send mail, the form sends and the copy is still kept.
- **A site's owners can read the messages.**  As it comes, Flamingo shows them to Administrators only, and owners are Editors.  The platform's rules give Editors the messages and nothing else.
- **No address book is kept.**  As it comes, Flamingo also keeps one entry for everyone who ever wrote in and one for every account on the site, and binning a message does not remove its sender.  Nobody on a site here could open it and nothing used it, so the rules stop anything being put in it.  A message still carries its own sender's name and address, and they go when the message goes.
- **It is called Messages** in the dashboard's menu, and the dashboard says how many have arrived since the owner last looked.  Nothing emails them, so something has to.

A site made before Flamingo joined the list needs it once by hand, run as the site's own account: `wp plugin install flamingo --activate`.  `launch-check` names any site that has the form and not its keeper.

**Labmates** is the people page.  It was written for this platform and is in the WordPress.org directory since 18 December 2026, so it is an ordinary entry now: every new site gets it by name and the nightly update keeps it current.  The package the directory serves for 0.2.6 was compared with the project's own release, file by file, and is the same 77 files.

**A host that kept Labmates from a file** (every host set up before this) goes on exactly as it was until it chooses to change.  While its kept list names Labmates and `/etc/research-web-hosting-kept/labmates.zip` is there, the name is the host's own: a new site gets the file's copy and is not sent to the directory for it, the nightly update never asks the directory for it, and the nightly look compares each site's copy with the file.  To hand it to the directory: take Labmates' line out of the host's kept list (in your overlay, then `overlay-apply`), and the next night's update brings every site's copy level with the directory.  The line is what holds the name.  The file is then nobody's: delete it on the host by hand, and take it out of your overlay, since `overlay-apply` lays packages and never removes one.

**Before you hand it over, ask a site whether the directory offers it an update.**  `sudo -u ACCOUNT -H wp --path=/home/ACCOUNT/public_html plugin list --name=labmates --fields=name,version,update`.  On 18 December 2026, the day Labmates entered the directory, the directory served the package to a new site by name but its update check did not yet list Labmates, so a site holding the file's 0.2.5 was offered nothing.  Until that line says an update is available, taking the kept line out leaves every site on the copy it has: nothing breaks, and nothing is brought level either.

**Keeping a plugin from a file** is still how a host carries one that is not in the directory, such as one of this project's own before it is submitted: name it in the host's kept list, put the package where [`kept-plugins`](../platform/README.md) looks, and every new site gets it.  Before a package goes in, compare its SHA-256 with the one its release was posted with; `kept-plugins` prints the same number once the file is in place.  Nothing updates a plugin kept this way by itself; a new package is put on each site that has it with one command, and until it is, the nightly report names that site as not compared.

**Team Members is no longer in the catalog.**  It was the people page before Labmates.  It came to show its own "Upgrade to PRO" box in a site's dashboard, which the bar above refuses, and Labmates was finished before any group had put people into it.  A site made while it was still on the list has it installed and empty, and the nightly report names it there as a plugin not in the catalog.  Take it off by hand, as the site's own account.  Count first: `wp post list --post_type=tmm --post_status=any --format=count`.  If the answer is `0`, `wp plugin uninstall team-members --deactivate`.  If it is not, somebody has people in it, and removing the plugin can remove them: have the site's owners move them into Labmates before anything is uninstalled.

**teachPress** is the weak brick.  It is one person's project.  It has about two thousand installs, had four published vulnerabilities across 2025 and 2026, was last released in April 2026, and declares itself tested only as far as WordPress 6.9.  It fails the bar we apply to themes.

It stays for now because the guide teaches it by name and nothing better has been proven.  It is patched and watched more closely than anything else on the host.

On this platform teachPress takes papers one way: a BibTeX file, or entries pasted in.  Its two other ways in, fetching a list of addresses on a schedule and looking records up at outside services by number, are switched off by the platform's rules for everyone on every site.  That is this platform's choice and not the plugin's default, so a site that leaves for another host gets them back.

One more thing about teachPress, found by asking a site instead of reading the plugin's page: it keeps its screens for Administrators, and a site's owners are Editors.  Installed as it comes, the people the guide tells to import their publications cannot open it.  The catalog's data file now names the one permission its owners need (`owners_need`), and `new-site` gives that permission to the Editor role on a site that carries the plugin.  Nothing else about what an owner may do changes.  A site made before that needs it once by hand: `wp cap add editor use_teachpress`, run as the site's own account.

## Plugins on request

Installed for a group that asks and has the need, not by default.

| Need | Plugin | Maintained by | Standing |
|---|---|---|---|
| Events calendar | **The Events Calendar** | Nexcess | Supported |
| Redirects after a page moves | **Redirection** | One developer | Watch |

Most groups do not need a calendar; a dated post does the job.  Redirection is a support-team tool: it is what keeps old links alive when a site is reorganized or migrated in.  It is one person's project, which the bar above says should worry us, and it is on watch for that reason alone.  It is current, it has two million installs, and what it holds is a list of redirects that exports to a file — if it has to go, its content goes with us.

## Plugins the platform installs for itself

Faculty never see or manage these.

| Need | Plugin | Notes |
|---|---|---|
| Single sign-on | **OpenID Connect Generic Client** | Only where the [identity integration](identity-and-access.md) is used.  Never below version 3.11.7.  It had four security releases in 2026, three of them inside three weeks; this is the plugin to patch within days. |

Everything else the platform enforces — no file editing, no self-installed plugins, comments off, the mail path — belongs in a must-use plugin the platform owns, not in a catalog entry a site could deactivate.

## What is not on the list, and why

- **Security plugins.**  Security and backups live at the platform layer.  A scanner is an incident-response tool the support team reaches for, not a resident on every site.
- **Page builders and premium themes.**  Lock-in, per-site licenses, and content that turns to shortcode rubble when the plugin goes.
- **Anything that feeds live from a personal account.**  A publications list that depends on one student's profile dies at graduation.  Content is imported into the site.
- **SVG uploads.**  Not accepted, so no sanitizer plugin is needed.
- **An analytics plugin.**  Page views are counted at the platform layer or not at all.  If you run a self-hosted, cookieless counting service (the platform's tag is Umami's), the host is told where it is, one file gives each site its identifier there, and the platform's rules add the tag.  Page views travel through the site that was visited, so a visitor's browser talks to nobody else and the service never faces the public.  Signed-in editors are not counted.  No plugin, no account for faculty to manage, no consent banner.
- **WPForms Lite**, considered for forms: capable, and it fills the dashboard with prompts to upgrade.  **Sa11y**, considered for accessibility: a good tool whose last release was July 2026.

## Who can do what

WordPress comes with five roles.  A research group needs three of them, and one more if it wants the whole lab to contribute news.

| Role | Give it to | They can | They cannot |
|---|---|---|---|
| **Editor** | The principal investigator's delegate: the lab manager, or the one person who looks after the site | Write, change and publish every page and post; upload images; approve what others submit | Change the theme, manage plugins, add users |
| **Author** | A trusted student or postdoc who writes news | Write and publish their own posts, with images | Touch pages, or anyone else's posts |
| **Contributor** | Anyone in the group | Draft a post and submit it for review | Publish, upload images, or touch pages |
| **Administrator** | The support team.  The principal investigator, if they ask. | Everything an Editor can, plus users, settings and the theme | Install or edit plugins and themes — nobody can; that is the platform's job |

Start every group with one Editor and add roles only when someone asks.  A new site with six accounts has five that will be forgotten.

People listed on the site are not accounts.  The roster on the people page is content; a login is a key.  Most of a group never needs one.

### "Everyone can suggest, one person approves"

Groups ask for this, and WordPress gives it to them for news and not for pages.

For **posts**, it works as built.  Make the lab Contributors and the lab manager an Editor.  A student drafts the announcement, submits it, and it waits until the Editor publishes it.  The one rough edge is that a Contributor cannot upload a photograph; the Editor adds it.

For **pages**, there is no such path.  A Contributor cannot open a page at all, and the editor's commenting feature needs editing rights to use.  A change to the research page goes to the Editor as a message, the way it would go to a colleague.  Say this plainly to groups that ask, rather than installing a workflow plugin to paper over it.

### What to decide before launch

- **Whether Editors may paste raw HTML.**  By default WordPress lets Editors and Administrators include scripts and embedded frames in a page.  That is how a map or a calendar gets embedded, and it is also how one compromised account becomes a compromised site.  If your sites share a single web address and differ only by path, turn it off for everyone; in that arrangement one site's script can act on another's.  If each site has its own hostname, it is a judgment call.
- **Whether the principal investigator is an Administrator.**  Our default is no, with the support team holding the role.  Since nobody can install anything, the practical difference is user management and settings.

## Open items

- **Outbound mail.**  The host runs no mail server, and the contact form no longer depends on one: its messages are kept on the site.  Mail is still wanted, so that a message also reaches an inbox and so that owners are told one has arrived.  The platform itself can now send through one relay for the whole host, your institution's (`host-prepare --mail-relay`).  Sites cannot yet: letting a site's mail out through that one relay, counted and limited per site, is the part not built.
- **Form spam.**  Bounded, not filtered.  A site keeps at most five messages from one address in ten minutes and sixty an hour altogether, however the form is reached and however many arrive at once, which stops a site's database being filled.  An IPv6 address is counted by its network, not by itself.  It says nothing about what a message contains, and someone with many addresses can spend a site's sixty so that the form refuses everyone until the hour turns.  When that happens the site says so to the host, once for the hour, in the same log as a changed role.  The remaining options are a challenge service, a filtering service, or a honeypot field, and each sends something to a third party or accepts some spam.
- **How long kept messages are kept.**  Yours to decide, and the platform will keep to it.  A site holds the names, addresses and words of everyone who wrote to it.  `host-prepare --messages-kept DAYS` (thirty or more) has the nightly update remove older ones from every site, the spam folder and the bin included; left unset, a site keeps them until an owner deletes them.  Whichever it is, your privacy notice has to say the same.  The number is the host's and not a site's, because the promise is made by the hosting team.
- **The provisional plugin.**  teachPress, tracked above.  A publications page that needs no plugin has not been tried yet; that trial decides it.
- **Vulnerability histories.**  The checks on this page used WordPress.org's own records and each plugin's changelog.  A pass through a vulnerability database for every entry has not been done yet.

## Keeping it honest

Between a vulnerability being announced and a fixed version existing, there is a third option besides waiting and ripping the plugin out.  The platform can switch a single plugin or theme off on every site at once, leaving it and each site's settings in place, and switch it back when the fix lands.  Reserve removal for the plugin that is not coming back.

**Read it before it is installed.**  Nothing goes on a site that someone here has not read in full, looking for what could go wrong; what is found goes back to its authors as a report, and the entry waits for their answer.  That holds for a plugin or theme from the directory and for one of your own.

**Every night, the report names what is waiting.**  An entry held at one version is named when a newer release is out, and stays held until that release has been read; an entry with a published hole is named with the sites it is on.  Read the night's report each morning (`last-night`).

Review the whole list every semester, and immediately when any entry publishes a security release.  For each entry: the date of its last release, whether it is tested against the WordPress version the fleet runs, and any new advisory.  An entry moves to watch on one slip and off the list on two.  Removing an entry means having somewhere for its content to go first — which is the best reason to prefer plugins whose content is ordinary pages.
