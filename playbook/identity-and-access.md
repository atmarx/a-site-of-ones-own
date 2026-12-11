# Identity and Access

This page is optional.  The platform works without it: every site has ordinary accounts with passwords, the hosting team hands each person a link to choose theirs, and for a small fleet with attentive owners that is genuinely fine.

But passwords accumulate three quiet problems as a fleet grows.  This page describes the campus sign-in the platform's tooling can connect a site to, what it settles, and what it deliberately leaves with you.

## The three problems

**The leaving problem.**  A student graduates, or a staff member moves on.  Their campus account is disabled the way campus accounts are: centrally, promptly, automatically.  Their password on the lab's site keeps working, because nobody remembers to remove it, because removal requires someone to remember it across every site they ever touched.  Ask any web team how many active accounts belong to people who left years ago.

**The password problem.**  Every account on every site is a password somebody chose, reuses, and will one day type into the wrong page.  A fleet of sites is a fleet of sign-in forms for strangers to guess at.

**The which-site problem.**  A perfectly capable editor does not remember their site's address, or that there is a sign-in page at all.  They should not have to.

## The shape of the answer

**Signing in proves who you are, and nothing more.**  A connected site sends its people to a sign-in service your institution runs, which sends them on to the campus identity provider.  What comes back is "this is that person".  It is never "and they may edit".

**Each site keeps its own list of who may edit it.**  A person gets in if the site has an account for them, with the role that account has.  Nobody is created by signing in.  Someone with a perfectly good campus account and no account on a site is told so in one plain sentence and turned away.

**Authority changes only where the platform can see it.**  Adding a person to a site, changing their role and removing them are things the hosting team does with one command, and each one is recorded.

That last point is a choice, and an earlier version of this page made the other one.  It gave each site two groups in an outside groups service and let faculty manage the membership there.  It reads beautifully: adding an editor is adding a person to a group, with no ticket.  It also means the list of who can change a university website is edited in someone else's application, by people the hosting team never hears from, leaving no record on your side.  We did not build it.  The cost is honest and you should weigh it: adding a student to a site is a request to the hosting team, not something a faculty member does alone.

So, against the three problems:

- *Someone left — can they still edit?*  No.  Their campus account is closed, so they cannot sign in.  The site has no password for them to fall back on, and no application passwords exist on any site.
- *Is there a password to guess?*  No.  A connected site has no password form and no password reset.
- *I don't remember our site's address.*  The [directory](first-sites.md) lists every launched site.  And on a host with a [desk](runbook.md#the-desk-for-people-without-a-shell), a signed-in person is shown their own sites and can open each one's dashboard from there; [the drawing](architecture.md#from-the-desk-into-a-site) shows why that needs no second sign-in.

## How a site is connected

The host is given three lines, in a file only root can read: where the sign-in service is, which realm of it to use, and a credential that can do exactly one thing there, which is register a site.  Then:

```bash
sudo /opt/research-web-hosting/bin/site-sso lab.unit.example.edu
```

That one command:

1. **Registers the site as its own client, with its own secret.**  One site's secret opens nothing on another.  It is the same reasoning as an account and a database per site: a break-in at one site yields that site.
2. **Installs the sign-in plugin** at the version the [catalog](catalog.md) requires.
3. **Writes the settings where the dashboard cannot change them.**  They are constants in the site's settings file, readable only by the site's own account.
4. **Switches passwords off.**  This is done by the platform's own rules on the site and not by the sign-in plugin, so it holds even if that plugin is deactivated or broken.  The site then has no way in at all until the hosting team fixes it from the host, which is the safe way to fail.

On a host that has those three lines, every new site is connected as it is made.  It never has a day with passwords on.

Renaming a site carries its sign-in with it: the new address is registered and the old one withdrawn.  That was learned by renaming a connected site and locking everyone out of it.

## People

```bash
sudo /opt/research-web-hosting/bin/site-sso lab.unit.example.edu --grant a.person@example.edu \
     --role editor --name "A Person" --eppn ap123@example.edu
```

Or the same through the menu, `sudo sites`.  The account is made with a password nobody holds.

- **An account is found by its email address the first time, and only if the sign-in service vouches that the address is verified.**  From then on it is tied to that campus identity.  A different identity arriving later with the same address is refused.  That refusal is the point: an address can be reissued to someone else.
- **`--eppn` records the name a person signs in with**, for the many campuses where that is not their email address.  It is recorded from the first account so that nobody has to be matched to their account by hand later.  It is not yet what an account is matched on.
- **`--revoke`** takes away an account's role and ends its sessions.  What they wrote keeps their name.
- **`--relink`** forgets the tie to a campus identity, so the next sign-in with that address makes a new one.  It is for the day described below.

## One stock plugin, and rules of your own

Each connected site runs the [OpenID Connect Generic Client](https://wordpress.org/plugins/daggerhart-openid-connect-generic/) plugin, stock, from the WordPress.org directory.

Resist the temptation to fork it.  A sign-in client is security-critical code, and a fork means merging every upstream security release into your own copy, forever, across a fleet.  If you want that argument as a number: the plugin shipped four security releases in 2026, three of them inside three weeks at the end of the year.  A stock install took each one as an update.  The same number says where this plugin belongs in your patch cadence: with the operating system, not with the themes.

What is specific to the platform lives in its **must-use plugin**, which loads always, appears in no dashboard, and cannot be switched off by a site's administrator.  The people a control governs should not hold its off switch.  For sign-in it does four things:

- switches passwords and password resets off on a connected site;
- pins the few settings the sign-in plugin keeps in the database, where an administrator could otherwise change them;
- replaces what a turned-away person is shown with one plain sentence, taken from the platform and never from the address, so nobody can craft a link that prints their own words on a site's sign-in page;
- where the host names its terms of use, asks each person to accept them, the first time and once a year.

### Settings that are not optional

*Checked against plugin version 3.11.7, December 2026.*

`site-sso` sets all of these.  They are listed so you can see that it did.

- **The service's signing keys.**  Since version 3.11.0 the plugin checks the signature on what the sign-in service sends against the service's published keys.  A site with no key address configured keeps working and stays vulnerable.  The tool reads every address from the service's own discovery document, not from guesswork.
- **PKCE on**, which ties the last step of a sign-in to the browser that started it.
- **Signing in never creates an account.**
- **An existing account is matched by a verified address only.**  The plugin offers a switch to match unverified ones.  It stays off.  An account matched on an unverified address is an account someone else can claim.
- **A floor on the plugin's version**, which the catalog carries.

## The sign-in service in the middle

Sites do not talk to the campus identity provider.  They talk to a sign-in service your institution runs, and it talks to the campus.  The platform's tooling has been built and tested against [Keycloak](https://www.keycloak.org/) in that seat.

It earns its place three ways:

- **One registration with the campus, not one per site.**  Whoever runs campus identity approves a single application.  Sites come and go without them.
- **It is where an address gets vouched for.**  Some campus-facing providers make no promise about the email address they report.  The sign-in service is where your institution decides to stand behind it, having required that the person came through the campus provider and no other.
- **It is where a way in survives a bad day.**  If the campus provider is unreachable, an account that lives in the sign-in service itself can still sign in.  Treat that account as an alarm and not a door: a second factor, a record every time it is used, and no use while the campus provider is up.

The worked example behind this page puts [Globus Auth](https://www.globus.org/) on the far side, for reasons that will be familiar at research institutions: many already run it for data transfer, so the accounts and the federation with the campus provider exist.  Globus is used for sign-in only.  Its groups are not consulted.

If that is your arrangement too, one thing to require of it: a Globus account can carry several linked identities, a personal one among them.  The sign-in service has to insist on the campus identity specifically, so that the sign-in that succeeds is always the one the campus can revoke.

## The day the campus identity changes underneath you

Everything above hangs on a person's campus identifier being stable, and it is stable right up until your campus replaces or reconfigures its identity provider.  It is not a rare event.  In 2026 several institutions moved to a new provider and every one of their people received a new identifier, more than three thousand at one university in a single day.

When that happens, each person arrives as a stranger.  Their account on a site is tied to the old identifier, so the site refuses them.  Nothing is broken and nobody can sign in.

`--relink` is the tool for that day, and the day deserves a runbook page before you need it: who hears about an identity-provider change in advance, and who decides that the people arriving with new identifiers are the same people.  Put the question to your identity team at design time.  You would rather learn it from them than from forty faculty on the same morning.

## When sign-in is broken

There is no spare administrator password in a vault.  The way in, when the sign-in service is down or a site's sign-in is broken, is the host: the hosting team's command line runs as the site's own account, beneath WordPress's sign-in entirely.  `site-sso DOMAIN --off` puts one site back on passwords if it must be reachable before the service is.

That makes administrative access to the host the thing to protect, which it already was.

## What this has been through

- The whole of it against a stand-in campus, in a real browser: one click for a site's owner, a plain sentence for anyone else, on five sites.  The stand-in and the rig are in [`dev/identity/`](../dev/identity/README.md), and anyone can run them.
- A site created already connected; renamed; its sign-in plugin switched off and put right by the nightly check; removed, with its registration withdrawn.
- The day an identifier changes, rehearsed on one site with one person: her recorded identifier was swapped for another, she was turned away, and one `--relink` let her back in.  A whole campus changing at once has not been rehearsed.

Not proven: any of it against a real campus identity provider.  The stand-in has no passwords and its people are invented.  The requirement that a sign-in come through the campus identity and no other has not been tested where it matters.

## If you don't have this

- **Another provider.**  The sites need only a sign-in service that speaks OpenID Connect and publishes a discovery document.  What stands behind it is yours.
- **Nothing at all.**  Passwords, a link from the hosting team to choose one, an offboarding step in your site-review checklist, and honesty in the decision register that the leaving problem is handled by process and not by architecture.  For a five-site fleet, that can be the right answer.

## If you adopt this, touch the guide

Two faculty-guide pages assume passwords and should be revised in your localized copy: `guide/how-it-works/users-and-roles.md` (adding an editor becomes "ask the hosting team to add them") and `guide/how-it-works/getting-started.md` (signing in becomes "use your campus account at the site").  The guide's underlying principle survives untouched: roster members are content, not accounts, and sites must outlive every graduation.

## Decisions this adds to the register

- The sign-in service: who runs it, where, and how it is patched and backed up.
- The campus identity it insists on, and whether a second factor is required there.
- Session length, which is how long a removed person can keep working.
- Who may ask for a person to be added to a site, and how the hosting team confirms the asker speaks for the site.
- Who holds the account that works when the campus provider is down, and who is told when it is used.
- The minimum plugin version, and how quickly a security release of it reaches every site.
- Who is told in advance of an identity-provider change, and who decides that the people arriving afterward are who they say.
