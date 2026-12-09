"""The drawing of the directory of sites (design/directory/index.html): what it promises about itself."""

import re
import unittest
from pathlib import Path

DRAWING = Path(__file__).resolve().parents[2] / "design" / "directory"


class TheDirectoryDrawing(unittest.TestCase):
    def setUp(self):
        self.page = (DRAWING / "index.html").read_text(encoding="utf-8")
        self.style = re.search(r"<style>(.*?)</style>", self.page, re.S).group(1)

    def test_it_has_no_script_and_asks_no_other_server(self):
        self.assertNotIn("<script", self.page.lower())
        self.assertEqual(re.findall(r"https?://", self.page), [])
        self.assertNotIn("@import", self.style)
        self.assertNotIn("url(", self.style)

    def test_it_carries_no_institutions_logo_or_colour(self):
        # A brand is a setting on a host.  The folder holds the drawing and nothing of anybody's.
        self.assertEqual(sorted(p.name for p in DRAWING.iterdir()), ["README.md", "index.html"])
        # The comment that marks the logo's place names the tag; no tag is drawn.
        self.assertNotIn("<img", re.sub(r"<!--.*?-->", "", self.page, flags=re.S))
        self.assertIn("--colour: #3d6a96;", self.style)

    def test_a_card_has_no_stripe_of_colour_down_its_side(self):
        self.assertNotRegex(self.style, r"border-left\s*:")

    def test_every_card_is_one_link_with_a_name_a_line_and_a_pi(self):
        cards = re.findall(r'<li><a class="site" href="[^"]*">(.*?)</a></li>', self.page)
        self.assertEqual(len(cards), 8)
        for card in cards:
            self.assertRegex(card, r'^<span class="name">[^<]+</span><span class="line">[^<]+</span><span class="pi">PI: [^<@]+</span>$')

    def test_the_switch_is_three_radio_buttons_and_system_is_the_one_checked(self):
        buttons = re.findall(r'<input type="radio" name="look" id="look-(\w+)"( checked)?>', self.page)
        self.assertEqual(buttons, [("system", " checked"), ("light", ""), ("dark", "")])
        for choice in ("light", "dark"):
            self.assertIn(":root:has(#look-%s:checked)" % choice, self.style)
        # A browser that cannot read the choice is not shown the switch.
        self.assertIn("@supports selector(:has(*)) { .look { display: inline-flex; } }", self.style)

    def test_colleges_hold_departments_and_departments_hold_sites(self):
        self.assertEqual(len(re.findall(r'<section class="college" id="[a-z-]+">\n<h2>', self.page)), 3)
        self.assertEqual(len(re.findall(r'<div class="dept">\n<h3>[^<]+</h3>\n<ul class="sites">', self.page)), 6)
        self.assertEqual(self.page.count("<section"), self.page.count("</section>"))


if __name__ == "__main__":
    unittest.main()
