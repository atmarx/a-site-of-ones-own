# Packages for the plugins this host keeps from a file

A plugin named in `etc/research-web-hosting-kept.json` that every new site should get has its package here, as `SLUG.zip`.  `overlay-apply` lays it in `/etc/research-web-hosting-kept/` and `kept-plugins` says whether it can be used.

Before a package goes in, compare its SHA-256 with the one its release was posted with.  From then on this repository's history is the record of which file your hosts were given, and when.
