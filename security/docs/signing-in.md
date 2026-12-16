# SIGN · Signing in

**State** built · **Checked against** `908f04d` · 12 December 2026

## Objective

A stranger is kept from every sign-in page.  One site's owners are kept from every other site.  A person is kept apart from somebody later issued their old email address.  And the hosting team never holds anybody's password.

## Controls

| ID | Control |
|---|---|
| SIGN-1 | **The campus sign-in, and nothing else.**  Each site is registered with the sign-in service as its own client with its own secret.  The settings are written where no dashboard can change them.  From then on passwords are off on that site: no password form, no reset by email |
| SIGN-2 | **A new site is connected before it is finished,** so it never has a day with passwords on, on a host already set up for the campus sign-in.  A site made before that was not connected, and the nightly report names each one still on passwords, with the command that connects it |
| SIGN-3 | **The site decides who may sign in.  The sign-in service only says who someone is.**  A person gets in if the site has an account carrying their campus email address, and gets that account's role.  Signing in never creates an account.  No group in any outside service grants anything |
| SIGN-4 | **An account is tied to a person, not to an address.**  The first sign-in ties the account to that person's campus identity, and only if the sign-in service vouches that the address is verified.  After that, a different identity arriving with the same address is refused, because addresses get reissued |
| SIGN-5 | **Removing someone ends their sessions.**  An account that wrote nothing, counted in the database across pages, posts, drafts, revisions, pictures and comments, is removed with them.  One that wrote anything is kept with no role, so what it wrote keeps its author |
| SIGN-6 | **No other way in.**  Application passwords and XML-RPC are off on every site ([RUL-2](platform-rules.md)) |
| SIGN-7 | **Guessing is counted across the whole host.**  Sign-in attempts are slowed per visitor.  Twenty failed or refused sign-ins in an hour, counted across all sites together, and the address is refused by every site for a day |
| SIGN-8 | **Optionally, the dashboard answers only on named networks.**  Readers notice nothing.  Editors need the campus network or its VPN |
| SIGN-9 | **Someone refused at a sign-in page from outside the named networks is shown a page that says so,** the platform's own or one the institution supplies, checked before it is installed |
| SIGN-10 | **Only the host sets the address on an account, on every site.**  An account's address is how the host knows whose it is.  Whatever way WordPress is asked to save an account, an existing one keeps the address it has; the host's own command line is the one hand let through.  A person's name on their group's site stays theirs to set |
| SIGN-11 | **An account with no role is nobody, on every site.**  However it came by its cookie, WordPress is told there is no signed-in person.  A sign-in as such an account ends there: its sessions are destroyed, its cookies cleared, and it is shown one sentence saying the site's owner took it off.  The refusal is a signal the hosting team can watch for.  This is in every site's rules, not the sign-in plugin's, so it holds on a site with passwords too |
| SIGN-12 | **Nobody signs in to a site as the host's own account, on every site.**  Every site is installed with one Administrator for the hosting team, whose password nobody holds, carrying the host's support address.  Through the web that account is never the current user, however it came by its cookie, and a sign-in as it ends there: sessions destroyed, cookies cleared, one sentence, and a signal.  The host's command line still acts as it.  The support address should be one nobody can sign in with as well, and the setup instructions say so |

## Tests

*How to read the table.*  **Stood as** is where the test was made from: P-1 a stranger; P-2 an owner of one site; P-3 code inside one site; P-4 one site's account, at a shell; P-5 someone with a desk account; P-6 whoever holds the backups' storage; P-7 a service the host relies on; P-8 root; P-9 a proposer; P-10 a newcomer at an open door ([all ten](system-description.md#where-an-attacker-stands)).  **Run** means somebody did it and looked at what happened.  **Read** means the code was read and nothing was executed, which is the weaker claim.  "The builder" is the AI agent that wrote the control, and "the finder" the AI agent whose job is to break it ([how it was assessed](assessment.md)).

Made against a development stand-in for a campus sign-in service, in a real browser, by the building agent unless a line says otherwise.

| Test | Stood as | How | Result |
|---|---|---|---|
| The site's owner signs in | P-2 | Run | In, with one click |
| A person with no account on the site; the owner of another lab | P-2 | Run | Both turned away |
| A correct password on a connected site, and on an unconnected one beside it; password reset on the connected one | P-1 | Run | Refused; accepted; refused |
| An account whose recorded identity is swapped for a stranger's | P-2 | Run | Refused until the hosting team deliberately released the tie |
| A removed person signs in | P-2 | Run | Before `c897ad9`: a dashboard that refused them everything, and a session, which is [F-31](findings.md).  After: turned away with the sentence, no cookie |
| With SIGN-8 on, requests carrying forged headers claiming an allowed address | P-1 | Run | Refused |
| A forged sign-in cookie presented to a site on hold | P-1 | Run, by the attacking agent | Changed nothing |
| A throwaway site taken through its whole life on a host set up for sign-in: created already connected, renamed, repaired after its sign-in plugin was switched off, removed | The hosting team | Run | At each step the sign-in service knew what it should and had forgotten what it should |
| SIGN-10: a person changes their own address, seven ways: by name and by number, two verbs, capitals only, with another field beside it; an Administrator changes someone else's | P-9, P-2, the hosting team's own account | Run, by the attacking agent, in a throwaway site with the rules loaded.  Run in a real browser by the builder | The address stayed as it was every time; the other field was saved |
| SIGN-11: a removed account, and one given a role that does not exist, present cookies made while they had one, at the REST interface and the dashboard; the removed one tries an application password and its own password.  An Editor's cookie alongside | P-9 | Run, by the attacking agent, in a throwaway site with the rules loaded | Both refused with their cookies; the application password refused; the password sign-in ended in the sentence with every cookie cleared and no session left; the Editor's cookie worked |
| SIGN-12: a person whom the sign-in service vouches for under the host's support address signs in to a connected site.  Before `908f04d` and after.  An Editor on the same site signs in afterwards; the host's command line acts as the account | P-2 | Run, by the builder, in a throwaway site at home.  The rules read by the finder | Before: the site's dashboard as its Administrator, with users and plugins, which is [F-36](findings.md).  After: the sentence, a 403, no session and the signal; the Editor in as before; the command line unchanged |
| SIGN-2: a WordPress site on a host set up for the campus sign-in, whose settings file was never connected | The hosting team | Run, by the builder, in the nightly check's tests; read by the attacking agent | Named in the nightly report with `site-sso` and its address.  A site switched off on purpose is named the same way, and left alone |
| SIGN-5: what counts as having written something, run with the removal's own count | The hosting team | Run, by the attacking agent | An account whose only traces were an empty draft from opening the dashboard and an agreement it had recorded counted as having written nothing, and was removed; see SIGN-L7 |

## Limits

- **SIGN-L1.  It has only met a stand-in.**  Not an institution's real sign-in service, with its own claims, its own outages and its own idea of what "verified" means.
- **SIGN-L2.  A second factor is the sign-in service's business.**  The platform inherits whatever the campus requires and adds nothing.
- **SIGN-L3.  Leaving the university does not remove anyone.**  Somebody has to take a name off the site's list.
- **SIGN-L4.  The network limit is narrower than it feels.**  One address under the dashboard stays open, because WordPress serves signed-out visitors through it.  The interface the editor saves through is a different address, and is not covered.
- **SIGN-L5.  Whoever can register a site with the sign-in service holds a real key.**  That credential lives in one root-only file on the host.
- **SIGN-L6.  A name on a group's own site is free text.**  A person can call themselves anything there, the hosting team's name included.  It is their byline; no list of the host's reads it back, and the desk does not show it.
- **SIGN-L7.  Removing an account forgets which person it was.**  The count of what an account wrote looks at pages, posts, revisions, pictures and comments.  A plugin that records who did something by account number, such as who recorded a person's agreement to be listed, is not counted.  After removal that record names an account that no longer exists, and nothing on the site says whose it was.  The host's record of who stood where keeps the address; it does not keep the account number beside it.
- **SIGN-L8.  The host's own account is known by its name.**  SIGN-12 looks for the account `new-site` makes.  An Administrator added to a site by hand under another name is not covered, though an Administrator appearing on a site is a signal the hosting team can watch for.
- **SIGN-L9.  Connecting a site made before the host's sign-in is a person's step.**  The nightly report says which ones; nothing connects them on its own, since a site may be on passwords on purpose.

## Where to look

`platform/bin/site-sso`, `shut-out-signal`, `new-site`, `rename-site`, `platform/mu-plugin/research-web-hosting.php`, `platform/fail2ban/`, `platform/nginx/limits.conf`.  Tests: `test_site_sso.py`, `test_terms_and_eppn.py`, `test_shut_out_signal.py`.
