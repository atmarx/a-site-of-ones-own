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
        self.patch = mock.patch.object(command, "HERE", Path(self.folder.name))
        self.patch.start()
        return Path(self.folder.name)

    def __exit__(self, *exc):
        self.patch.stop()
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
            self.assertEqual(command.copy_pictures(held, into), ["home.png", "portrait.webp"])
            self.assertEqual(sorted(p.name for p in into.iterdir()), ["home.png", "portrait.webp"])
            self.assertEqual(command.copy_pictures(None, Path(folder) / "never"), [])
            self.assertFalse((Path(folder) / "never").exists())


class TheSteps(unittest.TestCase):
    def go(self, themes, sites):
        """Run build() with every step recorded and nothing done.  `sites` is what site_of answers, in turn."""
        steps, answers = [], list(sites)

        def run(step, words, user=None, quiet=False):
            words = [str(word) for word in words]
            steps.append((step, words, user))
            if words[1].endswith("assemble"):
                (Path(words[3]) / "pages").mkdir(parents=True)
            return ""

        me = getpass.getuser()
        with Kit(*themes), tempfile.TemporaryDirectory() as work, contextlib.redirect_stdout(io.StringIO()), \
                mock.patch.object(command, "run", run), mock.patch.object(command, "menu", lambda user, root: None), \
                mock.patch.object(command, "site_of", lambda platform, domain: answers.pop(0)), \
                mock.patch.object(command, "ordinary_account", lambda: me):
            given = command.plan(WORDS + list(themes))
            placed = command.build(given, Path("/opt/research-web-hosting"), Path(work))
        return steps, placed, me

    def test_the_first_theme_makes_the_site_and_the_next_switches_it(self):
        there = ("top_example", "/home/top_example/public_html", True)
        steps, placed, me = self.go(["kadence", "ollie"], [None, there, there])
        tools = [(Path(words[1] if words[0].startswith(sys.executable[:4]) and len(words) > 1 and "python" in words[0] else words[0]).name, user)
                 for _, words, user in steps]
        self.assertEqual(tools, [
            ("assemble", None), ("md2blocks.py", None), ("new-site", None), ("import-posts", "top_example"), ("wp", "top_example"), ("site-save", me), ("site-examples", None),
            ("assemble", None), ("md2blocks.py", None), ("site-theme", None), ("import-pages", "top_example"), ("import-posts", "top_example"),
            ("wp", "top_example"), ("site-save", me), ("site-examples", None)])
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

    def test_the_finished_site_is_never_read_by_root_and_nothing_is_ever_removed_from_the_host(self):
        self.assertIn('return name if pwd.getpwnam(name).pw_uid != 0 else "nobody"', SOURCE)
        with mock.patch.dict(os.environ, {"SUDO_USER": "root"}):
            self.assertEqual(command.ordinary_account(), "nobody")
        with mock.patch.dict(os.environ, {"SUDO_USER": "no-such-account-here"}):
            self.assertEqual(command.ordinary_account(), "nobody")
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
