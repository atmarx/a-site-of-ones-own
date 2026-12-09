"""Making a take-away copy of a site for its owners (platform/bin/site-export)."""

import datetime
import importlib.machinery
import importlib.util
import io
import json
import os
import subprocess
import sys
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
                self.assertEqual(sorted(archive.namelist()), ["READ-ME-FIRST.txt", "ro-crate-metadata.json", "site/", "site/css/site.css", "site/index.html"])
            self.assertEqual([path.name for path in out.iterdir()], [target.name])

    def static_copy(self, **more):
        with tempfile.TemporaryDirectory() as folder:
            root, out = Path(folder) / "public_html", Path(folder) / "exports"
            root.mkdir()
            (root / "index.html").write_text("<h1>Docs</h1>" * 400)
            target = tool.export("docs.example.test", "nobody", folder, str(root), out, datetime.datetime(2026, 12, 5, 9, 30), **more)[0]
            with zipfile.ZipFile(target) as archive:
                return {info.filename: (info.compress_type, info.file_size, info.compress_size) for info in archive.infolist()}, \
                    json.loads(archive.read("ro-crate-metadata.json")), archive.read("READ-ME-FIRST.txt").decode("utf-8")

    def test_nothing_in_a_copy_is_compressed(self):
        entries = self.static_copy()[0]
        for name, (how, size, kept) in entries.items():
            self.assertEqual((name, how, kept), (name, zipfile.ZIP_STORED, size))
        self.assertNotIn("ZIP_DEFLATED", SOURCE)

    def test_the_copy_says_to_a_program_what_it_is(self):
        entries, described, read_me = self.static_copy(version="0.2.3-4-gabc1234")
        things = {thing["@id"]: thing for thing in described["@graph"]}
        self.assertEqual(things["ro-crate-metadata.json"]["conformsTo"], {"@id": "https://w3id.org/ro/crate/1.2"})
        self.assertEqual(things["./"]["about"], {"@id": "https://docs.example.test/"})
        self.assertEqual(things["./"]["datePublished"], "2026-12-05")
        self.assertEqual(things["./"]["hasPart"], [{"@id": "READ-ME-FIRST.txt"}, {"@id": "site/"}])
        # What it says of a part is read back from the zip, not assumed.
        self.assertEqual(things["READ-ME-FIRST.txt"]["contentSize"], str(entries["READ-ME-FIRST.txt"][1]))
        self.assertEqual(things["#tool"]["version"], "0.2.3-4-gabc1234")
        self.assertEqual(things["#copy-made"]["startTime"], "2026-12-05T09:30:00+00:00")
        # Made on the hosting team's own say, and the site is nobody's on record: neither is made up.
        self.assertEqual(things["#copy-made"]["agent"], {"@id": "#hosting-team"})
        self.assertNotIn("wasAttributedTo", things["https://docs.example.test/"])
        self.assertIn("ro-crate-metadata.json", read_me)
        self.assertIn("no licence", read_me)

    def test_who_asked_and_whose_the_site_is_go_into_the_copy_when_they_are_known(self):
        described = self.static_copy(asked_by="pi@example.test", owner="pi@example.test")[1]
        things = {thing["@id"]: thing for thing in described["@graph"]}
        self.assertEqual(things["#copy-made"]["agent"], {"@id": "mailto:pi@example.test"})
        self.assertEqual(things["https://docs.example.test/"]["wasAttributedTo"], {"@id": "mailto:pi@example.test"})

    def test_a_part_is_described_only_if_it_is_in_the_zip(self):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as archive:
            archive.writestr("READ-ME-FIRST.txt", "x")
            archive.writestr("content.xml", "<?xml")
            archive.writestr("site.txt", "y")
            self.assertEqual([part[0] for part in tool.parts_of(archive, "wordpress", {"items": 3})],
                             ["READ-ME-FIRST.txt", "content.xml", "site.txt"])
            archive.writestr("uploads/2026/a.jpg", "z")
            archive.writestr("pages/index.html", "z")
            parts = tool.parts_of(archive, "wordpress", {"items": 3, "files": 1, "pages": 1})
            self.assertEqual([part[0] for part in parts], ["READ-ME-FIRST.txt", "pages/", "content.xml", "uploads/", "site.txt"])
            self.assertEqual([part[3] for part in parts], [1, None, 5, None, 1])
            self.assertEqual([part[0] for part in tool.parts_of(archive, "static", {})], ["READ-ME-FIRST.txt"])

    def test_a_folder_the_copy_describes_has_an_entry_of_its_own_and_an_empty_one_is_not_invented(self):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as archive:
            archive.writestr("uploads/2026/a.jpg", "z")
            archive.writestr("content.xml", "<?xml")
            tool.name_folders(archive)
            tool.name_folders(archive)                                  # and only one
            self.assertEqual(archive.namelist(), ["uploads/2026/a.jpg", "content.xml", "uploads/"])
            self.assertTrue(archive.getinfo("uploads/").is_dir())
            self.assertEqual([part[0] for part in tool.parts_of(archive, "wordpress", {})],
                             ["READ-ME-FIRST.txt", "content.xml", "uploads/", "site.txt"])

    def test_wordpress_may_only_write_so_much_as_its_export(self):
        self.assertIn("preexec_fn=limit_content)", SOURCE)
        self.assertLess(SOURCE.index("st_size >= CONTENT_LIMIT"), SOURCE.index('startswith(b"<?xml")'))
        # The limit as the kernel keeps it: the file stops at the limit exactly, which is how it is recognised.
        with tempfile.NamedTemporaryFile() as handle, mock.patch.object(tool, "CONTENT_LIMIT", 4096):
            subprocess.run([sys.executable, "-c", "import sys\nwhile True: sys.stdout.buffer.write(b'x' * 1000); sys.stdout.buffer.flush()"],
                           stdout=handle, stderr=subprocess.DEVNULL, preexec_fn=tool.limit_content, timeout=60)
            self.assertEqual(os.fstat(handle.fileno()).st_size, 4096)


class WhichRelease(unittest.TestCase):
    def test_it_is_read_from_the_file_every_install_carries_and_a_copy_is_given_it(self):
        self.assertEqual(tool.platform_version(), (PLATFORM / "VERSION").read_text(encoding="utf-8").strip())
        self.assertIn("version=platform_version()", SOURCE)

    def test_a_file_that_is_missing_or_says_something_else_does_not_say(self):
        self.assertEqual(tool.platform_version("/nonexistent/VERSION"), "")
        for odd in ("", "latest\n", "0.2\n", "0.2.3 and a half\n", "0.2.3\n<script>\n"):
            with tempfile.NamedTemporaryFile("w") as handle:
                handle.write(odd)
                handle.flush()
                self.assertEqual(tool.platform_version(handle.name), "", odd)


class WhereTheToolLives(unittest.TestCase):
    def said(self, text):
        with tempfile.NamedTemporaryFile("w", suffix=".conf") as handle:
            handle.write(text)
            handle.flush()
            return tool.platform_at(handle.name)

    def test_it_is_what_the_institution_set_and_nothing_when_it_set_nothing(self):
        self.assertEqual(self.said("REQUESTS_AT=''\nPLATFORM_AT='https://research.example.edu/web-hosting'\n"),
                         "https://research.example.edu/web-hosting")
        self.assertEqual(self.said("PLATFORM_AT=''\n"), "")
        self.assertEqual(self.said("REQUESTS_AT='https://help.example.edu/'\n"), "")
        self.assertEqual(tool.platform_at("/nonexistent/settings"), "")

    def test_a_settings_file_edited_by_hand_is_believed_only_in_the_shape_expected(self):
        for never in ("http://example.edu/", "https://example.edu/<script>", "https://x:y@example.edu/", "ftp://example.edu/",
                      "https://example.edu/" + "a" * 200, "https://localhost/"):
            self.assertEqual(self.said("PLATFORM_AT='%s'\n" % never), "", never)

    def test_host_prepare_takes_an_https_address_and_writes_it_where_this_reads(self):
        prepare = (PLATFORM / "bin" / "host-prepare").read_text(encoding="utf-8")
        self.assertIn("PLATFORM_AT='${platform_at}'", prepare)
        self.assertIn("platform_at=${PLATFORM_AT}", prepare)                # kept from one run to the next
        check = prepare[prepare.index('if [[ -n "${platform_at}" ]] && {'):prepare.index("desk_open_to=$(printf")]
        self.assertIn("(( ${#platform_at} > 200 ))", check)
        self.assertIn("=~ ^https://", check)
        self.assertIn("tool_at=platform_at()", SOURCE)

    def test_a_copy_carries_it(self):
        with tempfile.TemporaryDirectory() as folder:
            root, out = Path(folder) / "public_html", Path(folder) / "exports"
            root.mkdir()
            (root / "index.html").write_text("<h1>Docs</h1>")
            target = tool.export("docs.example.test", "nobody", folder, str(root), out, tool_at="https://research.example.edu/web-hosting")[0]
            with zipfile.ZipFile(target) as archive:
                things = {thing["@id"]: thing for thing in json.loads(archive.read("ro-crate-metadata.json"))["@graph"]}
            self.assertEqual(things["#tool"]["url"], "https://research.example.edu/web-hosting")


class WhoACopyIsFor(unittest.TestCase):
    RECORD = {"sites": {"docs.example.test": {"pi@example.test": "owner", "postdoc@example.test": "approver"},
                        "other.example.test": {"else@example.test": "owner"}}}

    def whose(self, domain, by, record=None):
        return tool.whose(domain, by, load=lambda: (record if record is not None else self.RECORD, []))

    def test_without_a_name_it_is_the_hosting_teams_and_the_owner_on_record_is_still_found(self):
        self.assertEqual(self.whose("docs.example.test", ""), (None, "pi@example.test", ""))
        self.assertEqual(self.whose("unknown.example.test", ""), (None, None, ""))

    def test_the_owner_may_be_named_however_they_typed_it(self):
        self.assertEqual(self.whose("docs.example.test", " PI@Example.Test"), ("pi@example.test", "pi@example.test", ""))

    def test_nobody_but_the_owner_on_record_is_made_a_copy(self):
        for by in ("postdoc@example.test", "else@example.test", "stranger@example.test"):
            with self.assertRaises(tool.Problem) as refused:
                self.whose("docs.example.test", by)
            self.assertIn("not on record as the owner", str(refused.exception))
        with self.assertRaises(tool.Problem):
            self.whose("unknown.example.test", "pi@example.test")       # a site not on record has no owner to be
        with self.assertRaises(tool.Problem):
            self.whose("docs.example.test", "not an address")

    def test_a_record_that_cannot_be_read_stops_a_copy_for_a_person_and_not_the_hosting_teams_own(self):
        def broken():
            raise tool.site_access.Unreadable("The record is there and cannot be read.  Nothing was changed.")
        asked, owner, warning = tool.whose("docs.example.test", "", load=broken)
        self.assertEqual((asked, owner), (None, None))
        self.assertIn("does not say whose", warning)
        with self.assertRaises(tool.Problem) as refused:
            tool.whose("docs.example.test", "pi@example.test", load=broken)
        self.assertIn("No copy was made", str(refused.exception))

    def test_the_refusal_comes_before_anything_is_read_from_the_site(self):
        self.assertLess(SOURCE.index("asked, owner, warning = whose("), SOURCE.index("target, kind, counts, skipped = export("))

    def test_every_copy_made_is_written_down_where_only_root_reads(self):
        with tempfile.TemporaryDirectory() as folder:
            log = Path(folder) / "log" / "copies.log"
            tool.write_down("docs.example.test", "pi@example.test", Path("/x/docs.example.test-2026-12-05.zip"), 1234, log)
            tool.write_down("docs.example.test", None, Path("/x/docs.example.test-2026-12-06.zip"), 99, log)
            first, second = [json.loads(line) for line in log.read_text().splitlines()]
            self.assertEqual((first["by"], first["site"], first["file"], first["bytes"]),
                             ("pi@example.test", "docs.example.test", "docs.example.test-2026-12-05.zip", 1234))
            self.assertEqual(second["by"], "the hosting team, at the host")
            self.assertEqual(oct(log.stat().st_mode & 0o777), "0o600")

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
        self.assertEqual(SOURCE.count('add_tree(archive, tree, "wp-content/uploads", "uploads", SCRIPT, uploads)'), 1)
        self.assertEqual(SOURCE.count("= add_tree(archive,"), 2)

    def test_nothing_is_reached_by_path(self):
        # Paths are what a site's account can redirect.  Everything goes through tenant_files.
        for word in ("os.walk", "os.path.join(root", "open(full"):
            self.assertFalse(word in SOURCE, word)


DOMAIN = "lab.example.test"
NOW = datetime.datetime(2026, 12, 8, 4, 30)


def about(number, title="A page", kind="page", status="publish", name=None, **more):
    name = title.lower().replace(" ", "-") if name is None else name
    facts = {"id": number, "kind": kind, "status": status, "name": name, "title": title, "date": "2026-12-01",
             "changed": "2026-12-02", "address": "https://%s/%s/" % (DOMAIN, name), "locked": False}
    facts.update(more)
    return ("about", facts)


def drawn(number, text="<p>words</p>"):
    return ("drawn", {"id": number, "drawn": text})


class Site:
    """Stands in for the site drawing its pages: each run writes what it is scripted to, after the run's mark."""

    def __init__(self, *runs, status=0, noise=b""):
        self.runs, self.status, self.noise, self.calls = list(runs), status, noise, []

    def __call__(self, command, stdout=None, env=None, **keywords):
        self.calls.append((command, dict(env or {}), keywords))
        mark = env["RWH_MARK"].encode("ascii")
        lines = self.runs.pop(0) if self.runs else []
        stdout.seek(0, os.SEEK_END)
        stdout.write(self.noise)
        for line in lines:
            if isinstance(line, bytes):
                stdout.write(line)
            elif line == "end":
                stdout.write(b"\n" + mark + b" end\n")
            else:
                stdout.write(b"\n" + mark + b" " + line[0].encode("ascii") + b" " + json.dumps(line[1]).encode("utf-8") + b"\n")
        stdout.flush()
        finished = "end" in lines
        return subprocess.CompletedProcess(command, 0 if finished else (self.status or 255), stderr=b"" if finished else b"PHP Fatal error: it fell over\n")


class PagesAPersonCanRead(unittest.TestCase):
    def copy(self, site, uploads=()):
        buffer = io.BytesIO()
        with tempfile.TemporaryDirectory() as folder, zipfile.ZipFile(buffer, "w") as archive:
            counts = tool.add_pages(archive, "chem_alpha", "/home/chem_alpha/public_html", DOMAIN, folder, set(uploads), NOW, run=site)
            self.assertEqual(os.listdir(folder), [])
        return counts, zipfile.ZipFile(io.BytesIO(buffer.getvalue()))

    def text(self, archive, name):
        return archive.read(name).decode("utf-8")

    def test_every_page_and_post_is_there_twice_with_a_list_of_them_all(self):
        counts, archive = self.copy(Site([("site", {"language": "en-GB", "left": 2}), about(4, "People"), drawn(4, "<h2>Staff</h2><p>Pat</p>"),
                                          about(9, "Welcome", kind="post"), drawn(9), "end"]))
        self.assertEqual(counts, {"pages": 2})
        self.assertEqual(sorted(archive.namelist()), ["pages/index.html", "pages/page-people.html", "pages/page-people.md",
                                                      "pages/post-2026-12-01-welcome.html", "pages/post-2026-12-01-welcome.md"])
        page = self.text(archive, "pages/page-people.html")
        self.assertIn('<html lang="en-GB">', page)
        self.assertIn("<h1>People</h1>", page)
        self.assertIn("<h2>Staff</h2><p>Pat</p>", page)
        self.assertIn("A page from https://lab.example.test/people/.  Last changed 2026-12-02.  This copy was made 2026-12-08.", page)
        self.assertEqual(self.text(archive, "pages/page-people.md"),
                         '---\ntitle: "People"\nfrom: "https://lab.example.test/people/"\nstate: "published"\n'
                         'changed: "2026-12-02"\ncopied: "2026-12-08"\n---\n\n# People\n\n## Staff\n\nPat\n')
        index = self.text(archive, "pages/index.html")
        self.assertLess(index.index("<h2>Pages</h2>"), index.index("<h2>Posts, newest first</h2>"))
        self.assertIn('<a href="page-people.html">People</a>', index)
        self.assertIn('<a href="post-2026-12-01-welcome.md">as Markdown</a>', index)

    def test_a_draft_and_a_private_page_say_so_in_the_name_and_the_first_line(self):
        counts, archive = self.copy(Site([about(4, "Plans", status="draft", name="", address="https://lab.example.test/?page_id=4"), drawn(4),
                                          about(5, "Minutes", status="private", locked=True), drawn(5),
                                          about(6, "Next year", status="future"), drawn(6), "end"]))
        self.assertEqual(counts, {"pages": 3})
        names = archive.namelist()
        for name in ("pages/NOT-PUBLISHED-page-plans.html", "pages/PRIVATE-page-minutes.md", "pages/NOT-PUBLISHED-page-next-year.html"):
            self.assertIn(name, names)
        plans = self.text(archive, "pages/NOT-PUBLISHED-page-plans.html")
        self.assertIn('<p class="notice">This page was never published.  It was a draft when this copy was made.</p>', plans)
        self.assertLess(plans.index("never published"), plans.index("<h1>Plans</h1>"))
        self.assertIn("A page from https://lab.example.test.", plans)
        minutes = self.text(archive, "pages/PRIVATE-page-minutes.md")
        self.assertIn('state: "private"', minutes)
        self.assertIn("> This page was private: only people signed in to the site could read it.", minutes)
        self.assertIn("> Visitors needed a password to read this page.", minutes)
        index = self.text(archive, "pages/index.html")
        self.assertIn("<h2>Private, and never published</h2>", index)
        self.assertNotIn("<h2>Pages</h2>", index)

    def test_pictures_and_pages_in_the_copy_are_pointed_at_there_and_nothing_else_is(self):
        text = ('<p><img src="https://lab.example.test/wp-content/uploads/2026/12/us-300x200.jpg" alt="Us">'
                '<img src="/wp-content/uploads/2026/12/not%20copied.jpg" alt="No">'
                '<img src="/wp-content/uploads/../../wp-config.php" alt="Never">'
                '<img src="https://elsewhere.example.test/wp-content/uploads/2026/12/us-300x200.jpg" alt="Theirs">'
                '<a href="/people/#staff">People</a> <a href="https://lab.example.test/people/?edit=1">edit</a> '
                '<a href="/plans/">Plans</a> <a href="/wp-content/uploads/a%20cv.pdf">CV</a></p>')
        _, archive = self.copy(Site([about(3, "Home", name="home", address="https://lab.example.test/"), drawn(3, text), about(4, "People"), drawn(4),
                                     about(5, "Plans", status="draft"), drawn(5), "end"]),
                               uploads=["2026/12/us-300x200.jpg", "a cv.pdf"])
        page = self.text(archive, "pages/page-home.html")
        self.assertIn('<img src="../uploads/2026/12/us-300x200.jpg" alt="Us">', page)
        self.assertIn('<img src="https://lab.example.test/wp-content/uploads/2026/12/not%20copied.jpg" alt="No">', page)
        self.assertNotIn("../uploads/..", page)
        self.assertIn('<img src="https://elsewhere.example.test/wp-content/uploads/2026/12/us-300x200.jpg" alt="Theirs">', page)
        self.assertIn('<a href="page-people.html#staff">People</a>', page)
        self.assertIn('<a href="https://lab.example.test/people/?edit=1">edit</a>', page)
        self.assertIn('<a href="https://lab.example.test/plans/">Plans</a>', page)       # a draft has no address to be found at
        self.assertIn('<a href="../uploads/a%20cv.pdf">CV</a>', page)
        self.assertIn('<a href="page-home.html">', self.text(archive, "pages/index.html"))

    def test_nothing_the_site_draws_is_copied_across_as_it_came(self):
        _, archive = self.copy(Site([about(4, "People <script>alert(1)</script>"),
                                     drawn(4, '<p onclick="alert(1)">words</p><script>alert(2)</script><img src=x onerror=alert(3)>'
                                              '<a href="javascript:alert(4)">link</a><iframe srcdoc="<script>alert(5)</script>"></iframe>'),
                                     "end"]))
        for name in archive.namelist():
            # A bracket written as a plain mark (HTML's &lt; and Markdown's backslash) is words, not markup.
            text = self.text(archive, name).lower().replace("&lt;script", "").replace("\\<script", "")
            for word in ("<script", "onclick", "onerror", "javascript:", "srcdoc", "<iframe"):
                self.assertNotIn(word, text, name)

    def test_a_page_that_stops_the_drawing_is_stepped_over_and_named(self):
        site = Site([about(4, "People"), drawn(4), about(5, "Broken calendar")],
                    [about(6, "Contact"), drawn(6), "end"])
        counts, archive = self.copy(site)
        self.assertEqual(counts, {"pages": 2, "pages_not_drawn": ["Broken calendar"]})
        self.assertEqual([call[1]["RWH_AFTER"] for call in site.calls], ["0", "5"])
        self.assertIn("pages/page-contact.html", archive.namelist())
        self.assertNotIn("pages/page-broken-calendar.html", archive.namelist())
        self.assertIn("<li>Broken calendar</li>", self.text(archive, "pages/index.html"))

    def test_a_site_that_will_not_draw_at_all_makes_no_pages_and_says_why(self):
        counts, archive = self.copy(Site([]))
        self.assertEqual(counts, {"pages_said": "PHP Fatal error: it fell over"})
        self.assertEqual(archive.namelist(), [])

    def test_it_gives_up_on_a_site_where_page_after_page_stops_the_drawing(self):
        site = Site(*[[about(number, "Page %d" % number)] for number in range(1, 200)])
        counts, _ = self.copy(site)
        self.assertEqual(len(site.calls), tool.GIVE_UP_AFTER + 1)
        self.assertNotIn("pages", counts)
        self.assertEqual(len(counts["pages_not_drawn"]), tool.GIVE_UP_AFTER + 1)

    def test_a_run_that_makes_no_headway_is_not_tried_again(self):
        site = Site([about(4, "People")], [about(4, "People")], [about(3, "Earlier")], [about(9, "Later"), "end"])
        self.copy(site)
        self.assertEqual(len(site.calls), 2)

    def test_what_the_site_prints_while_drawing_is_not_taken_for_an_answer(self):
        forged = b"\n" + b"0" * 32 + b" about " + json.dumps(about(7, "Forged")[1]).encode() + b"\n"
        site = Site([about(4, "People"), b"Notice: something a plugin said\n" + forged, b'{"id": 8, "drawn": "<p>stray</p>"}\n',
                     drawn(4, "<p>the real page</p>"), "end"], noise=b"Deprecated: a line before anything\n")
        counts, archive = self.copy(site)
        self.assertEqual(counts, {"pages": 1})
        self.assertEqual(sorted(archive.namelist()), ["pages/index.html", "pages/page-people.html", "pages/page-people.md"])

    def test_a_page_too_long_to_take_is_named_and_the_rest_are_written(self):
        with mock.patch.object(tool, "PAGE_LIMIT", 2000):
            counts, archive = self.copy(Site([about(4, "Long"), drawn(4, "<p>%s</p>" % ("word " * 2000)), about(5, "Short"), drawn(5), "end"]))
        self.assertEqual(counts, {"pages": 1, "pages_not_drawn": ["Long"]})
        self.assertIn("pages/page-short.html", archive.namelist())

    def test_a_line_that_was_never_finished_is_not_a_page(self):
        with tempfile.TemporaryFile() as handle:
            handle.write(b"abc about {\"id\": 4}\nabc drawn {\"id\": 4, \"drawn\": \"<p>cut sh")
            self.assertEqual(list(tool.marked_lines(handle, "abc")), [("about", b'{"id": 4}\n'), ("drawn", None)])

    def test_what_a_page_is_said_to_be_is_believed_only_in_the_shape_expected(self):
        good = about(4, "People")[1]
        self.assertEqual(tool.page_facts(good, DOMAIN)["slug"], "people")
        for change in ({"id": "4"}, {"id": True}, {"id": 0}, {"id": -1}, {"id": 2 ** 60}, {"id": 4.5}, {"kind": "flamingo_inbound"},
                       {"kind": "attachment"}, {"kind": "labmates_person"}, {"status": "trash"}, {"status": "auto-draft"},
                       {"status": "inherit"}, {"status": ["publish"]}):
            self.assertIsNone(tool.page_facts(dict(good, **change), DOMAIN), change)
        odd = tool.page_facts(dict(good, title="A\x00 title\n---\nwith\ttabs " + "x" * 400, name="../../Etc/Passwd<script>",
                                   date="tomorrow", changed=20261202, address="https://elsewhere.example.test/people/",
                                   locked="yes"), DOMAIN)
        self.assertEqual(odd["title"], ("A title --- with tabs " + "x" * 400)[:300])
        self.assertEqual((odd["slug"], odd["date"], odd["changed"], odd["address"], odd["locked"]), ("etc-passwd-script", "", "", "", False))
        self.assertEqual(tool.page_facts(dict(good, title="  "), DOMAIN)["title"], "(no title)")
        self.assertEqual(tool.page_facts(dict(good, title="  ", name=""), DOMAIN)["slug"], "")
        self.assertEqual(tool.page_facts(dict(good, address="javascript:alert(1)"), DOMAIN)["address"], "")

    def test_two_pages_never_share_a_file_and_none_is_the_list(self):
        with tempfile.TemporaryFile() as handle:
            Site([about(1, "People", name="people"), about(2, "People too", name="PEOPLE"), about(3, "Index", name="index", kind="page"),
                  about(4, "Draft people", name="people", status="draft"), about(1, "Said twice", name="twice"),
                  about(5, "Post", name="index", kind="post", date=""), "end"])(["x"], stdout=handle, env={"RWH_MARK": "a" * 32})
            pages, _, _ = tool.pages_said(handle, "a" * 32, DOMAIN)
        self.assertEqual({number: facts["file"] for number, facts in pages.items()},
                         {1: "page-people", 2: "page-people-2", 3: "page-index", 4: "NOT-PUBLISHED-page-people", 5: "post-index"})

    def test_more_pages_than_it_takes_are_counted_and_left_for_the_export_file(self):
        with mock.patch.object(tool, "MOST_PAGES", 2):
            counts, archive = self.copy(Site([about(1, "One"), drawn(1), about(2, "Two"), drawn(2), about(3, "Three"), drawn(3), "end"]))
        self.assertEqual(counts, {"pages": 2, "pages_more": 1})
        self.assertNotIn("pages/page-three.html", archive.namelist())

    def test_the_site_is_asked_as_itself_with_a_time_limit_and_a_limit_on_what_it_may_write(self):
        site = Site(["end"])
        self.copy(site)
        command, env, keywords = site.calls[0]
        self.assertEqual(command[:7], ["runuser", "-u", "chem_alpha", "--", "timeout", "--kill-after=10", str(tool.DRAW_SECONDS)])
        self.assertEqual(command[7:], [tool.WP, "--path=/home/chem_alpha/public_html", "eval", tool.DRAW])
        self.assertRegex(env["RWH_MARK"], r"^[0-9a-f]{32}$")
        self.assertIs(keywords["preexec_fn"], tool.limit_writing)
        other = Site(["end"])
        self.copy(other)
        self.assertNotEqual(env["RWH_MARK"], other.calls[0][1]["RWH_MARK"])

    def test_what_is_asked_of_the_site(self):
        # Pages and posts only: never a kind a plugin keeps, such as a visitor's message or a person's record.
        self.assertIn("'post_type' => array( 'page', 'post' )", tool.DRAW)
        self.assertNotIn("trash", tool.DRAW)
        self.assertNotIn("'any'", tool.DRAW)
        # Drawn as a visitor is given it, with nobody signed in.
        self.assertIn("apply_filters( 'the_content', $page->post_content )", tool.DRAW)
        for word in ("wp_set_current_user", "switch_to_user", "current_user"):
            self.assertNotIn(word, tool.DRAW)
        # The day a page last changed is asked in the clock the copy's own date is in.
        self.assertIn("$page->post_modified_gmt", tool.DRAW)
        self.assertIn("datetime.datetime.now(datetime.timezone.utc)", SOURCE)
        # Said before it is drawn, so that a page that stops the drawing can be named.
        self.assertLess(tool.DRAW.index("$mark about"), tool.DRAW.index("apply_filters"))
        self.assertLess(tool.DRAW.index("apply_filters"), tool.DRAW.index("$mark drawn"))

    def test_the_read_me_says_what_pages_is_and_what_is_missing_from_it(self):
        text = tool.read_me(DOMAIN, "wordpress", "2026-12-08", {"items": 12, "files": 3, "pages": 9, "pages_not_drawn": ["Broken calendar"],
                                                                 "pages_more": 4}, [])
        self.assertIn("pages/index.html", text)
        self.assertIn("Pages and posts: 9.", text)
        self.assertLess(text.index("pages/        "), text.index("content.xml   "))
        self.assertLess(text.index("TO READ IT, OR COPY YOUR WORDS OUT"), text.index("TO USE IT IN ANOTHER WORDPRESS"))
        self.assertIn("1 page(s) could not be drawn for pages/.", text)
        self.assertIn("- Broken calendar", text)
        self.assertIn("4 were left for", text)
        none = tool.read_me(DOMAIN, "wordpress", "2026-12-08", {"items": 12, "files": 3, "pages_said": "it fell over"}, [])
        self.assertNotIn("pages/index.html", none)
        self.assertIn("pages/ is not in this copy: it fell over", none)
        self.assertTrue(all(len(line) <= 78 for line in text.splitlines()), [line for line in text.splitlines() if len(line) > 78])

    def test_pages_are_made_after_the_uploads_they_point_at_and_only_for_wordpress(self):
        self.assertLess(SOURCE.index("= add_tree(archive, tree, \"wp-content/uploads\""), SOURCE.index("counts.update(add_pages("))
        self.assertEqual(SOURCE.count("add_pages(archive,"), 2)       # where it is made, and where it is used


if __name__ == "__main__":
    unittest.main()
