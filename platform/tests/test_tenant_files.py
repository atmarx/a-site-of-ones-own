"""Root changing things inside a site's folder without being aimed elsewhere (platform/bin/tenant_files.py)."""

import errno
import os
import stat
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLATFORM / "bin"))
import tenant_files  # noqa: E402

ME, MINE = os.geteuid(), os.getegid()
RULES = b"<?php // the platform's rules\n"


class Site(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.home = Path(self.folder.name)
        self.root = self.home / "public_html"
        (self.root / "wp-content").mkdir(parents=True)
        (self.root / "wp-config.php").write_bytes(b"<?php // settings\n")
        os.chmod(self.root / "wp-config.php", 0o644)
        self.victim = self.home / "victim"
        self.victim.write_bytes(b"something of someone else's\n")
        os.chmod(self.victim, 0o640)

    def tearDown(self):
        self.folder.cleanup()

    def tree(self):
        return tenant_files.Tree(str(self.home), str(self.root))

    def mode(self, path):
        return stat.S_IMODE(os.lstat(path).st_mode)

    def install(self, change=True, content=RULES):
        with self.tree() as tree:
            return tenant_files.install_rules(tree, "rules.php", content, MINE, owner=ME, change=change, now="20261205000000")


class TheSettingsFile(Site):
    def test_it_is_made_the_owners_alone(self):
        with self.tree() as tree:
            self.assertEqual(tenant_files.is_private(tree, "wp-config.php"), "wrong")
            self.assertEqual(self.mode(self.root / "wp-config.php"), 0o644)
            self.assertEqual(tenant_files.make_private(tree, "wp-config.php"), "fixed")
            self.assertEqual(tenant_files.make_private(tree, "wp-config.php"), "ok")
        self.assertEqual(self.mode(self.root / "wp-config.php"), 0o600)

    def test_swapped_for_a_link_it_changes_nothing_anywhere(self):
        # chmod by path would have set the victim's permissions.
        os.unlink(self.root / "wp-config.php")
        os.symlink(self.victim, self.root / "wp-config.php")
        with self.tree() as tree:
            self.assertEqual(tenant_files.make_private(tree, "wp-config.php"), "link")
            self.assertEqual(tenant_files.is_private(tree, "wp-config.php"), "link")
        self.assertEqual(self.mode(self.victim), 0o640)

    def test_a_missing_one_is_said_to_be_missing(self):
        os.unlink(self.root / "wp-config.php")
        with self.tree() as tree:
            self.assertEqual(tenant_files.make_private(tree, "wp-config.php"), "missing")


class TheRulesFile(Site):
    def rules(self):
        return self.root / "wp-content/mu-plugins/rules.php"

    def test_it_is_put_in_place_from_nothing(self):
        wrong = self.install()
        self.assertEqual(len(wrong), 2, wrong)
        self.assertEqual(wrong[0], "the rules folder was missing")
        self.assertEqual(self.rules().read_bytes(), RULES)
        self.assertEqual((self.mode(self.rules()), self.mode(self.rules().parent)), (0o644, 0o755))
        self.assertEqual(self.install(), [])

    def test_looking_changes_nothing(self):
        self.assertTrue(self.install(change=False))
        self.assertFalse((self.root / "wp-content/mu-plugins").exists())
        self.install()
        self.rules().write_bytes(b"<?php // tampered\n")
        self.assertIn("out of date", self.install(change=False)[0])
        self.assertEqual(self.rules().read_bytes(), b"<?php // tampered\n")

    def test_an_out_of_date_file_is_replaced_by_a_new_one_not_rewritten(self):
        self.install()
        before = os.stat(self.rules()).st_ino
        held = open(self.rules(), "rb")
        self.assertTrue(self.install(content=RULES + b"// newer\n"))
        self.assertEqual(self.rules().read_bytes(), RULES + b"// newer\n")
        self.assertNotEqual(os.stat(self.rules()).st_ino, before)
        self.assertEqual(held.read(), RULES)
        held.close()
        self.assertEqual(sorted(os.listdir(self.rules().parent)), ["rules.php"])

    def test_a_rules_folder_swapped_for_a_link_is_moved_aside_and_nothing_is_written_through_it(self):
        # install by path would have written the rules file into the folder the link names.
        elsewhere = self.home / "etc-sudoers-d"
        elsewhere.mkdir()
        os.symlink(elsewhere, self.root / "wp-content/mu-plugins")
        wrong = self.install()
        self.assertIn("a link or a file", wrong[0])
        self.assertEqual(os.listdir(elsewhere), [])
        self.assertTrue((self.root / "wp-content/mu-plugins").is_dir())
        self.assertFalse((self.root / "wp-content/mu-plugins").is_symlink())
        self.assertTrue((self.root / "wp-content/mu-plugins.set-aside.20261205000000").is_symlink())
        self.assertEqual(self.rules().read_bytes(), RULES)

    def test_a_rules_file_swapped_for_a_link_is_replaced_not_followed(self):
        # chown and chmod by path would have changed the victim.
        self.install()
        os.unlink(self.rules())
        os.symlink(self.victim, self.rules())
        self.assertTrue(self.install())
        self.assertFalse(self.rules().is_symlink())
        self.assertEqual(self.victim.read_bytes(), b"something of someone else's\n")
        self.assertEqual(self.mode(self.victim), 0o640)

    def test_a_folder_the_site_made_is_not_adopted(self):
        made = self.root / "wp-content/mu-plugins"
        made.mkdir()
        (made / "theirs.php").write_bytes(b"<?php // the site's own must-use plugin\n")
        with self.tree() as tree:
            wrong = tenant_files.install_rules(tree, "rules.php", RULES, MINE, owner=ME + 1, change=False)
        self.assertIn("belonged to the site", wrong[0])
        self.assertTrue((made / "theirs.php").exists())

    def test_a_folder_that_appears_between_looking_and_making_is_judged_not_fatal(self):
        # The site wins the race and plants a link exactly where mkdir is about to make the folder.
        elsewhere = self.home / "elsewhere"
        elsewhere.mkdir()
        real_mkdir, planted = os.mkdir, []

        def mkdir(path, mode=0o777, *, dir_fd=None):
            if path == "mu-plugins" and not planted:
                planted.append(True)
                os.symlink(elsewhere, self.root / "wp-content/mu-plugins")
            return real_mkdir(path, mode, dir_fd=dir_fd)

        os.mkdir = mkdir
        try:
            wrong = self.install()
        finally:
            os.mkdir = real_mkdir
        self.assertEqual(os.listdir(elsewhere), [])
        self.assertEqual(self.rules().read_bytes(), RULES)
        self.assertFalse((self.root / "wp-content/mu-plugins").is_symlink())
        self.assertTrue(any("a link or a file" in sentence for sentence in wrong))

    def test_wp_content_itself_a_link_is_refused(self):
        os.rmdir(self.root / "wp-content")
        os.symlink(self.home, self.root / "wp-content")
        self.assertEqual(self.install(), ["wp-content is a link"])
        self.assertFalse((self.home / "mu-plugins").exists())


class TheEndOfAFile(Site):
    def test_only_the_end_is_read_and_only_of_an_ordinary_file(self):
        (self.home / "logs").mkdir()
        (self.home / "logs/php_log").write_bytes(b"a" * 100 + b"the end")
        with tenant_files.Tree(str(self.home), str(self.home)) as tree:
            self.assertEqual(tenant_files.tail(tree, "logs/php_log", 7), b"the end")
            self.assertEqual(tenant_files.tail(tree, "logs/none", 7), b"")
        os.rename(self.home / "logs", self.home / "logs.real")
        os.symlink(self.home / "logs.real", self.home / "logs")
        with tenant_files.Tree(str(self.home), str(self.home)) as tree:
            self.assertEqual(tenant_files.tail(tree, "logs/php_log", 7), b"")


class NobodyGoesByPath(unittest.TestCase):
    """The tools that run as root inside a site's folder, and the calls that follow a name wherever it points."""

    def source(self, name):
        return (PLATFORM / "bin" / name).read_text(encoding="utf-8")

    def test_the_shell_tools_no_longer_chmod_chown_or_install_inside_a_site(self):
        for name in ("site-enforce", "new-site"):
            for line in self.source(name).splitlines():
                if line.lstrip().startswith("#"):
                    continue
                for word in ("chmod ", "chown ", "install -"):
                    self.assertFalse(word in line and "${web_root}" in line, "%s: %s" % (name, line.strip()))
            self.assertIn('bin/site-files" rules "${site_user}" "${web_root}"', self.source(name))
            self.assertIn('bin/site-files" settings "${site_user}" "${web_root}"', self.source(name))

    def test_the_python_tools_change_a_site_only_through_what_they_have_open(self):
        self.assertNotIn("os.chmod(settings", self.source("site-sso"))
        self.assertNotIn("os.open(settings", self.source("site-sso"))
        self.assertIn('tree.read("wp-config.php", 1024 * 1024)', self.source("site-sso"))
        desk = self.source("desk-refresh")
        self.assertNotIn("shutil.copyfile(PAGE_SOURCE", desk)
        self.assertNotIn("shutil.chown(target", desk)
        self.assertIn("tenant_files.install_rules(tree, PAGE_SOURCE.name", desk)

    def test_the_nightly_readers_enter_from_the_accounts_home(self):
        updater = self.source("fleet-update")
        self.assertIn("read_site_tail(site.home(), site.php_log())", updater)
        self.assertIn('read_site_tail(home, os.path.join(home, ".ssh", name))', updater)
        self.assertNotIn('open(front', self.source("build-directory"))


class ARulesFileThatCannotBeWrittenWhole(Site):
    """A full disk, or a site at its limit, takes part of a write.  Never a cut-short rules file."""

    NEWER = b"<?php // the platform's rules, a later and longer version\n" * 40

    def setUp(self):
        super().setUp()
        self.install()
        self.rules = self.root / "wp-content" / "mu-plugins" / "rules.php"
        self.assertEqual(self.rules.read_bytes(), RULES)
        self.real_write = os.write

    def leftovers(self):
        return [name for name in os.listdir(self.rules.parent) if name != "rules.php"]

    def test_a_write_that_stops_partway_leaves_the_old_file_and_nothing_else(self):
        calls = []

        def half_then_refused(descriptor, data):
            calls.append(len(data))
            if len(calls) == 1:
                return self.real_write(descriptor, bytes(data[: len(data) // 2]))
            raise OSError(errno.EDQUOT, "Disk quota exceeded")

        with mock.patch.object(tenant_files.os, "write", half_then_refused):
            with self.assertRaises(OSError):
                self.install(content=self.NEWER)
        self.assertEqual(len(calls), 2)
        self.assertEqual(self.rules.read_bytes(), RULES)
        self.assertEqual(self.leftovers(), [])

    def test_a_write_that_takes_nothing_is_a_failure_not_a_wait(self):
        with mock.patch.object(tenant_files.os, "write", lambda descriptor, data: 0):
            with self.assertRaises(OSError):
                self.install(content=self.NEWER)
        self.assertEqual(self.rules.read_bytes(), RULES)
        self.assertEqual(self.leftovers(), [])

    def test_the_file_is_forced_to_disk_before_it_takes_its_name(self):
        """From a review: a host that lost power at the move could come back with a short rules file."""
        source = Path(tenant_files.__file__).read_text(encoding="utf-8")
        write = source[source.index("def install_rules("):source.index("def tail(")]
        self.assertLess(write.index("os.fsync(made)"), write.index("os.close(made)"))
        self.assertLess(write.index("os.close(made)"), write.index("os.rename(partial, name"))
        self.assertLess(write.index("os.rename(partial, name"), write.index("os.fsync(folder)"))
        synced = []
        with mock.patch.object(tenant_files.os, "fsync", side_effect=lambda descriptor: synced.append(descriptor)):
            self.install(content=self.NEWER)
        self.assertEqual(self.rules.read_bytes(), self.NEWER)
        self.assertEqual(len(synced), 2, "the file, and then the folder that holds its name")

    def test_a_write_taken_a_little_at_a_time_still_arrives_whole(self):
        def seven_bytes(descriptor, data):
            return self.real_write(descriptor, bytes(data[:7]))

        with mock.patch.object(tenant_files.os, "write", seven_bytes):
            wrong = self.install(content=self.NEWER)
        self.assertTrue(any("out of date" in sentence for sentence in wrong))
        self.assertEqual(self.rules.read_bytes(), self.NEWER)
        self.assertEqual(self.mode(self.rules), 0o644)
        self.assertEqual(self.leftovers(), [])

    def test_the_tool_that_calls_it_reports_a_failure_and_not_a_fix(self):
        tool = (Path(tenant_files.__file__).parent / "site-files").read_text(encoding="utf-8")
        self.assertIn("except OSError as problem:", tool)
        self.assertIn("could not put the rules in place", tool)


if __name__ == "__main__":
    unittest.main()
