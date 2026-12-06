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

## Turned off and kept off

Session replay and heatmaps.  Umami can record both; this platform counts
page views and does not watch people.

## Not proven here

- A site's figures reaching its owner's dashboard.  That is the platform's
  nightly job, not this service.
- Counting visitors from outside the LAN at home.  See the board for how
  a public site would reach the collect endpoint.
