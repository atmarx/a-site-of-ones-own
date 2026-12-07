"""Making a take-away copy of a site for its owners (platform/bin/site-export)."""

import datetime
import importlib.machinery
import importlib.util
import io
import os
import subprocess
import tempfile
import unittest
import zipfile
from unittest import mock
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
_loader = importlib.machinery.SourceFileLoader("site_export", str(PLATFORM / "bin" / "site-export"))
_spec = importlib.util.spec_from_loader("site_export", _loader)
tool = importlib.util.module_from_spec(_spec)
_loader.exec_module(tool)
tenant_files = tool.tenant_files
SOURCE = (PLATFORM / "bin" / "site-export").read_text(encoding="utf-8")


class Tree(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.top = Path(self.folder.name) / "uploads"
        (self.top / "2026/12").mkdir(parents=True)
        (self.top / "2026/12/group.jpg").write_bytes(b"jpeg" * 1000)
        (self.top / "cv.pdf").write_bytes(b"pdf")

    def tearDown(self):
        self.folder.cleanup()

    def zipped(self, leave_out=None):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as archive, tenant_files.Tree(self.folder.name, self.folder.name) as tree:
            added, skipped = tool.add_tree(archive, tree, "uploads", "uploads", leave_out or tool.SCRIPT)
        return added, skipped, zipfile.ZipFile(io.BytesIO(buffer.getvalue()))

    def everything(self, archive):
        return b"".join(archive.read(name) for name in archive.namelist())

    def test_ordinary_files_go_in_with_their_folders(self):
        added, skipped, archive = self.zipped()
        self.assertEqual((added, skipped), (2, []))
        self.assertEqual(sorted(archive.namelist()), ["uploads/2026/12/group.jpg", "uploads/cv.pdf"])
        self.assertEqual(archive.read("uploads/2026/12/group.jpg"), b"jpeg" * 1000)

    def test_a_script_is_left_out_and_said(self):
        (self.top / "2026/12/shell.php").write_bytes(b"<?php")
        added, skipped, archive = self.zipped()
        self.assertEqual(added, 2)
        self.assertEqual(skipped, [("2026/12/shell.php", "a script, not content")])
        self.assertNotIn("uploads/2026/12/shell.php", archive.namelist())

    def test_a_link_to_a_file_elsewhere_is_never_followed(self):
        secret = Path(self.folder.name) / "secret"
        secret.write_bytes(b"not theirs")
        os.symlink(secret, self.top / "innocent.jpg")
        added, skipped, archive = self.zipped()
        self.assertEqual(added, 2)
        self.assertEqual(skipped, [("innocent.jpg", "a link to somewhere else")])
        self.assertNotIn(b"not theirs", self.everything(archive))

    def test_the_uploads_folder_itself_swapped_for_a_link_copies_nothing(self):
        # The break an adversarial review found: the walk's own starting point is the site's to replace.
        other = Path(self.folder.name) / "another-site"
        (other / "private").mkdir(parents=True)
        (other / "private/grant-draft.pdf").write_bytes(b"not theirs")
        (other / "shadow").write_bytes(b"root:$6$not-theirs")
        os.rename(self.top, Path(self.folder.name) / "uploads.real")
        os.symlink(other, self.top)
        added, skipped, archive = self.zipped()
        self.assertEqual(added, 0)
        self.assertEqual(archive.namelist(), [])
        self.assertEqual(skipped, [("uploads", "this folder is a link to somewhere else, so nothing in it was copied")])

    def test_a_link_higher_up_the_path_copies_nothing_either(self):
        home = Path(self.folder.name)
        other = home / "another-site"
        (other / "uploads").mkdir(parents=True)
        (other / "uploads/theirs.pdf").write_bytes(b"not theirs")
        (home / "site").mkdir()
        os.symlink(other, home / "site/wp-content")
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as archive, tenant_files.Tree(str(home), str(home / "site")) as tree:
            added, skipped = tool.add_tree(archive, tree, "wp-content/uploads", "uploads", tool.SCRIPT)
        self.assertEqual((added, zipfile.ZipFile(io.BytesIO(buffer.getvalue())).namelist()), (0, []))
        self.assertIn("link", skipped[0][1])

    def test_a_web_root_that_is_a_link_is_refused_outright(self):
        home = Path(self.folder.name)
        os.symlink("/etc", home / "public_html")
        with tenant_files.Tree(str(home), str(home / "public_html")) as tree:
            self.assertEqual((tree.fd, tree.why), (None, "link"))
        with self.assertRaises(tool.Problem):
            tool.export("lab.example.test", "nobody", str(home), str(home / "public_html"), home / "exports")
        self.assertEqual(list((home / "exports").iterdir()), [])

    def test_a_folder_outside_the_home_is_refused(self):
        with tenant_files.Tree(self.folder.name, "/etc") as tree:
            self.assertIsNone(tree.fd)
        self.assertIsNone(tenant_files.parts_between("/home/a", "/home/ab/public_html"))
        self.assertIsNone(tenant_files.parts_between("/home/a", "/home/a/../b"))
        self.assertEqual(tenant_files.parts_between("/home/a", "/home/a/public_html"), ["public_html"])

    def test_an_anchor_someone_else_could_have_redirected_is_refused(self):
        # /tmp-style folder: sticky, and this test owns the name in it, so the anchor is sound.
        self.assertTrue(tenant_files.anchor_is_sound(self.folder.name))
        # A home nested inside a folder that anyone can write to is not.
        loose = Path(self.folder.name) / "loose"
        (loose / "home").mkdir(parents=True)
        os.chmod(loose, 0o777)
        self.assertFalse(tenant_files.anchor_is_sound(str(loose / "home")))
        with tenant_files.Tree(str(loose / "home"), str(loose / "home")) as tree:
            self.assertIsNone(tree.fd)
        self.assertFalse(tenant_files.anchor_is_sound("relative/path"))
        self.assertFalse(tenant_files.anchor_is_sound(str(loose / "no-such")))

    def test_the_host_does_not_leave_link_protection_to_the_image(self):
        prepare = (PLATFORM / "bin" / "host-prepare").read_text(encoding="utf-8")
        for needed in ("fs.protected_hardlinks = 1", "fs.protected_symlinks = 1", "sysctl --quiet --load /etc/sysctl.d/60-research-web-hosting.conf"):
            self.assertIn(needed, prepare)

    def test_a_hidden_file_is_left_out(self):
        (self.top / ".htaccess").write_bytes(b"deny from all")
        added, skipped, archive = self.zipped()
        self.assertEqual((added, skipped), (2, [(".htaccess", "a hidden file, not content")]))

    def test_a_linked_folder_is_not_walked(self):
        elsewhere = Path(self.folder.name) / "elsewhere"
        elsewhere.mkdir()
        (elsewhere / "x.jpg").write_bytes(b"x")
        os.symlink(elsewhere, self.top / "more")
        added, skipped, archive = self.zipped()
        self.assertEqual(added, 2)
        self.assertEqual(skipped, [("more/", "a folder that is a link to somewhere else")])
        self.assertNotIn("uploads/more/x.jpg", archive.namelist())

    def test_a_pipe_does_not_hang_it(self):
        os.mkfifo(self.top / "stuck.jpg")
        added, skipped, _ = self.zipped()
        self.assertEqual((added, skipped), (2, [("stuck.jpg", "not an ordinary file")]))

    def test_a_static_site_keeps_its_own_code_but_not_server_scripts(self):
        (self.top / "analysis.py").write_bytes(b"print(1)")
        (self.top / "old.php").write_bytes(b"<?php")
        added, skipped, archive = self.zipped(tool.LEFT_OUT_OF_A_STATIC_SITE)
        self.assertIn("uploads/analysis.py", archive.namelist())
        self.assertEqual([path for path, _ in skipped], ["old.php"])


class TheReadMe(unittest.TestCase):
    def test_a_wordpress_copy_says_how_to_use_it_and_what_is_missing(self):
        text = tool.read_me("lab.example.test", "wordpress", "2026-12-05", {"items": 42, "files": 7}, [], ["contact-form-7", "teachpress"])
        for needed in ("A copy of lab.example.test, made 2026-12-05.", "42 items", "Files: 7.", "Tools, then Import, then WordPress", "while the old site is still running",
                       "Download and import file attachments", "IF THE OLD SITE IS ALREADY GONE", "not be listed in the new site's media library",
                       "Accounts and passwords", "in its own tables", "contact-form-7, teachpress"):
            self.assertIn(needed, text)

    def test_messages_are_said_to_be_held_back_only_where_the_site_keeps_them(self):
        kept = tool.read_me("lab.example.test", "wordpress", "2026-12-05", {"items": 1, "files": 1, "messages_held_back": True}, [])
        self.assertIn("Messages visitors sent through the contact form", kept)
        self.assertIn("Read them in the dashboard", kept)
        plain = tool.read_me("lab.example.test", "wordpress", "2026-12-05", {"items": 1, "files": 1}, [])
        self.assertNotIn("Messages visitors sent", plain)

    def test_what_was_left_out_is_named(self):
        skipped = [("a%d.php" % number, "a script, not content") for number in range(30)]
        text = tool.read_me("lab.example.test", "wordpress", "2026-12-05", {}, skipped)
        self.assertIn("30 file(s) were not copied.  The first 20:", text)
        self.assertIn("- a0.php  (a script, not content)", text)
        self.assertNotIn("a25.php", text)

    def test_a_static_copy_has_no_wordpress_instructions(self):
        text = tool.read_me("docs.example.test", "static", "2026-12-05", {"files": 3}, [])
        self.assertIn("exactly as they were served.  Files: 3.", text)
        self.assertNotIn("Import", text)

    def test_it_is_plain_text_a_person_can_read_anywhere(self):
        text = tool.read_me("lab.example.test", "wordpress", "2026-12-05", {"items": 1, "files": 1}, [])
        self.assertTrue(all(len(line) <= 78 for line in text.splitlines()), max(text.splitlines(), key=len))
        self.assertTrue(text.isascii())


class TheWholeCopy(unittest.TestCase):
    def test_a_static_site_is_copied_whole_and_kept_private(self):
        with tempfile.TemporaryDirectory() as folder:
            root, out = Path(folder) / "public_html", Path(folder) / "exports"
            (root / "css").mkdir(parents=True)
            (root / "index.html").write_text("<h1>Docs</h1>")
            (root / "css/site.css").write_text("body{}")
            (root / ".marker").write_text("x")
            target, kind, counts, skipped = tool.export("docs.example.test", "nobody", folder, str(root), out, datetime.datetime(2026, 12, 5))
            self.assertEqual((target.name, kind, counts, skipped), ("docs.example.test-2026-12-05.zip", "static", {"files": 2}, [(".marker", "a hidden file, not content")]))
            self.assertEqual(oct(target.stat().st_mode & 0o777), "0o600")
            self.assertEqual(oct(out.stat().st_mode & 0o777), "0o700")
            with zipfile.ZipFile(target) as archive:
                self.assertEqual(sorted(archive.namelist()), ["READ-ME-FIRST.txt", "site/css/site.css", "site/index.html"])
            self.assertEqual([path.name for path in out.iterdir()], [target.name])

    def test_details_are_read_from_virtualmin(self):
        listing = "lab.example.test\n    Username: chem_alpha\n    HTML directory: /home/chem_alpha/public_html\n"
        self.assertEqual(tool.parse_details(listing), ("chem_alpha", "/home/chem_alpha/public_html"))

    def test_items_are_counted_without_parsing(self):
        with tempfile.NamedTemporaryFile() as handle:
            handle.write(b"<?xml?>\n<rss>\n<item>\n</item>\n\t<item>\n</item>\n</rss>\n")
            handle.flush()
            self.assertEqual(tool.count_items(handle.name), 2)

    def test_only_the_kinds_a_site_has_are_named_to_wordpress(self):
        # WordPress's export refuses to run when told to leave out a kind the site does not have.
        said = {"with": "post\npage\nflamingo_contact\nflamingo_inbound\nwpcf7_contact_form\n", "without": "post\npage\n"}
        for which, expected in (("with", ["flamingo_contact", "flamingo_inbound"]), ("without", [])):
            answer = subprocess.CompletedProcess([], 0, stdout=said[which], stderr="")
            with mock.patch.object(tool, "as_site", return_value=answer) as asked:
                self.assertEqual(tool.kinds_held_back("chem_alpha", "/home/chem_alpha/public_html"), expected)
            self.assertEqual(asked.call_args[0][2:], ("post-type", "list", "--field=name"))

    def test_a_site_that_will_not_say_what_it_holds_is_not_copied(self):
        answer = subprocess.CompletedProcess([], 1, stdout="", stderr="Error: could not connect")
        with mock.patch.object(tool, "as_site", return_value=answer), self.assertRaises(tool.Problem) as refused:
            tool.kinds_held_back("chem_alpha", "/home/chem_alpha/public_html")
        self.assertIn("nothing was copied", str(refused.exception))

    def test_a_message_in_the_finished_file_is_seen_and_a_page_quoting_the_marker_is_not(self):
        with tempfile.NamedTemporaryFile() as handle:
            handle.write(b"<item>\n<wp:post_type><![CDATA[page]]></wp:post_type>\n"
                         b"<content:encoded><![CDATA[how to spot <wp:post_type><![CDATA[flamingo_inbound]]]]><![CDATA[></wp:post_type>]]></content:encoded>\n</item>\n")
            handle.flush()
            self.assertEqual(tool.held_back_found(handle.name), 0)
            handle.write(b"<item>\n\t\t<wp:post_type><![CDATA[flamingo_inbound]]></wp:post_type>\n</item>\n"
                         b"<item><wp:post_type><![CDATA[flamingo_contact]]></wp:post_type></item>\n")
            handle.flush()
            self.assertEqual(tool.held_back_found(handle.name), 2)

    def test_the_finished_file_is_checked_before_it_is_counted_or_kept(self):
        self.assertLess(SOURCE.index("if held_back_found(wxr.name):"), SOURCE.index('counts["items"] = count_items(wxr.name)'))
        self.assertLess(SOURCE.index("if held_back_found(wxr.name):"), SOURCE.index('archive.write(wxr.name, "content.xml")'))

    def test_it_never_copies_the_settings_file_or_the_database(self):
        for word in ("mysqldump", "db export", "user list"):
            self.assertFalse(word in SOURCE, word)
        # The only folder of a WordPress site that is copied is its uploads.
        self.assertEqual(SOURCE.count('add_tree(archive, tree, "wp-content/uploads", "uploads", SCRIPT)'), 1)
        self.assertEqual(SOURCE.count("= add_tree(archive,"), 2)

    def test_nothing_is_reached_by_path(self):
        # Paths are what a site's account can redirect.  Everything goes through tenant_files.
        for word in ("os.walk", "os.path.join(root", "open(full"):
            self.assertFalse(word in SOURCE, word)


if __name__ == "__main__":
    unittest.main()
