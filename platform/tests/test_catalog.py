"""The catalog is read by tools, so its shape is a contract."""

import json
import re
import unittest
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[2]


class CatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = json.loads((REPOSITORY / "platform" / "catalog.json").read_text(encoding="utf-8"))
        cls.page = (REPOSITORY / "playbook" / "catalog.md").read_text(encoding="utf-8")

    def test_every_entry_has_a_known_standing(self):
        standings = set(self.catalog["standings"])
        for entry in self.catalog["themes"] + self.catalog["plugins"]:
            self.assertIn(entry["standing"], standings, entry["slug"])

    def test_anything_short_of_supported_says_why(self):
        for entry in self.catalog["themes"] + self.catalog["plugins"]:
            if entry["standing"] != "supported":
                self.assertTrue(entry.get("concern"), entry["slug"])

    def test_exactly_one_default_theme(self):
        self.assertEqual(sum(1 for theme in self.catalog["themes"] if theme["default"]), 1)

    def test_plugins_declare_how_they_are_installed(self):
        for plugin in self.catalog["plugins"]:
            self.assertIn(plugin["install"], {"every-site", "on-request", "platform"}, plugin["slug"])
            self.assertRegex(plugin["slug"], r"^[a-z0-9-]+$")

    def test_one_plugin_per_need(self):
        needs = [plugin["need"] for plugin in self.catalog["plugins"]]
        self.assertEqual(len(needs), len(set(needs)))

    def test_the_playbook_page_names_every_entry(self):
        for entry in self.catalog["themes"] + self.catalog["plugins"]:
            self.assertIn("**%s**" % entry["name"], self.page, entry["name"])

    def test_the_playbook_page_agrees_on_what_is_not_supported(self):
        for entry in self.catalog["themes"] + self.catalog["plugins"]:
            row = re.search(r"^\|.*\*\*%s\*\*.*$" % re.escape(entry["name"]), self.page, re.MULTILINE)
            self.assertIsNotNone(row, entry["name"])
            if entry.get("install") == "platform":
                continue
            self.assertIn(entry["standing"].capitalize(), row.group(0), entry["name"])


if __name__ == "__main__":
    unittest.main()
