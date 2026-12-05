#!/usr/bin/env python3
"""Prove the identity stack end to end, with no browser.

    ./prove.py            bring it up, sign someone in, check, tear it down
    ./prove.py --keep     leave it running to look at
    ./prove.py --mode start    run Keycloak the way a deployment does

It starts the compose stack under its own project name on two local ports,
with throwaway secrets, and then plays a browser using nothing but urllib
and a cookie jar:

  1. the platform's registrar credential registers a client for a site,
     the way the web host will for every real site;
  2. that site sends a visitor to Keycloak to sign in;
  3. Keycloak hands them to the campus sign-in, which here is Fauxbus;
  4. Fauxbus shows its cast, and the proof picks one person;
  5. Keycloak gets a code, a signed token and the person's details, makes
     them an account, and sends them back to the site with a code;
  6. the site trades the code for a token, and the proof reads it.

It then asks Keycloak which campus identity that account is tied to, and
checks it is the right one.  Needs Docker and nothing else.

The walking-and-form-filling approach is adapted from Fauxbus's own
examples/keycloak_broker.py (MIT).
"""

import argparse
import base64
import http.cookiejar
import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from html import unescape
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = "sooo-identity-proof"
KC_PORT, FX_PORT = 19810, 19811
ADDRESS = "localhost"
KC = "http://localhost:%d" % KC_PORT
FX = "http://localhost:%d" % FX_PORT
REALM = "research-sites"
SITE_REDIRECT = "http://localhost:19899/callback"  # never served; the proof reads the redirect


def log(message):
    print("[proof] %s" % message, flush=True)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *arguments, **options):
        return None


class _LocalhostPolicy(http.cookiejar.DefaultCookiePolicy):
    """Keycloak marks its cookies Secure even over http.  Browsers send them to
    localhost anyway; Python's cookie jar needs telling."""

    def return_ok_secure(self, cookie, request):
        return True


class Browser:
    def __init__(self):
        self.jar = http.cookiejar.CookieJar(policy=_LocalhostPolicy())
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar), _NoRedirect)

    def go(self, url, form=None):
        data = urllib.parse.urlencode(form).encode() if form is not None else None
        request = urllib.request.Request(url, data=data, method="POST" if data else "GET")
        try:
            with self.opener.open(request, timeout=30) as response:
                status, headers, body = response.status, response.headers, response.read()
        except urllib.error.HTTPError as error:
            status, headers, body = error.code, error.headers, error.read()
        location = headers.get("Location", "")
        if location:
            location = urllib.parse.urljoin(url, location)
        log("%s %s -> %s%s" % ("POST" if data else "GET ", url[:100], status, " -> " + location[:100] if location else ""))
        return status, location, body.decode("utf-8", "replace")

    def follow(self, url, form=None, stop_at=""):
        here = url
        status, location, body = self.go(url, form)
        while status in (301, 302, 303, 307) and location:
            if stop_at and location.startswith(stop_at):
                return status, location, body
            here = location
            status, location, body = self.go(location)
        return status, here, body


def form_on(page):
    match = re.search(r'<form[^>]*action="([^"]+)"', page)
    if not match:
        raise RuntimeError("no form on page:\n%s" % page[:1500])
    fields = {}
    for tag in re.findall(r"<input[^>]*>", page):
        name = re.search(r'name="([^"]+)"', tag)
        if name:
            value = re.search(r'value="([^"]*)"', tag)
            fields[name.group(1)] = unescape(value.group(1)) if value else ""
    return unescape(match.group(1)), fields


def post_form(url, fields, basic=None):
    request = urllib.request.Request(url, data=urllib.parse.urlencode(fields).encode())
    if basic:
        request.add_header("Authorization", "Basic " + base64.b64encode(("%s:%s" % basic).encode()).decode())
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def admin(method, path, token, document=None):
    request = urllib.request.Request(
        "%s/admin/realms%s" % (KC, path),
        data=json.dumps(document).encode() if document is not None else None, method=method,
        headers={"Authorization": "Bearer %s" % token, "Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=30) as response:
        raw = response.read()
        return json.loads(raw) if raw else None


def claims_of(token):
    payload = token.split(".")[1]
    return json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))


def wait_for(url, what, seconds=240):
    deadline = time.time() + seconds
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=3):
                log("%s is up" % what)
                return
        except Exception:
            time.sleep(2)
    raise RuntimeError("%s did not come up at %s" % (what, url))


def compose(environment, *arguments, check=True):
    result = subprocess.run(["docker", "compose", "-p", PROJECT, *arguments], cwd=HERE, env=environment,
                            capture_output=True, text=True)
    if check and result.returncode != 0:
        raise RuntimeError("docker compose %s failed:\n%s" % (" ".join(arguments), result.stderr[-3000:]))
    return result.stdout


def sign_in(person, account, client_id, client_secret):
    browser = Browser()
    start = "%s/realms/%s/protocol/openid-connect/auth?%s" % (KC, REALM, urllib.parse.urlencode({
        "client_id": client_id, "redirect_uri": SITE_REDIRECT, "response_type": "code",
        "scope": "openid profile email", "state": "proof-state", "kc_idp_hint": "campus"}))
    status, where, page = browser.follow(start)
    assert "/_fauxbus/auth/login" in where, "expected to land on the campus sign-in, got %s" % where
    assert person["email"] in page, "the campus sign-in should list %s" % person["email"]
    chosen = None
    for form in re.findall(r"<form.*?</form>", page, re.S):
        if account in form:
            chosen = form_on(form)
    assert chosen, "no button for %s on the campus sign-in page" % person["name"]
    status, where, page = browser.follow(urllib.parse.urljoin(where, chosen[0]), chosen[1], stop_at=SITE_REDIRECT)
    extra_pages = []
    while not where.startswith(SITE_REDIRECT):
        assert len(extra_pages) < 4, "stuck in Keycloak at %s:\n%s" % (where, page[:2500])
        action, fields = form_on(page)
        title = re.search(r"<title>([^<]*)</title>", page)
        extra_pages.append("%s (fields: %s)" % (title.group(1).strip() if title else "untitled", ", ".join(sorted(fields))))
        first, _, last = person["name"].partition(" ")
        for key, value in (("firstName", first), ("lastName", last or first)):
            if key in fields and not fields[key]:
                fields[key] = value
        status, where, page = browser.follow(urllib.parse.urljoin(where, action), fields, stop_at=SITE_REDIRECT)
    callback = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(where).query))
    assert callback.get("state") == "proof-state", callback
    tokens = post_form("%s/realms/%s/protocol/openid-connect/token" % (KC, REALM), {
        "grant_type": "authorization_code", "code": callback["code"], "redirect_uri": SITE_REDIRECT,
        "client_id": client_id, "client_secret": client_secret})
    return tokens, extra_pages


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--keep", action="store_true", help="leave the stack running")
    parser.add_argument("--person", default="dorn-pallish", help="who signs in (an id from cast.json)")
    parser.add_argument("--address", default="localhost",
                        help="the name or address to publish on and to use in every URL; "
                             "anything but localhost exposes a password-free sign-in to that network")
    parser.add_argument("--up-only", action="store_true",
                        help="start the stack, write its settings with --write-conf, and leave it running")
    parser.add_argument("--write-conf", metavar="FILE",
                        help="with --up-only: write the three lines a web host needs, mode 0600")
    parser.add_argument("--down", action="store_true", help="remove a stack left by --up-only or --keep")
    parser.add_argument("--mode", default="start-dev", choices=("start-dev", "start"),
                        help="how Keycloak is started; 'start' is what a deployment behind a proxy uses")
    arguments = parser.parse_args()

    global ADDRESS, KC, FX
    ADDRESS = arguments.address
    KC = "http://%s:%d" % (ADDRESS, KC_PORT)
    FX = "http://%s:%d" % (ADDRESS, FX_PORT)
    bind = "127.0.0.1" if ADDRESS == "localhost" else ADDRESS
    if arguments.down:
        placeholders = {name: "x" for name in (
            "KEYCLOAK_PUBLIC_URL", "FAUXBUS_PUBLIC_URL", "KEYCLOAK_ADMIN_PASSWORD",
            "SITE_REGISTRAR_SECRET", "CAMPUS_LOGIN_CLIENT_ID")}
        compose(dict(os.environ, **placeholders), "down", "--volumes", check=False)
        log("stack removed")
        return 0

    sys.path.insert(0, str(HERE))
    import importlib.util
    spec = importlib.util.spec_from_file_location("make_seed", HERE / "make-seed.py")
    make_seed = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(make_seed)

    cast = json.loads((HERE / "cast.json").read_text(encoding="utf-8"))
    ids = make_seed.identifiers(cast)
    person = next(p for p in cast["people"] if p["id"] == arguments.person)
    account = ids["people"][person["id"]]
    admin_password, registrar_secret = secrets.token_hex(16), secrets.token_hex(24)

    holder = None
    if arguments.up_only:
        # A stack left running needs its seed to outlive this script.
        holder = str(HERE / "generated" / "proof")
        os.makedirs(holder, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="sooo-identity-proof-") as scratch:
        temporary = holder or scratch
        seed_file = Path(temporary) / "seed.json"
        seed_file.write_text(json.dumps(make_seed.build(cast, FX, KC, REALM)), encoding="utf-8")
        os.chmod(temporary, 0o755)
        seed_file.chmod(0o644)
        environment = dict(os.environ, **{
            "IDENTITY_SEED_FILE": str(seed_file), "KEYCLOAK_MODE": arguments.mode,
            "KEYCLOAK_PUBLIC_URL": KC, "FAUXBUS_PUBLIC_URL": FX,
            "KEYCLOAK_BIND": "%s:%d" % (bind, KC_PORT), "FAUXBUS_BIND": "%s:%d" % (bind, FX_PORT),
            "KEYCLOAK_ADMIN_PASSWORD": admin_password, "SITE_REGISTRAR_SECRET": registrar_secret,
            "CAMPUS_LOGIN_CLIENT_ID": ids["login_client"], "CAMPUS_NAME": cast["institution"]["name"],
            "IDENTITY_REALM": REALM,
        })
        compose(environment, "down", "--volumes", check=False)
        try:
            log("starting the stack (the first run builds Fauxbus and pulls Keycloak)")
            compose(environment, "up", "-d", "--build")
            wait_for("%s/_fauxbus/" % FX, "fauxbus")
            wait_for("%s/realms/%s" % (KC, REALM), "keycloak with the imported realm")
            if arguments.up_only:
                if arguments.write_conf:
                    descriptor = os.open(arguments.write_conf, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
                    with os.fdopen(descriptor, "w") as handle:
                        handle.write("IDENTITY_URL=%s\nIDENTITY_REALM=%s\nSITE_REGISTRAR_SECRET=%s\n" % (
                            KC, REALM, registrar_secret))
                    log("settings for a web host written to %s" % arguments.write_conf)
                log("left running at %s and %s; remove with: ./prove.py --down" % (KC, FX))
                return 0

            registrar = post_form("%s/realms/%s/protocol/openid-connect/token" % (KC, REALM),
                                  {"grant_type": "client_credentials"}, basic=("site-registrar", registrar_secret))
            site_secret = secrets.token_hex(24)
            admin("POST", "/%s/clients" % REALM, registrar["access_token"], {
                "clientId": "site-proof.example", "secret": site_secret, "publicClient": False,
                "standardFlowEnabled": True, "directAccessGrantsEnabled": False,
                "redirectUris": [SITE_REDIRECT]})
            log("the registrar credential registered a client for a site")

            tokens, extra_pages = sign_in(person, account, "site-proof.example", site_secret)
            claims = claims_of(tokens["id_token"])
            log("the site was told: preferred_username=%r email=%r name=%r" % (
                claims.get("preferred_username"), claims.get("email"), claims.get("name")))
            assert claims.get("email") == person["email"], claims
            if extra_pages:
                log("Keycloak asked the visitor %d extra question(s): %s" % (len(extra_pages), "; ".join(extra_pages)))
            else:
                log("Keycloak asked the visitor nothing: one click at the campus sign-in was the whole of it")

            master = post_form("%s/realms/master/protocol/openid-connect/token" % KC, {
                "grant_type": "password", "client_id": "admin-cli", "username": "admin", "password": admin_password})
            users = admin("GET", "/%s/users?username=%s&exact=true" % (
                REALM, urllib.parse.quote(claims["preferred_username"])), master["access_token"])
            (user,) = users
            links = admin("GET", "/%s/users/%s/federated-identity" % (REALM, user["id"]), master["access_token"])
            (link,) = links
            assert link["identityProvider"] == "campus" and link["userId"] == account, links
            log("Keycloak ties that account to campus identity %s, which is %s" % (link["userId"], person["name"]))

            try:
                admin("GET", "/%s/users" % REALM, registrar["access_token"])
                raise AssertionError("the registrar credential could list people; it should only manage clients")
            except urllib.error.HTTPError as error:
                assert error.code == 403, error.code
                log("the registrar credential was refused the list of people (403), as it should be")

            found = admin("GET", "/%s/clients?clientId=site-proof.example" % REALM, registrar["access_token"])
            admin("DELETE", "/%s/clients/%s" % (REALM, found[0]["id"]), registrar["access_token"])
            log("the registrar credential removed the site's client again")
            log("PASS")
            if arguments.keep:
                log("--keep: Keycloak at %s, Fauxbus at %s; stop with: docker compose -p %s down --volumes" % (KC, FX, PROJECT))
                input("press Enter to tear it down ")
        except Exception:
            for service in ("fauxbus", "keycloak"):
                print("--- last lines of %s ---" % service, file=sys.stderr)
                print(compose(environment, "logs", "--tail", "30", service, check=False), file=sys.stderr)
            raise
        finally:
            if not arguments.up_only:
                compose(environment, "down", "--volumes", check=False)
                log("stack removed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
