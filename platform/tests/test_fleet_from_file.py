"""The night never asks WordPress.org for a newer copy of a plugin this host installs from its own file (fleet-update)."""

import importlib.machinery
import importlib.util
import json
import types
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
_loader = importlib.machinery.SourceFileLoader("fleet_update_for_files", str(PLATFORM / "bin" / "fleet-update"))
tool = importlib.util.module_from_spec(importlib.util.spec_from_loader("fleet_update_for_files", _loader))
_loader.exec_module(tool)

CATALOG = json.loads((PLATFORM / "catalog.json").read_text(encoding="utf-8"))
SOURCE = (PLATFORM / "bin" / "fleet-update").read_text(encoding="utf-8")


def plugin(name, version="0.2.0", update="none", offered=None):
    return {"name": name, "status": "active", "version": version, "update": update, "update_version": offered}


def stock(plugins, from_file=()):
    return {"wordpress": CATALOG["wordpress"]["release"] + ".0", "plugins": list(plugins), "themes": [], "from_file": list(from_file)}


class Site:
    def __init__(self):
        self.asked = []

    def wp(self, *command):
        self.asked.append(command)
        return types.SimpleNamespace(returncode=0, stdout="", stderr="")


def plugin_step(site):
    return next(command for command in site.asked if command[:2] == ("plugin", "update"))


class TheUpdateStep(unittest.TestCase):
    def test_a_plugin_from_the_hosts_own_file_is_left_out_of_the_update(self):
        site = Site()
        tool.update(site, CATALOG, stock([plugin("people")], from_file=["people"]))
        self.assertEqual(plugin_step(site), ("plugin", "update", "--all", "--exclude=people"))

    def test_several_are_left_out_together(self):
        site = Site()
        tool.update(site, CATALOG, stock([], from_file=["people", "another-one"]))
        self.assertEqual(plugin_step(site), ("plugin", "update", "--all", "--exclude=another-one,people"))

    def test_a_site_with_none_is_updated_as_it_always_was(self):
        site = Site()
        tool.update(site, CATALOG, stock([plugin("contact-form-7")]))
        self.assertEqual(plugin_step(site), ("plugin", "update", "--all"))

    def test_a_name_that_is_not_plain_never_reaches_the_command(self):
        site = Site()
        tool.update(site, CATALOG, stock([], from_file=["people", "x --version=9", "a,b", 7]))
        self.assertEqual(plugin_step(site), ("plugin", "update", "--all", "--exclude=people"))

    def test_only_what_a_site_has_and_the_host_keeps_from_a_file_is_its_from_file(self):
        self.assertIn('stock["from_file"] = sorted(plugin["name"] for plugin in stock["plugins"] if plugin["name"] in (from_file or {}))', SOURCE)

    def test_the_names_come_from_the_folder_of_files_and_are_read_once(self):
        self.assertEqual(SOURCE.count("kept_packages.from_a_file()"), 1)
        self.assertLess(SOURCE.index("kept_packages.from_a_file()"), SOURCE.index("for site in order_sites(sites, arguments.canary):"))
        self.assertEqual(SOURCE.count("plugins_known, kept, from_file, signs_in)"), 2)


class WhatTheReportSays(unittest.TestCase):
    def test_wordpress_org_listing_the_name_is_not_an_update_waiting(self):
        taken = stock([plugin("people", update="available", offered="9.9.9"), plugin("contact-form-7", "6.0", "available", "6.1")],
                      from_file=["people"])
        self.assertEqual(tool.pending(taken, CATALOG), [("plugin", "contact-form-7", "6.1")])

    def test_it_is_said_plainly_and_is_not_a_failure(self):
        taken = stock([plugin("people", update="available", offered="9.9.9")], from_file=["people"])
        lines = tool.file_lines(taken, {"people": "0.2.0"})
        self.assertEqual(lines, ["WordPress.org now lists a plugin named people, version 9.9.9.  "
                                 "This host installs its own from a file and did not take it"])
        self.assertIn('stock["kept"] = kept_lines(stock, catalog, kept) + file_lines(stock, from_file)', SOURCE)

    def test_a_version_offered_that_is_not_plain_is_not_printed(self):
        taken = stock([plugin("people", update="available", offered="1.0\n  BROKEN  every site")], from_file=["people"])
        self.assertNotIn("BROKEN", tool.file_lines(taken, {"people": "0.2.0"})[0])

    def test_a_copy_that_is_not_the_files_version_is_said_with_the_command_that_brings_it_level(self):
        lines = tool.file_lines(stock([plugin("people", "0.1.0")]), {"people": "0.2.0"})
        self.assertEqual(len(lines), 1)
        self.assertIn("people states 0.1.0 here and the file is 0.2.0.  Its files are compared with the file whatever it states", lines[0])
        self.assertNotIn("not compared", lines[0])
        self.assertIn("kept-plugins --put people --on this site", lines[0])

    def test_a_copy_level_with_the_file_is_not_mentioned(self):
        self.assertEqual(tool.file_lines(stock([plugin("people", "0.2.0")]), {"people": "0.2.0"}), [])

    def test_a_file_that_cannot_be_used_is_said_since_nothing_was_compared(self):
        lines = tool.file_lines(stock([plugin("people", "0.2.0")]), {"people": False})
        self.assertIn("that file cannot be used, so this copy's files were not compared", lines[0])

    def test_a_file_that_states_no_version_says_nothing_about_versions(self):
        self.assertEqual(tool.file_lines(stock([plugin("people", "0.2.0")]), {"people": None}), [])

    def test_the_night_tells_a_file_that_cannot_be_used_from_one_that_states_no_version(self):
        source = (PLATFORM / "bin" / "fleet-update").read_text(encoding="utf-8")
        self.assertIn('from_file[slug] = held.get("version") if held and "why" not in held else False', source)

    def test_a_plugin_the_host_does_not_keep_from_a_file_is_not_mentioned(self):
        self.assertEqual(tool.file_lines(stock([plugin("contact-form-7", "6.0", "available", "6.1")]), {"people": "0.2.0"}), [])
        self.assertEqual(tool.file_lines(stock([plugin("people")]), None), [])

    def test_the_kept_list_alone_does_not_stop_an_update(self):
        """A plugin kept on the host's say with no file may be WordPress.org's own, and goes on being updated from there."""
        self.assertIn("It is still updated, still compared with its release", SOURCE)
        self.assertIn("The exception is a kept plugin the host installs from a file of its own", SOURCE)


if __name__ == "__main__":
    unittest.main()
