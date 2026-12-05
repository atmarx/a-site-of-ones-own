"""The cast sheet for a rehearsal host (platform/bin/build-cast-sheet)."""

import importlib.machinery
import importlib.util
import tempfile
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
_loader = importlib.machinery.SourceFileLoader("build_cast_sheet", str(PLATFORM / "bin" / "build-cast-sheet"))
_spec = importlib.util.spec_from_loader("build_cast_sheet", _loader)
sheet = importlib.util.module_from_spec(_spec)
_loader.exec_module(sheet)

CAST = {
    "institution": {"name": "Example <University>", "domain": "example.test"},
    "people": [
        {"id": "a-one", "name": "A. One", "email": "A.One@example.test", "unit": "Chemistry", "title": "Professor"},
        {"id": "b-two", "name": "B. Two", "email": "b.two@example.test"},
        {"id": "c-three", "name": "C. Three", "email": "c.three@example.test"},
    ],
}
SITES = [
    {"name": "Alpha Lab", "address": "https://alpha.chem.example.test/", "connected": True, "accounts": [
        {"email": "a.one@example.test", "roles": ["editor"]},
        {"email": "support@example.test", "roles": ["administrator"]},
        {"email": "c.three@example.test", "roles": []}]},
    {"name": "Beta Group", "address": "https://beta.cs.example.test/", "connected": False, "accounts": [
        {"email": "a.one@example.test", "roles": ["author"]}]},
]


class ArrangeTests(unittest.TestCase):
    def setUp(self):
        self.people = {person["id"]: person for person in sheet.arrange(CAST, SITES)}

    def test_accounts_are_matched_by_address_whatever_the_case(self):
        self.assertEqual([place["name"] for place in self.people["a-one"]["places"]], ["Alpha Lab", "Beta Group"])
        self.assertEqual(self.people["a-one"]["places"][0]["role"], "editor")

    def test_someone_with_no_account_has_no_places(self):
        self.assertEqual(self.people["b-two"]["places"], [])

    def test_an_account_with_no_role_is_kept_and_marked(self):
        self.assertIsNone(self.people["c-three"]["places"][0]["role"])

    def test_accounts_outside_the_cast_are_never_shown(self):
        page = sheet.render(CAST, sheet.arrange(CAST, SITES))
        self.assertNotIn("support@example.test", page)


class RenderTests(unittest.TestCase):
    def setUp(self):
        self.page = sheet.render(CAST, sheet.arrange(CAST, SITES))

    def test_it_says_the_cast_is_fictional_and_asks_not_to_be_indexed(self):
        self.assertIn("is fictional, and so is everyone on this page", self.page)
        self.assertIn('<meta name="robots" content="noindex, nofollow">', self.page)

    def test_names_are_escaped(self):
        self.assertIn("Example &lt;University&gt;", self.page)
        self.assertNotIn("Example <University>", self.page)

    def test_a_working_account_gets_a_sign_in_link(self):
        self.assertIn('href="https://alpha.chem.example.test/wp-login.php">Sign in to Alpha Lab</a>', self.page)
        self.assertIn("as Editor", self.page)

    def test_a_site_still_on_passwords_gets_no_sign_in_link(self):
        self.assertNotIn("https://beta.cs.example.test/wp-login.php", self.page)
        self.assertIn("not on campus sign-in yet", self.page)

    def test_the_outsider_is_described_as_one(self):
        self.assertIn("Has no account on any site.", self.page)

    def test_the_page_carries_no_password_field_or_value(self):
        self.assertNotIn("<input", self.page)
        self.assertNotIn("<form", self.page)


class StagingTests(unittest.TestCase):
    def conf(self, text):
        handle = tempfile.NamedTemporaryFile("w", suffix=".conf", delete=False)
        handle.write(text)
        handle.close()
        self.addCleanup(Path(handle.name).unlink)
        return handle.name

    def test_a_marked_host_is_a_rehearsal(self):
        self.assertTrue(sheet.is_staging(self.conf("TLS_MODE=edge\nSTAGING=1\n")))

    def test_an_unmarked_host_is_not(self):
        self.assertFalse(sheet.is_staging(self.conf("TLS_MODE=edge\nSTAGING=\n")))
        self.assertFalse(sheet.is_staging(self.conf("TLS_MODE=edge\n")))
        self.assertFalse(sheet.is_staging("/nonexistent/platform.conf"))


if __name__ == "__main__":
    unittest.main()
