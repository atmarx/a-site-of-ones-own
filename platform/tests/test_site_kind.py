"""Whether a site is WordPress is asked of the control panel, not of the site's own folder (platform/bin/site_kind.py)."""

import os
import re
import sys
import tempfile
import types
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLATFORM / "bin"))
import site_kind  # noqa: E402

LISTING = """docs.example.edu
    ID: 1
    Username: docs
    HTML directory: %(files)s
    PHP execution mode: none
    Possible PHP execution modes: none fpm fcgid
lab.example.edu
    ID: 2
    Username: lab
    HTML directory: %(wordpress)s
    PHP execution mode: fpm
    PHP version: 8.3
"""


class AskingThePanel(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.files = os.path.join(self.folder.name, "docs", "public_html")
        self.wordpress = os.path.join(self.folder.name, "lab", "public_html")
        for root in (self.files, self.wordpress):
            os.makedirs(root)
            Path(root, "wp-config.php").write_text("<?php // a settings file, or something calling itself one\n")
        self.addCleanup(site_kind.forget)
        site_kind.forget()

    def panel(self, returncode=0, raises=None):
        def run(command, **unused):
            if raises:
                raise raises
            return types.SimpleNamespace(returncode=returncode, stdout=LISTING % {"files": self.files, "wordpress": self.wordpress})
        return run

    def test_a_site_with_php_off_is_files_whatever_is_in_its_folder(self):
        """From a review: a site of files that came to hold a settings file had it run by the next tool to look."""
        site_kind.files_roots(self.panel())
        self.assertFalse(site_kind.is_wordpress(self.files))
        self.assertTrue(site_kind.is_wordpress(self.wordpress))
        self.assertTrue(site_kind.is_files(self.files + "/"))

    def test_a_site_with_php_and_no_settings_file_is_not_wordpress(self):
        os.unlink(os.path.join(self.wordpress, "wp-config.php"))
        site_kind.files_roots(self.panel())
        self.assertFalse(site_kind.is_wordpress(self.wordpress))

    def test_a_panel_that_cannot_answer_is_not_a_reason_to_run_a_file(self):
        self.assertIsNone(site_kind.files_roots(self.panel(returncode=1)))
        original = site_kind.subprocess.run
        site_kind.subprocess.run = self.panel(returncode=1)
        try:
            self.assertFalse(site_kind.is_wordpress(self.wordpress))
            self.assertIsNone(site_kind.is_files(self.wordpress))
        finally:
            site_kind.subprocess.run = original

    def test_where_there_is_no_panel_at_all_there_are_no_such_sites(self):
        self.assertEqual(site_kind.files_roots(self.panel(raises=FileNotFoundError())), frozenset())
        self.assertTrue(site_kind.is_wordpress(self.wordpress))

    def test_the_panel_is_asked_once(self):
        asked = []

        def run(command, **unused):
            asked.append(command)
            return types.SimpleNamespace(returncode=0, stdout=LISTING % {"files": self.files, "wordpress": self.wordpress})
        site_kind.files_roots(run)
        site_kind.files_roots(run)
        self.assertEqual(len(asked), 1)
        self.assertEqual(asked[0], ["virtualmin", "list-domains", "--no-alias", "--multiline"])


class EveryToolAsksThePanel(unittest.TestCase):
    """No tool decides a site is WordPress from the site's folder alone before running WordPress's command line."""

    FOLDER_ALONE = re.compile(r'os\.path\.isfile\(os\.path\.join\([^)]*"wp-config\.php"\)\)|Path\([^)]*"wp-config\.php"\)\.is_file\(\)')

    def test_the_python_tools(self):
        offenders = []
        for path in sorted((PLATFORM / "bin").iterdir()):
            if path.is_file() and path.name != "site_kind.py":
                text = path.read_text(encoding="utf-8", errors="replace")
                if text.startswith("#!/usr/bin/env python3") or path.suffix == ".py":
                    offenders += ["%s: %s" % (path.name, found.group(0)) for found in self.FOLDER_ALONE.finditer(text)]
        self.assertEqual(offenders, [])

    def test_the_tools_that_were_changed_use_the_one_helper(self):
        for name in ("list-sites", "build-cast-sheet", "build-directory", "desk-refresh", "site-hold", "site-sso", "fleet-update", "site-launch", "site-export"):
            self.assertIn("site_kind.is_", (PLATFORM / "bin" / name).read_text(encoding="utf-8"), name)

    def test_the_shell_tools_read_the_panels_own_listing(self):
        for name in ("site-enforce", "remove-site", "rename-site"):
            text = (PLATFORM / "bin" / name).read_text(encoding="utf-8")
            self.assertIn("""grep -Eq '^ *PHP execution mode: none *$' <<< "${details}\"""", text, name)
            for line in text.splitlines():
                if 'wp-config.php" ]]' in line and not line.lstrip().startswith("#"):
                    self.assertTrue("is_files" in line or "PHP execution mode: none" in line, "%s: %s" % (name, line.strip()))


if __name__ == "__main__":
    unittest.main()
