"""A writer's own page: their picture is one the site holds, and their words about themselves come with the log."""

import contextlib
import importlib.machinery
import importlib.util
import io
import os
import tempfile
import unittest
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[2]
RULES = (REPOSITORY / "platform" / "mu-plugin" / "research-web-hosting.php").read_text(encoding="utf-8")


def load(name, file):
    loader = importlib.machinery.SourceFileLoader(name, str(REPOSITORY / "platform" / "bin" / file))
    spec = importlib.util.spec_from_loader(name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


portrait = load("site_portrait", "site-portrait")
importer = load("import_posts_for_bios", "import-posts")
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 40


class TheRule(unittest.TestCase):
    """The platform's rules: a picture from the site's own media, or none, and never an outside service."""

    BLOCK = RULES[RULES.index("A person's picture is one this site holds."):RULES.index("Publications come in as a file a person here chose.")]

    def test_a_small_picture_has_no_smaller_copies_made_so_anything_that_asks_gets_it_as_given(self):
        """Found on a site: a plugin asked for a size of its own and was handed a redrawn copy with the maker's record gone."""
        copies = self.BLOCK[self.BLOCK.index("A small picture has no smaller copies made of it."):]
        self.assertIn("'intermediate_image_sizes_advanced'", copies)
        self.assertIn("$wide > 0 && $high > 0 && $wide <= 512 && $high <= 512", copies, "a picture whose size is not known keeps its copies")
        self.assertIn("return array();", copies)
        self.assertIn("return $sizes;", copies, "a larger picture gets its copies as before")
        self.assertIn("PHP_INT_MAX", copies)

    def test_a_small_picture_that_may_say_where_it_was_taken_still_gets_its_copies(self):
        """From review: a redrawn copy also drops a position, and a small photograph served whole would hand it to every visitor."""
        copies = self.BLOCK[self.BLOCK.index("A small picture has no smaller copies made of it."):]
        self.assertIn("$picture && ! research_web_hosting_picture_may_say_where( get_attached_file( (int) $picture ) )", copies)
        reads = copies[copies.index("function research_web_hosting_picture_may_say_where"):copies.index("add_filter(")]
        for mark in ('"Exif\\0\\0"', "'eXIf'", "'EXIF'", "'GPSLatitude'", "'GPSLongitude'"):
            self.assertIn(mark, reads)
        self.assertEqual(reads.count("return true;"), 3, "not a file, too large to read, or unreadable: each is treated as one that may")
        self.assertEqual(reads.count("return false;"), 1, "only a file read whole with none of the marks is left as one file")
        self.assertLess(reads.index("return true;"), reads.index("file_get_contents"))

    def test_every_way_a_picture_is_asked_for_is_answered_here(self):
        for kind in ("WP_User", "WP_Post", "WP_Comment", "is_numeric( $who )", "is_email( $who )"):
            self.assertIn(kind, self.BLOCK)
        self.assertIn("'pre_get_avatar_data'", self.BLOCK)

    def test_an_account_with_no_picture_is_answered_too_so_nothing_is_built_for_an_outside_service(self):
        self.assertIn("$args['url']          = $address ? $address : false;", self.BLOCK)
        self.assertNotIn("return $args;\n\t\t}", self.BLOCK.split("$picture =")[0], "no early way out that leaves the address unset")
        self.assertNotIn("http", self.BLOCK, "the rule itself names no address anywhere")

    def test_a_small_picture_is_served_as_it_was_given(self):
        """Found on a real host: the resized copies had lost the record of how a picture was made that its maker wrote inside it."""
        self.assertIn("$shape['width'] <= 512 && $shape['height'] <= 512", self.BLOCK)
        self.assertIn("$small ? wp_get_attachment_url( $picture ) : wp_get_attachment_image_url(", self.BLOCK)

    def test_the_picture_is_the_one_the_hosting_team_named_and_is_a_picture(self):
        self.assertIn("get_user_meta( $user->ID, 'research_web_hosting_portrait', true )", self.BLOCK)
        self.assertIn("wp_attachment_is_image( $picture )", self.BLOCK)
        self.assertEqual(portrait.KEY, "research_web_hosting_portrait")


class Ran:
    def __init__(self, stdout="", returncode=0):
        self.stdout, self.stderr, self.returncode = stdout, "", returncode


class GivingAPicture(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.file = os.path.join(holder.name, "zoe.png")
        Path(self.file).write_bytes(PNG)
        self.calls, self.said = [], []

    def site(self, account="5", before="", added="41\n", takes=True):
        def wp(user, root, *arguments):
            self.calls.append(arguments)
            if arguments[:2] == ("user", "get"):
                return Ran(account)
            if arguments[:3] == ("user", "meta", "get"):
                return Ran(before)
            if arguments[:2] == ("media", "import"):
                self.copy = arguments[2]
                self.readable = oct(os.stat(arguments[2]).st_mode & 0o777), oct(os.stat(os.path.dirname(arguments[2])).st_mode & 0o777)
                return Ran(added, 0 if takes else 1)
            if arguments[:2] == ("post", "get"):
                return Ran("attachment\n")
            if arguments[:3] == ("post", "meta", "get"):
                return Ran(self.shape)
            if "eval" in arguments:
                return Ran(self.shown, 0 if self.answers else 1)
            return Ran()
        return wp

    shown, answers = "shown:0\n", True
    shape = '{"width":480,"height":480,"file":"2026/12/portrait-zoe.png"}'

    def test_a_picture_that_is_not_square_or_is_small_is_said_to_be(self):
        self.shape = '{"width":640,"height":480,"file":"x.png"}'
        self.assertEqual(portrait.give("press", "/r", "zoe", self.file, self.site(), self.said.append), 0)
        self.assertIn("640 by 480", self.said[-1])
        self.shape, self.said = '{"width":200,"height":200,"file":"x.png"}', []
        portrait.give("press", "/r", "zoe", self.file, self.site(), self.said.append)
        self.assertIn("200 pixels a side", self.said[-1])

    def test_the_file_is_added_as_the_sites_account_and_the_account_pointed_at_it(self):
        code = portrait.give("press", "/home/press/public_html", "zoe", self.file, self.site(), self.said.append)
        self.assertEqual(code, 0)
        self.assertEqual(self.readable, ("0o644", "0o755"), "the site's account can read the copy")
        self.assertFalse(self.copy.startswith("/home/"), "root puts nothing in the site's folder")
        self.assertFalse(os.path.exists(self.copy), "and the copy is gone afterwards")
        self.assertIn(("user", "meta", "update", "zoe", portrait.KEY, "41"), self.calls)
        self.assertEqual(self.said, ["zoe has a picture on this site now."])

    def test_a_new_picture_removes_the_old_one_from_the_media(self):
        portrait.give("press", "/r", "zoe", self.file, self.site(before="17\n"), self.said.append)
        self.assertIn(("post", "delete", "17", "--force"), self.calls)
        self.assertLess(self.calls.index(("user", "meta", "update", "zoe", portrait.KEY, "41")), self.calls.index(("post", "delete", "17", "--force")))

    def test_an_old_picture_something_else_still_shows_is_left_and_this_says_so(self):
        # A writer's picture that is also their photo on the page of people is one file.  Removing it for
        # the one took it from the other, on a real site, without a word.
        self.shown = "shown:1\n"
        self.assertEqual(portrait.give("press", "/r", "zoe", self.file, self.site(before="17\n"), self.said.append), 0)
        self.assertNotIn(("post", "delete", "17", "--force"), self.calls)
        self.assertIn(("user", "meta", "update", "zoe", portrait.KEY, "41"), self.calls, "the new picture is still given")
        self.assertIn("1 other thing(s) on this site still show it", self.said[1])
        self.calls, self.said = [], []
        self.assertEqual(portrait.take("press", "/r", "zoe", self.site(before="17"), self.said.append), 0)
        self.assertNotIn(("post", "delete", "17", "--force"), self.calls)
        self.assertIn("left in the site's media", self.said[1])

    def test_a_site_that_cannot_say_keeps_the_old_picture(self):
        for shown, answers in (("", True), ("shown:0\n", False), ("Warning: something\n", True), ("shown:two\n", True)):
            self.shown, self.answers, self.calls, self.said = shown, answers, [], []
            portrait.give("press", "/r", "zoe", self.file, self.site(before="17\n"), self.said.append)
            self.assertNotIn(("post", "delete", "17", "--force"), self.calls, repr(shown))
            self.assertIn("could not say", self.said[1])

    def test_the_question_counts_every_way_a_site_shows_a_picture_and_asks_for_this_one_only(self):
        portrait.give("press", "/r", "zoe", self.file, self.site(before="17\n"), self.said.append)
        asked = [call for call in self.calls if "eval" in call][0]
        code = asked[-1]
        self.assertIn("$id = 17;", code)
        for way in ("_thumbnail_id", portrait.KEY, "wp-image-", "usermeta", "post_type <> 'revision'", "get_option( 'site_icon' )", "get_theme_mod( 'custom_logo' )"):
            self.assertIn(way, code)
        self.assertNotIn("post_status", code, "a person kept for a while after being taken off a page still counts")
        self.assertLess(self.calls.index(("user", "meta", "update", "zoe", portrait.KEY, "41")), self.calls.index(asked),
                        "asked after the account has let go of it, so the account itself is not counted")

    def test_a_number_is_plain_digits_and_nothing_that_only_looks_like_one(self):
        self.assertEqual([portrait.number(text) for text in ("17", " 17\n", "0", "", "-3", "1.5", "\u00b2", "\u0663", "12 13", "9" * 30)],
                         [17, 17, 0, 0, 0, 0, 0, 0, 0, 0])

    def test_nobody_of_that_name_and_a_site_that_will_not_take_it(self):
        self.assertEqual(portrait.give("press", "/r", "ghost", self.file, self.site(account=""), self.said.append), 1)
        self.assertNotIn("media", [call[0] for call in self.calls])
        self.assertEqual(portrait.give("press", "/r", "zoe", self.file, self.site(added="", takes=False), self.said.append), 1)
        self.assertNotIn(("user", "meta", "update", "zoe", portrait.KEY, "41"), self.calls)

    def test_taking_it_away_removes_it(self):
        self.assertEqual(portrait.take("press", "/r", "zoe", self.site(before="17"), self.said.append), 0)
        self.assertIn(("user", "meta", "delete", "zoe", portrait.KEY), self.calls)
        self.assertIn(("post", "delete", "17", "--force"), self.calls)

    def test_what_is_not_a_picture(self):
        folder = os.path.dirname(self.file)
        cases = {"notes.txt": PNG, "page.svg": b"<svg onload=alert(1)>", "shell.png": b"<?php system($_GET[0]);", "big.png": PNG + b"\x00" * portrait.LIMIT,
                 "fake.webp": b"RIFF\x00\x00\x00\x00AVI "}
        for name, data in cases.items():
            path = os.path.join(folder, name)
            Path(path).write_bytes(data)
            self.assertNotEqual(portrait.a_picture(path), "", name)
        os.symlink("/etc/passwd", os.path.join(folder, "link.png"))
        self.assertNotEqual(portrait.a_picture(os.path.join(folder, "link.png")), "")
        self.assertEqual(portrait.a_picture(self.file), "")


class WhatAWriterSaysAboutThemselves(unittest.TestCase):
    def directory(self, files):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        for name, text in files.items():
            path = Path(holder.name) / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        return holder.name

    def test_it_is_read_as_plain_paragraphs_and_a_heading_is_left_out(self):
        found = importer.read_writers(self.directory({"writers/zoe.md": "# Zoe\n\nI draw the pages.\nAnd redraw them.\n\n\nSecond paragraph.\n",
                                                      "writers/empty.md": "\n", "entries/x.md": "not read here"}))
        self.assertEqual(found, {"zoe": "I draw the pages. And redraw them.\n\nSecond paragraph."})

    def test_markup_too_much_and_a_file_named_for_nobody_are_refused(self):
        for files in ({"writers/zoe.md": "I draw <b>pages</b>."}, {"writers/zoe.md": "x" * (importer.BIO_LIMIT + 1)}, {"writers/Zoe Q.md": "Hello."}):
            with self.assertRaises(importer.EntryError):
                importer.read_writers(self.directory(files))
        self.assertEqual(importer.read_writers(self.directory({"about.md": "# About\n"})), {})

    class Accounts:
        def __init__(self):
            self.calls = []

        def run(self, *arguments):
            self.calls.append(arguments)
            if arguments[:2] == ("user", "get") and arguments[2] == "ghost":
                raise importer.pages.ImportFailure("no such user")
            if arguments[:3] == ("user", "meta", "get"):
                if arguments[3] != "zoe":
                    # As on a real host: asking for a paragraph that is empty fails, the same as asking about nobody.
                    raise importer.pages.ImportFailure("empty")
                return "I draw the pages.\n"
            return ""

    def test_only_words_that_changed_are_written_and_nobody_is_made(self):
        site = self.Accounts()
        with contextlib.redirect_stdout(io.StringIO()) as said:
            changed = importer.write_bios(site, {"zoe": "I draw the pages.", "vex": "I break them.", "ghost": "Boo."})
        self.assertEqual(changed, 1)
        self.assertEqual([call for call in site.calls if call[1] == "update"], [("user", "update", "vex", "--description=I break them.")])
        self.assertIn("skipped  about ghost", said.getvalue())
        # Found on a real host: asked for the wrong way, what was held always read as empty, and every load wrote every paragraph again.
        self.assertIn(("user", "meta", "get", "zoe", "description"), site.calls)
        self.assertNotIn("create", [call[1] for call in site.calls])

    def test_a_dry_run_says_and_does_not_write(self):
        site = self.Accounts()
        with contextlib.redirect_stdout(io.StringIO()) as said:
            importer.write_bios(site, {"vex": "I break them."}, dry_run=True)
        self.assertEqual([call for call in site.calls if call[1] == "update"], [])
        self.assertIn("would be wrote    about vex", said.getvalue())


if __name__ == "__main__":
    unittest.main()
