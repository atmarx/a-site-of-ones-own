"""The tool that connects a site to the campus sign-in (platform/bin/site-sso)."""

import importlib.machinery
import importlib.util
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


if __name__ == "__main__":
    unittest.main()
