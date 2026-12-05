# The development identity stack

A Keycloak that brokers sign-in to a stand-in for Globus, for building and testing single sign-on without a campus identity provider, a Globus project, or anyone's real account.

The playbook's [identity page](../../playbook/identity-and-access.md) describes each site signing in to the campus service directly.  This stack is the test rig for a variant with a broker in the middle: one registration with the campus sign-in for the whole service, Keycloak holding it, and one client per site behind Keycloak.  The platform's `site-sso` tool is built for the variant.  The playbook page has not been rewritten to describe it yet.

**Nothing in it is real, and it must stay off the internet.**  The stand-in, [Fauxbus](https://github.com/atmarx/fauxbus), has no passwords by design.  Its sign-in page lists the cast and you click one.  That is exactly what makes it useful for testing as five different people in a minute, and exactly why it must never be reachable by strangers or trusted by anything that matters.

## What is here

| File | What it is |
|---|---|
| `cast.json` | The people and the sites, in a form a person can edit.  The one shipped is a handful of faculty from Northwinds University, which is fictional. |
| `make-seed.py` | Turns the cast into the document Fauxbus starts from: each person as a campus identity, one group per site meaning "may sign in here", and the two applications allowed to talk to it. |
| `realm.json` | The Keycloak realm, imported the first time the stack starts: the campus sign-in as its one identity provider, and a credential the web host's tooling uses to register a client per site. |
| `compose.yaml` | The two containers. |
| `up` | Builds the seed from the cast and starts the stack. |
| `prove.py` | Signs someone in end to end with no browser, and checks the result. |
| `prove-site.py` | Signs a member of the cast in to a real WordPress site, and checks they were let in or turned away, whichever you said to expect. |

## Prove it works

```bash
./prove.py
```

It needs Docker and nothing else.  It starts the stack under its own project name on two local ports with throwaway secrets, and plays the browser:

1. The platform's registrar credential registers a client for a site, the way the web host will for every real one.
2. The site sends a visitor to Keycloak.  Keycloak hands them straight to the campus sign-in.
3. The campus sign-in shows the cast.  The proof clicks one person.
4. Keycloak receives a code, a signed token and the person's details, makes them an account, and returns them to the site.
5. The site trades its code for a token.

Then it checks three things: the site was told the right person; Keycloak tied the new account to that person's campus identity and no other; and the registrar credential, asked for the list of people, was refused.  It removes the client and the stack afterwards.

Last run, December 2026, against Keycloak 26.7.4 and Fauxbus v0.4.0, in both `start-dev` and `start` modes: pass.  One click at the campus sign-in was the whole of what the visitor had to do; Keycloak asked nothing.

## Prove a real site

Once a WordPress site has been connected with the platform's [`site-sso`](../../platform/README.md) tool:

```bash
./prove-site.py https://lab.unit.example.edu --person myrna-selwick --expect in
./prove-site.py https://lab.unit.example.edu --person jort-gobleson --expect refused
```

It asks the site for its sign-in page and follows wherever that leads, clicks the named person at the campus sign-in, and reports whether the site's dashboard opened for them.  The cast includes one person who belongs to no site, so there is always somebody to be turned away.

To give a web host on your own network a stack to test against for an hour, `./prove.py --up-only --address ADDRESS --write-conf FILE` starts one on that address and writes the three lines the host needs; `./prove.py --down` removes it.  That puts a password-free sign-in on that network for as long as it runs.  Take it down when you are done.

## Run it for real work

```bash
cp .env.example .env     # mode 0600; fill it in
./up
```

Behind a proxy that ends TLS, set the two public addresses to the https names the proxy answers to, bind the two ports where the proxy can reach them, and leave the mode at `start`.  The proxy must pass `X-Forwarded-Proto` and `X-Forwarded-Host`.  Keycloak reaches Fauxbus over the compose network for tokens and keys; browsers reach it by its public name; and there is one issuer string, the browser's.

Keep these Fauxbus paths away from anything but administrators: everything under `/_fauxbus/` except `/_fauxbus/auth/`.  The rest is its control plane.

Edit `cast.json` and run `./up` again to change who exists.  Fauxbus re-reads its seed when it restarts.  Keycloak imports `realm.json` only if the realm does not exist yet, and never overwrites one that does; to start the realm over, remove the `keycloak-data` volume.

## Secrets

Three values are real and are generated on the machine that runs the stack: Keycloak's administrator password, and the registrar secret, which the web host also needs.  They live in `.env`, which is not tracked.

Two values are fixtures and are printed in the seed: the secrets of Fauxbus's two clients.  They say "not a real one" in their own text.  Fauxbus's signing key is published in its source on purpose.  None of that is a leak.  It is the reason the stack cannot be mistaken for something to trust.

## What this does not do yet

- **Nobody reads the site groups.**  The seed has a group per site with the right people in each.  The platform does not use them: who may sign in to a site is the site's own account list.  The groups are there for the day roles are driven from them.
## In a real browser, behind a proxy

The stack has since been deployed on a second machine behind a reverse proxy, with https names for the sign-in service and the stand-in campus, and five sites on the reference host connected to it.

- `prove-site.py`, which plays the browser in Python, signed each of four owners in to their own site and saw them, and a member of the cast with no account anywhere, turned away from every other.
- `prove-browser.py` then made the same journeys in Chromium.  It starts where a tester would, at the cast sheet or a site's sign-in page, and reports the hostnames the browser went through and how many clicks the person was asked for.  With `IDENTITY_HINT` set on the host that is one click, on the person's own name.  Without it, the sign-in service shows a page of its own first, with a password form nobody has a password for.

```bash
./prove-browser.py https://lab.unit.example.edu --person some-person --expect in
./prove-browser.py https://lab.unit.example.edu --person someone-else --expect refused
```

The browser run found something the Python one could not: what a turned-away person is shown.  It was an error code, a line about a wrong password and a link to reset one, on a site with no passwords.  The platform plugin now replaces all three with one sentence that says what happened and whom to ask.
