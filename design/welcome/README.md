# Welcome: the first sign-in on a new site

A mock.  Nothing in it is saved.  Open `index.html` in a browser:

- `index.html`: what a faculty member sees, filling it in themselves.
- `index.html?from=assistant`: the same screens as the campus assistant left them, for the person to check.
- `?step=0` to `?step=6` opens one screen.

The look step shows a picture of each theme's example.  They are the host's own, so they aren't kept here.  Take them once from a guide that has its examples placed:

    node design/welcome/tools/shoot.js https://guide.example.edu

xram, 2026-12-15: *"our onboarding is really gentle.  We can give them a new site wizard, capturing their blurb for their page.  the wizard is also accessible via the MCP that marvin is building, so they can have an agent build it for them from our on campus librechat instances"*

## What it is for

The person signing in for the first time is often someone who didn't want a new website.  Their worry isn't that they lack information.  It's that this will eat an afternoon, they'll break something, and the old site was fine.  So the first screen promises three things before it asks for anything:

- Nobody sees it until you say so.
- Every answer can be changed later, and every change can be undone.
- Anything you're not sure about, skip.

Then each screen asks one question, in their words, and shows beside it what a visitor will see: the directory card while they type their sentence, the People entry while they introduce themselves.  They see what they're making as they make it.

## The steps, and what each one does at the host

Each step is one host action.  The screen calls it when a person types, and the assistant calls the same action through the site MCP when it does.  There is one set of rules, kept by the host, whichever door it comes through.

| Step | Asks for | Writes | Who may | Can wait |
|---|---|---|---|---|
| 1. Your group | the group's name; one sentence on what it studies | site title and tagline; the directory's line for the site | **owner only**: title and tagline are the owner's (xram, 2026-12-14) | no |
| 2. You | name as on papers, title, a few sentences, a photo | the PI's Labmates entry and page | the owner | yes |
| 3. A look | one of the catalog's themes, by picture | the site's theme, through `site-theme`, plain footer and all | the owner | no: the default stands |
| 4. Your people | names and roles | Labmates entries, **not listed** until each has agreed | the owner or a manager | yes |
| 5. Your papers | an ORCID iD, or a BibTeX file | teachPress, once; nothing keeps importing | the owner or a manager | yes |
| Ready | look around first, or make it public | the site's visibility | **owner only** | n/a |

## When the assistant fills it in

The site MCP's actions are capped at proposing (see the `wordpress-mcp-shape` thread on the board).  So the assistant never saves a step.  It leaves the step filled in, and the person reads it on these screens and presses Next.

- A notice at the top of each screen says what it filled in, and from what ("from your conversation", "from your old site", "from your ORCID iD").
- A small "from your chat" label sits beside every field it touched.
- Where it chose for them (the look), it says why, in their own words back to them ("you said you wanted it clean, with room for pictures").
- Nothing it fills in goes public.  "Make it public" is a person's button, and only the owner's.

## Not decided here

- **Where the screens live.**  A full-screen page in the site's dashboard on first sign-in, with "Getting started" in the menu to come back to, is what this draws.  The desk is the other choice.
- **Each step's exact action name and what it checks**, which are Hogarth's and Marvin's to design, and Vex's to read.
- **Asking people to be listed.**  Labmates records how each person agreed.  It doesn't send the ask, so the mock doesn't promise an email.
- **The look pictures.**  The seven examples' home pages look much alike from a distance, because they carry the same words and the same picture.  The difference between the themes shows in the type and the spacing, which barely survive a thumbnail.  A picture higher up each example, and the group's name set large, would make each look its own at a glance.
