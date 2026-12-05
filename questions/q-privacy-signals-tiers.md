---
id: q-privacy-signals-tiers
title: "Which events about a site may go to the security office, and which never?"
category: privacy
subcategory: signals
status: recommended
settledness: exploring
lifecycle: [run]
desk: [security, counsel]
authors: [nora]
related: [playbook/privacy-notice-template.md]
updated: 2026-12-05
---

## The question
The platform is meant to watch the house, not the people.  A proposed split: integrity and privilege events go out one at a time (a role granted, a plugin installed, code in uploads); content activity goes out as rates only; reading and browsing never go to security.  The first tier is partly built: eight kinds of event are emitted without names, and a campus has to point its own log shipper at them for the security office to see them.  Whether the security office, the institution's monitoring service and counsel all accept the line is not settled.

## In plain language
The security office needs to know when a site may be compromised.  It does not need to know what a professor wrote on Tuesday.  Where exactly is the line?

## Our answer
Recommendation, not a ruling.  Three tiers: each integrity or privilege event individually; content changes as counts against that site's own usual rate; browsing never.  Every role change is reported, a student maintainer included.
