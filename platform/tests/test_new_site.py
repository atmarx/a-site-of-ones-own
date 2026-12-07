"""The site builder (platform/bin/new-site), where its text can be held to something."""

import re
import subprocess
import unittest
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[1] / "bin" / "new-site").read_text(encoding="utf-8")


class ATitleWithAColon(unittest.TestCase):
    """The control panel refuses a colon in its note about a site; a lab's title often has one."""

    def test_the_panel_is_never_handed_the_title_itself(self):
        self.assertNotIn('--desc "${title}"', SCRIPT)
        self.assertIn('--desc "${panel_note}"', SCRIPT)

    def test_the_panels_note_is_the_title_without_its_colons(self):
        line = re.search(r"^panel_note=(.+)$", SCRIPT, re.M).group(0)
        shown = subprocess.run(
            ["bash", "-c", 'title="$1"; %s; printf "%%s" "${panel_note}"' % line, "bash", "The Example Lab: Catalysis: Two"],
            capture_output=True, text=True, check=True).stdout
        self.assertEqual(shown, "The Example Lab - Catalysis - Two")
        self.assertNotIn(":", shown)

    def test_the_note_is_made_before_the_panel_is_asked(self):
        self.assertLess(SCRIPT.index("panel_note="), SCRIPT.index("virtualmin create-domain"))

    def test_visitors_still_see_the_title_as_it_was_typed(self):
        self.assertIn('--title="${title}"', SCRIPT)


if __name__ == "__main__":
    unittest.main()
