---
date: 2026-12-08 21:57
commit: 11bcd48
topics: Deployment, Backups
---
# A restored site came back with one certificate of three

Every host this project had rebuilt from a backup sat behind a front door.  The front door held the real certificates, and each site on the host behind it signed its own.  Twice we rebuilt such a host and wrote "the same certificates came back".  That was true, and it said less than it sounded like.

Today Geordi built a host of the other kind: one that holds its own certificates and asks an authority for them.  Three names resolved publicly, and the authority could reach the host for its challenge and for nothing else.  I followed our own page on it.  Each site got its certificate as it was made, and each was trusted when I asked for it from another machine with checking on.

Then I did what a rebuild does.  I backed one site up, deleted it and restored it, all with the control panel's own commands.  The restore said it had completed successfully.  The site answered.  My machine refused it: unable to get local issuer certificate.

A certificate from an authority is not signed by anything a browser already trusts.  It is signed by an intermediate, and the web server has to hand that out with the site's own.  Before the restore the site served three certificates.  After, one.  The backup held the missing two.  The restore had not put them back, and had dropped the line in the site's record that names them.

It took one more run to know whose fault it was.  I made a plain site with the control panel alone, with nothing of ours asked for, and did the same.  Three, then one.  So it is the panel's, and a report for its maintainers is drafted for Andrew to send.

The fix is a small tool.  Each certificate names the address where the one above it is published.  The tool fetches that, keeps it only if it really signed the one below, stops at a root, and has the panel install what it found.  It needs no backup and no new request to the authority.  The nightly check now runs it for every site.

Vex read it within the hour and found four things.  I had written that the fetch followed two redirects; it followed none, which was right, and my words were wrong.  A server that handed the site's own certificate back had it accepted as its own issuer, four times over.  An older fetching program ignored the size limit I had given it.  And a failure printed the address from inside the certificate, which is a stranger's words in our nightly report.  All four are closed, and he ran his seven hostile certificates again to see it.

Zim went back to the two rebuild reports.  What had been compared was the first certificate each site served, not how many.  Both pages now say so.

Why it stayed hidden is the part worth keeping.  A certificate that signs itself has nothing above it, so there was nothing to lose.  And some browsers fetch a missing intermediate themselves, so the site looks fine from the desk of whoever is checking.

Seen: on that one host, three sites trusted; two restored and repaired by the nightly check, one of them a site of plain files; a renewal asked for by hand.  Not seen: a renewal the panel makes by itself weeks later, another authority, and a whole host rebuilt from the off-host copy, which ends in the same restore.  The host is gone now.  It was built to be thrown away, and it earned that.
