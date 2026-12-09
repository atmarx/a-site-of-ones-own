# What the platform relies on

**Checked against** `91a0a92` · 7 December 2026

Each of these is outside the boundary this record describes.  The platform assumes it is honest and working.  The table says what each is trusted for, what it could do if it were wrong or taken over, and what the platform does to narrow that.

| ID | Relied on | Trusted for | If it were wrong | What narrows it |
|---|---|---|---|---|
| DEP-1 | **The campus sign-in service** | Who somebody is, and that their address is verified | It could sign in as any person who has an account on a site | The site's own list decides who has an account at all (SIGN-3).  An account stays tied to the identity that first used it (SIGN-4).  Nothing narrows a sign-in service that lies about that identity |
| DEP-2 | **The institution's mail relay** | Delivering the platform's own mail | The platform's notices do not arrive | The sender refuses any address outside its list before sending (OUT-3).  No site can reach the relay (OUT-1) |
| DEP-3 | **The page-view counting service** | The figures | Wrong figures.  And on the day a person takes a copy of its script, the script every counted page runs | Nothing it answers is run as code (OUT-6).  The script is the host's own copy (OUT-5).  The copy itself is taken on trust (OUT-L4) |
| DEP-4 | **A front door, where there is one** | Every visitor's address; carrying all traffic | It can claim any address, read everything, and take every site down | The host admits web traffic from it alone (NAME-6).  Nothing narrows the front door itself (NAME-L2) |
| DEP-5 | **The storage the backups are on** | Keeping what it was given | It can delete the backups, or roll them back | It cannot read or alter them unnoticed (BAK-2).  A rollback would not be noticed (BAK-L6) |
| DEP-6 | **The control panel** | Creating sites, setting their limits, making and restoring each backup archive, as root | Anything root can do | The nightly check puts back what a restore or a default undoes (ISO-10).  How it treats a site's folder has not been gone over (ROOT-L2) |
| DEP-7 | **WordPress, and each plugin and theme in the catalog** | Running as the site's account and nothing more | A flaw in one is a flaw in every site that runs it | The boundary between sites does not depend on any of them (ISO).  The nightly update, and the switch that turns one off everywhere (RUL-6, RUL-7) |
| DEP-8 | **The certificate authority** | Issuing a certificate for a name the host answers for | A site without a certificate | A closed site still answers its check (VIEW-5) |
| DEP-9 | **The operating system and its packages** | Keeping one account from another | The boundary between sites | Patching; this is the adopter's (ADO-2) |
| DEP-10 | **The institution's log collector, where there is one** | Keeping what it is sent, and showing it to the right people | Signals lost, or seen by the wrong people | A signal carries no names (WATCH-2), so what can be seen is limited.  Loss is not narrowed (WATCH-L5) |

## A weakness that is not ours

If building or testing this platform turns up a weakness in software other people also run, the people who maintain that software are told first and privately, and it is written about here only after they have had the chance to fix it.  So this record describes what the platform does.  It does not describe anyone else's defect, and at any given time it may be silent about one.
