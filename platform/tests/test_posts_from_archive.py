"""A log kept in a public repository, loaded onto a site from the repository's archive (platform/bin/posts-from-archive)."""

import contextlib
import importlib.machinery
import importlib.util
import io
import os
import stat
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

REPOSITORY = Path(__file__).resolve().parents[2]
_path = str(REPOSITORY / "platform" / "bin" / "posts-from-archive")
_loader = importlib.machinery.SourceFileLoader("posts_from_archive", _path)
_spec = importlib.util.spec_from_loader("posts_from_archive", _loader)
tool = importlib.util.module_from_spec(_spec)
_loader.exec_module(tool)

ENTRY = b"---\ndate: 2026-08-09\n---\n# First\n\nHello.\n"
THERE = "https://code.example.org/group/log/archive/refs/heads/main.zip"


class Ran:
    def __init__(self, returncode=0):
        self.returncode, self.stderr = returncode, ""


class TheArchive(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.folder = holder.name

    def archive(self, files, links=()):
        path = os.path.join(self.folder, "a.zip")
        with zipfile.ZipFile(path, "w") as made:
            for name, data in files.items():
                made.writestr(name, data)
            for name in links:
                entry = zipfile.ZipInfo(name)
                entry.external_attr = (stat.S_IFLNK | 0o777) << 16
                made.writestr(entry, "/etc/passwd")
        return path

    def test_only_the_one_folders_markdown_and_json_are_taken(self):
        found = tool.taken(self.archive({
            "log-main/blog/entries/2026-08-09-first.md": ENTRY, "log-main/blog/about.md": b"# About\n", "log-main/blog/topics.json": b"{}",
            "log-main/blog/README.md": b"# How this folder works\n", "log-main/blog/entries/run.sh": b"#!/bin/sh\n", "log-main/blog/entries/.hidden.md": b"x", "log-main/blog/entries/a b.md": b"x",
            "log-main/platform/bin/import-posts": b"not this", "log-main/README.md": b"nor this", "blog/entries/2026-01-01-top.md": b"nor this",
        }), "blog")
        self.assertEqual(sorted(found), ["about.md", "entries/2026-08-09-first.md", "topics.json"])

    def test_a_picture_is_taken_only_from_where_the_importer_looks_for_one(self):
        png = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
        found = tool.taken(self.archive({
            "log-main/blog/entries/2026-08-09-first.md": ENTRY,
            "log-main/blog/entries/pictures/the-desk.png": png, "log-main/blog/entries/pictures/the-desk.webp": b"RIFF....WEBP",
            "log-main/blog/entries/pictures/the-desk.jpg": b"x", "log-main/blog/entries/pictures/the-desk.svg": b"<svg/>",
            "log-main/blog/entries/pictures/deeper/the-desk.png": png, "log-main/blog/pictures/the-desk.png": png,
            "log-main/blog/entries/the-desk.png": png, "log-main/design/the-desk.png": png,
        }, links=["log-main/blog/entries/pictures/a-link.png"]), "blog")
        self.assertEqual(sorted(found), ["entries/2026-08-09-first.md", "entries/pictures/the-desk.png", "entries/pictures/the-desk.webp"])
        self.assertEqual(found["entries/pictures/the-desk.png"], png, "as bytes, unchanged")

    def test_a_picture_is_part_of_what_the_digest_follows(self):
        one = tool.taken(self.archive({"log-main/blog/entries/2026-08-09-first.md": ENTRY, "log-main/blog/entries/pictures/a.png": b"\x89PNG1"}), "blog")
        two = tool.taken(self.archive({"log-main/blog/entries/2026-08-09-first.md": ENTRY, "log-main/blog/entries/pictures/a.png": b"\x89PNG2"}), "blog")
        self.assertNotEqual(tool.digest(one), tool.digest(two), "a retaken screenshot is a change to load")

    def test_a_link_and_a_name_that_climbs_are_left_out(self):
        found = tool.taken(self.archive({"log-main/blog/entries/2026-08-09-first.md": ENTRY, "log-main/blog/../../etc/x.md": b"x",
                                         "log-main/blog/entries/../../../up.md": b"x"}, links=["log-main/blog/entries/2026-08-10-link.md"]), "blog")
        self.assertEqual(sorted(found), ["entries/2026-08-09-first.md"])

    def test_what_is_refused_whole(self):
        for files, why in (({"log-main/blog/about.md": b"# About\n"}, "no blog/entries folder"),
                           ({"log-main/blog/entries/2026-08-09-first.md": b"x" * (tool.FILE_LIMIT + 1)}, "larger than a megabyte")):
            with self.assertRaises(tool.Refused, msg=why) as caught:
                tool.taken(self.archive(files), "blog")
            self.assertIn(why, str(caught.exception))
        path = os.path.join(self.folder, "not.zip")
        Path(path).write_text("<html>Not found</html>")
        with self.assertRaises(tool.Refused):
            tool.taken(path, "blog")

    def test_the_digest_follows_the_words_and_the_names_and_nothing_else(self):
        one = {"entries/a.md": b"one", "about.md": b"two"}
        self.assertEqual(tool.digest(one), tool.digest(dict(reversed(list(one.items())))))
        self.assertNotEqual(tool.digest(one), tool.digest({"entries/a.md": b"one!", "about.md": b"two"}))
        self.assertNotEqual(tool.digest(one), tool.digest({"entries/b.md": b"one", "about.md": b"two"}))


class Loading(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.folder = holder.name
        self.zip = os.path.join(self.folder, "a.zip")
        with zipfile.ZipFile(self.zip, "w") as made:
            made.writestr("log-main/blog/entries/2026-08-09-first.md", ENTRY)
        self.state = os.path.join(self.folder, "state")
        self.calls = []

    def load(self, returncode=0, address=THERE, extra=()):
        def ran(command, **how):
            self.calls.append(command)
            if command[0].endswith("import-posts"):
                self.seen = sorted(str(path.relative_to(command[1])) for path in Path(command[1]).rglob("*") if path.is_file())
            return Ran(returncode)
        said = io.StringIO()
        with mock.patch.object(tool.os, "geteuid", return_value=1000), contextlib.redirect_stdout(said), contextlib.redirect_stderr(said):
            code = tool.main([address, "--path", "/home/x/public_html", "--state", self.state, "--from-file", self.zip, *extra], run=ran)
        return code, said.getvalue()

    def test_a_new_folder_is_loaded_and_the_same_one_again_asks_the_site_nothing(self):
        code, _ = self.load(extra=["--author", "pat"])
        self.assertEqual(code, 0)
        self.assertEqual(self.seen, ["entries/2026-08-09-first.md"])
        self.assertEqual(self.calls[0][2:], ["--path", "/home/x/public_html", "--author", "pat"])
        code, said = self.load()
        self.assertEqual((code, len(self.calls)), (0, 1))
        self.assertIn("Nothing new", said)

    def test_a_load_that_failed_is_tried_again(self):
        code, said = self.load(returncode=1)
        self.assertEqual(code, 1)
        self.assertFalse(os.path.exists(self.state))
        self.assertIn("tried again on the next run", said)
        self.assertEqual(self.load()[0], 0)
        self.assertEqual(len(self.calls), 2)

    def test_only_an_https_address_is_fetched_and_never_as_root(self):
        for address in ("http://code.example.org/a.zip", "file:///etc/passwd", "https://code.example.org/a.zip --output /etc/x", "https://localhost/a.zip"):
            self.assertEqual(self.load(address=address)[0], 2, address)
        self.assertEqual(self.calls, [])
        with mock.patch.object(tool.os, "geteuid", return_value=0), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(tool.main([THERE, "--path", "/x"]), 2)

    def test_the_fetch_is_https_through_every_redirect_and_bounded(self):
        seen = []

        def ran(command, **how):
            seen.append((command, how))
            Path(command[command.index("--output") + 1]).write_bytes(b"")
            return Ran()
        tool.fetch(THERE, os.path.join(self.folder, "got.zip"), ran)
        command, how = seen[0]
        for needed in ("--proto", "=https", "--proto-redir", "--max-filesize", "--max-time", "--fail"):
            self.assertIn(needed, command)
        self.assertEqual(command[-2:], ["--", THERE])
        self.assertIn("timeout", how)


if __name__ == "__main__":
    unittest.main()
