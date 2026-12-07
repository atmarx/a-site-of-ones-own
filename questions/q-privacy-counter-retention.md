---
id: q-privacy-counter-retention
title: "How long are page-view counts kept, and who can open the counter's own dashboard?"
category: privacy
subcategory: analytics
status: open
settledness: open
lifecycle: [run]
desk: [hosting, service-owner]
authors: [nora]
related: [playbook/privacy-notice-template.md]
updated: 2026-12-05
---

## The question
The platform tells a site which counter to report to and under which identifier.  It does not set how long the counter keeps its tallies or who has an account on the counter itself.  The faculty see their own site's numbers; whether anyone else can see all of them is a choice nobody has made.

## In plain language
Sites can count how many people read them, without cookies.  Those counts have to live somewhere, for some length of time, and someone has to be allowed to look.

## Our answer
Recommendation, not a ruling.  The counts are the point of the service, not a side effect: a group that publishes wants to know whether anyone reads its work, the way it wants citation counts, and without them everyone is guessing at impact.  So keep them, and keep them long.

- **Totals** (views per page per day, referring sites, countries): kept for as long as the site exists, with the site's closure deleting them.  They name no one, and impact is read over years, not months.
- **Anything that could tell one visitor from another** (the per-visitor identifier): discarded when the salt period rolls over, which is the price of counting without cookies.
- **Who looks:** owners see their own site; the hosting team can see all; nobody else gets a site-by-site view.

If counsel wants a ceiling on the totals, **24 months is the floor worth having**: it is the shortest period that shows a full year-over-year comparison, which is what a communications office will ask for first.  Longer is better for a lab (five years costs little); shorter than 24 months leaves nobody able to say whether this year beat last.

