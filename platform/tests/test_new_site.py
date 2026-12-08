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


class TheContactForm(unittest.TestCase):
    """From the guide's writer: every lab's contact form was addressed to the hosting team."""

    END = "place_in_tree\n\nsystemctl"

    def test_a_form_as_the_plugin_made_it_goes_to_the_owner(self):
        grant = SCRIPT.index('site-access" "${domain}" --owner "${owner}"')
        change = SCRIPT.index('wp post meta patch update "${form_id}" _mail recipient "${owner}"')
        self.assertLess(grant, change)
        self.assertLess(change, SCRIPT.index(self.END))

    def test_a_form_somebody_has_addressed_is_left_alone(self):
        block = SCRIPT[SCRIPT.index("for form_id in ${form_ids}"):SCRIPT.index(self.END)]
        self.assertIn("== '[_site_admin_email]' ]]", block)
        self.assertLess(block.index("[_site_admin_email]"), block.index("patch update"))

    def test_a_site_with_no_owner_keeps_the_hosting_teams_address(self):
        owner_block = SCRIPT[SCRIPT.index('if [[ -n "${owner}" ]]; then\n  step='):SCRIPT.index(self.END)]
        self.assertIn("patch update", owner_block)
        self.assertEqual(SCRIPT.count("_mail recipient"), 2, "nowhere else changes who a form writes to")

    def test_the_summary_says_where_messages_go(self):
        self.assertIn("the form's messages go to ${owner}", SCRIPT)
        self.assertIn("contact_line=''", SCRIPT)
        self.assertIn("${owner:-nobody yet}${contact_line}", SCRIPT)


if __name__ == "__main__":
    unittest.main()
