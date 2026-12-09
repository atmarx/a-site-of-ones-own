"""The hosting team switches a site to another theme from the catalog when its owners ask (site-theme)."""

import importlib.machinery
import importlib.util
import json
import tempfile
import types
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
_loader = importlib.machinery.SourceFileLoader("site_theme", str(PLATFORM / "bin" / "site-theme"))
tool = importlib.util.module_from_spec(importlib.util.spec_from_loader("site_theme", _loader))
_loader.exec_module(tool)

CATALOG = json.loads((PLATFORM / "catalog.json").read_text(encoding="utf-8"))
LAB = "lab.chem.example.edu"


class Site:
    """Stands in for WordPress's command line on one site: remembers what was asked and which themes are there."""

    def __init__(self, on="twentytwentyfive", installed=None, fail=(), wordpress=True):
        self.on, self.installed = on, set(installed or [on])
        self.fail, self.wordpress, self.asked = set(fail), wordpress, []

    def __call__(self, user, root, *command):
        self.asked.append(command)
        done = lambda code=0, out="", err="": types.SimpleNamespace(returncode=code, stdout=out, stderr=err)  # noqa: E731
        if command[:2] in self.fail:
            return done(1, err="Error: it did not go.\n")
        if command == ("core", "is-installed"):
            return done(0 if self.wordpress else 1)
        if command[:2] == ("theme", "list"):
            return done(0, self.on + "\n")
        if command[:2] == ("theme", "is-installed"):
            return done(0 if command[2] in self.installed else 1)
        if command[:2] == ("theme", "install"):
            self.installed.add(command[2])
        if command[:2] == ("theme", "activate"):
            self.on = command[2]
        if command[:2] == ("theme", "delete"):
            self.installed.discard(command[2])
        return done()


class Switching(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = folder.name
        (Path(self.root) / "wp-config.php").write_text("<?php\n", encoding="utf-8")
        self.said = []

    def switch(self, site, wanted, off=None, catalog=CATALOG):
        return tool.switch(LAB, "chem_lab", self.root, wanted, catalog, {} if off is None else off, wp=site, say=self.said.append)

    def test_a_catalog_theme_is_installed_and_made_the_sites(self):
        site = Site()
        status, done = self.switch(site, "twentytwentyfour")
        self.assertEqual((status, done), (0, {"site": LAB, "to": "twentytwentyfour", "from": "twentytwentyfive"}))
        self.assertIn(("theme", "install", "twentytwentyfour"), site.asked)
        self.assertEqual(site.on, "twentytwentyfour")
        self.assertIn("Its pages and their words are as they were.", " ".join(self.said))

    def test_only_a_catalog_theme(self):
        for never in ("astra", "generatepress", "hello-elementor", "twentytwenty"):
            site = Site()
            status, done = self.switch(site, never)
            self.assertEqual((status, done), (1, None), never)
            self.assertEqual([c for c in site.asked if c[:2] in (("theme", "install"), ("theme", "activate"))], [], never)
        self.assertIn("is not a theme in the catalog", self.said[0])

    def test_one_held_at_a_read_version_goes_on_at_that_version(self):
        site = Site()
        self.switch(site, "ollie")
        pin = next(theme["pin"] for theme in CATALOG["themes"] if theme["slug"] == "ollie")
        self.assertIn(("theme", "install", "ollie", "--version=%s" % pin), site.asked)

    def test_and_is_refused_if_the_catalog_does_not_say_which_version(self):
        """Never the newest of something nobody has read."""
        for odd in (None, "", "latest", "1.6.6 --force"):
            made = json.loads(json.dumps(CATALOG))
            for theme in made["themes"]:
                if theme["slug"] == "ollie":
                    theme["pin"] = odd
            site = Site()
            self.assertEqual(self.switch(site, "ollie", catalog=made), (1, None), odd)
            self.assertEqual([c for c in site.asked if c[:2] == ("theme", "install")], [], odd)

    def test_one_switched_off_for_the_whole_host_is_refused(self):
        site = Site()
        self.assertEqual(self.switch(site, "kadence", off={"kadence": "a hole, no fix yet"}), (1, None))
        self.assertEqual(site.on, "twentytwentyfive")
        self.assertIn("switched off on every site", self.said[0])

    def test_the_theme_it_was_on_goes_and_the_default_stays(self):
        site = Site(on="kadence", installed={"kadence", "twentytwentyfive"})
        self.switch(site, "extendable")
        self.assertEqual(site.installed, {"extendable", "twentytwentyfive"})
        site = Site()
        self.switch(site, "extendable")
        self.assertEqual(site.installed, {"extendable", "twentytwentyfive"}, "the default is what a site falls back to")

    def test_a_site_without_the_default_gets_it_back(self):
        site = Site(on="kadence", installed={"kadence"})
        self.switch(site, "extendable")
        self.assertIn("twentytwentyfive", site.installed)

    def test_already_on_it_changes_nothing(self):
        site = Site(on="extendable", installed={"extendable", "twentytwentyfive"})
        self.assertEqual(self.switch(site, "extendable"), (0, None))
        self.assertEqual([c for c in site.asked if c[0] == "theme" and c[1] not in ("list",)], [])

    def test_a_theme_that_will_not_install_leaves_the_site_as_it_was(self):
        site = Site(fail=[("theme", "install")])
        self.assertEqual(self.switch(site, "extendable"), (1, None))
        self.assertEqual(site.on, "twentytwentyfive")
        self.assertIn("nothing was changed", self.said[0])

    def test_one_that_will_not_activate_is_said_and_the_old_theme_is_not_removed(self):
        site = Site(on="kadence", installed={"kadence", "twentytwentyfive"}, fail=[("theme", "activate")])
        self.assertEqual(self.switch(site, "extendable"), (1, None))
        self.assertIn("kadence", site.installed)
        self.assertIn("It is still on kadence", self.said[0])

    def test_asked_with_no_theme_it_says_which_and_lists_the_catalogs(self):
        site = Site()
        self.assertEqual(self.switch(site, None), (0, None))
        self.assertIn("is on Twenty Twenty-Five", self.said[0])
        self.assertIn("ollie", self.said[2])
        self.assertEqual([c for c in site.asked if c[:2] in (("theme", "install"), ("theme", "activate"), ("theme", "delete"))], [])

    def test_a_site_of_files_has_no_theme(self):
        (Path(self.root) / "wp-config.php").unlink()
        (Path(self.root) / "index.html").write_text("<h1>x</h1>", encoding="utf-8")
        site = Site(wordpress=False)
        self.assertEqual(self.switch(site, "extendable"), (1, None))
        self.assertIn("has no WordPress in it", self.said[0])

    def test_a_reason_printed_in_colour_is_said_plainly(self):
        done = types.SimpleNamespace(stderr="\x1b[31;1mError:\x1b[0m No such theme.\n", stdout="")
        self.assertEqual(tool.last_line(done), "Error: No such theme.")


class TheCommand(unittest.TestCase):
    SOURCE = (PLATFORM / "bin" / "site-theme").read_text(encoding="utf-8")

    def test_the_site_is_asked_as_its_own_account_and_never_as_root(self):
        self.assertIn('["runuser", "-u", user, "--", WP, "--path=%s" % root, *arguments]', self.SOURCE)

    def test_a_name_is_taken_only_in_the_shape_of_one(self):
        for never in ("--all", "a b", "../x", "UPPER", "x;y", ""):
            self.assertIsNone(tool.SLUG.match(never), never)

    def test_a_switch_is_written_down_with_who_made_it(self):
        with tempfile.TemporaryDirectory() as folder:
            log = Path(folder) / "log" / "theme.log"
            tool.record({"site": LAB, "to": "ollie", "from": "twentytwentyfive"}, log)
            line = json.loads(log.read_text(encoding="utf-8"))
            self.assertEqual((line["site"], line["to"], line["from"]), (LAB, "ollie", "twentytwentyfive"))
            self.assertIn("by", line)
            self.assertRegex(line["time"], r"\A\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ\Z")

    def test_the_runbook_says_how(self):
        runbook = (PLATFORM.parent / "playbook" / "runbook.md").read_text(encoding="utf-8")
        self.assertIn("sudo site-theme lab.unit.example.edu twentytwentyfour", runbook)


if __name__ == "__main__":
    unittest.main()
