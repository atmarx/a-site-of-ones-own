# The runbook: doing the everyday jobs

This page is for the person at the keyboard.  It assumes you can sign in to the host over SSH and that your account may use `sudo`.  It does not assume you know Virtualmin, Nginx or WordPress, and you never open the Virtualmin panel for anything on this page.

[Running the host](running-the-host.md) explains why things are the way they are.  This page is what to type.

## The one command

```
sudo sites
```

It asks what you want to do, in a numbered list.  Type the number and press Enter.  It then asks for what that job needs, one question at a time.

Three things are true at every question:

- **`q` goes back.**  Nothing has happened until you have answered `y` to "Run it?".
- **It shows you the exact command before it runs it.**  That line is the thing to paste into a ticket, so the next person can see precisely what was done.
- **Looking is never asked about; changing always is.**  The answer to "Run it?" is no unless you type `y`.

If you want to practice, `sudo sites --dry-run` asks the same questions and runs nothing that changes anything.

When a command stops with an error, `sites` says so and runs nothing after it.  The lines just above say why, in a sentence.  Read them before trying again; most are a name typed wrong or a site that is not in the state you thought.

## See what is here

Choice 1.  Nothing in it changes anything, so use it as often as you like.

- **Every site, one line each.**  Address, account, how people sign in, whether it is public, when a page was last edited, space used, and a head count.
- **The longest untouched first.**  The same list sorted by the "changed" date.  This is the list for "whose site has been left to go out of date".  An edit to a page, a post or the people roster moves the date; a change to the publications list does not, so look at the site before writing to a group whose only recent work is there.
- **One site in full.**  Everything above plus every person on it and what each may do.
- **Every person.**  Each person once, with every site they can edit.  This is the list for "what does this person have access to", for example when someone leaves.
- **Which sites are on hold**, and **which plugins and themes are switched off everywhere**, each with the reason someone gave.
- **What the host's own jobs did last night, and what they found.**  Each overnight job with whether it worked and when it runs next, then the nightly report: every site, what was updated, and anything marked "look at".  This is the one to open first thing in the morning.

Under the same choice, "Whether this host is ready for a site that is not the hosting team's" runs through what a new host leaves undone: who hears about a failure, backups, terms, the vulnerability feed.  Run it before the first research group's site, and again after anything about the host changes.

## When the nightly report says "look at"

Most "look at" lines are housekeeping: a plugin nobody uses, a theme that is not in the catalog, an update that is waiting.  They can wait for a working day, and the line says what it is.

Six kinds should not wait.  Each means something is on a site that the platform did not put there and the site's owners could not have.

- **Scripts among the uploads.**
- **WordPress's own files differ, or a file WordPress never shipped.**
- **Plugin files differ from the release, or were never in it.**
- **The settings file changed and none of the platform's tools did it.**
- **The site's account has a scheduled job, or a login key.**
- **A folder that should be an ordinary folder is a link to somewhere else.**

For any of those:

1. **Close the site.**  Choice 5, "close", with a reason.  Closed, not on hold: a hold still serves WordPress's own folders, and you do not yet know what is in them.
2. **Delete nothing.**  The files are the evidence, and a closed site can do no harm while they sit there.  Do not tidy up, and do not let the site's owners tidy up.
3. **Tell whoever handles security incidents at your institution**, and the site's owners.  Give them the site's address and the line from the report.  The file names are in the report; the fuller record is in `/var/log/research-web-hosting/audit.log`, which only root can read and which is kept for thirty days.
4. **Leave the rest to them.**  Whether the site is cleaned or restored from a backup taken before the first sign of trouble is their decision and the owners', not the keyboard's.

**"Plugin not in the catalog", for a plugin you mean to run.**  The catalog is this project's list, and your institution may run a plugin of its own, or one it is trying.  Left alone, that line makes every night end as a failure, and a failure every night is one nobody reads.  Say so instead, once, in `/etc/research-web-hosting-kept.json` (copy `kept.example.json`): the plugin's folder name and a sentence on why and who keeps it.

- From then on the report lists it as **kept**, with your sentence, and the night is not a failure over it.
- It is still updated where there is anything to update from, and still reported if WordPress.org withdraws it, a hole is published in it, or it sits unused.
- A plugin that was never on WordPress.org is said to be that.  **"Closed on WordPress.org"** is kept for a plugin WordPress.org has withdrawn, with the date and its reason, and is one to act on the same day.

One more line is neither housekeeping nor an intrusion, and has its own answer: **"N MB left of its disk limit"**.

- **What it means.**  Every site has a limit on disk.  As shipped it is the control panel's own default, 2 GB, and the site's database counts toward it.  A site at its limit keeps answering and its neighbors notice nothing, but its owners can no longer upload, and the nightly update fails on it: WordPress unpacks a new release beside the old one before it changes anything, and there is no room to.  The site stays whole and stops being patched.  The line appears when less than about 200 MB is left, which is before any of that happens.
- **Ask first.**  Tell the site's owners how much is left.  It is usually photographs kept at full size, or a recording that could be a link.  Removing them from the media library frees the room.
- **Or raise the limit for that one site.**  The number is in KiB, so this is 4 GB:

  ```bash
  sudo virtualmin modify-domain --domain ADDRESS --quota 4194304 --uquota 4194304
  ```

  The platform has no job of its own for this yet; that command is the control panel's.  Choice 1, "one site in full", shows the new limit, and the next night's report drops the line.
- **Nothing needs repairing afterwards.**  A failed update leaves the site on its old version with every file as it was, and the next night's run brings it up to date once there is room.

If a job is marked FAILED instead, the line under it gives the command that shows why.  A failed update or check is worth a ticket the same morning: these jobs are the only thing patching the sites.

## Add a site

Choice 2.  Before you start, the site's address has to reach this host.  If your campus assigns names by request, that request comes first.

You will be asked for:

1. **The address**, such as `lab.unit.example.edu`.
2. **The account.**  This is the site's name on the host and is never shown to visitors.  The suggestion puts the unit first (`unit_lab`) so two groups with the same initials cannot collide.  Press Enter to accept it.
3. **The title**, as visitors will see it.  The group can change it later.
4. **The email address of the person who will run the site**, and their name.  They get an Editor account.  Leave it empty if you do not know yet.
5. **Whether to give it the starter pages.**  Say yes unless the group is bringing a finished site with them.

It takes about a minute.  The summary at the end gives the address and says how the owner signs in.  A new site asks search engines to stay away; the group opens it when it is ready.

## Add or remove a person

Choice 3.  Pick the site from the list, then the job.

- **Add a person, or change what they may do.**  Give their campus email address and say who they are on the site:
  - **the owner**, the person the site belongs to.  Whoever was the owner stays on as an approver, and the menu says so.
  - **an approver**, who publishes as the owner does.
  - **a proposer**, who drafts and suggests and cannot publish.
  - **something else**: an account on the web team's desk, a writer on a blog, the hosting team.  You then pick what the account may do.

  The first three are written in the hosting team's record of who stands where, at the same moment the site is changed (the next section).  The last gives an account and writes nothing there, and the menu says so before it runs.  You are also asked for their campus sign-in name, the one they type at the campus sign-in.  If it is the same as their email address, leave it empty.
- **Remove a person.**  Their account stays, so that what they wrote keeps their name, but it can no longer do anything and is signed out everywhere.  Someone in the record is taken off it in the same step.  A site's owner cannot be removed: name the new owner first, which leaves the old one an approver, and then remove them.
- **A new link to choose a password.**  Only for a site that signs in with passwords.  The link works once.  Send it to the person; nobody on the hosting team ever sees their password.

On a host with campus sign-in, adding a person is all there is to it.  They sign in with their campus account the next time they visit.

## Who stands where on a site: owner, approver, proposer

A site has three kinds of people, and the hosting team keeps its own record of which is which.

- **The owner** is the person the site belongs to: a faculty member, a group's lead.  The owner publishes, and is the only one who may invite anyone else.
- **An approver** was invited by the owner and decides: publishes, as the owner does.
- **A proposer** was invited by the owner and drafts and suggests.  A proposer cannot publish a page or a post and cannot touch one that is already published.  Everything a proposer writes is a draft until an approver or the owner publishes it.  A file a proposer uploads is the exception: it has an address the moment it lands.

```bash
sudo site-access                                   # every site, and who stands where
sudo site-access lab.example.edu --owner pat@example.edu --name "Pat Example"
sudo site-access lab.example.edu --invite sam@example.edu --as approver
sudo site-access lab.example.edu --invite lee@example.edu --as proposer
sudo site-access lab.example.edu --take-off lee@example.edu
sudo site-access --of sam@example.edu              # every site one person stands on
sudo site-access --check                           # the record against the sites; changes nothing
```

`new-site --owner` writes the owner here when the site is made.  For a site made before this existed, name its owner once with `--owner`; that person's account is left as it is.

Each change is made on the site and then written down, or not at all, and every one is logged in `/var/log/research-web-hosting/access.log`.  Naming a new owner leaves the old one an approver, and says so; taking them off is your next step if that is what is wanted.

**Why a record, when each site has its own list of users.**  That list is the site's, and a site that has been broken into can write anything in it.  `--check` compares the two and says what differs: a person the record has who has no account, and an account that can edit which the record has never heard of.  The second is worth a look every time.

**Whom an owner may invite** matters once owners can invite from the desk: only addresses at your institution.  `host-prepare --owners-may-invite example.edu,partner.example.org` names the endings; with none named, an owner may invite only addresses ending as their own does.  At the host, you may let in anyone.

Everyone on record is given a reader's account on the desk, if the host has one, so they have somewhere to see their sites.  Someone already on the desk keeps the account they have.

Choice 3 of `sites` (above) goes through this record for owners, approvers and proposers.  `--check` is still worth running now and then: it is how you would notice an account that was made some other way.

## The time your sites keep

Tell the host once, and every site follows:

```bash
sudo host-prepare --timezone America/New_York
```

A new site is given it.  A site that has never been given a zone gets it at the next nightly rules check, or now with `sudo site-enforce --all`; a site somebody has set is left alone.  Without it a site is on UTC, and a post written in the evening is dated tomorrow.  A site's own people cannot change this.

**One kind of site stays on UTC: one whose posts are loaded from files** (`import-posts`), if those files give their times in UTC, as this project's own build log does.  The importer hands WordPress the time as written, so on another zone a post dated this evening would be in the future and WordPress would hold it back.  Set that site to UTC by hand once, as its own account, and the rule leaves it alone:

```bash
sudo -u SITEUSER wp --path=/home/SITEUSER/public_html option update timezone_string UTC
```

This is a known gap in the importer, not a feature.

## A group asks for a different theme

A site's owners cannot change its theme; the guide tells them to pick one from the catalog and ask.  When they do:

```bash
sudo site-theme lab.unit.example.edu                      # which theme it is on, and the catalog's
sudo site-theme lab.unit.example.edu twentytwentyfour     # switch it
```

Only a catalog theme can be given.  The pages and every word in them are unchanged; the header and menu are the new theme's own, so look at the site afterwards and tell the group to.

**The footer is the plain one,** on a new site and on a switched one: the site's name, its tagline and its own pages.  Every catalog theme comes with a sample footer that links to its maker, to social networks or to pages the site does not have, and this takes its place (`platform/themes/footer.html`; one theme keeps its credit in a setting instead, and the catalog holds what that setting should say).  It is a starting point.  A footer somebody has changed since is left alone, and the command says so.  Running `site-theme` with the theme a site is already on lays it on a site made before this.  The theme it was on is removed unless it is the default, which every site keeps to fall back to.  A theme the catalog holds at a version that has been read goes on at that version.

## A site built from files: where its files come from

A static site's group builds it somewhere of its own and hands over the finished site as one zip file.  There are two ways, and a site uses one of them.  On a host with a desk the first is the ordinary one: its owner drops the zip on the site's card (see "Publishing from the desk", below).  The second is for a site that a pipeline or a server builds: the group leaves the zip at an https address and the host fetches it.

```bash
sudo site-publish docs.unit.example.edu --from https://builds.example.edu/docs/site.zip   # name the address, fetch now
sudo site-publish                                  # every such site: when it last published, how the last try went
sudo site-publish docs.unit.example.edu            # fetch now
sudo site-publish docs.unit.example.edu --stop     # stop fetching; the files stay
```

A timer fetches four times an hour.  When the archive has not changed, nothing is touched.

**When a group says "my change is not showing".**  Run `sudo site-publish` and read the last line for their site.  It is a sentence: the server did not answer, the archive has no `index.html` at its top, the archive has a link or a PHP file in it, the site is at its disk limit.  Almost always the fix is theirs, in what their build leaves at the address.

**What the address may be.**  https, a server with a name, reachable from the public internet.  An address on the campus network behind the host is refused on purpose: the host does not fetch from private addresses, its own included.  If a group's builds live only inside the campus network, that is the case for the other way in (a transfer-only key), which is not built.

**An address with a token in it** is kept in a file only root reads and is never shown on the desk or put on a command line the host runs.  Give it with `--from -`, which asks for it without showing it, so that it is not on your own command line or in your shell's history either.  It is still a secret in a file; prefer an address that needs none.

**What a refusal looks like.**  The sentence kept for the site, and shown to its group, is one of the host's own: "The archive contains a link."  The particulars, such as which entry or what the other server said, are printed after it in square brackets when you run the command, and are in `/var/log/research-web-hosting/publish.log`.  They are kept from the desk on purpose: they are somebody else's words.

**Whose a site of files is.**  It has no accounts, so its people are kept in the record and nowhere else.  Name its owner once it is made, and they see it on the desk among their sites:

```bash
sudo site-access docs.unit.example.edu --owner pat@example.edu
```

The owner can invite an approver from the desk.  Nobody is a proposer on a site of files; there are no drafts there to propose.

**Publishing from the desk.**  On a host with a desk, this is the way most groups publish, and the group's guide leads with it: most have no https address of their own to leave a build at, since this site is to be that address.  A site of files' owner or an approver opens the site's card, drops one zip on it (or chooses the file), and presses "Publish it".  The host takes it from there: it checks in its own record that they are that site's owner or an approver, copies the archive out of the desk's reach, and publishes it through the same refusals as any other.  What became of it is shown to them on the desk, as the host's own sentence.  The zip may be up to 56 MB: the desk's own site is the one site whose upload limit is not the host's `--upload-limit`, and `site-enforce` gives it the most the web server lets a request carry.  The card says the number, and turns a larger file away before it is sent.  The whole host publishes thirty an hour this way.  A site that is fetched from an address is refused, and its card offers no place to drop one.

**When the zip is larger than the desk takes,** or the host has no desk: they send it to you, and you publish it.

```bash
sudo site-publish docs.unit.example.edu --from-file /home/you/site.zip
```

It is the same kind of archive and meets the same refusals: the folder their generator builds, zipped, with `index.html` at its top, no PHP, no links.  A folder of pages written by hand is that too, if its front page is called `index.html`.  It is published once and nothing is remembered; the next version is another zip and another run.  The log keeps the archive's checksum and who ran it.  A site that is fetched from an address is refused until you `--stop` it, since the next fetch would put the fetched files back.  Nobody but the hosting team is let in to the host for this, or for anything: there is no SFTP for a site's people.

**The site as it was** is kept once, in `.previous-DATE` inside the site's folder, where nothing serves it.  To go back, the group publishes the older build again; there is no undo command.

## Show an example site under the guide

A guide that says what a group's site can look like wants somewhere to show one.  An example is a finished site as plain files, and it goes in a folder of the guide's own site, not on a site of its own:

```bash
sudo site-examples guide.example.edu                                        # what is placed
sudo site-examples guide.example.edu zensical/paper --from-file built.zip   # https://guide.example.edu/examples/zensical/paper/
sudo site-examples guide.example.edu zensical/paper --remove
```

- **The archive** is the folder a generator builds, zipped, with `index.html` at its top: the same kind a site of files publishes, with the same refusals and smaller limits (50 MB).  Its links have to be relative, since it lives in a folder; most generators build that way unless told the site's address.
- **The place** is two short words of yours, always under `/examples/`.  Placing one again replaces it, and the one before is kept once where nothing serves it.
- **Link to each example** from the guide's pages.  `/examples/` itself has no page, and a page of the guide's called `examples` would be hidden by the folder, so call that page something else.
- **Only on a site written in the browser.**  A site of files carries its examples in its own build.
- **Place only what you built yourselves,** from a skin or a theme you have read.  Never an archive someone sends in.  An example's pages are at the guide's own address, so a script inside one can do whatever the person looking at it can do on the guide's site, if they are signed in there.

**An example built from files:** `skins/zensical/bin/pack walkthrough OUT` builds the walkthrough in every skin and leaves one archive each, with the line that places it.

## Starters for sites built from files

A starter is a skin's example as files a group clones and makes its own: the walkthrough's pages, where every line says what belongs in its place, and the skin wearing your brand.  The guide names one per skin, from your overlay's `guide/words.json`.

```bash
skins/zensical/bin/starter banner ~/starters/zensical-banner [EXAMPLE] [BRAND]   # BRAND: your overlay's roles.yml
cd ~/starters/zensical-banner && git init && git add -A && git commit -m "Banner starter" && git push ...
```

- **One repository per skin,** wherever your groups can clone from.  Then fill `the banner starter`, `the paper starter`, `the bench starter` and `the atlas starter` in `guide/words.json` with each one's address as a link, and rebuild the guide.  If you'd rather hand them out yourselves, say so there instead ("ask the hosting team for it").
- **A new release of the kit** is the same command over the same folder, and a new commit.  It keeps `.git` and replaces the rest.  It refuses any folder it did not write.
- **A group's own copy doesn't change with yours.**  Once cloned, the site and its `theme/` are theirs.  A group that wants a later skin takes the new `theme/` from the starter.

**The examples this repository carries, one per theme,** are built and placed by one command, run on the host with `sudo` from your own account, from a copy of the repository that only root can change:

```bash
sudo examples/wordpress/build --site theme-example.example.edu --account top_example \
     --guide guide.example.edu --pictures /path/to/your/pictures twentytwentyfive kadence ollie
```

- **One example site, used for every theme in turn.**  The first theme makes it with `new-site`; each one after switches it with `site-theme` and loads that theme's pages.  So it needs one name that reaches the host, not one for each theme.
- **It runs that copy's code as root,** so it will not start if the copy, anything in it, or any folder above it belongs to someone else or can be written by anyone but root.  The same holds for the `--pictures` folder.  Put both somewhere under root's own, and it names the first thing it finds that is not.
- **`--pictures` is your own folder:** the four the pages name (`home.png`, `research-figure.png`, `portrait.png`, `instrument.png`).  Each stand-in person on the roster is given the portrait.  The repository ships none.  Without them the pages are built with no pictures, and it says so.
- **It stops at the first step that fails and says which.**  Running it again picks the site up where it is.
- **It removes nothing.**  The example site stays, on the last theme built.  Look at each placed example, then keep the site for the next change or remove it with `remove-site`.
- **It changes only a site it made.**  The site is marked when the build makes it, and a site of that name without the mark is refused before its theme or a page is touched, whatever account you named.
- **News is the page that lists the posts,** set by the build, so each theme draws its own list of the stand-in posts.  **Their dates are set at each build:** the newest is dated six days before, and the others keep their distance from it, so the list never looks abandoned on the day you build.  Build again before each time you show them.
- **The posts are by a stand-in the build makes:** the account `example-writer`, shown as "Whoever wrote it".  A theme that prints who wrote a post then has a name to print and that writer's page to open.  It is a Subscriber, so it may do nothing on the site and the nightly check of who stands where says nothing of it.  Nobody is shown its password, and its address is one no mail or sign-in can reach.  If someone has made it anything more, the build stops and says so.
- A theme can be built only once its words are written: `examples/wordpress/themes/THEME/`.
- **A theme with a drawing is laid from it.**  Where `design/examples/THEME/` holds one, the build lays its styles, its templates and parts, a five-page menu, and Home as the drawing has it: a full-width hero, bands, picture cards.  The copy you build from must hold `design/examples/` too, root's alone like the rest.  Two things are then needed, and the build stops before making anything if either is missing:
    - **The pictures the drawing names,** in `--pictures`: `bench.webp`, `field.webp`, `scope.webp` for the hero and cards, `meeting.webp` for the People card.  Wide photographs of work, nobody in them, WebP, 1600 pixels wide or so.  Yours to choose; the repository ships none.
    - **Slow drift kept from a file.**  The hero's slow movement, and its Pause, are that plugin's.  Its source is `plugins/sooo-slow-drift/`; package it as `sooo-slow-drift.zip` with that one folder inside, name it in your kept list and put the package where `kept-plugins` says.  The build puts it on the example site itself.
- **The layout is the drawing's and the words are the pages'.**  The folded teaching on a drawn page is poured in from the page as written in `examples/wordpress/`, so there is one place to change a sentence.

**An example of your own, on any theme,** is a real site first.  Make a site on that theme, give it the pages and the menu you want to show, and then save it as plain files:

```bash
site-save https://theme-example.example.edu/ twentytwentyfive.zip   # as yourself, never as root; on the host or on your own machine
sudo site-examples guide.example.edu wordpress/twentytwentyfive --from-file twentytwentyfive.zip
```

- **What is kept:** every page the front page leads to by links, and every stylesheet, script, font and picture those pages ask for.  Addresses inside them are rewritten to lead from one saved file to another, so the copy works in its folder.  The menu on a phone and a picture that opens larger still work; they are the theme's own scripts, saved with it.
- **What is not:** anything only WordPress can answer.  Search, a feed, the sign-in page and a comment form go nowhere in the copy, and a contact form sends nothing.  Build the example without them.
- **Read what it prints.**  It names every address it could not keep, and every other site a page asks for a script, a font or a picture.  The copy will ask those sites too, from the guide's address.
- **The site it was read from can go** once the copy is placed and you have looked at it.  Keep it if you expect to change the example; saving again and placing again replaces it.
- **The copy is the site as a visitor saw it that minute,** your common bar across the top included.  It does not update when WordPress or the theme does.  Save it again after a theme's new release if the look changed.

## Take a release's guide

The guide's pages come with each release.  Build them with your overlay's words file, so the pages say your own facts, and load them over the guide's site:

```bash
python3 platform/bin/md2blocks.py guide /tmp/guide-build --words ~/our-overlay/guide/words.json
sudo -u GUIDE-ACCOUNT /opt/research-web-hosting/bin/import-pages /tmp/guide-build --path /home/GUIDE-ACCOUNT/public_html --dry-run
```

Take `--dry-run` off when what it says is what you want.  Each page is one of these:

- **updated** or **unchanged**: nobody edited it on the site, so it is the release's page, with your facts in it.
- **yours**: someone edited it on the site, and the release has nothing new for it.  It is left alone.
- **both**: someone edited it on the site, and the release changed that page too.  The site's page is kept, and it stays "both" at every load until a person settles it.

For a page that is "both", add `--diff`.  Under the page it prints what the release changed since this site last took it, in words: `-` as the line was, `+` as it is now.  A `-` line marked *not on the site's page* is one somebody edited on the site as well, so that part is settled by reading both.  Then choose, page by page:

```bash
sudo -u GUIDE-ACCOUNT /opt/research-web-hosting/bin/import-pages /tmp/guide-build --path ... --take /start-here   # the release's page; the site's is among the page's revisions
sudo -u GUIDE-ACCOUNT /opt/research-web-hosting/bin/import-pages /tmp/guide-build --path ... --keep /start-here   # the site's page; quiet until the release changes it again
```

**To have both,** somebody writes the page that has both, and the loader takes it:

```bash
sudo -u GUIDE-ACCOUNT /opt/research-web-hosting/bin/import-pages /tmp/guide-build --path ... --versions /start-here --into /tmp/merge
# writes /tmp/merge/start-here/taken.html, site.html and build.html, and changes nothing.  Write merged.html beside them.
sudo -u GUIDE-ACCOUNT /opt/research-web-hosting/bin/import-pages /tmp/guide-build --path ... --merged /start-here=/tmp/merge/start-here/merged.html --dry-run
```

- **The folder has to be one the guide's account can write to,** and the merged file one it can read.
- **If you work with an agent,** this is a job for one: give it [the page written for it](for-an-agent-merging-a-guide-page.md), the folder, and what `--diff` printed.  It writes `merged.html` and a note of what it took from each side and what it left for you to decide.  It loads nothing.  Read the note, then load the page yourself.
- **What is loaded is filtered.**  The merged file goes through WordPress's own filter for what an editor may save, so a script or a frame in it is taken out, and the loader says when the filter changed anything.
- **Open the page in the editor once afterwards.**  A block the editor calls broken was not copied whole.  The page that was there before is among the page's revisions.
- **Small changes are quicker by hand:** keep the site's page and make the release's change in the editor, from what `--diff` printed.
- **A page you added on the site** is yours.  The loader only ever changes a page it made.
- **A guide loaded by an earlier release** has nothing kept of what it took.  The first time such a page is "both", `--diff` can only set the site's page against the release's, your own edits among the differences, and it says so.  After a `--take` or a `--keep` it knows.
- **The fewer pages you edit on the site, the less of this there is.**  A fact of yours belongs in `guide/words.json`; if the guide has no bracketed phrase where you needed one, tell upstream.

## Requests for a new site

People ask for a site from the desk: which kind, the group's name, where it sits, whose it will be.  Nothing is made when they ask.  The request waits for one of you, and you are told it arrived the way you are told about anything else (see "Who gets told").

```bash
sudo site-requests                       # what is waiting, oldest first
sudo site-requests R12                   # one request, in full
sudo site-requests R12 --question --say "Which college is the group in?"
sudo site-requests R12 --approve
sudo site-requests R12 --made lab.example.edu      # add --with-helper to let in the person named to manage it
sudo site-requests R12 --decline --say "This service is for research groups."
```

**Someone to manage the site with its owner.**  The form lets whoever asks name one person who will act for the owner on the site, and has a box for the commonest answer: "that is me".  It is usually the student who filled in the form and will be the one setting the site up.  The owner did not type that name, so it is one more thing you check with the owner.  Nobody is let in unless you say so: `--made DOMAIN --with-helper` lets that person in as an approver, who can write, publish and approve, and cannot invite.  `--made` alone lets nobody in and prints the command that would.  The owner adds anyone else from the desk afterwards.

`--made` is refused if the site you name belongs, on record, to someone other than the person the request names.  That is there to stop a slip between two open requests giving one group's site to another.

Reading it is the gate.  Check what your institution wants checked before a site exists: that the person named as responsible knows they have been named, and that the unit's web office knows.  Then make the site the usual way ("Add a site", with its owner), and come back and say `--made`.

What you say is shown to the person who asked and to the person the site will belong to, on their own page of the desk.  A question and a no need words they can act on.  A question can be answered on that page; you are told when it is, the request is waiting again, and `site-requests R12` shows their answer under yours, as their words.

A person may have three requests open at a time, and the host takes thirty a day.

**Where your institution takes requests on a form of its own.**  Many do: a service desk with its own approvals, where a ticket is the request.  Then the desk here is not the front door, and you say so:

```bash
sudo host-prepare --requests-at https://help.example.edu/request/site
sudo host-prepare --asks-for-others desk@example.edu,sam@example.edu
sudo site-sso desk.example.edu --grant sam@example.edu --role subscriber     # each of them needs an account on the desk
```

- **`--requests-at`** is the address of that form.  Everyone who signs in to the desk is shown the way there in place of the form, and a request posted to the desk anyway is refused.
- **`--asks-for-others`** names the people whose work is asking on other people's behalf: whoever works the tickets.  They keep the form.  They are not held to three open requests, and their form has a place for the ticket's number, which is kept with the request and shown to you and to the person the site is for.  The thirty a day holds for everyone.
- The people named at the top of the tree of units, your own team, ask for others without being named.
- Either works without the other.  With only `--asks-for-others`, everyone may still ask here and the people named are simply not stopped at three.
- `--requests-at here` and `--asks-for-others nobody` put each back.

Nothing else changes.  The person who works the ticket names the faculty or staff member the site will belong to and, if they like, the person who will do the day-to-day work; the request waits for you, and you read it as you read any other.  The ticket's number is that person's words, not something the host has checked against your service desk.

**Who can ask, and who a site belongs to.**  Who asks does not matter: it is often a student asking for the person who leads the group.  Who the site will belong to does.  **A site is owned by a member of the faculty or staff.**  The host does not know who is one.  You check, before you make the site, and `site-requests R12` reminds you.

**The desk's own words.**  Six things on the desk are your institution's to say, and are host settings:

```bash
sudo host-prepare --service-name "Research web hosting" --institution "Example University"
sudo host-prepare --answer-within "two working days"
sudo host-prepare --suggested-generator "Zensical" --other-generators "MkDocs, Hugo and Jekyll"
sudo host-prepare --owner-called "Principal investigator"
```

The first two are the names at the head of every page of the desk.  The third is how long someone asking for a site is told to expect to wait; say what you can keep.  The next two are what the request form names for a site built from files.  The last is what the desk calls the person a site belongs to: **"Group leader"** unless you say otherwise, because not everyone who leads a group is the PI on a grant, and the form says so ("Research group leaders and PIs").  It is a label beside a name, so it is 40 characters at most.  Give any of them as `""` to go back to the platform's own words.  Until the first two are set, the desk shows its own site's title and tagline.

**What one person can do to the desk, and cannot.**  Anyone who can sign in to the desk can post requests to it, and the host assumes some will post a great many.  Each person has three read in a run; more than that at once are removed unread, and the record tells them so.  Other people's requests wait their turn and are never dropped to make room.  The host does only so many holds, invitations, takings-off and welcomes in an hour, whoever asks, and counts them from its own tally (`/var/lib/research-web-hosting/desk-tally.json`).  You are told of each thing the desk carried out; of refusals you are told together, at most once in ten minutes, and each is in the desk's record and in `journalctl -u research-web-hosting-desk`.

**Letting people in to ask.**  As a host is first set up, only people you have given an account can sign in to the desk, so someone with no site yet cannot ask for their first there.  To open it:

```bash
sudo host-prepare --desk-open-to any                  # anyone the campus sign-in knows
sudo host-prepare --desk-open-to example.edu          # only addresses ending so
sudo host-prepare --desk-open-to nobody               # shut again
```

**How wide "any" is.**  As wide as your sign-in service, and no narrower.  Where that service is your own campus's, it is your own people.  Where it is a federation that many institutions sign in through, it is everyone at every one of them, and anyone a member lets register.  Give address endings unless you are sure which you have.  An ending is tested on the address the sign-in service sends.  A service that says an address was not checked is refused; one that does not say either way is taken at its word, because many campuses' services never say.  `launch-check` tells you which way the door stands.

Someone who comes in this way is given a reader's account on the desk the first time they sign in, under the name the sign-in service gives.  They are shown a welcome, the form and their own requests, and nothing about anyone's site.  It is the one kind of account on this platform that you did not make: the sign-in service decides it.  Shutting the door again stops new ones; it removes nobody.

## List a group's site that is hosted somewhere else

A research group whose site lives elsewhere belongs in the directory beside the ones hosted here.  It is printed under its unit like any other, with a small mark, "hosted elsewhere", and a link that goes straight there.

```
sudo site-listings                       # every listing
sudo site-listings --add https://group.example.org/ --name "Coastal Sediments Group" \
                   --unit geo --owner pat@example.edu --expires 2027-08-30 \
                   --line "How estuaries move sand." --ref HELP-20417
sudo site-listings L3 --line "A new line under the name."
sudo site-listings L3 --address https://new.example.org/ --expires 2028-01-15
sudo site-listings L3 --expires 2028-08-30   # its domain was renewed, and you looked it up again
sudo site-listings L3 --confirmed            # you opened it today and it is still the group's
sudo site-listings --add https://... --name "..." --unit geo --owner pat@example.edu --expires 2027-08-30 --ask-owner
sudo site-listings L4 --agreed               # its owner told you it is theirs; it goes in the directory
sudo site-listings --due                     # what the dates ask of you today
sudo site-listings L3 --remove
```

**You are the check.**  This is the one place where something a person asked for becomes a link on your institution's own directory, and nothing on the host fetches the address, when you add it or afterwards.  Before you add one, open it: is it the group's site, is it theirs, and is the person you are naming as its owner at your institution and answering for it?  

**When the owner is not the one who asked: `--ask-owner`.**  A student lists the site for their group's leader; a unit's web person lists one for a group in the unit.  The listing is in the leader's name, and the leader may know nothing of it.  With `--ask-owner` it is kept and **left out of the directory** until its owner has said it is theirs.

- Tell the owner it is there and who asked.  The host sends them nothing yet; that note is yours to write for now.
- When they have answered you, `site-listings L4 --agreed` puts it in the directory and writes that day down as the day it was found to be the group's own.  If it is not theirs, `--remove`.
- `last-night` asks about one that has waited thirty days.  Until then its dates ask nothing of you: it is not printed.
- It counts among its owner's five, and its address is taken, while it waits.
- Without `--ask-owner` you are saying the owner asked you themselves.  A request from the desk shows who asked and who it is for, and the line `site-requests` fills in carries `--ask-owner` when they differ.  The asker's page then says it goes in the directory when its owner has said it is theirs.

**The two dates, and why.**  What goes wrong with a listing is seldom the address on the day you add it.  It is a good address whose name lapses and is bought by somebody else, while your directory goes on linking to it.  Nothing on the host may look, so a listing carries two dates that you write down, and the host reads them back to you in time:

- `--expires` is the day the registration of the address's domain runs out.  Look it up while you have the site open: the registry for the name's ending shows it, through an RDAP or whois lookup of the registered name (for `group.example.org`, that is `example.org`).  It is needed to add a listing, and again when the address moves to another name.
- `last-night` says so thirty days before that day, and every morning after.  **Past the day, the listing is left out of the directory.**  It is kept, not removed.  Open it; if it is still the group's and the name was renewed, give it the new day and it is back within the hour.
- A year after you last looked at one, `last-night` asks you to open it again.  `--confirmed` says you did, and that it is still the group's own.
- **Only the date takes a listing out; the yearly look never does.**  A name that changes hands while it is still registered stays listed until a person opens it and sees.  Nothing on the host opens a listed address, so that look is the only check there is.
- A listing made on 0.2.6, before listings had dates, stays in the directory and is asked for every morning until it has one.

These are a person's dates, not a check.  A name can change hands without lapsing, and a site can go bad on a name that is paid up.  Until something outside the host does the looking, the yearly look is the only one there is.

A name written in `xn--` form is shown to you as a reader's browser shows it.  Read it letter by letter: such a name can be made to look like another.

**What the address may be.**  `https`, at a name, and a plain path.  Not an address in numbers, not a port, not a question mark or anything after one.  Never a site on this host: those list themselves once launched.

**What else it needs.**  A unit that is in the tree (`site-tree` shows them), so the directory has a heading to put it under; a host with no tree has nowhere to list one.  The owner is a person, by address, and one person has at most five.  The name and the one line are the group's own words; the directory prints them as plain text.

**To leave one out without removing it,** put its address in the directory settings' `exclude` list, as you would a site's.

**Asked for from the desk.**  The request form has a third choice beside the two kinds of site: "Our site is hosted somewhere else: list it".  It asks for the group's name, the site's address, one line, where the group sits and whose it is.  Asking lists nothing.  It goes on the same list as requests for a site, and `site-requests` marks it:

```
sudo site-requests            # "(to be listed: hosted elsewhere)" beside it
sudo site-requests R14        # the request, what to check, and the site-listings line filled in
sudo site-requests R14 --listed L3
```

**A site to move here.**  Beside listing a site where it is, the form offers "Move it here, with our help".  The request is for a site and is answered like one, with `--approve` and then `--made`:

```
sudo site-requests            # "(to be moved here from elsewhere)" beside it
sudo site-requests R16        # where it is now, what they say it is built with, whether anyone can sign in, old links, a day
sudo site-requests R16 --approve --say "We will copy it over the week of the 11th."
sudo site-requests R16 --made sediments.example.edu
```

Everything in it is the asker's word.  Open the address in your own browser before you plan anything: nothing on the host does.  The page tells the group that their old site keeps running until its owner says the copy here is right, and that links to the old address are pointed here only then; `--made` says the copy is at its new address, and nothing more.  If the old address is not the institution's own, only its owner can point it here, and they will want to be told what to ask for.

**Someone who asks to look after a unit's sites.**  This is a request about a person, not a site: a department's web person, a college's communications office.  It is for people whose work is supporting a unit.  Someone helping one group is invited onto that group's site by its owner.  The desk's door for this is for people who have nothing here yet: the host refuses the ask from anyone already on a site, and a support person who also has a site of their own is named by you, with `site-tree --staff`.

```
sudo site-requests            # "(asks to look after this unit's sites)" beside it
sudo site-requests R15        # who, which unit, their one word for what they are there for, what they wrote
sudo site-requests R15 --yes                 # names them at once, as site-tree --staff does, and they are told by mail
sudo site-requests R15 --yes --label comms   # with another word than the one they offered
sudo site-requests R15 --no                  # no words: they are shown that the answer was no
sudo site-requests R15 --other               # they meant a site of their own: they are shown that form again
```

Check that it is their work before you say yes: the host cannot.  If they cannot be named (the unit is gone, the tree cannot be read), nothing is changed and the request still waits.

**Where such a request comes from.**  Someone who signs in to the desk and has nothing there is asked which brings them: a site for their group, or looking after a unit's sites.  The second asks for the unit, one word for what they do there and a short note.  Nobody types an address: who is asking is whoever signed in.  You are told by mail, with the day the host first heard of that account, and the unit's leads are written to as well.  The note is on the page and at the host, never in a letter.

- **The second door is drawn only for an address that is your institution's own.**  Say which those are: `sudo host-prepare --sign-in-domains example.edu,med.example.edu`.  Each is matched whole.  Left unset, the endings `--desk-open-to` lists are used.  With neither, or with the desk open to `any`, nobody is offered that door and the host refuses the ask; you name people at the host.
- **One request at a time for one person.**  Asking again while the first waits takes its place, and nobody is written to a second time.  A person asks three times in a day at most, and the host reads sixty such asks in a day.
- **A lead over that unit can answer from the desk, and so can you, with the lines above.**  The first answer stands.  A lead presses one of three buttons and types nothing but, with a yes, one short word.  A lead never answers their own request.

**A lead's yes names nobody for a day.**  What you do at the host counts at once; what a lead does at the desk waits.

- **The yes is a naming asked from the desk.**  The person who asked is written to ("you asked, and the answer is yes; if you did not ask, tell the hosting team"), so is the lead whose yes it is, and so is every other lead over the unit.  You are told by mail.  It is in `sudo site-tree --named-from-desk --since YYYY-MM-DD` as "waiting".
- **Any of them can take it back before it counts.**  A lead, with "Take back" on their page.  You, with `sudo site-tree --cancel ADDRESS --on CODE`.  The request then ends as a no.
- **It counts within the hour after the day is over.**  The desk's own job names whoever is due each time it runs, and it runs hourly and whenever something is asked.  Nothing else has to be run.
- **A no and "a site of their own" close the request at once.**  The person is told by mail, and is not told who answered.
- **A lead can take off anyone on their units who is not a lead**, at once, with "Take off".  The person and the other leads are written to, and you are told.  Who was taken off and by whom is kept: `site-tree --named-from-desk` lists it, with the line that names them again.
- **Only you make a lead, and only at the host.**  Nothing on the desk does.
- **Limits, for the whole host:** twenty answers an hour, and twenty takings back or off an hour.  Past either, the page says so and you can do it at the host.
- **One letter of a kind to one person in a day** holds here too.  A lead who says yes to two people in a day is sent their own "you said yes" letter for the first only; the second is held back and `last-night` says so.

**The letters the host sends after something asked at the desk are counted.**  At most forty in an hour across the host, and one of a kind to one person in a day.  A letter over either is not sent, and `last-night` says who was not told and why.  That many asks in an hour is worth a look: `site-tree --named-from-desk --since YYYY-MM-DD`.  What you do at the host yourself is not counted.

- **You are the check.**  The address in a request is the asker's words: the host has read that it is shaped like one a listing takes, and nothing has opened it.  Open it yourself, see that it is that group's own site, check the person it is said to belong to as for any request, and look up the domain's date.
- **Then list it** with the line `site-requests R14` prints, adding the unit's code and the date.  `--ref R14` keeps the request's number on the listing.
- **`--listed L3` closes the request.**  It is refused unless L3 has the request's address and the request's owner, so a slip between two requests cannot close the wrong one.  The asker's page then says Listed, with the day.
- `--question` and `--decline` work as for any request.  The same address cannot be asked for twice while one request for it is open, and a site on this host is refused: it lists itself.

Where your institution takes requests on a form of its own (`host-prepare --requests-at`), this follows the same rule as a request for a site: only the people named with `--asks-for-others` have the form.  `--ref` keeps the ticket's number either way.  The owner cannot yet change a listing from their own page.

## Give a site a new address

Choice 4.  The new address has to reach this host first.  Say yes to keeping the old address unless it was never public: visitors arriving at the old one are sent on to the same page at the new one.

A site that is on hold cannot be renamed until it is released.

## Put a site on hold, close it, or release it

Choice 5.  This is for the day something is on a site that should not be there.

- **On hold.**  Visitors get a holding page.  The site's own people can still sign in, are shown your reason on every page of their dashboard, and can put it right.  They cannot lift the hold themselves.  While they are signed in they see the site exactly as it is, pictures and all; nobody else sees any of it.
- **Closed.**  The site answers nobody at all.  Use this for a site that has been broken into, or whose owners are not acting.
- **Campus only.**  The softer step, for a site that should stay in use on campus while the wider internet waits.  Someone on the networks your host names gets the site exactly as it was.  Everyone else gets one short page and "try again later", whatever they ask for; the page says the site can be reached only from the campus network for now, and does not say why.  The site's owners see your reason on their dashboard.  It works for a site of plain files too, which an ordinary hold does not.  It is not among the choices: type `sudo site-hold lab.example.edu --campus-only --reason "..."`.
- **Release.**  Puts the site back exactly as it was, whichever of the three it was.

You are asked why.  Write the reason as a sentence the site's owners can act on: "The photograph on the People page has to be replaced" is useful; "content issue" is not.  You are also asked who requested it, if that was not you.

**Nothing here sends anyone a message.**  Placing a hold and telling the owners are two jobs.  Do the second one yourself, straight away.

Nothing is deleted by a hold, and a held site stays held through the nightly jobs, a restore, and a rebuild of the host.

**Campus only leans on the networks the host names.**  They are the ones given to `host-prepare --admin-networks`, the same list the sign-in page goes by.  On a host that names none, everyone would count as on campus, so `site-hold` refuses and says what to run.  It refuses as well on a host behind a front door it has not been told to believe (`--front-door`), where every visitor looks like the front door.  `host-prepare` will not take the last network away while a site is campus only: it says which sites, and changes nothing.  Release each first, or put it on hold or close it.  If the list is emptied some other way, a campus-only site turns everyone away, campus included; it is never opened to everyone.  `site-hold --list`, `site-hold --sync` and the end of a `host-prepare` run each print a line starting `CHECK:` that names the sites.  Name the networks again, or put each site on hold, close it or release it.

**A cache in front of the host can undo campus only.**  The web server decides by the visitor's address, each time it is asked.  A front door that keeps copies of pages, by address alone, can hand someone off campus a page it kept from someone on campus, and the host is never asked.  A plain load balancer keeps nothing and this does not arise.  Before a campus-only site holds anything that must not be seen, see that what is in front of the host keeps no copies, or keeps none for that site.

When you place it from a host that is itself on those networks, the command cannot ask as an outside visitor would and says so; ask for the front page from off campus and expect 503.

## Remove a site

Choice 6.  If the site's people are taking their work with them, make them a take-away copy first (choice 9).  You are asked whether to keep one last backup (say yes) and then to type the site's address again.  The second typing is the safety catch: if the two do not match, nothing is removed.

The summary says where the final backup is and prints the two commands that bring the site back.  Paste those into the ticket.  Nothing prunes these backups; your team decides how long departed sites are kept.

## Switch a plugin or theme off everywhere

Choice 7.  This is for the day a vulnerability is announced and no fixed version exists yet.  You need the plugin's or theme's short name, which is the last part of its address on WordPress.org.

Nothing is removed.  On every site the plugin simply stops loading, and site owners see your reason on their dashboard.  So does everyone on the desk who looks after a site that had it.  Write the reason for those readers: what is switched off and until when, not how the fault works.  "Allow one again" puts everything back.

Switching a theme off changes how every site using it looks until it is allowed again.  Keep that for the serious cases.

## Check that every site is in order

Choice 8.  The host does this by itself every night.  Run it by hand after restoring a site from a backup, or when something looks off.

Answer no to only report what is out of place.  Answer yes to put it right.  It only ever tightens: it does not touch pages, people, themes or plugins.

## Make a take-away copy of a site

Choice 9.  This is for the day a group is leaving, or simply asks for what is theirs.

A site's owners cannot export their own content: WordPress keeps that for Administrators, and owners here are Editors.  So you make the copy for them.  It is one zip file that needs nothing from this service to be useful:

- every page and post as a file they can simply open and read: a web page for a browser and Markdown for a text editor, with pictures showing, so nobody has to set up a WordPress to get their words out
- every page, post, menu and comment, drafts included, in WordPress's own export format
- every picture and document they uploaded
- a note of the theme and plugins, so the site can be rebuilt to look the same
- a read-me in plain words: what is there, what is not, and how to bring it into WordPress somewhere else

For a static site it is simply the files.

Accounts, passwords and the site's settings file are never in it.  Scripts and hidden files found among the uploads are left out, and the read-me lists them.

The command prints where the zip is.  Only root can read it, because it holds drafts and private pages.  **Getting it to the owners is your job**, by whatever means your institution uses to hand someone a file, and so is deleting it afterwards.  Nothing prunes these.

It changes nothing about the site, so it is safe to run on a live one.  It does ask the site to draw every page once, as if one visitor had read them all; a plugin that counts each showing of a page will count that.  If a page cannot be drawn the command says so and the read-me names it; that page is still in the export file.  **Hand it over while the site is still running, not on its last day.**  WordPress's importer fetches pictures from the old site as it imports; once the old site is gone the pictures still travel in the zip, but the new site's media library has to be rebuilt by hand.  The read-me inside tells the owners the same.  Make the copy before you remove a site: the final backup that removal keeps is for restoring onto this platform, and is no use to someone who has left it.

## The desk, for people without a shell

If your host has a desk, the people who look after sites have their own page: they sign in to the desk site and open "Sites" in its dashboard.  They see their sites as an outline of your units.  Each site shows who runs it, when it was last edited, whether it is in view, how much space it has used, and anything the night's check said about it.  An Editor there can ask for a hold or the release of a hold they asked for.  The host acts within a minute and shows what it did on the same page.

Giving someone that page is two steps.

1. **An account on the desk site.**  Choice 3 above, on the desk site, "something else": Editor to ask for holds, Subscriber to look only.  Never Administrator.
2. **A place in the tree**, which decides what they are shown:

   ```
   sudo /opt/research-web-hosting/bin/site-tree --staff pat@example.edu --on eng
   ```

   Add `--label web` or `--label it`, or whatever one word your institution uses, to say what the person is there for.  When a unit has one person who answers for it, say so with `sudo site-tree --lead pat@example.edu --on eng`, and say it again each year: the tree keeps the day and reminds you when a year has passed.  A label and a lead are shown beside the name and change nothing about what anyone sees.

   Use the same address in both steps.  `eng` is a node: a college, a department, any level with someone responsible for the sites under it.  `top` is the whole host; put your own web team there.  `sudo site-tree` on its own shows the tree, every site under each node, and who is named where.  `sudo site-tree --who pat@example.edu` shows exactly what one person sees.

Until you name the first person, everyone with a desk account sees every site, as on a host with no tree.  **From the moment you name one person, everyone on the desk sees only what names them**, and a desk account named nowhere sees nothing.  So name your own team on `top` first.

Making the nodes is a job for the day you set the desk up:

```
sudo /opt/research-web-hosting/bin/site-tree --node eng --name "College of Engineering"
sudo /opt/research-web-hosting/bin/site-tree --node ece --name "Electrical and Computer Engineering" --under eng
```

If your institution already keeps a list of its units, do not type them in.  Read the list in, dry first:

```
sudo /opt/research-web-hosting/bin/site-tree --load units.yaml --dry-run
sudo /opt/research-web-hosting/bin/site-tree --load units.yaml
```

The file is a list of units, each with an id, a short code, a name and the id of the unit above it; `/opt/research-web-hosting/units.example.yaml` shows the shape, and anything else a unit says is not read.  The dry run prints every node it would make, rename or move and changes nothing.  A file with one thing wrong in it changes nothing either, and every fault is listed.  Nodes the file does not have are left as they are, and so is everyone named on any node: the list says what the units are, never who looks after them.  Read it in again whenever the list changes.

A site lands in the unit its account name starts with (`ece_voltlab` is in `ece`), so most sites need nothing more.  For one that belongs elsewhere, say so when you make it (`new-site ... --under CODE`) or afterwards (`site-tree --place ADDRESS --under CODE`).

**Once the tree has nodes, a unit comes from the tree.**  `new-site` refuses an account whose unit is not a node, and says so before it makes anything: `chme_voltlab` is a typing mistake, not a new unit.  An account with no unit in its name is refused too, unless you say `--under top`, which is where the hosting team's own sites go.  The one-command tool asks which unit instead of refusing.  `site-tree` lists any site already on the host whose unit is not a node, and `launch-check` holds the host "not ready" until each has been placed.  Load your units before the first research group's site, not after.

**What each line on the desk is about.**  Every line starts with its dial: Security, Backups, Updates, The site itself.  Those four are the host's own.  If your institution already runs something that checks pages (accessibility, broken links, spelling), its results can be a dial too, in your words:

1. Name the dial in `/etc/research-web-hosting-dials.json`: what it is called, and what "fine", "look at" and "needs someone" say.  Copy `/opt/research-web-hosting/dials.example.json` and change it.  The same file switches on Content freshness, by saying how many days without an edit is too many.
2. Have whatever runs your checker leave one file a night in `/var/lib/research-web-hosting/dials/`, named for the dial (`accessibility.json`), owned by root, with a state and a number for each site.  The [platform notes](../platform/README.md) give the shape.

The desk picks both up within the hour.  If a dial stops being filled, the rows go quiet on it and the head of your own desk page says which dial has gone silent; nobody is shown last week's reading as today's.

**If the host reports that the desk failed** and says the tree of units cannot be read, someone edited `/etc/research-web-hosting-tree.json` by hand and left it broken.  The desk has not opened up: it refuses every request and shows everyone the lists it last wrote.  `sudo site-tree` says what is wrong.  Put the file right and run `sudo desk-refresh`.  Do not move the file aside to get going again; with no file the desk shows every site to everyone on it.

**If the head of your own desk page says an account's address changed**, and nobody on the hosting team changed it, treat the desk site as broken into: close it (choice 5) and look.  Nothing on the desk site is able to change an address.

**After a desk site was broken into, look at who was named through it.**  A hold placed by an intruder ends when you release it.  A person they had named on a unit would go on seeing that unit's sites after the desk was clean.  `sudo site-tree --named-from-desk --since 2026-12-01`, with the day the trouble began, lists everyone named from the desk since, everyone still waiting, everyone a lead took off and every naming taken back; the same line with `--undo` takes off those it named and lets the waiting go.  Both also read the requests to help: the listing shows everyone who asked at the desk since that day and has no answer that counts, and the undo closes each as a no, so none is left on a lead's page for an honest lead to say yes to.  Whoever really asked can ask again.  The rightful ones are named again by their leads, or by you.  People you named at the host, and every lead, are left alone: the desk can never make a lead, and someone you have since made a lead is yours.  Read the lines that begin `LOOK:`.  Each is something the undo would not decide for you: a person named from the desk who leads now, or a person taken off, with the line that names them again.  An intruder who took a real team off has left you that list to put it back from.

The listing ends with **everyone who first signed in to the desk since that day.**  The desk tells the host each time it gives someone a reader's account, and the host writes each one down as it arrives, with its own clock, in `/var/log/research-web-hosting/hellos.log`.  That file is root's alone and is only ever added to, so a desk that was broken into cannot afterwards take a line out of it.  Nor can it fill it: a line holds an address, the host's time and the desk's, and nothing else the desk sent.  The file is rotated monthly and a year is kept (`/etc/logrotate.d/research-web-hosting-hellos`); the listing reads the kept months too.  On a morning after the desk filled its runs with requests, `last-night` says so and how many first sign-ins it reported: that many new people at once is worth this listing.  It is what the desk said, not proof that anyone signed in: an intruder who made an account had to say so, or the account has no line here at all.  Read the two halves against each other: someone named from the desk whose first sign-in is on or after the day, or who has none, is the one to ask about.  Nothing is undone about a sign-in; a reader's account stands nowhere.

Setting a desk up in the first place is in the [platform notes](../platform/README.md).

## Launch a site

Choice 10.  A new site asks search engines to stay away and is left off the directory of sites.  Launching it changes both.  Do it when the site's group tells you they have been through the guide's launch checklist; they cannot do it themselves, because they are Editors and WordPress keeps this setting for Administrators.

The same choice takes a launch back.  That hides nothing: the site still answers anyone who has its address.  To take a site out of view, put it on hold (choice 5).

## Once a year

Four things, about an hour together.  Nothing on the host reminds you yet, so put them on a calendar the day the host goes into service.

1. **Compare the backup key's check with the envelope.**  `sudo backup-key status` prints a short code, `check XXXX-XXXX-XXXX`.  The same code belongs on the outside of the sealed envelope that holds the recovery sheet; if nobody wrote it there, write it there now.  Compare the two without opening the envelope.
   - **The same:** the envelope holds this host's key.
   - **Different:** it holds some other host's key, or an earlier one.  Stop and find out which before anything else, because every backup made since is locked with a key that is in no envelope.
   - **A copy kept anywhere else**, such as a password manager, is compared the same way.  A flash drive in the envelope is a convenience: everything on it is on the paper.
2. **Bring one site back from the paper.**  The code proves which key is in the envelope.  It does not prove the sheet inside can be read, or that the sheet alone is enough.  Only a restore proves that: on another machine, with a copy of the sheet and nothing else, bring one site back.  The steps are in the [template notes](../templates/proxmox/README.md#rebuilding-a-host-from-its-backups).  `launch-check` says the same thing every time it is run, and this is the day to do it.
3. **Read the list of sites for the ones nobody is looking after.**  Under choice 1 of `sites`, "the longest untouched first" sorts by when each site was last edited, and "one site in full" names its people and when each last accepted the terms.  Everyone is asked to accept once a year, so an owner whose last acceptance is more than a year old has not signed in since.  Ask them, or ask their unit.
4. **Run `sudo launch-check` and read it as if for the first time.**  Settings drift: a sign-in service is renamed, a mail relay moves, a network range changes.  Anything it calls unsettled that was settled a year ago is the thing to chase.

## What is not on the list

These are deliberately left to someone who knows the host, because each one deserves a moment's thought:

- **Restoring a site from a backup.**  The command is printed when a site is removed, and in the [platform notes](../platform/README.md).
- **Connecting a site to campus sign-in, or disconnecting it** (`site-sso`).
- **Changing how the host itself is set up**: which networks may reach the dashboard, when the maintenance window is, where failures are reported (`host-prepare`).
- **Rebuilding the whole host.**  The steps, and how long they took the one time it was done, are in the [template notes](../templates/proxmox/README.md#rebuilding-a-host-from-its-backups).  Keeping a second host ready to take over is [its own page](a-second-host.md).

## What this has been through

Every choice above but the last was run through `sites` on the reference host, by typing the answers: a site added with starter pages and an owner, a second person added, the site held and released, a removal refused because the address was typed wrong the second time, and then the site removed.  The dry run showed each command and ran none.  Launching was proven by running its command directly, and has not yet been typed through `sites`.

It has not been put in front of someone who has never seen the host.  That is the test that matters, and the first person to run it will find the questions that are less plain than they looked to the people who wrote them.
