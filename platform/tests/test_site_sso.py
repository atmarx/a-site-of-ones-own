"""The tool that connects a site to the campus sign-in (platform/bin/site-sso)."""

import importlib.machinery
import contextlib
import importlib.util
import io
import tempfile
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
_loader = importlib.machinery.SourceFileLoader("site_sso", str(PLATFORM / "bin" / "site-sso"))
_spec = importlib.util.spec_from_loader("site_sso", _loader)
site_sso = importlib.util.module_from_spec(_spec)
_loader.exec_module(site_sso)

DISCOVERY = {
    "issuer": "https://login.example.test/realms/research-sites",
    "authorization_endpoint": "https://login.example.test/realms/research-sites/protocol/openid-connect/auth",
    "token_endpoint": "https://login.example.test/realms/research-sites/protocol/openid-connect/token",
    "userinfo_endpoint": "https://login.example.test/realms/research-sites/protocol/openid-connect/userinfo",
    "jwks_uri": "https://login.example.test/realms/research-sites/protocol/openid-connect/certs",
    "end_session_endpoint": "https://login.example.test/realms/research-sites/protocol/openid-connect/logout",
}


def constants(settings=None, private=False):
    return site_sso.constants_for("lab.unit.example.test", "s3cret", DISCOVERY, settings or {}, private)


class ClientTests(unittest.TestCase):
    def test_a_site_may_only_be_returned_to_at_its_own_sign_in_address(self):
        client = site_sso.client_document("lab.unit.example.test", "s3cret")
        self.assertEqual(client["redirectUris"],
                         ["https://lab.unit.example.test/wp-admin/admin-ajax.php?action=openid-connect-authorize"])
        self.assertFalse([uri for uri in client["redirectUris"] if "*" in uri])

    def test_a_site_client_can_only_do_the_browser_sign_in(self):
        client = site_sso.client_document("lab.unit.example.test", "s3cret")
        self.assertFalse(client["publicClient"])
        self.assertTrue(client["standardFlowEnabled"])
        for off in ("implicitFlowEnabled", "directAccessGrantsEnabled", "serviceAccountsEnabled"):
            self.assertFalse(client[off], off)
        self.assertEqual(client["attributes"]["pkce.code.challenge.method"], "S256")


class ConstantTests(unittest.TestCase):
    def test_signing_in_never_creates_an_account(self):
        self.assertEqual(constants()["OIDC_CREATE_IF_DOES_NOT_EXIST"], 0)

    def test_accounts_are_matched_only_on_a_verified_address(self):
        self.assertEqual(constants()["OIDC_LINK_EXISTING_USERS"], 1)
        self.assertEqual(constants()["OIDC_LINK_UNVERIFIED_USERS"], 0)

    def test_private_address_allowance_is_off_unless_needed(self):
        self.assertIsNone(constants()["RESEARCH_WEB_HOSTING_SSO_PRIVATE"])
        self.assertIs(constants(private=True)["RESEARCH_WEB_HOSTING_SSO_PRIVATE"], True)

    def test_hint_is_only_written_when_the_host_sets_one(self):
        self.assertIsNone(constants()["RESEARCH_WEB_HOSTING_SSO_HINT"])
        self.assertEqual(constants({"IDENTITY_HINT": "campus"})["RESEARCH_WEB_HOSTING_SSO_HINT"], "campus")

    def test_disconnecting_removes_everything_connecting_wrote(self):
        self.assertEqual(set(constants()), set(site_sso.CONSTANTS))

    def test_endpoints_come_from_the_service_not_from_guesswork(self):
        self.assertEqual(constants()["OIDC_ISSUER"], DISCOVERY["issuer"])
        self.assertEqual(constants()["OIDC_ENDPOINT_JWKS_URL"], DISCOVERY["jwks_uri"])


class SettingsTests(unittest.TestCase):
    def write(self, text):
        handle = tempfile.NamedTemporaryFile("w", suffix=".conf", delete=False)
        handle.write(text)
        handle.close()
        self.addCleanup(Path(handle.name).unlink)
        return handle.name

    def test_reads_the_three_required_lines(self):
        settings = site_sso.read_settings(self.write(
            "# comment\nIDENTITY_URL=https://login.example.test/\nIDENTITY_REALM=research-sites\nSITE_REGISTRAR_SECRET='abc'\n"))
        self.assertEqual(settings["IDENTITY_URL"], "https://login.example.test")
        self.assertEqual(settings["SITE_REGISTRAR_SECRET"], "abc")

    def test_a_missing_line_is_named(self):
        with self.assertRaises(site_sso.Problem) as raised:
            site_sso.read_settings(self.write("IDENTITY_URL=https://login.example.test\n"))
        self.assertIn("IDENTITY_REALM", str(raised.exception))

    def test_a_missing_file_says_the_host_is_not_set_up(self):
        with self.assertRaises(site_sso.Problem):
            site_sso.read_settings("/nonexistent/identity.conf")


class SmallThings(unittest.TestCase):
    def test_private_addresses_are_recognised(self):
        self.assertTrue(site_sso.is_private("http://10.1.2.3:8080"))
        self.assertTrue(site_sso.is_private("http://127.0.0.1"))
        self.assertFalse(site_sso.is_private("https://93.184.216.34"))

    def test_versions_compare_as_numbers(self):
        self.assertLess(site_sso.version_tuple("3.9.9"), site_sso.version_tuple("3.11.7"))
        self.assertGreaterEqual(site_sso.version_tuple("3.11.7"), site_sso.version_tuple("3.11.7"))

    def test_the_catalog_names_a_minimum_version(self):
        self.assertTrue(site_sso.minimum_plugin_version())


class FakeSite:
    """A site that remembers what it was asked to do."""

    def __init__(self, connected, accounts=None):
        self.domain = "alpha.chem.example.test"
        self.is_connected = connected
        self.accounts = dict(accounts or {})          # email -> (id, login)
        self.commands = []
        self.links = 0

    def connected(self):
        return self.is_connected

    def account(self, email):
        return self.accounts.get(email, ("", ""))[0]

    def login_of(self, identifier):
        return next((login for number, login in self.accounts.values() if number == identifier), "")

    def new_password_link(self, email):
        self.links += 1
        return "https://alpha.chem.example.test/wp-login.php?action=rp&key=KEY&login=someone"

    def wp(self, *arguments, environment=None, check=True):
        self.commands.append(arguments)
        if arguments[:2] == ("user", "create"):
            self.accounts[arguments[3]] = ("7", arguments[2])
        return ""


def said(function, *arguments):
    import contextlib
    import io
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        function(*arguments)
    return out.getvalue()


class PeopleOnASiteWithPasswords(unittest.TestCase):
    def test_a_new_person_gets_a_link_to_choose_their_own_password(self):
        site = FakeSite(connected=False)
        text = said(site_sso.grant, site, "new.person@example.test", "editor", "New Person")
        self.assertIn("no password yet", text)
        self.assertIn("wp-login.php?action=rp", text)
        self.assertEqual(site.links, 1)

    def test_no_password_is_ever_chosen_for_them(self):
        site = FakeSite(connected=False)
        said(site_sso.grant, site, "new.person@example.test", "editor", None)
        created = [command for command in site.commands if command[:2] == ("user", "create")][0]
        self.assertFalse(any(part.startswith("--user_pass") for part in created))

    def test_on_campus_sign_in_there_is_no_link_and_asking_for_one_is_refused(self):
        site = FakeSite(connected=True)
        text = said(site_sso.grant, site, "new.person@example.test", "editor", None)
        self.assertIn("may now sign in", text)
        self.assertEqual(site.links, 0)
        with self.assertRaises(site_sso.Problem):
            site_sso.password_link(site, "new.person@example.test")

    def test_changing_a_role_does_not_hand_out_a_new_link(self):
        site = FakeSite(connected=False, accounts={"here@example.test": ("5", "here")})
        said(site_sso.grant, site, "here@example.test", "author", None)
        self.assertEqual(site.links, 0)
        self.assertIn(("user", "set-role", "5", "author"), site.commands)

    def test_a_link_for_someone_with_no_account_is_refused(self):
        with self.assertRaises(site_sso.Problem):
            site_sso.password_link(FakeSite(connected=False), "stranger@example.test")


class TakingSomeoneOffWhoIsNotFound(unittest.TestCase):
    """From review: a person who had changed their own address could not be found, and that was reported as done."""

    def test_asked_by_hand_it_says_so_and_does_nothing(self):
        site = FakeSite(connected=True)
        with contextlib.redirect_stdout(io.StringIO()) as said:
            site_sso.revoke(site, "gone@example.test")
        self.assertIn("has no account", said.getvalue())
        self.assertEqual(site.commands, [])

    def test_asked_by_the_record_it_fails_so_the_record_is_not_saved(self):
        site = FakeSite(connected=True)
        with self.assertRaises(site_sso.Problem) as failed:
            site_sso.revoke(site, "gone@example.test", must_exist=True)
        self.assertIn("Nothing was taken away", str(failed.exception))
        self.assertIn("--check", str(failed.exception))
        self.assertEqual(site.commands, [])

    def test_someone_who_is_found_is_taken_off_either_way(self):
        for must_exist in (False, True):
            site = FakeSite(connected=True, accounts={"sam@example.test": ("7", "sam")})
            with contextlib.redirect_stdout(io.StringIO()):
                site_sso.revoke(site, "sam@example.test", must_exist=must_exist)
            self.assertTrue(any("set-role" in command for command in site.commands), site.commands)


class TheHostingTeamsOwnAccount(unittest.TestCase):
    def setUp(self):
        self.site = FakeSite(connected=False, accounts={"support@example.test": ("1", "platform-support")})

    def test_it_cannot_be_revoked_demoted_or_given_a_password_link(self):
        for attempt in (lambda: site_sso.revoke(self.site, "support@example.test"),
                        lambda: site_sso.grant(self.site, "support@example.test", "subscriber", None),
                        lambda: site_sso.password_link(self.site, "support@example.test")):
            with self.assertRaises(site_sso.Problem):
                attempt()
        self.assertEqual(self.site.commands, [])
        self.assertEqual(self.site.links, 0)


class WhatATurnedAwayPersonIsShown(unittest.TestCase):
    def setUp(self):
        self.plugin = (PLATFORM / "mu-plugin" / "research-web-hosting.php").read_text(encoding="utf-8")

    def test_the_words_never_come_from_the_address(self):
        self.assertNotIn("$_GET['message']", self.plugin)

    def test_having_no_account_is_said_in_plain_words(self):
        self.assertIn("'cannot-authorize'", self.plugin)
        self.assertIn("this site has no account for you", self.plugin)

    def test_a_site_without_passwords_does_not_offer_to_reset_one(self):
        self.assertIn("add_filter( 'lost_password_html_link', '__return_empty_string' );", self.plugin)
        self.assertIn("This site does not use passwords.", self.plugin)


if __name__ == "__main__":
    unittest.main()
