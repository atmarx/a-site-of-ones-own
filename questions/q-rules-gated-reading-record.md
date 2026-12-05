---
id: q-rules-gated-reading-record
title: "When a page requires sign-in, is who read what recorded anywhere?"
category: rules
subcategory: audience
status: recommended
settledness: exploring
lifecycle: [run]
desk: [security, counsel]
authors: [nora]
related: [playbook/privacy-notice-template.md]
updated: 2026-12-05
---

## The question
The platform watches the house, not the people, and that principle gets tested the moment pages are gated, because the platform now knows who is reading.  Sign-in events already reach the identity provider.  A per-page reader log would be new surveillance, and nothing in the design needs it.

## In plain language
If only signed-in people can see a page, do we write down who looked at it?

## Our answer
Recommendation, not a ruling.  No per-page reader record.  Sign-in is logged by the identity service as it already is.  The page-view counter never receives an identity, and gated pages are not counted, indexed or listed publicly.
