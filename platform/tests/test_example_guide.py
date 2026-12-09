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
        self.assertIn("It does not touch a page's words, the logo or any setting.", (HERE / "README.md").read_text())

    def test_the_folder_holds_no_address_of_anyones(self):
        for name in sorted(HERE.glob("*.html")) + [HERE / "apply.php"]:
            text = name.read_text()
            for found in re.findall(r"https?://[^\s\"'<)]+", text):
                self.assertRegex(found.rstrip("."), r"^https://(help\.example\.edu/|address$)", "%s names %s" % (name.name, found))
            # A link in a template is one of the guide's own pages, never somewhere else.
            for found in re.findall(r'"url":"([^"]*)"', text):
                self.assertRegex(found, r"^/([a-z-]+/)*$", "%s links to %s" % (name.name, found))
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
        for name in ("header.html", "page.html"):
            self.assertIn('"className":"is-style-section-4","textColor":"base"', (HERE / name).read_text(), name)
        # The trail is links, and the site's links are the band's own colour: on the band they are set white.
        self.assertIn('"elements":{"link":{"color":{"text":"var:preset|color|base"}}}', (HERE / "page.html").read_text())

    def test_the_menu_is_short_labels_and_its_folds_fill_themselves(self):
        header = (HERE / "header.html").read_text()
        labels = re.findall(r'"label":"([^"]+)"', header)
        self.assertEqual(labels, ["Start here", "The editor", "Site pages", "How it works", "From files", "Launch checklist"])
        self.assertIn('"textTransform":"uppercase"', header)
        for section in ("site-pages", "how-it-works"):
            self.assertIn('<!-- wp:page-list {"parentPageID":{{id:%s}},"isNested":true} /-->' % section, header)

    def test_the_footers_lists_are_menus_and_a_missing_section_takes_the_whole_menu(self):
        footer = (HERE / "footer.html").read_text()
        for section, label in (("site-pages", "Site pages"), ("how-it-works", "How it works")):
            lines = [line for line in footer.splitlines() if "{{id:%s}}" % section in line]
            self.assertEqual(len(lines), 1, section)
            # One line, opened and closed, so the line can go as a whole: a menu left
            # empty would fill itself with every page on the site.
            self.assertTrue(lines[0].startswith('<!-- wp:navigation {"overlayMenu":"never","ariaLabel":"%s",' % label), section)
            self.assertIn('"orientation":"vertical"', lines[0])
            self.assertIn('<!-- wp:page-list {"parentPageID":{{id:%s}}} /-->' % section, lines[0])
            self.assertTrue(lines[0].endswith("<!-- /wp:navigation -->"), section)
        self.assertIn("'/^<!-- wp:navigation(?:-submenu)? [^\\n]*\\{\\{id:", SCRIPT)

    def test_the_colour_is_the_institutions_to_give_and_a_gentle_blue_when_none_is(self):
        # xram, 2026-12-09: "the Violet is a little loud.  Let's let the org choose it.  We pick a
        # gentle blue for the default, but the school styles it."
        self.assertIn("$colour = '#3d6a96';", SCRIPT)
        self.assertIn("preg_match( '/^colou?r=(.*)$/i', $given, $found )", SCRIPT)
        # Refused before anything is written: a malformed colour, and one white words cannot be read on.
        first_write = SCRIPT.index("kses_remove_filters()")
        for refusal in ("Not a colour: ", "would be hard to read", "has no Accent 3"):
            self.assertLess(SCRIPT.index(refusal), first_write, refusal)
        self.assertIn("if ( $against_white < 4.5 ) {", SCRIPT)
        # One swatch carries it: nothing in the folder names a colour of its own.
        self.assertIn("$settings['color']['palette']['theme'] = $palette;", SCRIPT)
        front = (HERE / "front-page.html").read_text()
        self.assertEqual(front.count("linear-gradient(180deg,{{colour}} 0%,{{colour-deep}} 100%)"), 2)
        for name in ("header.html", "page.html", "front-page.html", "footer.html"):
            words = (HERE / name).read_text()
            self.assertIsNone(re.search(r"#[0-9a-fA-F]{6}\b|rgb\(", words), name)
            self.assertNotIn("accent-1", words, name)

    def test_the_default_blue_holds_white_words(self):
        r, g, b = (int("3d6a96"[i:i + 2], 16) / 255 for i in (0, 2, 4))
        lin = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
        self.assertGreaterEqual(1.05 / (0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b) + 0.05), 4.5)

    def test_the_header_has_a_place_for_the_sites_logo_and_the_folder_holds_none(self):
        header = (HERE / "header.html").read_text()
        self.assertEqual(header.count('<!-- wp:site-logo {"width":76,"shouldSyncIcon":false} /-->'), 1)
        self.assertLess(header.index("wp:site-logo"), header.index("wp:site-title"))
        # The logo is a setting of the site's: the script neither sets nor clears it, and no picture ships here.
        for word in ("site_logo", "custom_logo", "set_theme_mod"):
            self.assertNotIn(word, SCRIPT, word)
        self.assertEqual([p.name for p in HERE.iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".svg", ".webp", ".gif")], [])

    def test_a_section_the_site_does_not_have_leaves_no_fold_and_no_list(self):
        looked_up = SCRIPT[SCRIPT.index("$number = function ( $path ) {"):SCRIPT.index("// The site's account is nobody signed in")]
        self.assertIn("'publish' === $page->post_status", looked_up)
        self.assertEqual(looked_up.count("return '' === $id ? '' :"), 2)
        self.assertLess(SCRIPT.index("$number = function ( $path ) {"), SCRIPT.index("kses_remove_filters()"))


if __name__ == "__main__":
    unittest.main()
