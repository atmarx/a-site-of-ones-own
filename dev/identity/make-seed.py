#!/usr/bin/env python3
"""Build the Fauxbus seed for the development identity stack from a cast file.

    make-seed.py cast.json --fauxbus-url URL --keycloak-url URL [--realm NAME] [--output FILE]

Fauxbus is a stand-in for Globus Auth and Globus Groups.  It starts from one
"seed" document describing the world: who exists, which groups they are in,
and which applications may ask it to sign people in.  This writes that
document from a short, readable cast file, so the cast can be edited by a
person and the seed never is.

What it puts in the seed:

  - the institution, as an identity provider;
  - each person, as an account holding one identity at that institution;
  - one group per site, meaning "may sign in to this site", with the site's
    owner as its manager and the listed members as members;
  - a login client, which is how Keycloak asks Fauxbus to sign someone in;
  - a provisioner client, which is an administrator of every site group, the
    way the hosting service's own credential would be at a real campus.

Every identifier is derived from a name, so building twice gives the same
seed, and adding a person does not renumber anyone else.

The two client secrets are fixtures, printed in the seed, and say so.
Fauxbus's signing key is published on purpose: anyone can forge its tokens,
so nobody can be tempted to trust one.  Never point anything real at it.
"""

import argparse
import json
import sys
import time
import uuid
from pathlib import Path

NAMESPACE = uuid.UUID("5b0f2c0e-6a55-4d0b-9b0a-7d2d4f6a1c10")
GLOBUS_ID_PROVIDER = "41143743-f3c8-4d60-bbdb-eeecaba85bd9"
LOGIN_SECRET = "login-client-secret-not-a-real-one"
PROVISIONER_SECRET = "provisioner-secret-not-a-real-one"

GROUP_POLICIES = {
    "authentication_assurance_timeout": 28800,
    "group_members_visibility": "managers",
    "group_visibility": "private",
    "is_high_assurance": False,
    "join_requests": False,
    "signup_fields": [],
}


def derived(kind, name):
    return str(uuid.uuid5(NAMESPACE, "%s:%s" % (kind, name)))


def identifiers(cast):
    """The stable identifiers other tools need, by name."""
    domain = cast["institution"]["domain"]
    return {
        "provider": derived("provider", domain),
        "login_client": derived("client", "login"),
        "provisioner_client": derived("client", "provisioner"),
        "people": {person["id"]: derived("identity", person["email"]) for person in cast["people"]},
        "groups": {site["id"]: derived("group", site["id"]) for site in cast["sites"]},
    }


def build(cast, fauxbus_url, keycloak_url, realm, clock=None):
    ids = identifiers(cast)
    people = {person["id"]: person for person in cast["people"]}
    institution = cast["institution"]

    accounts = {}
    for person in cast["people"]:
        identity = ids["people"][person["id"]]
        accounts[identity] = {"identities": {identity: {
            "email": person["email"],
            "identity_provider": ids["provider"],
            "name": person["name"],
            "organization": institution["name"],
            "username": person["email"],
        }}}

    provisioner_username = "%s@clients.auth.globus.org" % ids["provisioner_client"]
    groups = {}
    for site in cast["sites"]:
        if site["owner"] not in people:
            raise ValueError("site %s names an owner who is not in the cast: %s" % (site["id"], site["owner"]))
        memberships = {ids["provisioner_client"]: {
            "role": "admin", "status": "active", "username": provisioner_username}}
        for member, role in [(site["owner"], "manager")] + [(member, "member") for member in site.get("members", [])]:
            if member not in people:
                raise ValueError("site %s names a member who is not in the cast: %s" % (site["id"], member))
            memberships.setdefault(ids["people"][member], {
                "role": role, "status": "active", "username": people[member]["email"]})
        groups[ids["groups"][site["id"]]] = {
            "name": "Site: %s" % site["id"],
            "description": "May sign in to %s." % site["name"],
            "enforce_session": False,
            "group_type": "regular",
            "membership_fields": {},
            "memberships": memberships,
            "parent_id": None,
            "policies": dict(GROUP_POLICIES),
            "session_limit": 28800,
            "session_timeouts": {},
            "subscription_admin_verified_id": None,
            "subscription_id": None,
            "subscription_info": None,
        }

    return {
        "version": 0,
        "clock": int(clock if clock is not None else time.time()),
        "counters": {"group": len(groups)},
        "preferences": {},
        "oidc": {"issuer": fauxbus_url.rstrip("/"), "signed_token_clock": "wall"},
        "identity_providers": {
            ids["provider"]: {"name": institution["name"]},
            GLOBUS_ID_PROVIDER: {"name": "Globus ID"},
        },
        "accounts": accounts,
        "identities": {},
        "clients": {
            ids["login_client"]: {
                "name": "Research sites sign-in (development)",
                "redirect_uris": ["%s/realms/%s/broker/campus/endpoint" % (keycloak_url.rstrip("/"), realm)],
                "required_idp": ids["provider"],
                "secret": LOGIN_SECRET,
                "username": "%s@clients.auth.globus.org" % ids["login_client"],
            },
            ids["provisioner_client"]: {
                "name": "Research sites provisioner (development)",
                "redirect_uris": [],
                "required_idp": None,
                "secret": PROVISIONER_SECRET,
                "username": provisioner_username,
            },
        },
        "groups": groups,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("cast")
    parser.add_argument("--fauxbus-url", required=True, help="the address a browser uses for Fauxbus")
    parser.add_argument("--keycloak-url", required=True, help="the address a browser uses for Keycloak")
    parser.add_argument("--realm", default="research-sites")
    parser.add_argument("--output", default="-")
    parser.add_argument("--ids", action="store_true", help="print the derived identifiers instead of the seed")
    arguments = parser.parse_args()

    cast = json.loads(Path(arguments.cast).read_text(encoding="utf-8"))
    try:
        document = identifiers(cast) if arguments.ids else build(
            cast, arguments.fauxbus_url, arguments.keycloak_url, arguments.realm)
    except (KeyError, ValueError) as error:
        print("cast: %s" % error, file=sys.stderr)
        return 1
    text = json.dumps(document, indent=2, sort_keys=True) + "\n"
    if arguments.output == "-":
        sys.stdout.write(text)
    else:
        Path(arguments.output).write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
