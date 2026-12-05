#!/usr/bin/env python3
"""Sign a member of the cast in to a real WordPress site, with no browser.

    ./prove-site.py https://SITE --person ID --expect in
    ./prove-site.py https://SITE --person ID --expect refused
    ./prove-site.py https://SITE --person ID --expect powerless    (signed in, allowed nothing)

It asks the site for its sign-in page and follows wherever that leads: the
sign-in service, the campus sign-in (Fauxbus, here), one click on the named
person, and back.  Then it checks the site either let them into the
dashboard or turned them away, whichever you said to expect.

The site has to be connected first (the platform's site-sso tool), and the
identity stack has to be the one this cast was seeded into.
"""

import argparse
import importlib.util
import json
import re
import sys
import urllib.parse
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, HERE / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("site", help="the site's address, with https://")
    parser.add_argument("--person", required=True, help="an id from cast.json")
    parser.add_argument("--expect", required=True, choices=("in", "refused", "powerless"))
    parser.add_argument("--quiet", action="store_true", help="do not print every hop")
    arguments = parser.parse_args()

    prove, make_seed = load("prove", "prove.py"), load("make_seed", "make-seed.py")
    if arguments.quiet:
        prove.log = lambda message: None
    cast = json.loads((HERE / "cast.json").read_text(encoding="utf-8"))
    person = next((p for p in cast["people"] if p["id"] == arguments.person), None)
    if person is None:
        print("Nobody in cast.json is called %s." % arguments.person, file=sys.stderr)
        return 2
    account = make_seed.identifiers(cast)["people"][person["id"]]
    site = arguments.site.rstrip("/")
    site_host = urllib.parse.urlsplit(site).netloc

    browser = prove.Browser()
    status, where, page = browser.follow("%s/wp-login.php" % site)
    if urllib.parse.urlsplit(where).netloc == site_host:
        print("FAIL: the site showed its own sign-in page and sent nobody anywhere.  Is it connected?")
        return 1
    if "/_fauxbus/auth/login" not in where:
        # The sign-in service showed a page of its own first; take its campus button.
        button = re.search(r'href="([^"]*/broker/[^"/]+/login[^"]*)"', page)
        if not button:
            print("FAIL: landed on %s, which is neither the campus sign-in nor a page offering it." % where)
            return 1
        status, where, page = browser.follow(urllib.parse.urljoin(where, prove.unescape(button.group(1))))
    chosen = None
    for form in re.findall(r"<form.*?</form>", page, re.S):
        if account in form:
            chosen = prove.form_on(form)
    if not chosen:
        print("FAIL: the campus sign-in does not list %s." % person["name"])
        return 1

    status, where, page = browser.follow(urllib.parse.urljoin(where, chosen[0]), chosen[1])
    questions = 0
    while urllib.parse.urlsplit(where).netloc != site_host:
        questions += 1
        if questions > 3:
            print("FAIL: stuck at %s" % where)
            return 1
        action, fields = prove.form_on(page)
        status, where, page = browser.follow(urllib.parse.urljoin(where, action), fields)

    signed_in = any(cookie.name.startswith("wordpress_logged_in_") for cookie in browser.jar)
    landed = urllib.parse.urlsplit(where)
    if signed_in:
        status, _, _ = browser.go("%s/wp-admin/" % site)
        outcome = "in" if status == 200 else "powerless" if status == 403 else "signed in but the dashboard answered %s" % status
    else:
        reason = dict(urllib.parse.parse_qsl(landed.query)).get("login-error", "no reason given")
        outcome = "refused"
    told = "%s was let in to the dashboard" % person["name"] if outcome == "in" else \
        "%s was turned away (%s)" % (person["name"], reason) if outcome == "refused" else \
        "%s was signed in and the dashboard refused them (403)" % person["name"] if outcome == "powerless" else outcome
    verdict = "PASS" if outcome == arguments.expect else "FAIL"
    print("%s: at %s, %s; expected %s%s." % (
        verdict, site_host, told, arguments.expect,
        "" if not questions else "; the sign-in service asked %d extra question(s)" % questions))
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
