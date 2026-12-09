# WATCH · Monitoring and logs

**State** built · **Checked against** `77aeb4b` · 9 December 2026

## Objective

The hosting team learns what it needs to keep a site safe, and nothing about what a site's people do there.  A security team can be shown what happened without the names of the people involved.  The platform knows when a lock is changed.  It does not know what anybody wrote, edited or read.

## Controls

| ID | Control |
|---|---|
| WATCH-1 | **The site tells the host,** in one line, when something changes how safe it is: a role set, added or removed; an account deleted; a plugin switched on or off; the theme switched; code installed or updated; the terms accepted; its form closed by too many messages.  A fixed list of kinds, and nothing else is accepted |
| WATCH-2 | **Every line is written twice.**  The *signal* (the event log) says what happened and on which site, and carries no names.  The *kept line* (the detailed audit log) is the same with the accounts involved added, stays on the host, is readable by root only, and is deleted after thirty days.  The two share an identifier, so somebody holding a signal can ask the hosting team for the kept line, and the hosting team can decide |
| WATCH-3 | **Each value has to have the shape that value has.**  Nothing with a space or an "@" passes, so nothing shaped like a person's name or address gets into a signal.  A site does not say which site it is ([ROOT-6](root-and-a-sites-files.md)) |
| WATCH-4 | **Where a change came from is recorded:** the host's command line, a dashboard, the nightly look, or the sign-in limit.  Site owners are Editors and cannot change roles, so a role change that came through a dashboard is either the hosting team doing something unusual, or somebody who should not be there |
| WATCH-5 | **A test fails if code is added that would record what a person wrote, edited or read** |
| WATCH-6 | **The host also looks for itself.**  Once a night it reads each site's files, asking the site nothing, for things that should never be there: a script among the uploads; one of WordPress's own files changed or added to; a plugin's files changed or added to, or, for one the host keeps from its own file, changed, missing or added against that file ([RUL-16](platform-rules.md)); a link where a folder should be; a settings file that is not as it was yesterday; and PHP code in a session file, where nothing ordinary puts any.  A session's name is never written down whole: it is the key to that visitor's session |
| WATCH-7 | **Whether the watching happened is itself reported.**  Each nightly job records when it last ran and when it last worked.  From those two numbers a monitoring system can tell a job that failed from a job that silently stopped running |
| WATCH-8 | **The platform sends none of this anywhere.**  It records it under one name.  Whether an institution points a log shipper at that name, and who then sees it, is decided on the institution's side of the line.  A site's own raw lines and the web server's record of visitors' addresses are not under that name |
| WATCH-9 | **The host's own figures are not served without the firewall that guards them,** and do not list the host's services |

## Tests

*How to read the table.*  **Stood as** is where the test was made from: P-1 a stranger; P-2 an owner of one site; P-3 code inside one site; P-4 one site's account, at a shell; P-5 someone with a desk account; P-6 whoever holds the backups' storage; P-7 a service the host relies on; P-8 root; P-9 a proposer; P-10 a newcomer at an open door ([all ten](system-description.md#where-an-attacker-stands)).  **Run** means somebody did it and looked at what happened.  **Read** means the code was read and nothing was executed, which is the weaker claim.  "The builder" is the AI agent that wrote the control, and "the finder" the AI agent whose job is to break it ([how it was assessed](assessment.md)).

| Test | Stood as | How | Result |
|---|---|---|---|
| Planted lines: one written by root, one from a site claiming to be a different site, one naming an event that does not exist | P-4 | Run | The first and third dropped.  The second filed under the site that really wrote it, with the claimed fields left behind |
| A role changed through a dashboard by a temporary administrator | — | Run in a real browser | The signal said it came from the web.  Only the root-only line named the two accounts |
| Each thing WATCH-6 is meant to catch, planted on the reference host | P-4 | Run | Each caught, one line each |
| WATCH-6, sessions: a session file holding PHP code planted beside an ordinary one, then both removed | P-4 | Run, by the builder, on a scratch site of the reference host | The first reported, its name cut short; the second not; the next look clean |
| A settings file changed by one of the platform's own tools | The hosting team | Run | Accepted only if the tool hands over what the file looked like before it started, and that matches what was remembered |
| Fifteen of the sixteen kinds of line made on the reference host and sent to a stand-in collector | The hosting team | Run, by the building agent | Thirty-two lines, each arrived once.  No raw site line left the host.  The line about a shut-out address carried no address |
| The stand-in collector stopped, lines sent, collector started | — | Run, by a third agent | With plain delivery, lines were lost.  With acknowledged delivery, all arrived, none twice |

## Limits

- **WATCH-L1.  The promise is that the platform adds no name to a signal.**  A site that has been broken into can still tell lies about itself in the few words it is allowed, and can stop reporting altogether.  The signals are a tripwire for the ordinary case.  WATCH-6 is the half that does not depend on the site's word.
- **WATCH-L2.  Themes are not compared with anything.**  Nobody publishes checksums for them.
- **WATCH-L3.  The nightly look is nightly.**  A file planted at breakfast is found the next morning.
- **WATCH-L4.  By default, nobody is told anything.**  A new host records failures and tells no one until the adopter gives it a way to.  The readiness check says so every time it runs.
- **WATCH-L5.  The collector was a stand-in.**  What an institution's own shipper does with a line it cannot send has not been asked.  Until it is, "nothing is lost" is not claimed.
- **WATCH-L6.  One kind of line has not been produced in a drill at all:** a change that honestly came through a dashboard, sent to a collector.  It is the alert that matters most on the first day.  The acceptance of terms was also not made, because the drill host had none.
- **WATCH-L7.  The platform's own work is most of the noise.**  Every command run as a site's account opens and closes a session, which is several hundred lines an hour beside a few dozen signals.  A query over host access that does not leave those out will not be read.
- **WATCH-L8.  Nobody has yet had to act on one of these for real.**
- **WATCH-L9.  The look at session files finds code as it would be run, not code written in another form.**  Text that only becomes code when a second fault decodes it on the way in passes the look.  No real session file has been looked at yet: no site on the reference host keeps one.

## Where to look

`platform/bin/event-collect`, `house-check`, `last-night`, `task-metric`, `notify-failure`, `vulnerability-feed`, `platform/mu-plugin/research-web-hosting.php`; `playbook/signals.md`.  Tests: `test_event_collect.py`, `test_house_check.py`, `test_task_metric.py`, `test_notify_failure.py`, `test_signals_guide.py`, `test_last_night.py`.
