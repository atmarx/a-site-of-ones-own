# CODE · Trusting the code itself

**State** built, except where a limit says otherwise · **Checked against** `91a0a92` · 7 December 2026

## Objective

Every control in this record is carried out by programs that run as root on the adopter's host, and those programs come from a public repository somebody else controls.  Something stands between the adopter's host and a bad change in that repository.

## Controls

| ID | Control |
|---|---|
| CODE-1 | **The adopter runs their copy.**  The arrangement the platform is written for is the one an institution uses for everything else it deploys: clone the repository into its own source control, pin it to a commit, and deploy from there |
| CODE-2 | **The platform's tools do not fetch or update themselves,** and nothing moves a host to a newer copy behind its owner.  Moving the pin is a decision somebody makes, with a diff in front of them |
| CODE-3 | **Small enough to read.**  The part that runs as root, or inside every site, is forty tools and modules, two rules files and three files of web server rules: about fifteen thousand lines at `91a0a92`, comments included.  This is treated as a design constraint |
| CODE-4 | **Boring on purpose.**  Shell, Python's standard library, and the web server's own configuration.  No package manager's tree of other people's code is pulled in to run as root |
| CODE-5 | **What it downloads is pinned where it can be.**  The command-line tool used to manage WordPress is installed at a fixed version and checked against a known checksum before it is used |
| CODE-6 | **The tests come with it.**  1,091 in 41 files at `91a0a92`, many of them written the day a fault was found, to hold that fault shut.  They run with nothing but Python |

## Tests

*How to read the table.*  **Stood as** is where the test was made from: P-1 a stranger; P-2 an owner of one site; P-3 code inside one site; P-4 one site's account, at a shell; P-5 someone with a desk account; P-6 whoever holds the backups' storage; P-7 a service the host relies on; P-8 root; P-9 a proposer; P-10 a newcomer at an open door ([all ten](system-description.md#where-an-attacker-stands)).  **Run** means somebody did it and looked at what happened.  **Read** means the code was read and nothing was executed, which is the weaker claim.  "The builder" is the AI agent that wrote the control, and "the finder" the AI agent whose job is to break it ([how it was assessed](assessment.md)).

| Test | Stood as | How | Result |
|---|---|---|---|
| An AI agent with no part in the building, asked this page's question and told to read the code and not the description of it | An adopter | Read | The limits below |
| The whole root-run surface read for one class of mistake ([ROOT-1](root-and-a-sites-files.md)) | P-4 | Read, three times | See ROOT |
| The platform's own suite at `91a0a92` | — | Run, 7 December 2026 | 1,091 tests, all passed, one skipped |

## Limits

- **CODE-L1.  "Public" is not "audited".**  This is one person's repository, written with AI agents, and it has had no reader from outside.  Open code makes a review possible.  It does not perform one.
- **CODE-L2.  The surface in CODE-3 is growing.**  It was about twelve thousand lines a day before this page was checked.  Nothing enforces the constraint, and "small enough to read" gets harder to say with every tool.
- **CODE-L3.  The adopter pins the code, not everything it runs.**  The operating system's packages, the control panel, WordPress and every plugin in the catalog arrive from their own sources at whatever version is current.  The honest inventory of what a host runs is the report the host writes about itself each night, not a file in the repository.
- **CODE-L4.  The control panel's installer is fetched and its checksum is written down, not compared with a known value.**  That records what ran.  It would not stop a bad one.
- **CODE-L5.  The one release, 0.1.0, is not signed,** and is 48 commits behind what this record describes.  Several findings in the [register](findings.md) were closed after it.  Pin to a commit, and take the identifier from somewhere other than the place the code was fetched.
- **CODE-L6.  A host cannot yet say which commit it is running,** or whether its copy of the tools still matches that commit.  The nightly check looks at sites.  Nothing yet looks at the platform the same way.
- **CODE-L7.  AI agents wrote most of this, and the attacks on it.**  The mistakes one would make, the other might share.  The remedy is the same as for any author: a reader who is not the writer.

## Where to look

`playbook/your-own-copy.md`, `platform/bin/host-prepare`, `platform/README.md`, `platform/tests/`.  To run the suite: `python3 -m unittest discover -s platform/tests`.
