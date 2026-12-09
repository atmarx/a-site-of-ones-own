# NAME · Names, certificates and the front door

**State** built, except NAME-L5 · **Checked against** `acb6fa8` · 8 December 2026

## Objective

The host answers only for names the institution has approved.  And the host knows a visitor's real address, whatever the visitor claims it is.

## Controls

| ID | Control |
|---|---|
| NAME-1 | **A site's address is given, not taken.**  Each site gets its name by request, with its own DNS record made for it.  Nothing on the platform lets a site's owner add a name by themselves |
| NAME-2 | **A name the host does not know gets no answer.**  Not a default site and not an error page from somebody's lab: the connection is refused ([ISO-6](per-site-isolation.md)) |
| NAME-3 | **Who holds the certificates is the institution's choice, and both arrangements are supported.**  Either the host holds one certificate per site, asked for when the site is created and renewed by the host.  Or a front door the institution runs holds them, and the host is never reachable from the internet at all |
| NAME-4 | **Behind a front door, the host believes the front door, and only the front door, about who the visitor is** |
| NAME-5 | **Behind a front door, the hop between them stays encrypted** |
| NAME-6 | **Behind a front door, the host's firewall admits web traffic from the front door alone,** so nobody on the internal network can walk around it |
| NAME-7 | **A closed site still answers the certificate authority's check,** and nothing else ([VIEW-5](taking-a-site-out-of-view.md)) |
| NAME-8 | **A renamed site keeps its old address as a redirect.**  A link somebody printed still goes somewhere, and the old name does not fall free while the site still exists |
| NAME-9 | **A site is served with the certificates that stand above its own.**  A restored site can come back without them, and a browser that checks properly then refuses it.  The nightly check looks at every site, and so does the step after a restore.  What is missing is fetched from the address the certificate below names: a plain web address, no redirect followed, 64 KB at most counted by the tool itself, four steps up, and kept only if it is not a certificate already in hand, carries the name the one below says signed it, and did sign it.  The control panel then installs them.  The tool reads only the panel's own certificate folder, after following links |

## Tests

*How to read the table.*  **Stood as** is where the test was made from: P-1 a stranger; P-2 an owner of one site; P-3 code inside one site; P-4 one site's account, at a shell; P-5 someone with a desk account; P-6 whoever holds the backups' storage; P-7 a service the host relies on; P-8 root; P-9 a proposer; P-10 a newcomer at an open door ([all ten](system-description.md#where-an-attacker-stands)).  **Run** means somebody did it and looked at what happened.  **Read** means the code was read and nothing was executed, which is the weaker claim.  "The builder" is the AI agent that wrote the control, and "the finder" the AI agent whose job is to break it ([how it was assessed](assessment.md)).

| Test | Stood as | How | Result |
|---|---|---|---|
| With the dashboard limited to named networks, requests carrying three different headers that each claimed an allowed address | P-1 | Run | All refused.  The host believed the front door's account of the visitor and nobody else's |
| A name that is not a site | P-1 | Run | Nothing answered |
| A closed site asked for every kind of path | P-1 | Run | "Temporarily unavailable", except the certificate check, which answered as it should |
| A held site, through the front door | P-1, P-2 | Run | What an owner was sent and what a visitor was sent were each marked not to be stored |
| NAME-3, with the host holding the certificates: three sites made, each asked for from another machine with checking on; a renewal asked for by hand | The hosting team | Run, by the builder, on a host built for it, against a real certificate authority | Each trusted; the renewal came back whole |
| NAME-9: a site backed up, deleted and restored; then the nightly check | The hosting team | Run, by the builder, on the same host, twice | One certificate served after the restore and refused from another machine; found, repaired, three served and trusted |
| NAME-9's fetch, against a hostile authority: its own certificate served back, a body with no end, a redirect, an unrelated certificate, addresses of the wrong shape | P-7, and P-3 if a certificate could be planted | Run, by the attacking agent, in throwaway containers with no network, on an older and a newer fetching program | Refused after one request; cut off at once; not followed; refused; refused with no text of the certificate's in the message |

## Limits

- **NAME-L1.  A renewal the host makes by itself, weeks on, has not been seen.**  Certificates were asked for, and one renewed by hand, on a host built and thrown away in a day.  The first unattended renewal should be watched.
- **NAME-L2.  A front door is trusted completely.**  Whoever is named as one is believed about every visitor's address, sees all traffic, and takes every site down when it is down.  Name only proxies you control.
- **NAME-L3.  A front door that keeps copies despite being told not to** could hand an owner's view of a held site to a visitor.  The host marks the answers.  It cannot make the front door honour the mark.
- **NAME-L4.  The platform ships no web application firewall.**  If an institution wants one, it belongs in front of the host, and it should watch before it blocks.
- **NAME-L5.  Nothing watches a name after it is issued.**  A domain a group bought for itself can lapse and be bought by somebody else, and today the platform would not notice.  Self-service names, proof of who controls a name, and a nightly look at whether names are about to lapse are designed and **not built**.
- **NAME-L6.  NAME-9 asks whatever address a certificate names, an inside one included, and shows nothing of the answer.**  That is acceptable only while nobody but root can put a certificate in the panel's folder, which was read in the panel's source and seen on one host.  The day a site can arrive from a backup another host made, inside addresses should be refused.
- **NAME-L7.  NAME-9 has met one authority and two restores.**

## Where to look

`platform/bin/host-prepare`, `new-site`, `rename-site`, `nginx-site-include`, `platform/nginx/`; `playbook/certificates-and-front-doors.md`.  Tests: `test_nginx_rules.py`, `test_nginx_site_include.py`, `test_new_site.py`.
