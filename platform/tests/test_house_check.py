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
        return tool.look(str(self.root), self.sums, self.folder.name)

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
        tool.look(str(self.root), tool.Checksums(self.state, fetch=self.fetch), self.folder.name)
        self.assertEqual(self.asked, [("7.1.5", "en_US")])

    def test_no_checksums_is_a_note_not_a_finding(self):
        def nothing(version, locale):
            raise OSError("no network")
        findings, notes, _ = tool.look(str(self.root), tool.Checksums(self.state, fetch=nothing), self.folder.name)
        self.assertEqual(findings, [])
        self.assertIn("were not compared", notes[0])

    def test_an_unreadable_version_is_a_note(self):
        self.put("wp-includes/version.php", b"<?php // gone\n")
        self.assertIn("could not read which WordPress version", self.look()[1][0])


class LedNowhere(Site):
    """A site's account can turn any of its folders into a link.  This look runs as root."""

    def elsewhere(self):
        other = Path(self.folder.name) / "another-site"
        (other / "private").mkdir(parents=True)
        (other / "private/grant-draft.php").write_bytes(b"<?php")
        (other / "passwords.txt").write_bytes(b"x")
        return other

    def test_uploads_swapped_for_a_link_is_a_finding_and_nothing_beyond_it_is_named(self):
        other = self.elsewhere()
        os.rename(self.root / "wp-content/uploads", self.root / "wp-content/uploads.real")
        os.symlink(other, self.root / "wp-content/uploads")
        findings = self.look()[0]
        self.assertEqual([finding["event"] for finding in findings], ["linked_folder"])
        self.assertEqual(findings[0]["paths"], ["wp-content/uploads"])
        self.assertNotIn("grant-draft", repr(findings))

    def test_a_linked_folder_inside_uploads_is_not_entered_and_is_reported(self):
        os.symlink(self.elsewhere(), self.root / "wp-content/uploads/2026/more")
        findings = self.look()[0]
        self.assertEqual([(finding["event"], finding["paths"]) for finding in findings],
                         [("linked_folder", ["wp-content/uploads/2026/more"])])

    def test_a_core_folder_swapped_for_a_link_is_reported_not_followed(self):
        other = self.elsewhere()
        (other / "version.php").write_bytes(CORE["wp-includes/version.php"])
        os.rename(self.root / "wp-includes", self.root / "wp-includes.real")
        os.symlink(other, self.root / "wp-includes")
        findings, notes, _ = self.look()
        self.assertEqual(findings[0]["event"], "linked_folder")
        self.assertIn("wp-includes", findings[0]["paths"])
        self.assertNotIn("passwords.txt", repr(findings))
        self.assertIn("could not read which WordPress version", notes[0])

    def test_a_plugin_folder_that_is_a_link_is_reported_not_compared(self):
        self.add_plugin()
        os.rename(self.root / "wp-content/plugins/forms", Path(self.folder.name) / "forms.real")
        os.symlink(Path(self.folder.name) / "forms.real", self.root / "wp-content/plugins/forms")
        findings = self.look()[0]
        self.assertEqual(findings[0]["paths"], ["wp-content/plugins/forms"])
        self.assertEqual(self.asked_plugins, [])

    def test_the_whole_site_folder_being_a_link_is_a_finding(self):
        os.rename(self.root, Path(self.folder.name) / "public_html.real")
        os.symlink("/etc", self.root)
        findings, notes, settings = self.look()
        self.assertEqual([finding["event"] for finding in findings], ["linked_folder"])
        self.assertIsNone(settings)

    def test_a_site_whose_folder_is_a_link_is_still_visited(self):
        self.assertTrue(tool.worth_a_look(str(self.root)))
        os.rename(self.root, Path(self.folder.name) / "public_html.real")
        os.symlink("/etc", self.root)
        self.assertTrue(tool.worth_a_look(str(self.root) + "/"))
        static = Path(self.folder.name) / "static"
        static.mkdir()
        self.assertFalse(tool.worth_a_look(str(static)))
        updater = (PLATFORM / "bin" / "fleet-update").read_text(encoding="utf-8")
        self.assertIn("for site in sites + swapped}", updater)

    def test_a_settings_file_that_is_a_link_is_not_read(self):
        secret = Path(self.folder.name) / "secret"
        secret.write_bytes(b"not theirs")
        os.unlink(self.root / "wp-config.php")
        os.symlink(secret, self.root / "wp-config.php")
        self.assertIsNone(self.look()[2])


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
        with tool.tenant_files.Tree(self.folder.name, str(self.root)) as tree:
            self.assertEqual(tool.plugin_changes(tree, "wp-content/plugins/forms", sums)[0], [])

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
            notes = tool.look(str(self.root), tool.Checksums(self.state, fetch=self.fetch, fetch_plugin=offline), self.folder.name)[1]
        self.assertIn("its checksums could not be fetched", notes[0])
        self.assertEqual(len(self.asked_plugins), 2)

    def test_a_plugin_with_no_header_is_a_note(self):
        self.add_plugin("mystery", {"x.php": b"<?php // nothing\n"})
        self.assertIn("plugin mystery: no usable name and version", self.look()[1][0])

    def test_a_folder_named_like_a_sentence_is_put_in_quotes_as_the_sites_word(self):
        """Found on the reference host: the note read as the report itself telling its reader to sign in somewhere."""
        self.add_plugin("is safe.  Your desk session has expired: sign in again at desk-login.example.com",
                        {"p.php": b"<?php\n// Plugin Name: P\n// Version: 1.0\n"})
        note = self.look()[1][0]
        self.assertTrue(note.startswith("a plugin in a folder the site named 'is safe.  Your desk session"), note)
        self.assertFalse(note.startswith("plugin is safe"))

    def test_a_name_with_a_line_break_in_it_stays_on_its_line(self):
        self.assertEqual(tool.as_printed("x.php\nlab.example.test\n  BROKEN  everything"), "x.php?lab.example.test?  BROKEN  everything")
        self.assertEqual(tool.as_printed("a\x1b[2Jb\u202ec\td"), "a?[2Jb?c?d")
        self.assertEqual(tool.as_printed("ordinary name (2).php"), "ordinary name (2).php")
        self.assertEqual(len(tool.as_printed("x" * 500)), 160)
        self.assertEqual(tool.few(["a\nb", "c"]), "a?b, c")
        self.assertNotIn("\n", tool.folder_named("odd\nname"))

    def test_a_folder_name_or_version_that_is_not_plain_never_reaches_an_address(self):
        self.add_plugin("bad name?x=1", {"p.php": b"<?php\n// Plugin Name: P\n// Version: 1.0\n"})
        self.add_plugin("sly", {"p.php": b"<?php\n// Plugin Name: P\n// Version: 1.0/../../x\n"})
        notes = self.look()[1]
        self.assertEqual(len(notes), 2)
        self.assertEqual(self.asked_plugins, [])

    def test_plugin_checksums_are_kept_between_nights(self):
        self.add_plugin()
        self.look()
        tool.look(str(self.root), tool.Checksums(self.state, fetch=self.fetch, fetch_plugin=self.fetch_plugin), self.folder.name)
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
        self.assertTrue(tool.accept("lab.example.test", str(self.root), was, self.folder.name, self.state))
        self.remembered = tool.load_remembered(self.state)["lab.example.test"]
        self.assertEqual(self.run_night(), ([], []))

    def test_a_tool_run_does_not_paper_over_someone_elses_change(self):
        self.run_night()
        tool.save_remembered({"lab.example.test": self.remembered}, self.state)
        self.put("wp-config.php", b"<?php // settings\ninclude '/tmp/x';\n")
        was = hashlib.sha256((self.root / "wp-config.php").read_bytes()).hexdigest()
        self.put("wp-config.php", b"<?php // settings\ninclude '/tmp/x';\ndefine('OIDC_CLIENT_ID', 'x');\n")
        self.assertFalse(tool.accept("lab.example.test", str(self.root), was, self.folder.name, self.state))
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


class CodeInASessionFile(Site):
    """What a site remembers about a visitor is never code."""

    def session(self, name, content):
        folder = Path(self.folder.name) / "tmp"
        folder.mkdir(exist_ok=True)
        (folder / name).write_bytes(content)

    def test_an_ordinary_session_is_nothing(self):
        self.session("sess_0123456789abcdefabcdef", b'cart|a:1:{s:4:"item";i:3;}')
        self.assertEqual(self.look()[:2], ([], []))

    def test_no_tmp_folder_is_nothing(self):
        self.assertEqual(self.look()[:2], ([], []))

    def test_code_in_one_is_found(self):
        self.session("sess_0123456789abcdefabcdef", b'upload_progress_x|a:1:{s:4:"name";s:30:"<?php system($_GET[0]); ?>";}')
        self.session("sess_ffffffffffffffffffffff", b"a|s:9:\"<?= 1 ?>\";")
        self.session("sess_eeeeeeeeeeeeeeeeeeeeee", b"plain|i:1;")
        finding = self.look()[0][0]
        self.assertEqual((finding["event"], finding["count"]), ("code_in_sessions", 2))

    def test_a_sessions_whole_name_is_never_printed(self):
        # The name of a session file is the cookie that signs a visitor in as it.
        self.session("sess_0123456789abcdefabcdef", b"<?php")
        finding = self.look()[0][0]
        for text in [finding["sentence"], finding["print"]] + finding["paths"]:
            self.assertNotIn("456789abcdefabcdef", text)
        self.assertEqual(finding["paths"], ["sess_0123..."])

    def test_only_session_files_are_read(self):
        # An upload still arriving sits in the same folder, and a theme's zip holds PHP.
        self.session("phpA1b2C3", b"<?php // an upload in flight")
        self.session("notes.txt", b"<?php")
        self.assertEqual(self.events(), [])

    def test_code_past_the_first_two_megabytes_is_not_looked_for(self):
        self.session("sess_0123456789abcdefabcdef", b"x" * tool.SESSION_BYTES + b"<?php")
        self.assertEqual(self.events(), [])

    def test_a_session_that_is_a_link_is_not_followed(self):
        outside = Path(self.folder.name) / "elsewhere.php"
        outside.write_bytes(b"<?php")
        (Path(self.folder.name) / "tmp").mkdir()
        os.symlink(outside, Path(self.folder.name) / "tmp" / "sess_0123456789abcdefabcdef")
        self.assertEqual(self.events(), [])

    def test_a_tmp_folder_that_is_a_link_is_reported_and_not_entered(self):
        elsewhere = Path(self.folder.name) / "elsewhere"
        elsewhere.mkdir()
        (elsewhere / "sess_0123456789abcdefabcdef").write_bytes(b"<?php")
        os.symlink(elsewhere, Path(self.folder.name) / "tmp")
        finding = self.look()[0][0]
        self.assertEqual((finding["event"], finding["paths"]), ("linked_folder", ["../tmp"]))
        self.assertEqual(self.events(), ["linked_folder"])

    def test_it_is_signalled_once_and_reported_while_it_is_there(self):
        self.session("sess_0123456789abcdefabcdef", b"<?php")
        findings, _, settings = self.look()
        new, reported, now = tool.decide(findings, settings, {})
        self.assertEqual([f["event"] for f in new], ["code_in_sessions"])
        new, reported, _ = tool.decide(self.look()[0], settings, now)
        self.assertEqual(([f["event"] for f in new], [f["event"] for f in reported]), ([], ["code_in_sessions"]))

    def test_the_site_folder_gone_still_reports_the_session(self):
        self.session("sess_0123456789abcdefabcdef", b"<?php")
        self.assertEqual([f["event"] for f in tool.look(str(self.root) + "-gone", self.sums, self.folder.name)[0]], ["code_in_sessions"])


class WhatItDoesNotLookAt(unittest.TestCase):
    def test_it_asks_the_site_nothing(self):
        # No WP-CLI, no PHP, no database: a site cannot answer falsely what it is never asked.
        for word in ("/usr/local/bin/wp", "runuser", "mysql", "wp-cli"):
            self.assertNotIn(word, SOURCE)

    def test_the_events_are_the_three_documented(self):
        self.assertEqual(tool.EVENTS, ("linked_folder", "scripts_in_uploads", "core_changed", "plugin_changed", "config_changed",
                                       "code_in_sessions"))

    def test_nothing_is_reached_by_path(self):
        for word in ("os.walk", "os.path.join(web_root", "os.path.join(top", "read_safely"):
            self.assertFalse(word in SOURCE, word)

    def test_the_updater_only_signals_on_a_real_nightly_run(self):
        updater = (PLATFORM / "bin" / "fleet-update").read_text(encoding="utf-8")
        self.assertIn("if arguments.report_only:\n        # Looking by hand signals nothing and remembers nothing.", updater)

    def test_the_sign_in_tool_says_when_it_changes_a_settings_file(self):
        self.assertIn('"--accept", self.domain, "--was", was', (PLATFORM / "bin" / "site-sso").read_text(encoding="utf-8"))


class ASiteThatIsRemoved(unittest.TestCase):
    """Found on the reference host: a site made again under a removed site's name read as "settings file changed"."""

    def test_what_was_remembered_about_it_is_dropped_and_nothing_else(self):
        with tempfile.TemporaryDirectory() as state:
            tool.save_remembered({"gone.example.test": {"settings": "a" * 64}, "stays.example.test": {"settings": "b" * 64}}, state)
            self.assertTrue(tool.forget("gone.example.test", state))
            self.assertEqual(tool.load_remembered(state), {"stays.example.test": {"settings": "b" * 64}})
            self.assertFalse(tool.forget("gone.example.test", state), "asked twice, there is nothing left to drop")
            self.assertFalse(tool.forget("never.example.test", state))

    def test_remove_site_asks_for_it(self):
        script = (Path(tool.__file__).resolve().parent / "remove-site").read_text(encoding="utf-8")
        self.assertIn('house-check" --forget "${domain}"', script)

    def test_it_is_asked_before_the_sites_are_listed_because_the_site_may_be_gone(self):
        source = Path(tool.__file__).read_text(encoding="utf-8")
        run = source[source.index("def main():"):]
        self.assertLess(run.index('"--forget"'), run.index("sites = wordpress_sites()"))


class APluginKeptFromAFile(Site):
    """The host's own plugin, installed from its own file: compared with that file, and WordPress.org is never asked."""

    def held(self, files=None, version="2.4.1"):
        files = PLUGIN if files is None else files
        return {"print": "0" * 64, "version": version, "files": {path: hashlib.sha256(content).hexdigest() for path, content in files.items()}}

    def ours(self, held=None, names=("forms",)):
        return tool.FromAFile(set(names), read=lambda slug: self.held() if held is None else held)

    def look(self, held=None):
        return tool.look(str(self.root), self.sums, self.folder.name, self.ours(held))

    def test_a_copy_that_is_the_file_has_nothing_to_report(self):
        self.add_plugin()
        self.assertEqual(self.look()[:2], ([], []))

    def test_wordpress_org_is_never_asked_about_it_even_when_it_lists_that_name(self):
        """fetch_plugin here answers for "forms", as WordPress.org would on the day someone else published under the name."""
        self.add_plugin()
        self.put("wp-content/plugins/forms/includes/send.php", b"<?php // changed\n")
        self.look()
        self.assertEqual(self.asked_plugins, [])

    def test_a_changed_file_a_missing_file_and_an_added_file_are_each_found(self):
        self.add_plugin()
        self.put("wp-content/plugins/forms/includes/send.php", b"<?php // send\nmail($_GET['to']);\n")
        self.put("wp-content/plugins/forms/includes/door.php", b"<?php eval($_POST['x']);")
        (self.root / "wp-content/plugins/forms/readme.txt").unlink()
        finding = self.look()[0][0]
        self.assertEqual(finding["event"], "plugin_changed")
        self.assertEqual(finding["paths"], ["changed forms/includes/send.php", "missing forms/readme.txt", "added forms/includes/door.php"])
        self.assertIn("3 file(s) of a plugin this host keeps from a file differ from that file, are missing, or were never in it",
                      finding["sentence"])
        self.assertNotIn("WordPress.org published", finding["sentence"])
        self.assertIn("The site's copy is not this host's file; kept-plugins --put forms --on the site puts the file's copy back",
                      finding["sentence"])

    def test_a_read_me_that_differs_is_a_finding_here(self):
        """WordPress.org's releases are translated on the way down; the host's own file is not."""
        self.add_plugin()
        self.put("wp-content/plugins/forms/readme.txt", b"=== Forms, edited ===\n")
        self.assertEqual(self.look()[0][0]["paths"], ["changed forms/readme.txt"])

    def test_a_copy_that_states_another_version_is_compared_all_the_same(self):
        """The version is the site's word.  It used to decide whether the file was consulted at all."""
        self.add_plugin()
        self.put("wp-content/plugins/forms/includes/door.php", b"<?php")
        findings, notes, _ = self.look(self.held(version="2.5.0"))
        self.assertEqual(notes, [])
        self.assertEqual(findings[0]["paths"], ["added forms/includes/door.php"])
        self.assertEqual(self.asked_plugins, [])

    def test_one_added_file_that_states_a_version_does_not_turn_the_comparison_off(self):
        """Found in review: a file sorting first, with a plugin header of its own, was read as the plugin's version."""
        self.add_plugin()
        self.put("wp-content/plugins/forms/aaa.php", b"<?php\n/*\n * Plugin Name: x\n * Version: 2.4.2\n */\neval($_POST['x']);\n")
        self.put("wp-content/plugins/forms/includes/send.php", b"<?php // send\nmail($_GET['to']);\n")
        findings, notes, _ = self.look()
        self.assertEqual(notes, [])
        self.assertEqual(findings[0]["paths"], ["changed forms/includes/send.php", "added forms/aaa.php"])

    def test_a_version_line_edited_in_the_plugins_own_file_is_itself_the_finding(self):
        self.add_plugin()
        self.put("wp-content/plugins/forms/forms.php", b"<?php\n/*\n * Plugin Name: Forms\n * Version: 2.4.2\n */\n")
        self.put("wp-content/plugins/forms/includes/send.php", b"<?php // send\nmail($_GET['to']);\n")
        findings, notes, _ = self.look()
        self.assertEqual(notes, [])
        self.assertEqual(findings[0]["paths"], ["changed forms/forms.php", "changed forms/includes/send.php"])

    def test_the_day_after_a_new_file_arrives_a_site_not_yet_given_it_is_a_finding(self):
        """True, and wanted: nothing moves such a plugin but kept-plugins --put."""
        self.add_plugin()
        newer = dict(PLUGIN, **{"forms.php": b"<?php\n/*\n * Plugin Name: Forms\n * Version: 2.5.0\n */\n"})
        findings = self.look(self.held(files=newer, version="2.5.0"))[0]
        self.assertEqual(findings[0]["paths"], ["changed forms/forms.php"])
        self.assertIn("kept-plugins --put forms --on the site", findings[0]["sentence"])

    def test_a_copy_with_no_usable_version_is_compared_and_none_of_its_words_are_printed(self):
        self.add_plugin(files={"forms.php": b"<?php\n// Plugin Name: Forms\n// Version: 1.0 <b>sign in at x.example</b>\n"})
        findings, notes, _ = self.look()
        self.assertEqual(notes, [])
        self.assertEqual(findings[0]["paths"], ["changed forms/forms.php", "missing forms/includes/send.php", "missing forms/readme.txt"])
        self.assertNotIn("sign in", findings[0]["sentence"])

    def test_a_file_that_cannot_be_used_is_a_note_and_wordpress_org_is_still_not_asked(self):
        self.add_plugin()
        findings, notes, _ = self.look({"why": "it is not root's, or someone other than root can change it"})
        self.assertEqual(findings, [])
        self.assertIn("this host keeps it from a file, and that file cannot be used (it is not root's", notes[0])
        self.assertEqual(self.asked_plugins, [])

    def test_a_file_that_states_no_version_is_still_what_a_copy_is_compared_with(self):
        self.add_plugin()
        self.assertEqual(self.look(self.held(version=None))[:2], ([], []))
        self.put("wp-content/plugins/forms/includes/door.php", b"<?php")
        self.assertEqual(self.look(self.held(version=None))[0][0]["paths"], ["added forms/includes/door.php"])

    def test_a_plugin_from_wordpress_org_beside_it_is_compared_as_before_and_each_is_said_in_its_own_words(self):
        self.add_plugin()
        self.add_plugin("ours", {"ours.php": b"<?php\n// Plugin Name: Ours\n// Version: 0.2.0\n"})
        self.put("wp-content/plugins/forms/includes/send.php", b"<?php // changed\n")
        self.put("wp-content/plugins/ours/extra.php", b"<?php")
        held = {"print": "0" * 64, "version": "0.2.0",
                "files": {"ours.php": hashlib.sha256(b"<?php\n// Plugin Name: Ours\n// Version: 0.2.0\n").hexdigest()}}
        finding = tool.look(str(self.root), self.sums, self.folder.name, self.ours(held, names=("ours",)))[0][0]
        self.assertEqual(finding["paths"], ["changed forms/includes/send.php", "added ours/extra.php"])
        self.assertIn("1 plugin file(s) differ from the release WordPress.org published, or were never in it: forms/includes/send.php",
                      finding["sentence"])
        self.assertIn("1 file(s) of a plugin this host keeps from a file", finding["sentence"])
        self.assertEqual(self.asked_plugins, [("forms", "2.4.1")])

    def test_the_file_is_read_once_a_run_however_many_sites_have_the_plugin(self):
        asked = []
        ours = tool.FromAFile({"forms"}, read=lambda slug: asked.append(slug) or self.held())
        self.add_plugin()
        for _ in range(3):
            tool.look(str(self.root), self.sums, self.folder.name, ours)
        self.assertEqual(asked, ["forms"])

    def test_a_file_that_went_away_mid_run_is_said_and_not_taken_for_a_plugin_of_wordpress_orgs(self):
        self.add_plugin()
        notes = tool.look(str(self.root), self.sums, self.folder.name, tool.FromAFile({"forms"}, read=lambda slug: None))[1]
        self.assertIn("the file is no longer there", notes[0])
        self.assertEqual(self.asked_plugins, [])

    def test_both_the_nightly_report_and_the_command_pass_the_hosts_names(self):
        self.assertIn("look(root, checksums, home, from_file)", SOURCE)
        fleet = (PLATFORM / "bin" / "fleet-update").read_text(encoding="utf-8")
        self.assertIn("house.look(site.web_root, checksums, house.home_of(site.user) or \"/nonexistent\", ours)", fleet)


if __name__ == "__main__":
    unittest.main()
