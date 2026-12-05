"""The development identity stack's seed builder (dev/identity/make-seed.py)."""

import importlib.util
import json
import unittest
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[2]
IDENTITY = REPOSITORY / "dev" / "identity"
_spec = importlib.util.spec_from_file_location("make_seed", IDENTITY / "make-seed.py")
make_seed = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(make_seed)

CAST = json.loads((IDENTITY / "cast.json").read_text(encoding="utf-8"))


def build(cast=CAST):
    return make_seed.build(cast, "https://globus.example.test/", "https://login.example.test", "research-sites", clock=1)


class SeedTests(unittest.TestCase):
    def test_same_cast_gives_the_same_seed(self):
        self.assertEqual(build(), build())

    def test_every_person_is_an_account_at_the_institution(self):
        seed = build()
        ids = make_seed.identifiers(CAST)
        self.assertEqual(set(seed["accounts"]), set(ids["people"].values()))
        for person in CAST["people"]:
            identity = seed["accounts"][ids["people"][person["id"]]]["identities"][ids["people"][person["id"]]]
            self.assertEqual(identity["username"], person["email"])
            self.assertEqual(identity["identity_provider"], ids["provider"])

    def test_one_group_per_site_with_owner_as_manager_and_provisioner_as_admin(self):
        seed = build()
        ids = make_seed.identifiers(CAST)
        self.assertEqual(len(seed["groups"]), len(CAST["sites"]))
        for site in CAST["sites"]:
            memberships = seed["groups"][ids["groups"][site["id"]]]["memberships"]
            self.assertEqual(memberships[ids["people"][site["owner"]]]["role"], "manager")
            self.assertEqual(memberships[ids["provisioner_client"]]["role"], "admin")

    def test_somebody_in_the_cast_belongs_to_no_site(self):
        """The cast needs an outsider, to test that outsiders are kept out."""
        seed = build()
        ids = make_seed.identifiers(CAST)
        in_a_group = {member for group in seed["groups"].values() for member in group["memberships"]}
        self.assertTrue(set(ids["people"].values()) - in_a_group)

    def test_login_client_returns_to_the_broker_and_requires_the_institution(self):
        seed = build()
        ids = make_seed.identifiers(CAST)
        client = seed["clients"][ids["login_client"]]
        self.assertEqual(client["redirect_uris"], ["https://login.example.test/realms/research-sites/broker/campus/endpoint"])
        self.assertEqual(client["required_idp"], ids["provider"])
        self.assertEqual(seed["oidc"], {"issuer": "https://globus.example.test", "signed_token_clock": "wall"})

    def test_fixture_secrets_say_what_they_are(self):
        for client in build()["clients"].values():
            self.assertIn("not-a-real-one", client["secret"])

    def test_a_site_owned_by_a_stranger_is_refused(self):
        cast = json.loads(json.dumps(CAST))
        cast["sites"][0]["owner"] = "nobody"
        with self.assertRaises(ValueError):
            build(cast)

    def test_adding_a_person_does_not_renumber_anyone(self):
        cast = json.loads(json.dumps(CAST))
        cast["people"].insert(0, {"id": "new-person", "name": "New Person", "email": "new.person@northwinds.edu"})
        before, after = make_seed.identifiers(CAST), make_seed.identifiers(cast)
        for person, identity in before["people"].items():
            self.assertEqual(after["people"][person], identity)


class RealmTests(unittest.TestCase):
    def test_realm_file_is_valid_and_keeps_no_secret(self):
        text = (IDENTITY / "realm.json").read_text(encoding="utf-8")
        realm = json.loads(text)
        self.assertEqual(realm["clients"][0]["secret"], "${SITE_REGISTRAR_SECRET}")
        self.assertEqual(realm["identityProviders"][0]["config"]["clientSecret"], "${CAMPUS_LOGIN_CLIENT_SECRET}")

    def test_registrar_can_manage_clients_and_nothing_about_people(self):
        realm = json.loads((IDENTITY / "realm.json").read_text(encoding="utf-8"))
        roles = realm["users"][0]["clientRoles"]["realm-management"]
        self.assertIn("manage-clients", roles)
        self.assertFalse([role for role in roles if "user" in role or role == "realm-admin"])


if __name__ == "__main__":
    unittest.main()
