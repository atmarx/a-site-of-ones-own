# The counting service

A self-hosted, cookieless [Umami](https://umami.is/) that every site on a
host reports page views to.  It is the one thing the platform reads each
site's figures from, so owners can see how their site is used without
anyone adding an analytics plugin or an account.

It is the platform's own, not a shared instance belonging to something
else: the sites need a common, reliable thing to attach to, and the
platform needs to be able to rebuild it.

## Run it

```sh
UMAMI_BIND=0.0.0.0:8313 ./up
```

The first run writes `.env` (mode 0600) with a fresh database password,
app secret and admin password, prints none of them, starts Umami on
loopback only, replaces Umami's documented default admin password, proves
the default no longer works, and only then binds `UMAMI_BIND`.  Later runs
just start it.

The admin password in `.env` is a recovery secret.  It belongs in the same
envelope as the host's others.

## How sites attach

The platform's rules add Umami's tag to a site when
`/etc/research-web-hosting-analytics.json` on the host lists that site and
names the script.  Signed-in people are never counted; the tag sets
`data-do-not-track`.  A site the file does not list is not counted.

Visitors' browsers need exactly two things from this service: the tracker
script and the collect endpoint (`/api/send`).  Nothing else, and never the
admin side, should face the people a site serves.

They do not get even those two from here.  Tell the host where this
service is, `host-prepare --counting http://ADDRESS:PORT`, and every site
answers `/_count/script.js` and `/_count/api/send` itself.  The script is
a copy the host took from this service once and serves from its own disk;
only the reports are passed on.  After you upgrade this service the host's
`counting-sites` says its tracker differs, and `counting-sites
--take-tracker` takes the new one.  With `"script": "/_count/script.js"`
in the analytics file, the tag names only the site being read.  So this service needs to be reachable
from the hosting VM and from nobody else, at home or at any institution,
and a site that is public counts its public visitors.

## Turned off and kept off

Session replay and heatmaps.  Umami can record both; this platform counts
page views and does not watch people.

## Not proven here

- A site's figures reaching its owner's dashboard.  That is the platform's
  nightly job, not this service.
- An upgrade of this service, and the host taking the new tracker after
  it.  The comparison was tried against a stand-in offering a different
  script, not against a newer release.
