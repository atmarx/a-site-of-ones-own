# SIGN · Signing in

**State** built · **Checked against** `0823d8e` · 8 December 2026

## Objective

A stranger is kept from every sign-in page.  One site's owners are kept from every other site.  A person is kept apart from somebody later issued their old email address.  And the hosting team never holds anybody's password.

## Controls

| ID | Control |
|---|---|
| SIGN-1 | **The campus sign-in, and nothing else.**  Each site is registered with the sign-in service as its own client with its own secret.  The settings are written where no dashboard can change them.  From then on passwords are off on that site: no password form, no reset by email |
| SIGN-2 | **A new site is connected before it is finished,** so it never has a day with passwords on |
| SIGN-3 | **The site decides who may sign in.  The sign-in service only says who someone is.**  A person gets in if the site has an account carrying their campus email address, and gets that account's role.  Signing in never creates an account.  No group in any outside service grants anything |
| SIGN-4 | **An account is tied to a person, not to an address.**  The first sign-in ties the account to that person's campus identity, and only if the sign-in service vouches that the address is verified.  After that, a different identity arriving with the same address is refused, because addresses get reissued |
| SIGN-5 | **Removing someone ends their sessions,** and leaves what they wrote under their name |
| SIGN-6 | **No other way in.**  Application passwords and XML-RPC are off on every site ([RUL-2](platform-rules.md)) |
| SIGN-7 | **Guessing is counted across the whole host.**  Sign-in attempts are slowed per visitor.  Twenty failed or refused sign-ins in an hour, counted across all sites together, and the address is refused by every site for a day |
| SIGN-8 | **Optionally, the dashboard answers only on named networks.**  Readers notice nothing.  Editors need the campus network or its VPN |
| SIGN-9 | **Someone refused at a sign-in page from outside the named networks is shown a page that says so,** the platform's own or one the institution supplies, checked before it is installed |
| SIGN-10 | **Only the host sets the address on an account, on every site.**  An account's address is how the host knows whose it is.  Whatever way WordPress is asked to save an account, an existing one keeps the address it has; the host's own command line is the one hand let through.  A person's name on their group's site stays theirs to set |

## Tests

*How to read the table.*  **Stood as** is where the test was made from: P-1 a stranger; P-2 an owner of one site; P-3 code inside one site; P-4 one site's account, at a shell; P-5 someone with a desk account; P-6 whoever holds the backups' storage; P-7 a service the host relies on; P-8 root; P-9 a proposer; P-10 a newcomer at an open door ([all ten](system-description.md#where-an-attacker-stands)).  **Run** means somebody did it and looked at what happened.  **Read** means the code was read and nothing was executed, which is the weaker claim.  "The builder" is the AI agent that wrote the control, and "the finder" the AI agent whose job is to break it ([how it was assessed](assessment.md)).

Made against a development stand-in for a campus sign-in service, in a real browser, by the building agent unless a line says otherwise.

| Test | Stood as | How | Result |
|---|---|---|---|
| The site's owner signs in | P-2 | Run | In, with one click |
| A person with no account on the site; the owner of another lab | P-2 | Run | Both turned away |
| A correct password on a connected site, and on an unconnected one beside it; password reset on the connected one | P-1 | Run | Refused; accepted; refused |
| An account whose recorded identity is swapped for a stranger's | P-2 | Run | Refused until the hosting team deliberately released the tie |
| A removed person signs in | P-2 | Run | A dashboard that refused them everything |
| With SIGN-8 on, requests carrying forged headers claiming an allowed address | P-1 | Run | Refused |
| A forged sign-in cookie presented to a site on hold | P-1 | Run, by the attacking agent | Changed nothing |
| A throwaway site taken through its whole life on a host set up for sign-in: created already connected, renamed, repaired after its sign-in plugin was switched off, removed | The hosting team | Run | At each step the sign-in service knew what it should and had forgotten what it should |
| SIGN-10: a person changes their own address, seven ways: by name and by number, two verbs, capitals only, with another field beside it; an Administrator changes someone else's | P-9, P-2, the hosting team's own account | Run, by the attacking agent, in a throwaway site with the rules loaded.  Run in a real browser by the builder | The address stayed as it was every time; the other field was saved |

## Limits

- **SIGN-L1.  It has only met a stand-in.**  Not an institution's real sign-in service, with its own claims, its own outages and its own idea of what "verified" means.
- **SIGN-L2.  A second factor is the sign-in service's business.**  The platform inherits whatever the campus requires and adds nothing.
- **SIGN-L3.  Leaving the university does not remove anyone.**  Somebody has to take a name off the site's list.
- **SIGN-L4.  The network limit is narrower than it feels.**  One address under the dashboard stays open, because WordPress serves signed-out visitors through it.  The interface the editor saves through is a different address, and is not covered.
- **SIGN-L5.  Whoever can register a site with the sign-in service holds a real key.**  That credential lives in one root-only file on the host.
- **SIGN-L6.  A name on a group's own site is free text.**  A person can call themselves anything there, the hosting team's name included.  It is their byline; no list of the host's reads it back, and the desk does not show it.

## Where to look

`platform/bin/site-sso`, `shut-out-signal`, `new-site`, `rename-site`, `platform/mu-plugin/research-web-hosting.php`, `platform/fail2ban/`, `platform/nginx/limits.conf`.  Tests: `test_site_sso.py`, `test_terms_and_eppn.py`, `test_shut_out_signal.py`.
