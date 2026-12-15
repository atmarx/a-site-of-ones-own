"""Placing a finished example under a site's /examples/ folder (platform/bin/site-examples)."""

import importlib.machinery
import importlib.util
import io
import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLATFORM / "bin"))
import site_publish  # noqa: E402


def load(name):
    loader = importlib.machinery.SourceFileLoader(name.replace("-", "_") + "_command", str(PLATFORM / "bin" / name))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


command = load("site-examples")
SOURCE = (PLATFORM / "bin" / "site-examples").read_text()


def zipped(folder, entries, links=()):
    path = Path(folder) / "built.zip"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as made:
        for name, content in entries.items():
            info = zipfile.ZipInfo(name)
            info.external_attr = ((stat.S_IFLNK | 0o777) if name in links else (stat.S_IFREG | 0o644)) << 16
            made.writestr(info, content)
    return str(path)


def here(script, plan, user, python=None):
    """What as_account does, as whoever runs the tests: the scripts change nothing outside the folder they are given."""
    ran = subprocess.run([sys.executable, "-I", "-c", script], input=json.dumps(plan), capture_output=True, text=True, cwd="/")
    return ran.returncode, ran.stdout or "", ((ran.stderr or "").strip().split("\n") or [""])[-1].strip()


class Publish:
    """The parts of site-publish this command uses, with the unpacking run as whoever runs the tests."""

    def __init__(self, root, wordpress=True):
        self.root, self.wordpress, self.real = str(root), wordpress, load("site-publish")
        self.take = self.real.take

    def details(self, domain):
        if domain != "guide.example.edu":
            raise site_publish.Refused("There is no site %s on this host." % domain)
        return "guide", self.root, self.wordpress

    def unpack(self, plan, archive, user, root):
        descriptor = os.open("/proc/self/fd/%d" % archive.fileno(), os.O_RDONLY)
        try:
            ran = subprocess.run([sys.executable, "-I", "-c", site_publish.UNPACK], capture_output=True, text=True, cwd="/",
                                 input=json.dumps(dict(plan, descriptor=descriptor, root=root, stamp="20261215T000000Z")),
                                 pass_fds=[descriptor])
        finally:
            os.close(descriptor)
        if ran.returncode != 0:
            raise site_publish.Refused(site_publish.UNPACK_SAID.get(ran.stderr.strip().split("\n")[-1], site_publish.UNPACK_FAILED))


SITE = {"index.html": "<h1>An example</h1>", "people/index.html": "people", "assets/site.css": "body{}", ".hidden": "x"}


class WhereAnExampleGoes(unittest.TestCase):
    def test_a_place_is_two_short_words_and_always_under_examples(self):
        self.assertEqual(command.place_of("zensical/paper"), ["examples", "zensical", "paper"])
        self.assertEqual(command.place_of("wordpress/twentytwentyfive"), ["examples", "wordpress", "twentytwentyfive"])
        for wrong in ("paper", "zensical/", "/paper", "a/b/c", "../x", "zensical/..", "Zensical/paper", "zensical/pa per", "zensical/.paper",
                      "wp-content/uploads/x", "zensical/paper.php", "-a/b", "a" * 41 + "/b", "", None, "a\\b/c", "a/b\n"):
            with self.subTest(wrong=wrong):
                with self.assertRaises(site_publish.Refused):
                    command.place_of(wrong)

    def test_an_example_is_smaller_than_a_site(self):
        self.assertLess(command.ARCHIVE_LIMIT, site_publish.ARCHIVE_LIMIT)
        self.assertLess(command.UNPACKED_LIMIT, site_publish.UNPACKED_LIMIT)
        self.assertLess(command.ENTRY_LIMIT, site_publish.ENTRY_LIMIT)
        self.assertIn("site_publish.inspect(archive, ARCHIVE_LIMIT, UNPACKED_LIMIT, ENTRY_LIMIT)", SOURCE)
        self.assertIn("publish.take(path, archive, ARCHIVE_LIMIT)", SOURCE)


class PlacingOne(unittest.TestCase):
    def setUp(self):
        self.held = tempfile.TemporaryDirectory()
        self.addCleanup(self.held.cleanup)
        self.root = Path(self.held.name) / "public_html"
        self.root.mkdir()
        (self.root / "wp-config.php").write_text("<?php")
        (self.root / "index.php").write_text("<?php")
        self.publish = Publish(self.root)

    def place(self, words="zensical/paper", entries=SITE, links=()):
        return command.place("guide.example.edu", words, zipped(self.held.name, entries, links), self.publish, run=here)

    def test_it_is_put_in_its_folder_and_the_site_around_it_is_left_alone(self):
        said, sha = self.place()
        there = self.root / "examples" / "zensical" / "paper"
        self.assertEqual((there / "index.html").read_text(), "<h1>An example</h1>")
        self.assertEqual((there / "people" / "index.html").read_text(), "people")
        self.assertFalse((there / ".hidden").exists(), "nothing whose name begins with a dot is written")
        self.assertEqual(said, "placed 3 file(s), 0.0 MB, at /examples/zensical/paper/; 1 file(s) whose names begin with a dot were left out")
        self.assertRegex(sha, r"\A[0-9a-f]{64}\Z")
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), ["examples", "index.php", "wp-config.php"])
        self.assertEqual(stat.S_IMODE((self.root / "examples").stat().st_mode), 0o755)

    def test_a_second_one_sits_beside_the_first_and_a_newer_one_replaces_its_own(self):
        self.place()
        self.place("zensical/bench", {"index.html": "bench"})
        self.place("zensical/paper", {"index.html": "newer", "new.html": "n"})
        paper = self.root / "examples" / "zensical" / "paper"
        self.assertEqual((paper / "index.html").read_text(), "newer")
        self.assertFalse((paper / "people").exists(), "what the older one had and the newer has not is gone from what is served")
        kept = [p for p in paper.iterdir() if p.name.startswith(".previous-")]
        self.assertEqual(len(kept), 1, "the one before is kept once, where nothing serves it")
        self.assertEqual((kept[0] / "people" / "index.html").read_text(), "people")
        self.assertEqual((self.root / "examples" / "zensical" / "bench" / "index.html").read_text(), "bench")
        self.assertEqual([one[:2] for one in command.placed(str(self.root), "guide", run=here)], [["zensical", "bench"], ["zensical", "paper"]])

    def test_what_a_site_of_files_would_be_refused_for_is_refused_here_and_nothing_is_made(self):
        for why, entries, links in (("PHP", {"index.html": "x", "shell.php": "<?php"}, ()),
                                    ("link", {"index.html": "x", "away": "/etc/passwd"}, ("away",)),
                                    ("outside", {"index.html": "x", "../../wp-config.php": "x"}, ()),
                                    ("no index.html", {"page.html": "x"}, ())):
            with self.subTest(why=why):
                with self.assertRaises(site_publish.Refused) as refused:
                    self.place(entries=entries, links=links)
                self.assertIn(why, str(refused.exception))
                self.assertFalse((self.root / "examples").exists(), "it is read before any folder is made")

    def test_a_site_of_files_is_refused_and_says_where_the_example_belongs(self):
        self.publish.wordpress = False
        with self.assertRaises(site_publish.Refused) as refused:
            self.place()
        self.assertEqual(str(refused.exception).split(".")[0], "This is a site of files")
        self.assertIn("that site's own build", str(refused.exception))
        self.assertFalse((self.root / "examples").exists())

    def test_a_link_where_a_folder_has_to_be_is_never_written_through(self):
        elsewhere = Path(self.held.name) / "elsewhere"
        elsewhere.mkdir()
        (elsewhere / "kept.txt").write_text("kept")
        for at in ("examples", "examples/zensical", "examples/zensical/paper"):
            with self.subTest(at=at):
                link = self.root / at
                link.parent.mkdir(parents=True, exist_ok=True)
                link.symlink_to(elsewhere, target_is_directory=True)
                with self.assertRaises(site_publish.Refused) as refused:
                    self.place()
                self.assertEqual(str(refused.exception), command.SAID["taken"])
                self.assertEqual(sorted(p.name for p in elsewhere.iterdir()), ["kept.txt"])
                link.unlink()
        (self.root / "examples" / "zensical").rmdir()
        (self.root / "examples" / "zensical").write_text("a file")
        with self.assertRaises(site_publish.Refused) as refused:
            self.place()
        self.assertEqual(str(refused.exception), command.SAID["taken"])

    def test_no_site_of_that_name_is_said_so(self):
        with self.assertRaises(site_publish.Refused) as refused:
            command.place("other.example.edu", "zensical/paper", zipped(self.held.name, SITE), self.publish, run=here)
        self.assertIn("There is no site other.example.edu", str(refused.exception))


class TakingOneAway(unittest.TestCase):
    def setUp(self):
        self.held = tempfile.TemporaryDirectory()
        self.addCleanup(self.held.cleanup)
        self.root = Path(self.held.name) / "public_html"
        self.root.mkdir()
        (self.root / "index.php").write_text("<?php")
        self.publish = Publish(self.root)
        for words in ("zensical/paper", "zensical/bench"):
            command.place("guide.example.edu", words, zipped(self.held.name, SITE), self.publish, run=here)

    def test_it_goes_and_its_neighbour_stays_and_empty_folders_above_go_too(self):
        self.assertEqual(command.remove("guide.example.edu", "zensical/paper", self.publish, run=here), "removed /examples/zensical/paper/")
        self.assertFalse((self.root / "examples" / "zensical" / "paper").exists())
        self.assertTrue((self.root / "examples" / "zensical" / "bench" / "index.html").exists())
        command.remove("guide.example.edu", "zensical/bench", self.publish, run=here)
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), ["index.php"], "nothing of it is left on the site")

    def test_one_that_is_not_there_or_is_a_link_is_not_removed(self):
        with self.assertRaises(site_publish.Refused) as refused:
            command.remove("guide.example.edu", "zensical/atlas", self.publish, run=here)
        self.assertEqual(str(refused.exception), command.SAID["none"])
        elsewhere = Path(self.held.name) / "elsewhere"
        elsewhere.mkdir()
        (elsewhere / "kept.txt").write_text("kept")
        (self.root / "examples" / "zensical" / "atlas").symlink_to(elsewhere, target_is_directory=True)
        with self.assertRaises(site_publish.Refused):
            command.remove("guide.example.edu", "zensical/atlas", self.publish, run=here)
        self.assertEqual((elsewhere / "kept.txt").read_text(), "kept")

    def test_the_listing_leaves_out_links_and_folders_with_no_front_page(self):
        zensical = self.root / "examples" / "zensical"
        (zensical / "empty").mkdir()
        (zensical / "linked").symlink_to(zensical / "paper", target_is_directory=True)
        self.assertEqual([one[:2] for one in command.placed(str(self.root), "guide", run=here)], [["zensical", "bench"], ["zensical", "paper"]])


class TheCommand(unittest.TestCase):
    def test_root_never_writes_in_the_site_and_every_script_follows_no_link(self):
        self.assertIn("user=account.pw_uid, group=account.pw_gid, extra_groups=[]", SOURCE)
        self.assertIn("os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW", command.DOWN)
        for script in (command.PREPARE, command.LISTING, command.REMOVE):
            self.assertTrue(script.startswith(command.DOWN))
        body = SOURCE.split("def load_publish", 1)[1]
        for never in ("open(", "os.mkdir", "os.makedirs", "shutil", "os.rename", "os.remove", "os.unlink", "write_text"):
            with self.subTest(never=never):
                self.assertNotIn(never, body.replace("os.open(str(publish.RUN_DIR", ""), "root's own code makes and removes nothing")

    def test_every_word_a_script_can_say_has_a_sentence(self):
        import re
        said = set(re.findall(r'say\("([a-z]+)"', command.DOWN + command.PREPARE + command.LISTING + command.REMOVE))
        self.assertEqual(said, set(command.SAID))

    def test_usage_is_refused_before_anything_is_looked_up(self):
        for wrong in ([], ["guide.example.edu", "zensical/paper"], ["guide.example.edu", "--remove"], ["guide.example.edu", "--from-file", "x.zip"],
                      ["guide.example.edu", "zensical/paper", "--remove", "--from-file", "x.zip"], ["guide.example.edu", "zensical/paper", "--from-file"],
                      ["a", "b", "c"], ["--all"]):
            with self.subTest(wrong=wrong):
                ran = subprocess.run([sys.executable, str(PLATFORM / "bin" / "site-examples")] + wrong, capture_output=True, text=True)
                self.assertEqual(ran.returncode, 2)

    def test_the_site_is_looked_up_before_a_lock_is_made_in_its_name(self):
        main = SOURCE.split("def main", 1)[1]
        self.assertLess(main.index("publish.details(domain)"), main.index("examples.lock"))

    def test_the_help_says_whose_archives_may_be_placed(self):
        self.assertIn("Place only what the hosting team built itself", command.__doc__)
        self.assertIn("Never an archive someone sends in", command.__doc__)

    def test_what_is_done_is_logged_with_the_digest_and_not_the_path(self):
        self.assertIn('line = {"site": domain, "said": said, "example": arguments[1], "by": os.environ.get("SUDO_USER") or "root"}', SOURCE)
        self.assertIn("publish.record(line)", SOURCE)
        self.assertNotIn('"path"', SOURCE)


if __name__ == "__main__":
    unittest.main()
