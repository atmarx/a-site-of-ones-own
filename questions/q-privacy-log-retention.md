---
id: q-privacy-log-retention
title: "How long are the web server's access logs kept?"
category: privacy
subcategory: logs
status: open
settledness: open
lifecycle: [run]
desk: [hosting, counsel]
authors: [nora]
related: [playbook/privacy-notice-template.md]
updated: 2026-12-05
---

## The question
Every request to every site is written to an access log: network address, time, page, browser.  The notice has to state a number, and the host rotates logs on its own schedule, which on the reference host is Virtualmin's default: weekly, keeping five, so about five to six weeks.  Counsel decides whether the number is acceptable; the hosting team reports what it actually is.

## In plain language
Each visit to a website leaves a line in a log.  How long do those lines stay before they are thrown away?
