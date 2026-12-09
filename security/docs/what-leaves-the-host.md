# OUT · What leaves the host

**State** built · **Checked against** `91a0a92` · 7 December 2026

## Objective

A site's code cannot use the institution's mail relay.  A page-view counting service cannot write into the pages it counts.  And as little as possible is kept about a visitor who reads a site or writes to one.

## Controls: mail

| ID | Control |
|---|---|
| OUT-1 | **No account but root may open a connection to a mail port,** whether or not the host has a relay at all.  A campus relay usually trusts a host by its address, and every site's code runs on that address, so the fence is on the way out of the host, by account |
| OUT-2 | **The rule looks only at the packet that opens a connection,** so it cannot disturb one a visitor opened |
| OUT-3 | **The platform's own sender runs as root,** sends through the one relay the host was told about, from one address, to a list of domains, and refuses anything else before it is sent |
| OUT-4 | **The rule is loaded by a unit of its own,** so a mistake in it cannot stop the host's firewall loading, and the readiness check reads what is actually loaded |

## Controls: page views

These apply where the host has its own counting service.

| ID | Control |
|---|---|
| OUT-5 | **The counting script is a file on the host's own disk:** a copy taken from the service once, with its checksum written down, and replaced only when a person says so |
| OUT-6 | **Each site answers two addresses for the service and nothing else:** the script, and one that passes the script's reports on.  Nothing the service answers is ever run as code, and whatever it answers is served as data and cannot be opened as a page |
| OUT-7 | **The visitor's browser talks only to the site it is reading.**  No cookie is set and none is passed along.  People who are signed in are not counted |
| OUT-8 | **The service is told the visitor's address as the web server settled it,** not as a header claims |
| OUT-9 | **A site's own code cannot reach the service.**  Only the web server's account can |
| OUT-10 | **Reports are limited per address** |

## Controls: messages from a contact form

| ID | Control |
|---|---|
| OUT-11 | **A site keeps what its form is sent in its own database,** where its owners can read it.  Nothing is mailed |
| OUT-12 | **The rules remove the address book** the form's companion would build from everyone who ever wrote in |
| OUT-13 | **The rules remove the writer's network address and the name of their browser,** which would otherwise be stored beside each message and shown to the site's owners |
| OUT-14 | **A few messages from one address in ten minutes, and a ceiling for the whole site in an hour.**  Each count is one statement that adds one and answers the new total, so messages that arrive together are each counted.  An IPv6 address is counted by its network |
| OUT-15 | **Where the host has been told how long messages are kept, older ones are removed each night.**  The number is the host's, because it is a promise made to strangers in a privacy notice, and not a setting of the site's |
| OUT-16 | **A take-away copy leaves the messages behind.**  The finished copy is searched for them before it is kept, and refused if any is there |

## Tests

*How to read the table.*  **Stood as** is where the test was made from: P-1 a stranger; P-2 an owner of one site; P-3 code inside one site; P-4 one site's account, at a shell; P-5 someone with a desk account; P-6 whoever holds the backups' storage; P-7 a service the host relies on; P-8 root; P-9 a proposer; P-10 a newcomer at an open door ([all ten](system-description.md#where-an-attacker-stands)).  **Run** means somebody did it and looked at what happened.  **Read** means the code was read and nothing was executed, which is the weaker claim.  "The builder" is the AI agent that wrote the control, and "the finder" the AI agent whose job is to break it ([how it was assessed](assessment.md)).

| Test | Stood as | How | Result |
|---|---|---|---|
| Hand a message to the relay from two sites' accounts and from the web server's own account | P-3, P-4 | Run | Refused |
| Root's sender, through the relay | The hosting team | Run | Delivered |
| A site opens a mail port on the host itself; a site reaches the servers it needs for updates | P-4 | Run | Refused; reached |
| The firewall restarted, then the host | — | Run | OUT-1 loaded again both times |
| A stand-in counting service that answers everything with a web page and a cookie | P-7 | Run | Answers served as a script and as data regardless; no cookie came through; headers in which a visitor named their own address arrived as nothing |
| The service's sign-in page and its list of sites, asked for through a site | P-1 | Run | "Not found" |
| Sixty reports at once from one address | P-1 | Run | Forty through, twenty refused |
| The host pointed at a stand-in offering a different script, marked as a web page, with a header asking the browser for wider reach | P-7 | Run, by the building agent on a rehearsal host | Every site went on serving the host's copy with neither, and the difference was reported |
| The form sent to by each of the five differently spelled addresses it answers at | P-1 | Run | Seven messages by each route left five kept |
| Seventy addresses sending one message each | P-1 | Run | Sixty kept |
| Eighteen at once from one address; eighteen from one IPv6 network; 135 in bursts | P-1 | Run, by the building agent on a rehearsal host | Five; five; exactly sixty, and one line on the host |

## Limits

- **OUT-L1.  Root is the whole exception to OUT-1.**  Anything that runs as root and can be talked into opening a connection is outside the fence.  The root tools were read for that, and none follows a redirect a site could send.  Read, not run.
- **OUT-L2.  Mail goes out unencrypted and without a sign-in to the relay.**  That suits an institution's own relay on its own network, and nothing else yet.
- **OUT-L3.  A site can still call out to the web.**  It has to, for updates.  A broken-into site can therefore send what it holds to somewhere else over an ordinary web connection.
- **OUT-L4.  The host's copy of the counting script is taken on trust.**  The tool that takes it can tell a script from an error page, and not a good script from a bad one.  It is fetched over an unencrypted connection.  A service that was already wrong on the day of the first copy, or on the day a person accepts a new one, is believed.  The checksum is printed so it can be compared with the release that was installed, and nothing makes anyone do that.  Nothing compares the service's script with the host's copy each night.
- **OUT-L5.  The changes behind OUT-2, OUT-5 and the exact counts in OUT-14 have run on a rehearsal host only.**  Each was run by the agent that made it, and re-read, not re-run, by the one that found the fault.
- **OUT-L6.  The page-view figures are the visitors' word.**  A report says which site it is for, and nothing checks that it came from there.  A count answers "is anybody reading this" and must never decide anything.
- **OUT-L7.  The form's limits are windows.**  Around the turn of a ten-minute window, or of an hour, up to twice the stated number can pass.  Someone with many networks can still spend a site's hourly ceiling and close its form until the hour turns; the site reports that to the host when it happens.
- **OUT-L8.  A count per address exists for a few minutes,** filed under a name made from the address with the site's own secret.  Someone holding both the database and that secret, which a backup does, could work an address back.
- **OUT-L9.  A removed message stays in backups** until those age out.

Findings against this family: [F-05 to F-10](findings.md).

## Where to look

`platform/bin/host-prepare`, `send-mail`, `counting-sites`, `site-export`, `launch-check`, `platform/mu-plugin/research-web-hosting.php`, `platform/nginx/`.  Tests: `test_send_mail.py`, `test_counting_sites.py`, `test_forget_messages.py`, `test_site_export.py`, `test_nginx_rules.py`.
