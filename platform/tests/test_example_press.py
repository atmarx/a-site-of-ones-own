"""The Twenty Twenty-Five example can be applied by command: what the script names is there to be read."""

import pathlib
import re
import unittest

HERE = pathlib.Path(__file__).resolve().parents[2] / "examples" / "twentytwentyfive-press"
SCRIPT = (HERE / "apply.php").read_text()


class ApplyingTheExample(unittest.TestCase):
    def test_every_template_it_names_is_in_the_folder(self):
        named = re.findall(r"'([a-z-]+\.html)'", SCRIPT)
        self.assertEqual(sorted(set(named)), ["archive.html", "author.html", "footer.html", "header.html", "home-category.html", "home.html", "single.html"])
        for name in named:
            self.assertTrue((HERE / name).read_text().strip(), name)

    def test_it_reads_everything_before_it_writes_anything(self):
        first_write = min(SCRIPT.index(word) for word in ("wp_update_post(", "wp_insert_post(", "update_option(", "wp_set_object_terms("))
        last_read = SCRIPT.rindex("$read(")
        self.assertLess(last_read, first_write)

    def test_it_stops_on_a_site_running_another_theme(self):
        check = SCRIPT.index("$name !== $theme->get_stylesheet()")
        self.assertLess(check, SCRIPT.index("kses_remove_filters()"))
        self.assertIn("Nothing was changed.", SCRIPT[check:check + 300])

    def test_closing_comments_is_not_an_edit_made_on_the_site(self):
        # The importer keeps an entry someone edited on the site; a design must not look like that edit.
        closing = SCRIPT[SCRIPT.index("'comment_status' => 'closed'") - 200:]
        self.assertIn("$GLOBALS['wpdb']->update(", closing[:400])

    def test_the_footer_points_at_the_source_and_the_person_and_closes_what_it_opens(self):
        footer = (HERE / "footer.html").read_text()
        self.assertIn('href="https://github.com/atmarx/a-site-of-ones-own"', footer)
        self.assertIn('href="https://xram.net"', footer)
        # The public copy of the source moves only at a release, so the link must not promise the newest work.
        self.assertNotRegex(footer, r"(?i)latest|newest|current")
        opened = re.findall(r"<!-- wp:([a-z-]+) (?:\{.*?\} )?-->", footer)
        closed = re.findall(r"<!-- /wp:([a-z-]+) -->", footer)
        self.assertEqual(sorted(opened), sorted(closed))
        self.assertIn("All three paragraphs are this log's own.", (HERE / "README.md").read_text())

    def test_the_page_about_it_says_what_it_leaves_alone(self):
        page = (HERE / "README.md").read_text()
        self.assertIn("wp eval-file apply.php", page)
        self.assertIn("does not file entries under topics, set a logo or touch the menu", page)


if __name__ == "__main__":
    unittest.main()
