"""The plain footer a site gets when its theme goes on: design/themes/footer.html."""

import re
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[2] / "design" / "themes"
FOOTER = (HERE / "footer.html").read_text()


class ThePlainFooter(unittest.TestCase):
    def test_it_holds_the_sites_name_tagline_and_pages_and_nothing_else(self):
        blocks = re.findall(r"<!-- wp:([a-z-]+)", FOOTER)
        self.assertEqual(sorted(set(blocks)), ["group", "navigation", "page-list", "site-tagline", "site-title"])
        self.assertEqual(blocks.count("site-title"), 1)
        self.assertEqual(blocks.count("page-list"), 1)

    def test_no_link_leaves_the_site_and_no_words_are_written_in(self):
        # Every theme's own footer links out: WordPress.org, the theme's maker, social networks.
        self.assertNotIn("http", FOOTER)
        self.assertNotIn("<a ", FOOTER)
        self.assertNotIn("<p", FOOTER)

    def test_it_names_nothing_of_any_one_theme(self):
        # No palette slug, font slug or spacing preset: each theme draws it in its own.
        for word in ("var:preset", "--wp--preset", "backgroundColor", "textColor", "fontFamily", '"fontSize":"', "is-style-"):
            self.assertNotIn(word, FOOTER, word)

    def test_the_menu_is_given_its_pages_so_it_cannot_fall_back_to_a_themes_own(self):
        line = [one for one in FOOTER.splitlines() if "wp:navigation" in one]
        self.assertEqual(len(line), 1)
        self.assertIn('"overlayMenu":"never"', line[0])
        self.assertIn('"ariaLabel":"Footer"', line[0])
        self.assertIn("<!-- wp:page-list /-->", line[0])
        self.assertTrue(line[0].endswith("<!-- /wp:navigation -->"))

    def test_what_it_opens_it_closes(self):
        self.assertEqual(FOOTER.count("<!-- wp:group"), FOOTER.count("<!-- /wp:group -->"))
        self.assertEqual(FOOTER.count("<div"), FOOTER.count("</div>"))
        self.assertEqual(FOOTER.count("<div"), FOOTER.count("<!-- wp:group"))

    def test_the_name_is_one_size_under_every_theme(self):
        self.assertIn('<!-- wp:site-title {"level":0,"style":{"typography":{"fontSize":"1.125rem"', FOOTER)


if __name__ == "__main__":
    unittest.main()
