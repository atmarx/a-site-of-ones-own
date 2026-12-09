# VIEW · Taking a site out of view

**State** built · **Checked against** `91a0a92` · 7 December 2026

## Objective

A site's visitors can be kept from the site for as long as it takes to put something right, without deleting it.  There are two states.  On **hold**, the site's own people still get in.  **Closed**, nobody does.

## Controls

| ID | Control |
|---|---|
| VIEW-1 | **On hold, a visitor gets a holding page and a "try again later" answer** for everything of the site's own: pages, feeds, the programming interface, what was uploaded, a loose file in the web root, and the files of its themes and plugins, so what is installed and at which version goes out of view too |
| VIEW-2 | **The web server serves nothing of a held site's own by itself.**  It cannot tell an owner from a visitor, and anything it could check a visitor could forge.  Every such request goes to WordPress, where the platform's rules know who is really signed in.  One of the site's own people gets the file, by a route that cannot be asked for from outside |
| VIEW-3 | **The site's people see the reason** for the hold on every page of their dashboard, and cannot release it themselves |
| VIEW-4 | **Closed, the web server alone answers every request with "temporarily unavailable",** the owners included.  WordPress is not consulted |
| VIEW-5 | **A closed site still answers the certificate authority's check,** and nothing else, so a site closed for a month does not come back with an expired certificate |
| VIEW-6 | **One root-only file holds the list,** with who asked and when.  It rides in the nightly backup, and a held site stays held through a restore |
| VIEW-7 | **What a held site sends is marked not to be stored,** so a front door that keeps copies has been told not to keep an owner's view |

Which state to use is the security decision.  A hold is for content.  For a site that has been broken into, close it.

## Tests

*How to read the table.*  **Stood as** is where the test was made from: P-1 a stranger; P-2 an owner of one site; P-3 code inside one site; P-4 one site's account, at a shell; P-5 someone with a desk account; P-6 whoever holds the backups' storage; P-7 a service the host relies on; P-8 root; P-9 a proposer; P-10 a newcomer at an open door ([all ten](system-description.md#where-an-attacker-stands)).  **Run** means somebody did it and looked at what happened.  **Read** means the code was read and nothing was executed, which is the weaker claim.  "The builder" is the AI agent that wrote the control, and "the finder" the AI agent whose job is to break it ([how it was assessed](assessment.md)).

| Test | Stood as | How | Result |
|---|---|---|---|
| A held site asked for its front page, a page, the feed, the sitemap, the programming interface, an uploaded file, a loose file, a theme's stylesheet, a plugin's files, and a file planted among the plugins | P-1 | Run | All "try again later" |
| A forged sign-in cookie presented to a held site | P-1 | Run | Changed nothing |
| The owners' route asked for directly; attempts to climb out of the site's folder through it | P-1 | Run | "Not found"; never served a file |
| The owner signs in to a held site | P-2 | Run in a real browser, by the building agent | One click, the reason on the dashboard, the front page fully styled.  Not served even to the owner: a script among the uploads, a hidden file, the settings file, anything outside the site |
| A release watched ten times a second | P-1 | Run | A stylesheet went from "try again later" straight to served, with no moment between |
| A closed site asked for every kind of path | P-1 | Run | "Temporarily unavailable", except the certificate check |

## Limits

- **VIEW-L1.  A hold is for content, not for a break-in.**  WordPress's own stylesheets and scripts are still served on a held site, because the sign-in page needs them before anyone has signed in.  So a file an intruder drops in WordPress's own two folders stays fetchable.  The nightly look at each site's files reports exactly that kind of file ([WATCH-6](watching-the-house.md)).
- **VIEW-L2.  A hold depends on the site's own WordPress.**  Somebody with the site's file access can undo that half.  Closing does not depend on it.
- **VIEW-L3.  The owners' route was read, not attacked, from the owner's side.**  The attacking agent had no account the test sites' sign-in would accept.  The route's checks were read line by line and the owner's experience was confirmed separately in a browser.
- **VIEW-L4.  The host cannot make a front door honour VIEW-7.**

Finding against this family: [F-01](findings.md).

## Where to look

`platform/bin/site-hold`, `nginx-site-include`, `platform/mu-plugin/research-web-hosting.php`, `platform/nginx/wordpress.conf`.  Tests: `test_site_hold.py`, `test_nginx_site_include.py`, `test_nginx_rules.py`.
