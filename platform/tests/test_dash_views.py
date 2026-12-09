"""Page views on the dash: one line of bars on a site, and a page about one site (design/dash/dash.js)."""

import re
import unittest
from pathlib import Path

DRAWN = Path(__file__).resolve().parents[2] / "design" / "dash"


class PageViewsOnTheDash(unittest.TestCase):
    def setUp(self):
        self.script = (DRAWN / "dash.js").read_text(encoding="utf-8")
        self.views = self.script[self.script.index("/* ---- who is reading"):self.script.index("const view = ( site ) => site.held")]

    def test_a_site_the_host_does_not_count_has_no_line(self):
        self.assertRegex(self.views, r"function seen\( site \) \{\s+if \( ! site\.views \) \{\s+return '';")

    def test_the_pencil_stays_only_while_no_site_is_counted(self):
        self.assertIn("D.sites.some( ( x ) => x.views ) ? '' : pencil( 'Page views'", self.script)

    def test_the_bars_are_drawn_without_a_style_written_into_the_page(self):
        self.assertNotIn("style=", self.views)
        self.assertIn('<svg class="bars"', self.views)

    def test_a_day_before_counting_began_has_no_bar_and_a_day_nobody_read_has_a_stub(self):
        self.assertIn("if ( ! counted( n ) ) {\n\t\t\t\treturn '';", self.views)
        self.assertIn("n ? '' : ' class=\"none\"'", self.views)

    def test_the_page_about_a_site_is_only_for_a_site_on_the_readers_list(self):
        self.assertIn("const site = sites.concat( mine ).find( ( s ) => s.domain === domain );", self.views)
        self.assertIn("That site is not on your list.", self.views)

    def test_everything_from_the_host_is_escaped_before_it_is_drawn(self):
        # A page's address and a referrer are whatever a visitor's browser sent.
        self.assertIn("<span class=\"tally-name\">' + esc( r.name ) + '</span>", self.views)
        self.assertIn("esc( there( site.domain ) )", self.views)

    def test_the_page_says_what_a_count_is_worth(self):
        self.assertIn("Nothing is decided by them.", self.views)
        self.assertIn("People signed in to the site are not counted", self.views)

    def test_the_mock_gives_no_figures_to_a_site_that_is_not_counted(self):
        data = (DRAWN / "data.js").read_text(encoding="utf-8")
        self.assertIn("if ( ! site.public || false === site.wordpress || site.held ) {", data)
        self.assertEqual(len(re.findall(r"site\.views = ", data)), 1)


if __name__ == "__main__":
    unittest.main()
