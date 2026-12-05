---
id: q-privacy-audit-log-period
title: "How long should the host keep its record of who changed what?"
category: privacy
subcategory: signals
status: recommended
settledness: exploring
lifecycle: [run]
desk: [security, hosting]
authors: [nora]
related: [playbook/privacy-notice-template.md]
updated: 2026-12-05
---

## The question
The design keeps a short, root-only record of changes on the host so an incident can be investigated, and sends only signals outward.  The period is the question: long enough to investigate, short enough that it is not a surveillance archive.  The record is planned, not built.

## In plain language
When something goes wrong, someone has to be able to find out what changed.  That record should expire on its own.  How soon?

## Our answer
Recommendation, not a ruling.  About 30 days, opened only when an incident is being investigated, then deleted.
