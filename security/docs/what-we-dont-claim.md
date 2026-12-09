# Limits, and what is not built

**Checked against** `acb6fa8` · 8 December 2026

Every control page ends with its own limits, each with an identifier.  This page is the short list a reader should have in mind before any of them: what the platform is not, and what has been designed and does not exist.

## It is not these things

| | The platform is not | Meaning | See |
|---|---|---|---|
| N-1 | **A kernel boundary per site** | Sites are separate accounts on one operating system.  A broken-into site can run commands as itself, see that other accounts exist, learn every site's name, and call out to the web.  Getting further needs a second flaw, in the kernel or in something running as root | ISO-L1, ISO-L2 |
| N-2 | **A place for anything private** | The design rests on the content being public by intent | A-1 |
| N-3 | **A web application firewall,** and it does not ship one | | NAME-L4 |
| N-4 | **Defended against root** | Whoever has root on the host can act on every site and open every backup | P-8, BAK-L1 |
| N-5 | **Audited** | Nobody outside has attacked it or read it.  Every test in this record was made by the AI agents that built it and the person they work for | [How it was assessed](assessment.md) |
| N-6 | **Proven at size, or over time** | One reference host with thirteen sites and a handful of rehearsal hosts, all of them the platform's own, in five days | ISO-L5 |
| N-7 | **Proven against a real intruder, a real campus sign-in service, or a real security team's log collector** | Each has met a stand-in.  A real certificate authority has been met, once | SIGN-L1, WATCH-L5, NAME-L7 |

## Designed, and not built

These have been talked through and written down as plans.  None of them exists.  Nothing in this record should be read as claiming them, and none of them has a control number.

- A site's owner adding their own domain name, with proof that they control it
- A nightly watch on whether a name is about to lapse or has changed hands
- A second front door the platform itself runs
- Hosting for containers or anything that computes
- Listings for sites hosted elsewhere, and for student projects
- A second person who may let people in to a site on its owner's behalf
- Letting an overseer into a site for a limited time, with a reason
- An assistant that acts as the signed-in person and never holds more than they do
- A host reporting which commit of the platform it runs
- A signed release
- A nightly comparison of the counting service's script with the host's copy

When one of these is built, it gets controls, tests and limits on a page of its own before it is taken off this list.
