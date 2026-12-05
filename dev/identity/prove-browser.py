#!/usr/bin/env python3
"""Sign a member of the cast in to a real WordPress site, in a real browser.

    ./prove-browser.py https://SITE --person ID --expect in
    ./prove-browser.py https://SITE --person ID --expect refused
    ./prove-browser.py https://SITE --person ID --expect in --from-sheet https://HOST/cast/
    ./prove-browser.py https://SITE --person ID --expect in --at ADDRESS

prove-site.py makes the same journey by playing the browser in Python.
That proves the servers agree with each other.  It cannot prove a browser
will carry the cookies between three hostnames, follow the redirects, and
show a person something they can act on.  This does.

It opens the site's sign-in page (or, with --from-sheet, the cast sheet,
and clicks the link a tester would click), goes wherever that leads, clicks
the named person on the campus sign-in, and reports where the browser ends
up: in the dashboard under that person's name, or turned away.

It also counts what the person had to do.  On a host set up to skip the
sign-in service's own page, that is one click.  Anything more is reported,
because every extra page is a place for a real person to stop.

--at ADDRESS asks for the site at that address instead of wherever its name
points.  That is how to prove a host rebuilt from backups, or a standby,
before any name is moved to it: the browser goes to the new machine for the
site and to the real sign-in service for everything else.  The new machine's
certificate is not checked, since it cannot have a proper one yet.

It signs in and looks.  It changes nothing on the site.

Needs Playwright for Python and a Chromium it can drive:
    pip install playwright && playwright install chromium
"""

import argparse
import json
import sys
import urllib.parse
from pathlib import Path

HERE = Path(__file__).resolve().parent


def host_of(url):
    return urllib.parse.urlsplit(url).hostname or ""


def verdict(expect, landed_in_dashboard, shown_name, person_name):
    """(passed, sentence) for where the browser ended up."""
    if landed_in_dashboard:
        named = shown_name is not None and person_name in shown_name
        outcome = "in"
        detail = "was let in to the dashboard" + (" as %s" % person_name if named else
                                                  ", but the dashboard greets somebody else (%s)" % shown_name)
        return expect == "in" and named, outcome, detail
    return expect == "refused", "refused", "was turned away"


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("site", help="the site's address, with https://")
    parser.add_argument("--person", required=True, help="an id from cast.json")
    parser.add_argument("--expect", required=True, choices=("in", "refused"))
    parser.add_argument("--from-sheet", metavar="URL", help="start at the cast sheet and click the site's sign-in link")
    parser.add_argument("--cast", default=str(HERE / "cast.json"))
    parser.add_argument("--screenshot", metavar="FILE", help="save a picture of where the browser ended up")
    parser.add_argument("--at", metavar="ADDRESS", help="reach the site at this address, whatever its name points to")
    arguments = parser.parse_args()

    site = arguments.site.rstrip("/")
    cast = json.loads(Path(arguments.cast).read_text(encoding="utf-8"))
    person = next((entry for entry in cast["people"] if entry["id"] == arguments.person), None)
    if person is None:
        print("Nobody in the cast is called %s." % arguments.person, file=sys.stderr)
        return 2
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("This needs Playwright: pip install playwright && playwright install chromium", file=sys.stderr)
        return 2

    with sync_playwright() as playwright:
        launch = {}
        if arguments.at:
            launch["args"] = ["--host-resolver-rules=MAP %s %s" % (host_of(site), arguments.at)]
        browser = playwright.chromium.launch(**launch)
        page = browser.new_context(ignore_https_errors=bool(arguments.at)).new_page()
        hosts = []
        page.on("framenavigated", lambda frame: frame == page.main_frame and (
            not hosts or hosts[-1] != host_of(frame.url)) and hosts.append(host_of(frame.url)))
        clicks = 0

        if arguments.from_sheet:
            page.goto(arguments.from_sheet, wait_until="domcontentloaded")
            link = page.locator('a[href="%s/wp-login.php"]' % site)
            if link.count() == 0:
                print("FAIL: the cast sheet has no sign-in link for %s." % site)
                return 1
            link.first.click()
            clicks += 1
        else:
            page.goto("%s/wp-login.php" % site, wait_until="domcontentloaded")
        page.wait_for_load_state("networkidle")

        # The sign-in service's own page, if the host does not skip it: a
        # password form nobody on this platform has a password for, and one
        # button that leads to the campus sign-in.
        campus_button = page.locator("#social-campus, a[id^='social-']")
        if page.locator("input[name='username']").count() and campus_button.count():
            print("NOTE: the sign-in service showed its own page first.  IDENTITY_HINT on the host skips it.")
            campus_button.first.click()
            clicks += 1
            page.wait_for_load_state("networkidle")

        choice = page.get_by_role("button", name=person["name"], exact=True)
        if choice.count() == 0:
            print("FAIL: no button for %s at %s." % (person["name"], page.url.split("?")[0]))
            return 1
        choice.first.click()
        clicks += 1
        page.wait_for_load_state("networkidle")

        if host_of(page.url) != host_of(site):
            text = " ".join(page.inner_text("body").split())[:200]
            print("FAIL: the browser was left at %s, not back at the site.  The page says: %s"
                  % (page.url.split("?")[0], text))
            return 1

        in_dashboard = "/wp-admin/" in page.url
        shown = None
        if in_dashboard:
            greeting = page.locator("#wp-admin-bar-my-account .display-name")
            shown = greeting.first.inner_text().strip() if greeting.count() else None
        if arguments.screenshot:
            page.screenshot(path=arguments.screenshot)
        said = " ".join(page.inner_text("body").split())[:160] if not in_dashboard else ""
        browser.close()

    passed, outcome, detail = verdict(arguments.expect, in_dashboard, shown, person["name"])
    asked_of_them = clicks - (1 if arguments.from_sheet else 0)
    print("%s: at %s, %s %s; expected %s." % ("PASS" if passed else "FAIL", host_of(site), person["name"], detail, arguments.expect))
    print("  the browser went through: %s" % " -> ".join(hosts))
    print("  clicks after reaching the sign-in: %d" % asked_of_them)
    if outcome == "refused":
        print("  what they were shown: %s" % said)
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
