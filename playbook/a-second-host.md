# A second host, kept cold

The platform's availability story is one host, and a way to stand up another from what it sent away the night before.  That has been done twice on an empty machine, and the machine's part took under fifteen minutes.

This page is the next step up, for an institution with a second VM to spare: the other host already built, refreshed from the backups on a schedule, and one name away from serving.  A common arrangement is the live host with a cloud provider and the second on campus, or the other way round.

**It is not high availability.**  Nothing fails over by itself.  A person decides, and the sites come back as they were at the last backup.

| | One host | A second, kept cold |
|---|---|---|
| Edits lost in a failure | up to a day | up to a day |
| Sites away for | a rebuild: minutes of machine, plus however long the people take | the time to decide, check, and change one name |
| The restore is proven | when somebody rehearses it | every time the second host is refreshed |
| Costs | nothing extra | a second VM, and a person's hour each time it is refreshed |

The third row is the real reason to do it.  A backup nobody has restored is a hope.  A second host that is rebuilt from the backups every week is the proof, kept current, with a use.

## The shape

**One name carries every site.**  Give each site's name a CNAME to a single name of your own, such as `sites.example.edu`, and give that one name the live host's address.  Falling back is then one change to one record, however many sites there are.  Keep that record's time-to-live short, minutes and not a day, because it decides how long visitors keep going to the old address.  A wildcard does the same job with one record; the [service offering](service-offering.md) says why production names are better made one at a time.

**The second host has an address the public can reach, and it is shut.**  A second network interface that is switched off, or a firewall rule that is not yet there.  Opening it is one of the two steps of falling back.

**Certificates depend on who holds them.**  See [Certificates: who holds them](certificates-and-front-doors.md).

- *The host holds them:* each site's certificate and key are in its backup, so they come back with the site.  The certificates above the site's own do not: the control panel's restore leaves them out, and a browser that checks properly then refuses the site.  `site-enforce --all`, which the rebuild ends with, fetches them, checks them against the site's certificate and puts them back; it needs nothing from the authority, so it works before any name points at the second host.  Seen once, for one site and one authority.  The second host cannot renew a certificate until the names point at it.  Refresh it more often than certificates run out and this never bites.
- *A front door holds them:* nothing on the hosts changes.  Point the front door at the second host.  If the same front door can reach both, there is no DNS change at all.

**Sign-in needs nothing.**  Each site's credential for the sign-in service is in its own settings file and comes back with the site.  The names do not change, so the sign-in service sees the same sites.

## Keeping it ready

Refreshing the second host **is** the restore rehearsal.  The steps are [Rebuilding a host from its backups](../templates/proxmox/README.md#rebuilding-a-host-from-its-backups), followed from an empty VM, on a schedule you choose.  Weekly is a reasonable start.

- **From empty each time.**  That is the path that has been rehearsed.  Restoring over a host that already holds last week's copy has not been tried.
- **Its backup timer stays off, and its key can only read.**  A second host is the first one's twin: the same passwords, the same sign-in secrets, the same backup destination.  A twin that also writes backups can damage the only copy of them.  The rebuild steps say how.  Two keys are meant here, and only one of them differs.  The key that *opens* the backups, from the recovery sheet, is the same on both hosts.  The key that *reaches* the place they are kept is the second host's own, and that is the one to make read-only.  Fetching needs no more than that: it writes nothing there.
- **Write the day down on the live host** when a refresh passes (the last step of the rebuild page), so that what tells an owner their site is backed up can also say when a restore last worked.
- **Check it before you leave it.**  `list-sites` on the second host, and one site's front page asked for at the second host's own address: `curl --resolve NAME:443:ADDRESS https://NAME/`.

## Falling back

1. **Decide, and say who decided.**  Falling back loses every edit since the last backup.  For most failures, waiting an hour for the live host is the better answer.
2. **Make sure the live host is out.**  Stopped, or cut off from the network.  Two hosts answering as the same sites is worse than none: owners edit one, visitors read the other, and both believe they are the record.
3. **Refresh the second host if the backups can be reached.**  Otherwise it serves what it had at its last refresh, and you tell the owners which day that was.
4. **Check it at its own address**, as above, and sign one person in.
5. **Open its public address, and change the one record** (or the front door's target).
6. **It is the live host now.**  Turn its backup timer on and give it a key that can write.  The backups go on in the same place: the same repositories, opened by the same key from the recovery sheet, with nothing to set up.  Expect the first night to send a good part of every site again.
7. **Tell every site's owners** what day their site is as of.  Choice 1 of `sites` lists every person once, with their sites.

Coming back is the same in the other direction: the host that is now live sends its backups away, and the repaired one is rebuilt from them.

## What this has and has not been through

**Seen, twice, on an empty VM:** every site rebuilt from the off-host backup alone.  The first time, the rebuilt host served the same certificates and an owner signed in on it with one click.  The second time, every file in every site was compared with the old host's by checksum, and matched.  The times are on the rebuild page.

The step after falling back has been seen once as well: a rebuilt host, given its turn, backed up into the first host's repositories and each one simply gained a night.

**Not seen:**

- a second host fetching with a key that can really only read; the tool is written for it and was tried against storage that refuses writes, not against such an account

- the change of name itself, and how long visitors took to follow it
- a second host refreshed in place, or left idle for weeks between refreshes
- falling back when the old host is really gone
- a front door moved from one host to the other
- more than seven sites
- mail, the desk, and the page-view counter on a twin: each has a job of its own that may need switching off there, and none has been worked through

So this page is a design with a proven middle.  The rebuild is rehearsed.  The moments either side of it, deciding and switching, are written from reasoning and not from a bad day.
