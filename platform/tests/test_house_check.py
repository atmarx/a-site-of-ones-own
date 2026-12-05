"""Looking at a site's files from outside the site (platform/bin/house-check)."""

import hashlib
import importlib.machinery
import importlib.util
import json
import os
import tempfile
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]


def load(name, file):
    loader = importlib.machinery.SourceFileLoader(name, str(PLATFORM / "bin" / file))
    spec = importlib.util.spec_from_loader(name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


tool = load("house_check", "house-check")
SOURCE = (PLATFORM / "bin" / "house-check").read_text(encoding="utf-8")
CORE = {"index.php": b"<?php // front\n", "wp-admin/admin.php": b"<?php // admin\n",
        "wp-includes/version.php": b"<?php\n$wp_version = '7.1.5';\n", "wp-includes/load.php": b"<?php // load\n",
        "wp-content/plugins/hello.php": b"<?php // bundled\n"}


PLUGIN = {"forms.php": b"<?php\n/*\n * Plugin Name: Forms\n * Version: 2.4.1\n */\n", "includes/send.php": b"<?php // send\n",
          "readme.txt": b"=== Forms ===\n"}


class Site(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.root = Path(self.folder.name) / "public_html"
        self.state = Path(self.folder.name) / "state"
        for path, content in CORE.items():
            self.put(path, content)
        self.put("wp-config.php", b"<?php // settings\n")
        self.put("wp-content/uploads/2026/12/photo.jpg", b"jpeg")
        self.asked = []
        self.asked_plugins = []
        self.sums = tool.Checksums(self.state, fetch=self.fetch, fetch_plugin=self.fetch_plugin)

    def tearDown(self):
        self.folder.cleanup()

    def put(self, path, content):
        full = self.root / path
        full.parent.mkdir(parents=True, exist_ok=True)
        full.write_bytes(content)

    def fetch(self, version, locale):
        self.asked.append((version, locale))
        return {path: hashlib.md5(content).hexdigest() for path, content in CORE.items()}

    def fetch_plugin(self, slug, version):
        self.asked_plugins.append((slug, version))
        if slug != "forms":
            return None
        return {path: hashlib.sha256(content).hexdigest() for path, content in PLUGIN.items()}

    def add_plugin(self, slug="forms", files=None):
        for path, content in (PLUGIN if files is None else files).items():
            self.put("wp-content/plugins/%s/%s" % (slug, path), content)

    def look(self):
        return tool.look(str(self.root), self.sums)

    def events(self):
        return [finding["event"] for finding in self.look()[0]]


class WhatItFinds(Site):
    def test_a_site_as_installed_has_nothing_to_report(self):
        findings, notes, settings = self.look()
        self.assertEqual((findings, notes), ([], []))
        self.assertEqual(settings, hashlib.sha256(b"<?php // settings\n").hexdigest())

    def test_a_script_among_the_uploads_is_found(self):
        self.put("wp-content/uploads/2026/12/photo.php", b"<?php")
        self.put("wp-content/uploads/cache/x.PHTML", b"<?php")
        finding = self.look()[0][0]
        self.assertEqual((finding["event"], finding["count"]), ("scripts_in_uploads", 2))
        self.assertIn("2026/12/photo.php", finding["sentence"])

    def test_pictures_and_documents_are_not_scripts(self):
        for name in ("a.jpg", "b.pdf", "c.docx", "php-notes.txt", "d.php.jpg"):
            self.put("wp-content/uploads/" + name, b"x")
        self.assertEqual(self.events(), [])

    def test_a_changed_core_file_is_found(self):
        self.put("wp-includes/load.php", b"<?php // load\neval($_POST['x']);\n")
        finding = self.look()[0][0]
        self.assertEqual((finding["event"], finding["count"]), ("core_changed", 1))
        self.assertEqual(finding["paths"], ["changed wp-includes/load.php"])

    def test_a_file_wordpress_never_shipped_is_found_in_its_two_folders(self):
        self.put("wp-includes/css/dist/cache.php", b"<?php")
        self.put("wp-admin/x.txt", b"x")
        finding = self.look()[0][0]
        self.assertEqual(finding["paths"], ["added wp-admin/x.txt", "added wp-includes/css/dist/cache.php"])

    def test_a_loose_file_in_the_web_root_is_the_groups_own_business(self):
        self.put("google-verification.html", b"x")
        self.put("wp-content/themes/mine/functions.php", b"<?php")
        self.assertEqual(self.events(), [])

    def test_a_removed_bundled_plugin_or_readme_is_not_a_finding(self):
        os.unlink(self.root / "wp-content/plugins/hello.php")
        os.unlink(self.root / "index.php")
        self.assertEqual(self.events(), [])

    def test_a_core_file_swapped_for_a_link_counts_as_changed(self):
        target = Path(self.folder.name) / "elsewhere"
        target.write_bytes(CORE["wp-includes/load.php"])
        os.unlink(self.root / "wp-includes/load.php")
        os.symlink(target, self.root / "wp-includes/load.php")
        self.assertEqual(self.look()[0][0]["paths"], ["changed wp-includes/load.php"])

    def test_a_pipe_where_a_file_should_be_does_not_hang_the_look(self):
        os.unlink(self.root / "wp-includes/load.php")
        os.mkfifo(self.root / "wp-includes/load.php")
        self.assertEqual(self.look()[0][0]["paths"], ["changed wp-includes/load.php"])

    def test_checksums_are_asked_for_once_and_kept(self):
        self.look()
        self.look()
        tool.look(str(self.root), tool.Checksums(self.state, fetch=self.fetch))
        self.assertEqual(self.asked, [("7.1.5", "en_US")])

    def test_no_checksums_is_a_note_not_a_finding(self):
        def nothing(version, locale):
            raise OSError("no network")
        findings, notes, _ = tool.look(str(self.root), tool.Checksums(self.state, fetch=nothing))
        self.assertEqual(findings, [])
        self.assertIn("were not compared", notes[0])

    def test_an_unreadable_version_is_a_note(self):
        self.put("wp-includes/version.php", b"<?php // gone\n")
        self.assertIn("could not read which WordPress version", self.look()[1][0])


class Plugins(Site):
    def test_a_plugin_as_released_has_nothing_to_report(self):
        self.add_plugin()
        self.assertEqual(self.look()[:2], ([], []))
        self.assertEqual(self.asked_plugins, [("forms", "2.4.1")])

    def test_a_changed_plugin_file_is_found(self):
        self.add_plugin()
        self.put("wp-content/plugins/forms/includes/send.php", b"<?php // send\nmail($_GET['to']);\n")
        finding = self.look()[0][0]
        self.assertEqual((finding["event"], finding["paths"]), ("plugin_changed", ["changed forms/includes/send.php"]))
        self.assertIn("forms/includes/send.php", finding["sentence"])

    def test_a_file_the_release_never_had_is_found(self):
        self.add_plugin()
        self.put("wp-content/plugins/forms/includes/cache.php", b"<?php")
        self.assertEqual(self.look()[0][0]["paths"], ["added forms/includes/cache.php"])

    def test_a_readme_that_differs_is_not_a_finding(self):
        self.add_plugin()
        self.put("wp-content/plugins/forms/readme.txt", b"=== Forms, translated ===\n")
        self.assertEqual(self.events(), [])

    def test_a_release_with_two_valid_checksums_for_a_file_is_accepted(self):
        self.add_plugin()
        good = hashlib.sha256(PLUGIN["includes/send.php"]).hexdigest()
        sums = {"includes/send.php": ["0" * 64, good]}
        self.assertEqual(tool.plugin_changes(str(self.root / "wp-content/plugins/forms"), sums)[0], [])

    def test_a_plugin_wordpress_org_does_not_know_is_a_note(self):
        self.add_plugin("homemade", {"homemade.php": b"<?php\n// Plugin Name: Homemade\n// Version: 1.0\n"})
        findings, notes, _ = self.look()
        self.assertEqual(findings, [])
        self.assertIn("plugin homemade 1.0: WordPress.org has no checksums for it", notes[0])

    def test_checksums_that_could_not_be_fetched_are_said_differently_and_asked_for_again(self):
        def offline(slug, version):
            self.asked_plugins.append((slug, version))
            raise OSError("no network")
        self.add_plugin()
        for _ in range(2):
            notes = tool.look(str(self.root), tool.Checksums(self.state, fetch=self.fetch, fetch_plugin=offline))[1]
        self.assertIn("its checksums could not be fetched", notes[0])
        self.assertEqual(len(self.asked_plugins), 2)

    def test_a_plugin_with_no_header_is_a_note(self):
        self.add_plugin("mystery", {"x.php": b"<?php // nothing\n"})
        self.assertIn("plugin mystery: no usable name and version", self.look()[1][0])

    def test_a_folder_name_or_version_that_is_not_plain_never_reaches_an_address(self):
        self.add_plugin("bad name?x=1", {"p.php": b"<?php\n// Plugin Name: P\n// Version: 1.0\n"})
        self.add_plugin("sly", {"p.php": b"<?php\n// Plugin Name: P\n// Version: 1.0/../../x\n"})
        notes = self.look()[1]
        self.assertEqual(len(notes), 2)
        self.assertEqual(self.asked_plugins, [])

    def test_plugin_checksums_are_kept_between_nights(self):
        self.add_plugin()
        self.look()
        tool.look(str(self.root), tool.Checksums(self.state, fetch=self.fetch, fetch_plugin=self.fetch_plugin))
        self.assertEqual(self.asked_plugins, [("forms", "2.4.1")])


class WhatItSaysAndWhen(Site):
    def run_night(self):
        findings, _, settings = self.look()
        new, reported, now = tool.decide(findings, settings, self.remembered)
        self.remembered = now
        return [finding["event"] for finding in new], [finding["event"] for finding in reported]

    def setUp(self):
        super().setUp()
        self.remembered = None

    def test_a_finding_is_signalled_once_and_reported_until_fixed(self):
        self.run_night()
        self.put("wp-content/uploads/x.php", b"<?php")
        self.assertEqual(self.run_night(), (["scripts_in_uploads"], ["scripts_in_uploads"]))
        self.assertEqual(self.run_night(), ([], ["scripts_in_uploads"]))
        self.put("wp-content/uploads/y.php", b"<?php")
        self.assertEqual(self.run_night(), (["scripts_in_uploads"], ["scripts_in_uploads"]))
        os.unlink(self.root / "wp-content/uploads/x.php")
        os.unlink(self.root / "wp-content/uploads/y.php")
        self.assertEqual(self.run_night(), ([], []))
        self.put("wp-content/uploads/x.php", b"<?php")
        self.assertEqual(self.run_night()[0], ["scripts_in_uploads"])

    def test_the_first_look_at_a_settings_file_says_nothing(self):
        self.assertEqual(self.run_night(), ([], []))

    def test_a_changed_settings_file_is_said_once(self):
        self.run_night()
        self.put("wp-config.php", b"<?php // settings\ninclude '/tmp/x';\n")
        self.assertEqual(self.run_night(), (["config_changed"], ["config_changed"]))
        self.assertEqual(self.run_night(), ([], []))

    def test_a_change_the_platform_made_is_accepted(self):
        self.run_night()
        tool.save_remembered({"lab.example.test": self.remembered}, self.state)
        was = hashlib.sha256((self.root / "wp-config.php").read_bytes()).hexdigest()
        self.put("wp-config.php", b"<?php // settings\ndefine('OIDC_CLIENT_ID', 'x');\n")
        self.assertTrue(tool.accept("lab.example.test", str(self.root), was, self.state))
        self.remembered = tool.load_remembered(self.state)["lab.example.test"]
        self.assertEqual(self.run_night(), ([], []))

    def test_a_tool_run_does_not_paper_over_someone_elses_change(self):
        self.run_night()
        tool.save_remembered({"lab.example.test": self.remembered}, self.state)
        self.put("wp-config.php", b"<?php // settings\ninclude '/tmp/x';\n")
        was = hashlib.sha256((self.root / "wp-config.php").read_bytes()).hexdigest()
        self.put("wp-config.php", b"<?php // settings\ninclude '/tmp/x';\ndefine('OIDC_CLIENT_ID', 'x');\n")
        self.assertFalse(tool.accept("lab.example.test", str(self.root), was, self.state))
        self.remembered = tool.load_remembered(self.state)["lab.example.test"]
        self.assertEqual(self.run_night()[0], ["config_changed"])

    def test_the_signal_says_how_many_and_keeps_the_file_names_back(self):
        self.put("wp-content/uploads/jane-doe-cv.php", b"<?php")
        finding = self.look()[0][0]
        signal, kept = tool.records("lab.example.test", finding, make_id=lambda: "0123456789abcdef")
        self.assertEqual(signal["origin"], "check")
        self.assertEqual(signal["count"], 1)
        self.assertNotIn("jane", json.dumps(signal))
        self.assertEqual(kept["paths"], ["jane-doe-cv.php"])
        self.assertEqual(kept["id"], signal["id"])

    def test_filing_writes_both_lines_and_remembers(self):
        filed = []

        class Filing:
            LOG_DIR = self.state / "log"

            @staticmethod
            def file_it(name, record):
                filed.append((name, record))

        self.state.mkdir()
        self.put("wp-content/uploads/x.php", b"<?php")
        findings, _, settings = self.look()
        for _ in range(2):
            reported = tool.file_new({"lab.example.test": (findings, settings)}, self.state, Filing)
        self.assertEqual([name for name, _ in filed], ["rwh-signal", "rwh-audit"])
        self.assertEqual([finding["event"] for finding in reported["lab.example.test"]], ["scripts_in_uploads"])
        self.assertEqual(oct((self.state / "house.json").stat().st_mode & 0o777), "0o600")

    def test_a_whole_host_look_forgets_sites_that_are_gone(self):
        self.state.mkdir()
        tool.save_remembered({"gone.example.test": {"settings": "x"}, "lab.example.test": {"settings": "y"}}, self.state)
        tool.file_new({"other.example.test": ([], "z")}, self.state)
        self.assertIn("gone.example.test", tool.load_remembered(self.state))
        tool.file_new({"lab.example.test": ([], "y")}, self.state, whole_host=True)
        self.assertEqual(sorted(tool.load_remembered(self.state)), ["lab.example.test"])


class WhatItDoesNotLookAt(unittest.TestCase):
    def test_it_asks_the_site_nothing(self):
        # No WP-CLI, no PHP, no database: a site cannot answer falsely what it is never asked.
        for word in ("/usr/local/bin/wp", "runuser", "mysql", "wp-cli"):
            self.assertNotIn(word, SOURCE)

    def test_the_events_are_the_three_documented(self):
        self.assertEqual(tool.EVENTS, ("scripts_in_uploads", "core_changed", "plugin_changed", "config_changed"))

    def test_the_updater_only_signals_on_a_real_nightly_run(self):
        updater = (PLATFORM / "bin" / "fleet-update").read_text(encoding="utf-8")
        self.assertIn("if arguments.report_only:\n        # Looking by hand signals nothing and remembers nothing.", updater)

    def test_the_sign_in_tool_says_when_it_changes_a_settings_file(self):
        self.assertIn('"--accept", self.domain, "--was", was', (PLATFORM / "bin" / "site-sso").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
