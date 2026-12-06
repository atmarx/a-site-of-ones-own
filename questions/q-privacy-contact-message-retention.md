---
id: q-privacy-contact-message-retention
title: "How long are messages sent through a site's contact form kept?"
category: privacy
subcategory: messages
status: recommended
settledness: exploring
lifecycle: [run, retire]
desk: [counsel, service-owner]
authors: [nora]
related: [playbook/privacy-notice-template.md]
updated: 2026-12-06
---

## The question
Every site's contact form now keeps each message in the site's database: the sender's name, email address and words.  Owners can read them and delete them.  Nothing removes them on its own, so without a rule they stay for as long as the site does.  The address book the plugin would build from senders is no longer kept at all.  Each message may also carry the sender's network address and browser name, which the notice has to mention or the platform has to stop recording.

## In plain language
People write to a lab through the website.  We keep what they wrote.  For how long?

## Our answer
Recommendation, not a ruling.  Twelve months, then deleted automatically, with owners free to delete sooner and the site's closure deleting the rest.  A year covers a recruiting cycle; longer keeps strangers' addresses for no reason.  The host enforces it only once it is given the number (`host-prepare --messages-kept 365`); the notice may print a number only where the host has the same one.  Backups hold the deleted copy until they expire.
