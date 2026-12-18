"""A plugin a host keeps from a file, and how it reaches every new site (platform/bin/kept-plugins)."""

import hashlib
import importlib.machinery
import importlib.util
import io
import json
import os
import stat
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]


def load(name, file):
    loader = importlib.machinery.SourceFileLoader(name, str(PLATFORM / "bin" / file))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(module)
    return module


tool = load("kept_plugins", "kept-plugins")
fleet = load("fleet_update_for_kept", "fleet-update")
launch = load("launch_check_for_kept", "launch-check")
NEW_SITE = (PLATFORM / "bin" / "new-site").read_text(encoding="utf-8")
ME = os.getuid()


def package(entries):
    """The bytes of a zip holding these names; a value of None makes the entry a link."""
    held = io.BytesIO()
    with zipfile.ZipFile(held, "w") as archive:
        for name, text in entries.items():
            if text is None:
                info = zipfile.ZipInfo(name)
                info.external_attr = (stat.S_IFLNK | 0o777) << 16
                archive.writestr(info, "/etc/passwd")
            else:
                archive.writestr(name, text)
    return held.getvalue()


GOOD = {"people/people.php": "<?php // Plugin Name: People", "people/readme.txt": "x", "people/build/a.js": "1"}


class Host(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.folder = Path(self.temporary.name) / "kept"
        self.folder.mkdir(mode=0o755)
        os.chmod(self.folder, 0o755)
        self.list = Path(self.temporary.name) / "kept.json"
        self.keep({"people": "Ours, installed from a file."})

    def keep(self, plugins):
        self.list.write_text(json.dumps({"plugins": plugins}), encoding="utf-8")

    def place(self, slug="people", entries=GOOD, mode=0o644, raw=None):
        path = self.folder / ("%s.zip" % slug)
        path.write_bytes(raw if raw is not None else package(entries))
        os.chmod(path, mode)
        return path

    def judged(self, slug="people"):
        return tool.judged(slug, self.folder, owner=ME)


class WhichPackagesAreUsed(Host):
    def test_a_good_package_is_used_and_its_print_is_the_files(self):
        path = self.place()
        found, said = self.judged()
        self.assertEqual(found, str(path))
        self.assertRegex(said, r"^[0-9a-f]{64}$")

    def test_no_package_is_not_a_fault(self):
        self.assertEqual(self.judged(), (None, None))

    def test_no_folder_is_not_a_fault(self):
        self.assertEqual(tool.judged("people", self.folder / "absent", owner=ME), (None, None))

    def test_a_link_is_not_followed(self):
        real = self.place("other")
        os.symlink(real, self.folder / "people.zip")
        found, said = self.judged()
        self.assertIsNone(found)
        self.assertIn("link", said)

    def test_a_package_someone_else_could_change_is_not_used(self):
        self.place(mode=0o664)
        self.assertIn("someone other than root can change it", self.judged()[1])
        self.place(mode=0o646)
        self.assertIn("someone other than root can change it", self.judged()[1])

    def test_a_package_that_is_not_roots_is_not_used(self):
        self.place()
        found, said = tool.judged("people", self.folder, owner=ME + 1)
        self.assertIsNone(found)

    def test_a_folder_someone_else_could_change_spoils_every_package_in_it(self):
        self.place()
        os.chmod(self.folder, 0o777)
        self.assertIn("folder", self.judged()[1])

    def test_a_package_a_site_could_not_read_is_said_with_the_modes_it_wants(self):
        self.place(mode=0o600)
        self.assertIn("0644", self.judged()[1])
        self.place()
        os.chmod(self.folder, 0o700)
        self.assertIn("0755", self.judged()[1])

    def test_something_that_is_not_a_zip_is_not_used(self):
        self.place(raw=b"<?php echo 1;")
        self.assertEqual(self.judged()[1], "it is not a zip")

    def test_everything_must_be_inside_one_folder_named_as_the_plugin(self):
        for entries in ({"people/people.php": "x", "other/other.php": "x"}, {"people.php": "x"},
                        {"people/people.php": "x", "people/../../etc/cron.d/x": "x"}, {"People/people.php": "x"},
                        {"people/people.php": "x", "people\\evil.php": "x"}):
            self.place(entries=entries)
            self.assertIn("inside one folder named people", self.judged()[1], entries)

    def test_a_link_inside_the_package_is_refused(self):
        self.place(entries={"people/people.php": "x", "people/secrets": None})
        self.assertEqual(self.judged()[1], "it holds a link")

    def test_a_folder_with_no_plugin_file_in_it_is_not_a_plugin(self):
        self.place(entries={"people/readme.txt": "x", "people/includes/a.php": "x"})
        self.assertIn("no plugin file", self.judged()[1])

    def test_a_package_larger_than_a_plugin_is_refused_unread(self):
        path = self.place()
        with open(path, "ab") as handle:
            handle.truncate(tool.PACKAGE_LIMIT + 1)
        self.assertIn("larger than", self.judged()[1])

    def test_one_that_unpacks_to_far_more_than_it_is_is_refused(self):
        held = io.BytesIO()
        with zipfile.ZipFile(held, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("people/people.php", "x")
            archive.writestr("people/big.bin", b"\0" * (tool.UNPACKED_LIMIT + 1))
        self.place(raw=held.getvalue())
        self.assertIn("unpacks to more than", self.judged()[1])


class WhatIsKept(Host):
    def test_the_list_is_read_exactly_as_the_nightly_report_reads_it(self):
        for plugins in ({"people": "Ours."}, {"people": "", "Bad Name": "x", "ok-one": "Fine.", "angle": "a <b> c"},
                        {"people": "x" * 201}, ["people"], "people"):
            self.list.write_text(json.dumps({"plugins": plugins}), encoding="utf-8")
            self.assertEqual(tool.kept(self.list), fleet.load_kept(self.list), plugins)
        self.assertEqual(tool.kept(PLATFORM / "kept.example.json"), fleet.load_kept(PLATFORM / "kept.example.json"))

    def test_a_package_for_something_not_in_the_list_is_named_and_not_used(self):
        self.place()
        self.place("stranger", entries={"stranger/stranger.php": "x"})
        rows = tool.look(self.list, self.folder, owner=ME)
        self.assertEqual([(slug, bool(path)) for slug, _, path, _ in rows], [("people", True), ("stranger.zip", False)])
        self.assertIn("not a package for anything in the kept list", rows[1][3])

    def test_a_kept_plugin_with_no_package_is_still_kept_and_goes_nowhere(self):
        rows = tool.look(self.list, self.folder, owner=ME)
        self.assertEqual(rows, [("people", "Ours, installed from a file.", None, None)])

    def test_putting_one_on_a_site_refuses_before_it_asks_the_site_anything(self):
        self.assertIn("not in this host's kept list", tool.put("stranger", "a.example.edu", self.list, self.folder))
        self.assertIn("not in this host's kept list", tool.put("../people", "a.example.edu", self.list, self.folder))
        self.assertIn("no package", tool.put("people", "a.example.edu", self.list, self.folder))

    def test_it_is_installed_by_the_sites_account_and_never_by_root(self):
        source = (PLATFORM / "bin" / "kept-plugins").read_text(encoding="utf-8")
        self.assertIn('["sudo", "-u", user, "-H", WP, "--path=%s" % root, "plugin", "install", path, "--force", "--activate"]', source)
        self.assertIn("if account.pw_uid == 0:", source)
        self.assertIn("os.O_NOFOLLOW", (PLATFORM / "bin" / "kept_packages.py").read_text(encoding="utf-8"))


class EveryNewSiteGetsIt(unittest.TestCase):
    def test_new_site_installs_the_kept_packages_as_the_site_with_the_catalogs_own(self):
        start = NEW_SITE.index("kept-plugins\" --for-new-sites")
        block = NEW_SITE[NEW_SITE.rindex("if [[ \"${kept_too}\" == 'yes' ]]", 0, start):start]
        self.assertIn('wp plugin install "${kept_package}" --activate --quiet', block)
        self.assertIn("step=\"installing ${kept_slug}, which this host keeps from a file\"", block)
        self.assertLess(NEW_SITE.index("wp plugin install ${plugins} --activate --quiet"), start)
        self.assertLess(start, NEW_SITE.index("step='importing the starting pages'"))
        self.assertIn('wp() { as_site "${WP}"', NEW_SITE)

    def test_a_site_made_with_its_plugins_named_gets_none_of_them(self):
        chosen = NEW_SITE[NEW_SITE.index("kept_too='no'"):NEW_SITE.index("for plugin in ${plugins}; do")]
        self.assertEqual(chosen.count("kept_too='yes'"), 1)
        self.assertLess(chosen.index("if [[ \"${plugins}\" == '__catalog__' ]]"), chosen.index("kept_too='yes'"))

    def test_the_older_people_plugin_is_out_of_the_catalog_and_says_why(self):
        catalog = json.loads((PLATFORM / "catalog.json").read_text(encoding="utf-8"))
        self.assertNotIn("team-members", [plugin["slug"] for plugin in catalog["plugins"]])
        declined = [entry for entry in catalog["considered_and_declined"] if entry["slug"] == "team-members"]
        self.assertEqual(len(declined), 1)
        self.assertIn("Upgrade to PRO", declined[0]["reason"])

    def test_the_playbook_says_how_to_take_it_off_a_site_that_still_has_it(self):
        page = (PLATFORM.parent / "playbook" / "catalog.md").read_text(encoding="utf-8")
        for said in ("wp post list --post_type=tmm --post_status=any --format=count",
                     "wp plugin uninstall team-members --deactivate", "Count first"):
            self.assertIn(said, page)

    def test_the_command_can_be_run(self):
        self.assertTrue(os.access(PLATFORM / "bin" / "kept-plugins", os.X_OK))


class LaunchCheckSaysSo(unittest.TestCase):
    def ran(self, out="", err=""):
        return subprocess.CompletedProcess([], 0, stdout=out, stderr=err)

    def test_it_reads_which_plugins_go_on_and_which_packages_are_refused(self):
        packaged, refused = launch.kept_packages(self.ran(
            "people\t/etc/research-web-hosting-kept/people.zip\nBad Name\t/x\nnoise\n",
            "Not put on this site: other, which this host keeps from a file.  It is a link, or cannot be opened.\nsomething else\n"))
        self.assertEqual(packaged, ["people"])
        self.assertEqual(refused, ["other, which this host keeps from a file.  It is a link, or cannot be opened."])

    def test_a_refused_package_holds_the_host_back_and_a_used_one_is_a_note(self):
        import test_launch_check
        facts = test_launch_check.ready_host(kept_packages=(["people"], ["other, which this host keeps from a file.  It is not a zip."]))
        lines = launch.judge(facts)
        said = {text: state for state, text, _ in lines}
        self.assertEqual(said["Every new site gets 1 plugin this host keeps from a file"], launch.NOTE)
        self.assertEqual(said["A package for a kept plugin is not being used"], launch.NOT_READY)
        quiet = launch.judge(test_launch_check.ready_host())
        self.assertFalse([text for _, text, _ in quiet if "keeps from a file" in text or "package" in text])


RELEASED = {"people/people.php": "<?php\n/*\n * Plugin Name: People\n * Version: 0.2.0\n */\n", "people/readme.txt": "=== People ===\n",
            "people/build/a.js": "1", "people/includes/draw.php": "<?php // draw\n"}


class WhatAPackageHolds(Host):
    """The package is the record a site's copy is compared with at night (house-check)."""

    def release(self, slug="people"):
        return tool.kept_packages.release(slug, self.folder, owner=ME)

    def test_every_file_in_it_is_named_as_it_will_lie_on_a_site_with_its_sha256(self):
        self.place(entries=RELEASED)
        held = self.release()
        self.assertEqual(sorted(held["files"]), ["build/a.js", "includes/draw.php", "people.php", "readme.txt"])
        self.assertEqual(held["files"]["includes/draw.php"], hashlib.sha256(b"<?php // draw\n").hexdigest())
        self.assertEqual(held["print"], self.judged()[1])

    def test_its_version_is_the_one_its_own_header_states(self):
        self.place(entries=RELEASED)
        self.assertEqual(self.release()["version"], "0.2.0")

    def test_a_header_with_no_version_or_one_that_is_not_plain_gives_none(self):
        for header in ("<?php // Plugin Name: People", "<?php\n// Plugin Name: People\n// Version: 1.0/../../x\n"):
            self.place(entries={"people/people.php": header})
            self.assertIsNone(self.release()["version"], header)

    def test_a_header_in_a_file_deeper_in_is_not_the_plugins(self):
        self.place(entries={"people/people.php": "<?php // nothing", "people/lib/other.php": "<?php\n// Plugin Name: Other\n// Version: 9.9\n"})
        self.assertIsNone(self.release()["version"])

    def test_a_folder_entry_is_not_a_file(self):
        self.place(entries={"people/": "", "people/build/": "", "people/people.php": "<?php // Plugin Name: People"})
        self.assertEqual(sorted(self.release()["files"]), ["people.php"])

    def test_a_package_that_is_refused_says_why_and_holds_nothing(self):
        self.place(entries=RELEASED, mode=0o666)
        self.assertEqual(sorted(self.release()), ["why"])
        self.assertIn("someone other than root can change it", self.release()["why"])

    def test_no_package_is_none(self):
        self.assertIsNone(self.release())

    def test_reading_stops_at_the_limit_whatever_an_entry_says_its_size_is(self):
        self.place(entries=RELEASED)
        was = tool.kept_packages.UNPACKED_LIMIT
        self.addCleanup(setattr, tool.kept_packages, "UNPACKED_LIMIT", was)
        with zipfile.ZipFile(self.folder / "people.zip") as archive:
            entries = archive.infolist()
            tool.kept_packages.UNPACKED_LIMIT = 20
            files, why = tool.kept_packages._held(archive, entries, "people")
        self.assertIsNone(files)
        self.assertIn("unpacks to more than", why)


class WhichNamesAreTheHostsOwn(Host):
    """A kept plugin with a file here is never fetched by name and never compared with what WordPress.org lists under it."""

    def named(self):
        return tool.kept_packages.from_a_file(self.list, self.folder)

    def test_a_kept_plugin_with_a_file_is_one(self):
        self.place()
        self.assertEqual(self.named(), ["people"])

    def test_a_kept_plugin_with_no_file_is_not(self):
        """It may well be from WordPress.org, kept on the host's say, and it goes on being updated from there."""
        self.assertEqual(self.named(), [])

    def test_a_file_that_is_refused_still_counts(self):
        """A slip in a file's mode must not send the night to WordPress.org for a plugin of the same name."""
        self.place(mode=0o666)
        self.assertIsNone(self.judged()[0])
        self.assertEqual(self.named(), ["people"])
        self.place(raw=b"not a zip")
        self.assertEqual(self.named(), ["people"])

    def test_a_link_where_the_file_should_be_still_counts(self):
        os.symlink("/nonexistent", self.folder / "people.zip")
        self.assertEqual(self.named(), ["people"])

    def test_a_file_for_something_not_in_the_list_does_not(self):
        self.place("stranger", entries={"stranger/stranger.php": "x"})
        self.assertEqual(self.named(), [])

    def test_the_command_prints_the_whole_checksum_and_says_to_compare_it(self):
        source = (PLATFORM / "bin" / "kept-plugins").read_text(encoding="utf-8")
        self.assertNotIn("said[:16]", source)
        self.assertIn("SHA-256 %s", source)
        self.assertIn("Compare that with the checksum its release was posted with", source)


if __name__ == "__main__":
    unittest.main()
