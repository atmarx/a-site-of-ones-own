"""A host can say which release it runs: platform/VERSION, carried by every install, and held to the release notes."""

import re
import unittest
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[2]
VERSION = (REPOSITORY / "platform" / "VERSION").read_text(encoding="utf-8")
FIRST = re.search(r"^## (.+)$", (REPOSITORY / "CHANGELOG.md").read_text(encoding="utf-8"), re.M).group(1)


class TheVersionAHostCarries(unittest.TestCase):
    """A host is installed from an archive of platform/, not from a checkout, so it cannot ask git what it is."""

    def test_it_is_one_line_and_nothing_else(self):
        self.assertRegex(VERSION, r"\A[0-9]+\.[0-9]+\.[0-9]+\+?\n\Z")

    def test_it_is_what_the_release_notes_say_is_on_main(self):
        """A release's own commit says the number; anything after it says the number and a plus.

        The heading of the first section of the release notes is changed in the
        same commit as a tag is made, and again by the first change after it.
        This fails until the file is changed with it, so neither can be forgotten.
        """
        after = re.match(r"After ([0-9]+\.[0-9]+\.[0-9]+) — on main, not yet tagged\Z", FIRST)
        tagged = re.match(r"([0-9]+\.[0-9]+\.[0-9]+) — \d{1,2} [A-Z][a-z]+ \d{4}\Z", FIRST)
        self.assertTrue(after or tagged, "the first heading of the release notes is neither a release nor what follows one: %s" % FIRST)
        self.assertEqual(VERSION.strip(), after.group(1) + "+" if after else tagged.group(1))

    def test_the_launch_check_says_it_and_says_nothing_for_a_file_that_is_not_one(self):
        import importlib.machinery
        import importlib.util
        import tempfile
        loader = importlib.machinery.SourceFileLoader("launch_check_for_version", str(REPOSITORY / "platform" / "bin" / "launch-check"))
        tool = importlib.util.module_from_spec(importlib.util.spec_from_loader("launch_check_for_version", loader))
        loader.exec_module(tool)
        self.assertEqual(tool.release(), VERSION.strip())
        with tempfile.TemporaryDirectory() as folder:
            for text, wanted in (("0.3.0\n", "0.3.0"), ("0.3.0+\n", "0.3.0+"), ("latest\n", ""), ("0.3.0; rm -r /\n", ""), ("", "")):
                Path(folder, "VERSION").write_text(text, encoding="utf-8")
                self.assertEqual(tool.release(Path(folder, "VERSION")), wanted, text)
            self.assertEqual(tool.release(Path(folder, "none")), "")

    def test_it_goes_wherever_the_tools_go(self):
        """The documented install is an archive of platform/ with tests left out; the file is at its top."""
        self.assertTrue((REPOSITORY / "platform" / "VERSION").is_file())
        self.assertIn("tar", (REPOSITORY / "playbook" / "first-sites.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
