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


class WhatOwnersNeed(unittest.TestCase):
    """A site's owners are Editors.  A plugin that keeps its screens for Administrators is no use to them."""

    def setUp(self):
        self.catalog = json.loads((REPOSITORY / "platform" / "catalog.json").read_text(encoding="utf-8"))
        self.new_site = (REPOSITORY / "platform" / "bin" / "new-site").read_text(encoding="utf-8")

    def test_the_publications_plugin_says_which_permission_its_owners_need(self):
        entry = next(plugin for plugin in self.catalog["plugins"] if plugin["slug"] == "teachpress")
        self.assertEqual(entry["owners_need"], ["use_teachpress"])

    def test_a_permission_is_a_plain_name(self):
        for plugin in self.catalog["plugins"]:
            for capability in plugin.get("owners_need", []):
                self.assertRegex(capability, r"^[a-z][a-z0-9_]{2,60}$", plugin["slug"])

    def test_nothing_in_the_catalog_gives_owners_the_sites_styles(self):
        """An Editor cannot open Styles or the Customizer, so an owner cannot recolor a whole site.

        Asked of the reference host on 2026-12-18: as an Editor, saving a text color to a site's styles was
        refused (403) on every catalog theme.  The guide says the same thing to owners.  A permission named
        here would quietly end that.
        """
        never = {"edit_theme_options", "customize", "switch_themes", "edit_themes", "install_themes", "update_themes",
                 "manage_options", "install_plugins", "activate_plugins", "update_plugins", "edit_plugins",
                 "create_users", "edit_users", "promote_users", "delete_users"}
        for plugin in self.catalog["plugins"] + self.catalog["kept_from_a_file"]:
            self.assertFalse(never & set(plugin.get("owners_need", [])), plugin["slug"])
        guide = (REPOSITORY / "guide" / "how-it-works" / "themes.md").read_text(encoding="utf-8")
        self.assertIn("Those settings are ours to change, not yours", guide)

    def test_a_site_put_back_in_order_gives_editors_only_what_the_catalog_names(self):
        enforce = (REPOSITORY / "platform" / "bin" / "site-enforce").read_text(encoding="utf-8")
        self.assertEqual(enforce.count("cap add"), 1)
        self.assertIn('cap add editor "${capability}"', enforce)

    def test_new_site_gives_the_editor_role_what_the_catalog_names_and_nothing_else(self):
        self.assertIn("(.owners_need // [])[]", self.new_site)
        self.assertIn('wp cap add editor "${capability}"', self.new_site)
        self.assertEqual(self.new_site.count("wp cap add"), 1)
        self.assertNotIn("cap add administrator", self.new_site)


class TheContactFormKeepsItsMessages(unittest.TestCase):
    """A host built from these templates cannot send mail, so the form's messages are kept on the site."""

    def setUp(self):
        self.catalog = json.loads((REPOSITORY / "platform" / "catalog.json").read_text(encoding="utf-8"))
        self.every_site = [plugin["slug"] for plugin in self.catalog["plugins"] if plugin["install"] == "every-site"]

    def test_wherever_the_form_goes_its_keeper_goes(self):
        self.assertIn("contact-form-7", self.every_site)
        self.assertIn("flamingo", self.every_site)

    def test_the_starter_publications_page_carries_the_list(self):
        page = (REPOSITORY / "platform" / "starter" / "publications.md").read_text(encoding="utf-8")
        self.assertIn("\n[tplist]\n", page)
        self.assertIn("teachpress", self.every_site)

    def test_the_guide_says_how_the_list_gets_onto_a_page(self):
        guide = (REPOSITORY / "guide" / "site-pages" / "publications.md").read_text(encoding="utf-8")
        for said in ("`[tplist]`", '`[tpcloud show_user_filter="0"]`', "everything you import is public"):
            self.assertIn(said, guide)

    def test_a_kind_of_content_is_a_plain_name(self):
        for plugin in self.catalog["plugins"]:
            for kind in plugin.get("content_types", []):
                self.assertRegex(kind, r"^[a-z0-9_-]{1,20}$", plugin["slug"])

    def test_the_people_plugin_says_what_it_keeps_so_a_tended_roster_is_seen(self):
        entry = next(plugin for plugin in self.catalog["plugins"] if plugin["need"] == "people page")
        self.assertEqual(entry["content_types"], ["labmates_person"], "the roster would not count as the site being edited")
        self.assertEqual((entry["slug"], entry["install"]), ("labmates", "every-site"))

    def test_a_name_the_host_has_a_file_for_is_never_fetched_by_name_for_a_new_site(self):
        """A host that kept a plugin from a file before the catalog listed it goes on using its file.

        The nightly update already leaves such a name alone.  A new site must too, or it would carry the
        directory's copy while the night compared it with the host's file.
        """
        new_site = (REPOSITORY / "platform" / "bin" / "new-site").read_text(encoding="utf-8")
        from_catalog = new_site.index("select(.install == \"every-site\")")
        self.assertIn("kept_packages.from_a_file()", new_site, "read as the nightly update reads it")
        sieve = new_site.index('[[ " ${from_a_file} " == *" ${listed} "* ]] || by_name=')
        fetched = new_site.index("wp plugin install ${plugins} --activate --quiet")
        self.assertLess(from_catalog, sieve)
        self.assertLess(sieve, new_site.index("plugins=\"${by_name# }\""))
        self.assertLess(new_site.index("plugins=\"${by_name# }\""), fetched)

    def test_a_plugin_kept_from_a_file_is_not_also_one_installed_by_name(self):
        by_name = {plugin["slug"] for plugin in self.catalog["plugins"]}
        needs = {plugin["need"] for plugin in self.catalog["plugins"]}
        for entry in self.catalog["kept_from_a_file"]:
            self.assertRegex(entry["slug"], r"^[a-z0-9-]+$")
            self.assertNotIn(entry["slug"], by_name)
            self.assertNotIn(entry["need"], needs, "one plugin per need")
            self.assertIn("**%s**" % entry["name"], (REPOSITORY / "playbook" / "catalog.md").read_text(encoding="utf-8"))
            for kind in entry.get("content_types", []):
                self.assertRegex(kind, r"^[a-z0-9_-]{1,20}$", entry["slug"])

    def test_what_a_visitor_sends_is_never_a_sign_the_site_is_tended(self):
        keeper = next(plugin for plugin in self.catalog["plugins"] if plugin["slug"] == "flamingo")
        self.assertNotIn("content_types", keeper)

    def test_the_starter_contact_page_carries_the_form(self):
        page = (REPOSITORY / "platform" / "starter" / "contact.md").read_text(encoding="utf-8")
        self.assertIn('\n[contact-form-7 title="Contact form 1"]\n', page)


if __name__ == "__main__":
    unittest.main()
