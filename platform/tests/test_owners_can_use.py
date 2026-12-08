"""A site's owners are Editors; a plugin they are meant to use says which permission that takes, and they are given it."""

import json
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
ENFORCE = (PLATFORM / "bin" / "site-enforce").read_text(encoding="utf-8")
CATALOG = json.loads((PLATFORM / "catalog.json").read_text(encoding="utf-8"))


class OwnersCanUseWhatTheyAreMeantTo(unittest.TestCase):
    BLOCK = ENFORCE[ENFORCE.index("# --- a site's owners can use the plugins they are meant to use"):ENFORCE.index("# --- no downloaded archives")]

    def test_the_publications_plugin_says_what_its_owners_need_and_no_more(self):
        needs = {plugin["slug"]: plugin.get("owners_need") for plugin in CATALOG["plugins"] if plugin.get("owners_need")}
        self.assertEqual(needs.get("teachpress"), ["use_teachpress"], "its courses permission is not an owner's")

    def test_a_site_that_got_the_plugin_later_is_put_right(self):
        """Until this, only new-site gave it: a site given the plugin afterwards left its owners outside."""
        self.assertIn('select(.owners_need)', self.BLOCK)
        self.assertIn('plugin list --status=active --field=name', self.BLOCK)
        self.assertIn('cap add editor "${capability}"', self.BLOCK)
        self.assertLess(self.BLOCK.index("if (( ! check_only )); then"), self.BLOCK.index("cap add editor"), "a check looks and gives nothing")

    def test_only_a_plugin_that_is_switched_on_and_only_what_the_catalog_names(self):
        self.assertIn('grep -qxF -- "${slug}" <<< "${active}" || continue', self.BLOCK)
        self.assertIn('"${capability}" =~ ^[a-z][a-z0-9_]{2,60}$', self.BLOCK)
        self.assertNotIn("administrator", self.BLOCK)
        self.assertNotIn("proposer", self.BLOCK, "someone who only drafts is not given a plugin's screens")

    def test_new_site_and_the_nightly_check_read_the_same_line_of_the_catalog(self):
        self.assertIn("(.owners_need // [])[]", (PLATFORM / "bin" / "new-site").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
