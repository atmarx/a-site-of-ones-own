"""The guide's design can be applied by command: what the script names is there to be read, and the folder points at nobody."""

import pathlib
import re
import unittest

HERE = pathlib.Path(__file__).resolve().parents[2] / "examples" / "twentytwentyfive-guide"
SCRIPT = (HERE / "apply.php").read_text()


class ApplyingTheGuidesDesign(unittest.TestCase):
    def test_every_template_it_names_is_in_the_folder_and_no_other_is(self):
        named = sorted(set(re.findall(r"'([a-z-]+\.html)'", SCRIPT)))
        self.assertEqual(named, ["footer.html", "front-page.html", "header.html", "page.html"])
        self.assertEqual(named, sorted(path.name for path in HERE.glob("*.html")))

    def test_it_reads_everything_before_it_writes_anything(self):
        first_write = min(SCRIPT.index(word) for word in ("wp_update_post(", "wp_insert_post(", "wp_set_object_terms("))
        self.assertLess(SCRIPT.rindex("$read("), first_write)
        self.assertLess(SCRIPT.index("Not a link for the footer"), first_write)

    def test_it_stops_on_a_site_running_another_theme(self):
        check = SCRIPT.index("$name !== $theme->get_stylesheet()")
        self.assertLess(check, SCRIPT.index("kses_remove_filters()"))
        self.assertIn("Nothing was changed.", SCRIPT[check:check + 300])

    def test_it_changes_no_setting_and_no_pages_words(self):
        self.assertNotIn("update_option(", SCRIPT)
        self.assertNotIn("'post_type' => 'page'", SCRIPT)
        self.assertIn("does not touch a page's words, the menu, the logo or any setting", (HERE / "README.md").read_text())

    def test_the_folder_holds_no_address_of_anyones(self):
        for name in sorted(HERE.glob("*.html")) + [HERE / "apply.php"]:
            text = name.read_text()
            for found in re.findall(r"https?://[^\s\"'<)]+", text):
                self.assertRegex(found.rstrip("."), r"^https://(help\.example\.edu/|address$)", "%s names %s" % (name.name, found))
            self.assertNotIn("xram", text, name.name)
            self.assertNotIn("github", text.lower(), name.name)

    def test_every_template_closes_what_it_opens_and_each_page_has_one_main(self):
        for path in sorted(HERE.glob("*.html")):
            text = path.read_text()
            opened = re.findall(r"<!-- wp:([a-z-]+) (?:\{.*?\} )?-->", text)
            closed = re.findall(r"<!-- /wp:([a-z-]+) -->", text)
            self.assertEqual(sorted(opened), sorted(closed), path.name)
        for name in ("page.html", "front-page.html"):
            text = (HERE / name).read_text()
            self.assertEqual(text.count("<main "), 1, name)
            # The page's title is its first heading and is inside the main part, for someone who jumps there.
            self.assertLess(text.index("<main "), text.index("wp:post-title"), name)
            self.assertLess(text.index("wp:post-title"), text.index("</main>"), name)

    def test_the_bands_words_are_set_white_not_left_to_the_section_style(self):
        for name in ("header.html", "page.html", "front-page.html"):
            self.assertIn('"className":"is-style-section-4","textColor":"base"', (HERE / name).read_text(), name)


if __name__ == "__main__":
    unittest.main()
