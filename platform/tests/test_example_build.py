"""The build that makes a theme's example site and places it under the guide (examples/wordpress/build).

It runs as root on a host, so what is tested here is what can be without one: the words it refuses
before anything is made, which pictures it will carry, and the order of the steps and who runs each.
"""

import contextlib
import getpass
import importlib.machinery
import importlib.util
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parents[2]
PATH = REPO / "examples" / "wordpress" / "build"
SOURCE = PATH.read_text()


def load():
    loader = importlib.machinery.SourceFileLoader("example_build_command", str(PATH))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode, before = True, sys.dont_write_bytecode
    try:
        loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = before
    return module


command = load()
WORDS = ["--site", "theme-example.example.edu", "--account", "top_example", "--guide", "guide.example.edu"]


class Kit:
    """A folder standing in for examples/wordpress, with words written for the themes named."""

    def __init__(self, *themes):
        self.folder = tempfile.TemporaryDirectory()
        for theme in themes:
            (Path(self.folder.name) / "themes" / theme).mkdir(parents=True)
            (Path(self.folder.name) / "themes" / theme / "theme.md").write_text("# Using it well\n")

    def __enter__(self):
        # No theme has a drawing here: these are the steps for a theme without one.  test_example_design.py has the rest.
        self.patches = [mock.patch.object(command, "HERE", Path(self.folder.name)),
                        mock.patch.object(command, "DESIGNS", Path(self.folder.name) / "no-drawings")]
        for patch in self.patches:
            patch.start()
        return Path(self.folder.name)

    def __exit__(self, *exc):
        for patch in self.patches:
            patch.stop()
        self.folder.cleanup()


class WhatIsRefusedBeforeAnythingIsMade(unittest.TestCase):
    def refused(self, words):
        with self.assertRaises(command.Stopped) as raised:
            command.plan(words)
        return str(raised.exception)

    def test_a_theme_with_no_words_yet_is_said_by_name(self):
        with Kit("kadence"):
            self.assertIn("There are no words for ollie yet", self.refused(WORDS + ["kadence", "ollie"]))
            self.assertEqual(command.plan(WORDS + ["kadence"]).themes, ["kadence"])

    def test_the_example_and_the_guide_are_two_sites(self):
        with Kit("kadence"):
            said = self.refused(["--site", "guide.example.edu", "--account", "top_example", "--guide", "Guide.Example.edu.", "kadence"])
        self.assertIn("They are two sites", said)

    def test_names_that_are_not_names(self):
        with Kit("kadence"):
            for words in (["--site", "../x", "--account", "top_example", "--guide", "guide.example.edu", "kadence"],
                          ["--site", "a.example.edu", "--account", "Top Example", "--guide", "guide.example.edu", "kadence"],
                          ["--site", "a.example.edu", "--account", "top_example", "--guide", "guide", "kadence"],
                          WORDS + ["../kadence"], WORDS + ["--title", "<b>x</b>", "kadence"], WORDS + ["--pictures", "/no/such/folder", "kadence"],
                          WORDS, ["kadence"]):
                with self.subTest(words=words):
                    self.refused(words)

    def test_it_is_roots_to_run_and_says_so_after_the_words_are_checked(self):
        self.assertLess(SOURCE.index("given = plan("), SOURCE.index("if os.geteuid() != 0:"))


class Pictures(unittest.TestCase):
    def test_only_plain_files_with_plain_names_are_carried(self):
        with tempfile.TemporaryDirectory() as folder:
            held, into = Path(folder) / "held", Path(folder) / "into"
            (held / "people").mkdir(parents=True)
            for name in ("home.png", "portrait.webp", "Photo 1.PNG", "notes.txt", ".hidden.png"):
                (held / name).write_bytes(b"x")
            os.symlink("/etc/hostname", held / "linked.png")
            os.mkfifo(held / "pipe.png")
            (held / "folder.png").mkdir()
            self.assertEqual(command.copy_pictures(held, into), ["home.png", "portrait.webp"])
            self.assertEqual(sorted(p.name for p in into.iterdir()), ["home.png", "portrait.webp"])
            self.assertEqual(command.copy_pictures(None, Path(folder) / "never"), [])
            self.assertFalse((Path(folder) / "never").exists())


    def test_a_picture_is_opened_once_refusing_a_link_and_what_was_opened_is_what_is_copied(self):
        body = SOURCE.split("def copy_pictures", 1)[1].split("\ndef ", 1)[0]
        self.assertIn("os.O_RDONLY | os.O_NOFOLLOW", body)
        self.assertIn("status = os.fstat(handle)", body)
        self.assertIn("shutil.copyfileobj(held, copy)", body)
        for looked_twice in ("is_symlink", "is_file", "copyfile("):
            self.assertNotIn(looked_twice, body)


class OnlyRoots(unittest.TestCase):
    """It runs the copy's code as root and reads the pictures as root, so both are root's alone or it does not start."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.top = Path(folder.name).resolve()
        self.here = self.top / "examples" / "wordpress"
        (self.here / "themes").mkdir(parents=True)
        (self.here / "assemble").write_text("#!/usr/bin/env python3\n")
        (self.top / "platform" / "bin").mkdir(parents=True)
        (self.top / "platform" / "bin" / "new-site").write_text("#!/bin/bash\n")
        self.pictures = self.top / "pictures"
        self.pictures.mkdir()
        for path in [self.top] + sorted(self.top.rglob("*")):
            os.chmod(path, 0o755 if path.is_dir() else 0o644)

    def loose(self, owners, platform=None, pictures=None):
        """As not_roots sees it, with the folders above the test's own left out: they are the machine's, not the test's."""
        real = command.only_owners
        with mock.patch.object(command, "only_owners", lambda path, owners=(0,): Path(path) in self.top.parents or real(path, owners)):
            return command.not_roots(self.here, platform or self.top / "platform", pictures, owners)

    def test_a_copy_that_is_somebody_elses_is_named(self):
        self.assertIsNotNone(command.not_roots(self.here, self.top / "platform", None, (0,)) if os.getuid() != 0 else True)
        self.assertIsNone(self.loose((os.getuid(),), pictures=self.pictures))

    def test_anything_another_account_can_write_to_is_named_wherever_it_is(self):
        me = (os.getuid(),)
        for path in (self.here / "assemble", self.here / "themes", self.here, self.top / "examples", self.top / "platform" / "bin" / "new-site",
                     self.top / "platform", self.pictures):
            with self.subTest(path=path):
                was = path.stat().st_mode & 0o777
                os.chmod(path, was | 0o020)
                self.assertEqual(self.loose(me, pictures=self.pictures), path)
                os.chmod(path, was)
        self.assertIsNone(self.loose(me, pictures=self.pictures))

    def test_a_link_in_the_copy_is_nobodys(self):
        os.symlink("/etc/hostname", self.here / "themes" / "words.md")
        self.assertEqual(self.loose((os.getuid(),)), self.here / "themes" / "words.md")

    def test_the_hosts_installed_tools_are_the_hosts_own_and_the_copys_are_not_looked_at(self):
        os.chmod(self.top / "platform" / "bin" / "new-site", 0o666)
        self.assertIsNone(self.loose((os.getuid(),), platform=command.INSTALLED))

    def test_every_folder_above_is_looked_at_up_to_the_top(self):
        asked = []
        with mock.patch.object(command, "only_owners", lambda path, owners=(0,): asked.append(Path(path)) or True):
            command.not_roots(self.here, command.INSTALLED)
        self.assertEqual(asked[:len(self.here.parents)], list(self.here.parents))
        self.assertEqual(asked[len(self.here.parents) - 1], Path("/"))

    def test_it_is_looked_at_before_anything_is_made_and_said_plainly(self):
        self.assertLess(SOURCE.index("loose = not_roots(HERE, platform, given.pictures,"), SOURCE.index("tempfile.mkdtemp("))
        self.assertIn("only root can change", command.__doc__)


class TheSteps(unittest.TestCase):
    def go(self, themes, sites, marked=True, writer=""):
        """Run build() with every step recorded and nothing done.  `sites` is what site_of answers, in turn.

        `writer` is the role the stand-in writer's account has on the site before the build: none, as on a new site.
        """
        steps, answers, held = [], list(sites), [writer]

        def run(step, words, user=None, quiet=False):
            words = [str(word) for word in words]
            steps.append((step, words, user))
            if words[1].endswith("assemble"):
                (Path(words[3]) / "pages").mkdir(parents=True)
            if "--login=%s" % command.WRITER in words:
                return held[0] + "\n"
            if step == "making the posts' stand-in writer":
                held[0] = "subscriber"
            return "41\n" if "--meta_value=news" in words else ""

        me = getpass.getuser()
        with Kit(*themes), tempfile.TemporaryDirectory() as work, contextlib.redirect_stdout(io.StringIO()), \
                mock.patch.object(command, "run", run), mock.patch.object(command, "menu", lambda user, root: None), \
                mock.patch.object(command, "site_of", lambda platform, domain: answers.pop(0)), \
                mock.patch.object(command, "ordinary_account", lambda: me), mock.patch.object(command, "marked", lambda user, root: marked):
            given = command.plan(WORDS + list(themes))
            placed = command.build(given, Path("/opt/research-web-hosting"), Path(work))
        return steps, placed, me

    def test_the_posts_are_by_a_stand_in_made_once_who_may_do_nothing_on_the_site(self):
        there = ("top_example", "/home/top_example/public_html", True)
        steps, _, _ = self.go(["kadence", "ollie"], [None, there, there])
        made = [words for step, words, _ in steps if step == "making the posts' stand-in writer"]
        self.assertEqual(len(made), 1, "made for the first theme, found there for the second")
        self.assertEqual(made[0][-7:], ["user", "create", "example-writer", "example-writer@example.invalid", "--role=subscriber",
                                        "--display_name=Whoever wrote it", "--porcelain"])
        loads = [words for _, words, _ in steps if words[0].endswith("import-posts")]
        self.assertEqual([words[-2:] for words in loads], [["--author", "example-writer"]] * 2)
        # More than a Subscriber, on a site whose record names nobody, is what the nightly check calls a difference.
        self.assertNotIn("--role=author", SOURCE)
        # No mail and no sign-in can reach the address, and the password is never printed.
        self.assertTrue(command.WRITER_ADDRESS.endswith("@example.invalid"))
        self.assertNotIn("--user_pass", SOURCE)
        self.assertNotIn("--send-email", SOURCE)

    def test_a_stand_in_someone_has_raised_stops_the_build_before_a_post_carries_its_name(self):
        there = ("top_example", "/home/top_example/public_html", True)
        with self.assertRaises(command.Stopped) as stopped:
            self.go(["ollie"], [there], writer="editor")
        self.assertIn("is editor", str(stopped.exception))
        self.assertIn("Subscriber", str(stopped.exception))

    def test_the_first_theme_makes_the_site_and_the_next_switches_it(self):
        there = ("top_example", "/home/top_example/public_html", True)
        steps, placed, me = self.go(["kadence", "ollie"], [None, there, there])
        tools = [(Path(words[1] if words[0].startswith(sys.executable[:4]) and len(words) > 1 and "python" in words[0] else words[0]).name, user)
                 for _, words, user in steps]
        self.assertEqual(tools, [
            ("assemble", None), ("md2blocks.py", None), ("new-site", None), ("wp", "top_example"), ("wp", "top_example"), ("wp", "top_example"),
            ("wp", "top_example"), ("wp", "top_example"), ("wp", "top_example"),
            ("import-posts", "top_example"), ("wp", "top_example"), ("site-save", me), ("site-examples", None),
            ("assemble", None), ("md2blocks.py", None), ("wp", "top_example"), ("site-theme", None), ("import-pages", "top_example"), ("wp", "top_example"), ("wp", "top_example"),
            ("wp", "top_example"), ("wp", "top_example"),
            ("import-posts", "top_example"), ("wp", "top_example"), ("site-save", me), ("site-examples", None)])
        mark = [words for step, words, _ in steps if step == "marking the site as this build's"]
        self.assertEqual(len(mark), 1, "marked when it is made, and only then")
        self.assertEqual(mark[0][-4:], ["update", command.MARK, command.MARKED, "--autoload=no"])
        news = [words for step, words, _ in steps if step == "making News the page that lists the posts"]
        self.assertEqual([words[-3:] for words in news], [["update", "page_for_posts", "41"]] * 2)
        made = [words for _, words, _ in steps if words[0].endswith("new-site")][0]
        self.assertEqual(made[made.index("--theme") + 1], "kadence")
        self.assertEqual(made[made.index("--under") + 1], "top")
        self.assertIn("--content", made)
        again = [words for _, words, _ in steps if words[0].endswith("import-pages")][0]
        self.assertIn("--overwrite", again)
        self.assertEqual(placed, ["https://guide.example.edu/examples/wordpress/kadence/", "https://guide.example.edu/examples/wordpress/ollie/"])
        last = [words for _, words, _ in steps if words[0].endswith("site-examples")][-1]
        self.assertEqual(last[1:3], ["guide.example.edu", "wordpress/ollie"])

    def test_a_site_of_that_name_that_is_somebody_elses_is_left_alone(self):
        for found in (("chem_selwick", "/home/chem_selwick/public_html", True), ("top_example", "/home/top_example/public_html", False)):
            with self.subTest(found=found), self.assertRaises(command.Stopped) as raised:
                self.go(["kadence"], [found])
            self.assertIn("Nothing was changed", str(raised.exception))

    def test_a_site_this_build_did_not_make_is_refused_before_its_theme_or_a_page_is_touched(self):
        there = ("top_example", "/home/top_example/public_html", True)
        with self.assertRaises(command.Stopped) as raised:
            self.go(["kadence"], [there], marked=False)
        self.assertIn("this build did not make it", str(raised.exception))
        self.assertIn("Nothing was changed", str(raised.exception))
        body = SOURCE.split("def build(", 1)[1]
        self.assertLess(body.index("if not marked(found[0], found[1]):"), body.index('tools / "site-theme"'))
        self.assertLess(body.index("if not marked(found[0], found[1]):"), body.index('tools / "import-pages"'))
        self.assertIn('asked.returncode == 0 and asked.stdout.strip() == MARKED', SOURCE)

    def test_the_finished_site_is_never_read_by_root_and_nothing_is_ever_removed_from_the_host(self):
        for name in ("root", "no-such-account-here", ""):
            with self.subTest(name=name), mock.patch.dict(os.environ, {"SUDO_USER": name}), self.assertRaises(command.Stopped) as raised:
                command.ordinary_account()
            self.assertIn("with sudo from your own account", str(raised.exception))
        with mock.patch.dict(os.environ, {"SUDO_USER": getpass.getuser()}):
            self.assertEqual(command.ordinary_account(), getpass.getuser()) if os.getuid() != 0 else None
        self.assertNotIn('"nobody"', SOURCE)
        code = SOURCE.split('"""', 2)[2]
        for never in ("remove-site", "delete-domain", "--allow-root", "post delete", "site empty"):
            with self.subTest(never=never):
                self.assertNotIn(never, code.replace("remove it with remove-site", ""))

    def test_the_menu_goes_in_the_headers_place_and_a_phones_and_not_in_the_footer(self):
        self.assertEqual(command.main_places(["primary", "secondary", "mobile", "footer"]), ["primary", "mobile"])
        self.assertEqual(command.main_places(["footer", "main"]), ["main"])
        self.assertEqual(command.main_places(["menu-1", "social"]), ["menu-1"])
        self.assertEqual(command.main_places([]), [])

    def test_a_step_run_as_an_account_has_nothing_of_roots(self):
        self.assertIn("extra = dict(user=account.pw_uid, group=account.pw_gid, extra_groups=[], cwd=\"/\",", SOURCE)
        self.assertIn('env={"HOME": account.pw_dir, "PATH": "/usr/local/bin:/usr/bin:/bin", "LANG": "C.UTF-8"})', SOURCE)


if __name__ == "__main__":
    unittest.main()
