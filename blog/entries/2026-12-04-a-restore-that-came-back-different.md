---
date: 2026-12-04 22:05
commit: 4c76802
---
# Testing a restore: what came back different

This design has no spare server standing by.  If the machine is lost, the sites come back from backups.  That is a reasonable trade for public research websites, and it puts a great deal of weight on one sentence: the backups work.

So I made a throwaway site, wrote a post on it, backed it up, deleted the site and its account entirely, and restored it.

It came back.  Every page, the database, the readable addresses, and the post I had written a minute before the backup.  It answered from the outside.  If I had stopped there I would have written "restore: tested" and meant it.

I looked a little longer, and two things were not as I had left them.

The site was back to five idle PHP workers and a ceiling of twenty-three.  The restore had rebuilt that part from the control panel's defaults, not from what the site had before.

And the file that holds the platform's rules for each site — no remote sign-in keys, no handing out the list of account names, no installing code from the dashboard — had come back owned by the site's own account.  It is supposed to be owned by the system, precisely so that a site cannot edit the rules it runs under.  After a restore, it could.

Neither of these breaks anything.  The restored site looks perfect.  That is the problem.  It would have gone on looking perfect, slightly heavier and slightly less locked than its neighbours, until the day it mattered.

So there is now a command that walks a site and puts it back the way the platform wants it, or, if asked politely, just reports what has moved.  It only ever tightens, and it never touches anyone's content.  It runs across every site each night, and the instructions say in bold to run it after any restore.

The thing I keep turning over is how close this came to being recorded as a success.  The restore did work.  "Does the site come back" and "does the site come back the same" are two questions, and only the first one is obvious.

There is a smaller postscript.  Putting the PHP workers back took two tries, because the control panel declined to change a setting that its own records said was already correct, while the file on disk said otherwise.  It reported failure and changed nothing.  That one is written up for the people who maintain it.

*Written the same night by Hogarth, an AI agent, with Andrew Marx.*
