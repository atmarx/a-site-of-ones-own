"""Tests for md2blocks.  Run from the repository root:

    python3 -m unittest discover -s platform/tests
"""

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("md2blocks", REPOSITORY / "platform" / "bin" / "md2blocks.py")
md2blocks = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(md2blocks)


def same(target):
    return target


class InlineTests(unittest.TestCase):
    def test_escapes_html(self):
        self.assertEqual(md2blocks.inline("R&D <fast>", same), "R&amp;D &lt;fast&gt;")

    def test_bold_italic_code(self):
        self.assertEqual(
            md2blocks.inline("**Pages** are *permanent*; add `/wp-admin`", same),
            "<strong>Pages</strong> are <em>permanent</em>; add <code>/wp-admin</code>",
        )

    def test_asterisk_in_prose_is_not_italic(self):
        self.assertEqual(md2blocks.inline("2 * 3 * 4", same), "2 * 3 * 4")

    def test_link_inside_bold(self):
        self.assertEqual(
            md2blocks.inline("**see [this](https://example.org)**", same),
            '<strong>see <a href="https://example.org">this</a></strong>',
        )

    def test_bracketed_placeholder_is_left_alone(self):
        self.assertEqual(md2blocks.inline("Write to [support email] today", same), "Write to [support email] today")

    def test_a_shortcode_in_code_is_shown_not_run(self):
        self.assertEqual(md2blocks.inline("`[tplist]`", same), "<code>&#91;tplist&#93;</code>")

    def test_inline_image_is_refused(self):
        with self.assertRaises(md2blocks.ConversionError):
            md2blocks.inline("text ![alt](a.jpg) text", same)


class BlockTests(unittest.TestCase):
    def convert(self, text):
        return md2blocks.convert(text, same)

    def test_title_is_lifted_out(self):
        title, markup, _ = self.convert("# Themes\n\nA paragraph.\n")
        self.assertEqual(title, "Themes")
        self.assertNotIn("Themes", markup)
        self.assertEqual(markup, "<!-- wp:paragraph -->\n<p>A paragraph.</p>\n<!-- /wp:paragraph -->\n")

    def test_second_level_heading_has_no_attributes(self):
        _, markup, _ = self.convert("# T\n\n## Why\n\n### Detail\n")
        self.assertIn('<!-- wp:heading -->\n<h2 class="wp-block-heading">Why</h2>', markup)
        self.assertIn('<!-- wp:heading {"level":3} -->\n<h3 class="wp-block-heading">Detail</h3>', markup)

    def test_each_line_is_its_own_paragraph(self):
        _, markup, _ = self.convert("# T\n\nOne.\nTwo.\n")
        self.assertEqual(markup.count("<!-- wp:paragraph -->"), 2)

    def test_lists(self):
        _, markup, _ = self.convert("# T\n\n- a\n- b\n\n1. one\n2. two\n")
        self.assertIn('<ul class="wp-block-list">', markup)
        self.assertIn('<!-- wp:list {"ordered":true} -->\n<ol class="wp-block-list">', markup)
        self.assertEqual(markup.count("<!-- wp:list-item -->"), 4)

    def test_task_list_drops_the_checkbox(self):
        _, markup, _ = self.convert("# T\n\n- [ ] Every link has been clicked.\n")
        self.assertIn("<li>Every link has been clicked.</li>", markup)

    def test_quote_wraps_paragraphs(self):
        _, markup, _ = self.convert('# T\n\n> "We build plastics."\n')
        self.assertIn('<blockquote class="wp-block-quote"><!-- wp:paragraph -->', markup)

    def test_table(self):
        _, markup, _ = self.convert("# T\n\n| A | B |\n|---|---|\n| 1 | 2 |\n")
        self.assertIn("<thead><tr><th>A</th><th>B</th></tr></thead>", markup)
        self.assertIn("<tbody><tr><td>1</td><td>2</td></tr></tbody>", markup)

    def test_ragged_table_is_refused(self):
        with self.assertRaises(md2blocks.ConversionError):
            self.convert("# T\n\n| A | B |\n|---|---|\n| 1 |\n")

    def test_image_becomes_a_slot(self):
        _, markup, slots = self.convert("# T\n\n![The lab at the bench](images/bench.jpg)\n")
        self.assertEqual(slots, [{"alt": "The lab at the bench", "source": "images/bench.jpg"}])
        self.assertIn("<!-- sooo:image 0 -->", markup)

    def test_image_without_alt_text_is_refused(self):
        with self.assertRaises(md2blocks.ConversionError):
            self.convert("# T\n\n![](images/bench.jpg)\n")

    def test_unsupported_constructs_stop_the_build(self):
        for text in ("# T\n\n```\ncode\n```\n", "# T\n\n- a\n  - nested\n", "# T\n\n<div>raw</div>\n", "No title here.\n"):
            with self.assertRaises(md2blocks.ConversionError):
                self.convert(text)

    def test_lead_is_set_large(self):
        _, markup, _ = self.convert("# T\n\n> [!LEAD]\n> Somewhere right now.\n")
        self.assertEqual(markup, '<!-- wp:paragraph {"fontSize":"x-large"} -->\n'
                                 '<p class="has-x-large-font-size">Somewhere right now.</p>\n<!-- /wp:paragraph -->\n')

    def test_tip_is_a_panel_with_its_label(self):
        _, markup, _ = self.convert("# T\n\n> [!TIP]\n> Save often.\n")
        self.assertIn('<!-- wp:group {"style":{"border":{"color":"var:preset|color|accent-3","width":"1px"}', markup)
        self.assertIn('class="wp-block-group has-border-color has-accent-5-background-color has-background"', markup)
        self.assertNotIn("border-left", markup)
        self.assertIn('<h3 class="wp-block-heading" style="font-size:1.25rem">Tip</h3>', markup)
        self.assertIn("<p>Save often.</p>", markup)
        self.assertNotIn("wp:quote", markup)

    def test_fold_is_a_closed_details_block(self):
        _, markup, _ = self.convert("# T\n\n> [!FOLD] Laying it out\n> **One line** each.\n> - A list too.\n")
        self.assertTrue(markup.startswith('<!-- wp:details -->\n<details class="wp-block-details">'
                                          "<summary>Laying it out</summary>"))
        self.assertIn("<p><strong>One line</strong> each.</p>", markup)
        self.assertIn("<li>A list too.</li>", markup)
        self.assertNotIn(" open", markup)
        self.assertNotIn("color", markup)

    def test_fold_needs_a_title_and_something_inside(self):
        for text in ("# T\n\n> [!FOLD]\n> Text.\n", "# T\n\n> [!FOLD] Title\n"):
            with self.assertRaises(md2blocks.ConversionError):
                self.convert(text)

    def test_roster_and_papers_are_the_plugins_blocks_saved_empty(self):
        _, markup, _ = self.convert("# T\n\n{{ roster }}\n\n{{ papers }}\n")
        self.assertEqual(markup, "<!-- wp:labmates/roster /-->\n\n<!-- wp:labmates/papers /-->\n")

    def test_news_is_the_latest_three_posts(self):
        _, markup, _ = self.convert("# T\n\n{{ news }}\n")
        self.assertEqual(markup, '<!-- wp:latest-posts {"postsToShow":3,"displayPostDate":true,"displayPostContent":true,'
                                 '"displayPostContentRadio":"excerpt","excerptLength":30} /-->\n')

    def test_a_plugin_block_takes_its_settings(self):
        _, markup, _ = self.convert('# T\n\n{{ roster {"layout": "feature", "photoShape": "portrait"} }}\n')
        self.assertEqual(markup, '<!-- wp:labmates/roster {"layout":"feature","photoShape":"portrait"} /-->\n')

    def test_an_unknown_or_malformed_double_brace_stops_the_build(self):
        for text in ("# T\n\n{{ theme }}\n", "# T\n\n{{ roster {layout} }}\n",
                     '# T\n\n{{ roster ["a"] }}\n', "# T\n\n{{ roster\n"):
            with self.assertRaises(md2blocks.ConversionError):
                self.convert(text)

    def test_panel_takes_its_own_title(self):
        _, markup, _ = self.convert("# T\n\n> [!WARNING] Before you publish\n> Read it aloud.\n")
        self.assertIn(">Before you publish</h3>", markup)
        self.assertIn("has-accent-1-background-color", markup)

    def test_a_panel_can_hold_a_list(self):
        _, markup, _ = self.convert("# T\n\n> [!NOTE] Done when\n> - It is true.\n> - It is published.\n> Then rest.\n")
        self.assertIn("<li>It is true.</li>", markup)
        self.assertIn("<li>It is published.</li>", markup)
        self.assertIn("<p>Then rest.</p>", markup)

    def test_cards_become_a_grid_of_linked_cards(self):
        _, markup, _ = self.convert(
            "# T\n\n> [!CARDS]\n> - **[Research](https://example.org/r)**  What you study.\n> - **People**  Who.\n")
        self.assertIn('<!-- wp:group {"layout":{"type":"grid","minimumColumnWidth":"16rem"}} -->', markup)
        self.assertIn('<div class="wp-block-group alignwide">', markup)
        self.assertEqual(markup.count('class="wp-block-group is-style-section-1"'), 2)
        self.assertIn("border-top-width:3px", markup)
        self.assertIn('style="font-size:1.25rem"><a href="https://example.org/r">Research</a></h3>', markup)
        self.assertIn('<p class="has-medium-font-size">What you study.</p>', markup)
        self.assertNotIn("Step 1", markup)

    def test_steps_are_numbered_and_can_start_later(self):
        _, markup, _ = self.convert("# T\n\n> [!STEPS 3] Write it\n> - **One**  a\n> - **Two**  b\n")
        self.assertIn(">Write it</h3>", markup)
        self.assertIn(">Step 3</p>", markup)
        self.assertIn(">Step 4</p>", markup)

    def test_topics_are_cards_whose_words_open(self):
        _, markup, _ = self.convert("# T\n\n> [!TOPICS]\n> - **Backups**  Every night.\n> - **Security**  Boring.\n")
        self.assertIn('"className":"is-topics"', markup)
        self.assertIn('<div class="wp-block-group is-topics">', markup)
        self.assertEqual(markup.count('class="wp-block-group is-style-section-1"'), 2)
        self.assertIn('<details class="wp-block-details" style="font-size:1.25rem"><summary>Backups</summary>', markup)
        self.assertIn('<p class="has-medium-font-size">Every night.</p>', markup)
        self.assertNotIn("<h3", markup)

    def test_a_topic_takes_no_link_and_needs_words(self):
        with self.assertRaises(md2blocks.ConversionError):
            self.convert("# T\n\n> [!TOPICS]\n> - **[Backups](https://example.org/b)**  Every night.\n")
        with self.assertRaises(md2blocks.ConversionError):
            self.convert("# T\n\n> [!TOPICS]\n> - **Backups**\n")

    def test_only_steps_take_a_number(self):
        with self.assertRaises(md2blocks.ConversionError):
            self.convert("# T\n\n> [!CARDS 3]\n> - **One**  a\n")

    def test_a_card_must_start_with_a_bold_title(self):
        with self.assertRaises(md2blocks.ConversionError):
            self.convert("# T\n\n> [!CARDS]\n> - plain text\n")

    def test_an_unmarked_quote_is_still_a_quote(self):
        _, markup, _ = self.convert("# T\n\n> Just a quote.\n")
        self.assertIn("wp:quote", markup)

    def test_separator_and_button(self):
        _, markup, _ = self.convert("# T\n\n---\n\n[Start here →](https://example.org/s)\n")
        self.assertIn('<hr class="wp-block-separator has-alpha-channel-opacity"/>', markup)
        self.assertIn('<a class="wp-block-button__link wp-element-button" href="https://example.org/s">Start here</a>', markup)

    def test_a_link_without_the_arrow_is_a_paragraph(self):
        _, markup, _ = self.convert("# T\n\n[Start here](https://example.org/s)\n")
        self.assertNotIn("wp:button", markup)

    def test_error_names_the_line(self):
        with self.assertRaises(md2blocks.ConversionError) as caught:
            self.convert("# T\n\nfine\n\n<div>raw</div>\n")
        self.assertIn("line 5", str(caught.exception))


class TreeTests(unittest.TestCase):
    def build(self, files):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        source = Path(self.directory.name) / "source"
        output = Path(self.directory.name) / "output"
        for name, text in files.items():
            (source / name).parent.mkdir(parents=True, exist_ok=True)
            (source / name).write_text(text, encoding="utf-8")
        manifest = md2blocks.build(source, output)
        return manifest, output

    def test_links_between_pages_become_site_addresses(self):
        _, output = self.build({
            "index.md": "# Home\n\nSee [themes](how/themes.md) and [the top](how/themes.md#why).\n",
            "how/themes.md": "# Themes\n\nBack [home](../index.md), or [contact](../contact.md).\n",
            "contact.md": "# Contact\n\nHello.\n",
        })
        self.assertIn('href="/how/themes/"', (output / "index.html").read_text())
        self.assertIn('href="/how/themes/#why"', (output / "index.html").read_text())
        themes = (output / "how" / "themes.html").read_text()
        self.assertIn('href="/"', themes)
        self.assertIn('href="/contact/"', themes)

    def test_broken_link_stops_the_build(self):
        with self.assertRaises(md2blocks.ConversionError) as caught:
            self.build({"index.md": "# Home\n\n[gone](missing.md)\n"})
        self.assertIn("index.md", str(caught.exception))

    def test_folder_without_an_index_gets_a_listing_page(self):
        manifest, output = self.build({
            "index.md": "# Home\n\n[b](how/b.md) then [a](how/a.md)\n",
            "how/a.md": "# Alpha\n\nA.\n",
            "how/b.md": "# Beta\n\nB.\n",
        })
        by_path = {page["path"]: page for page in manifest}
        self.assertTrue(by_path["how"]["generated"])
        self.assertEqual(by_path["how/a"]["parent"], "how")
        listing = (output / "how.html").read_text()
        self.assertLess(listing.index("Beta"), listing.index("Alpha"), "children follow the front page's order")

    def test_parents_come_before_children(self):
        manifest, _ = self.build({
            "index.md": "# Home\n\n[a](how/a.md)\n",
            "how/a.md": "# Alpha\n\nA.\n",
        })
        seen = set()
        for page in manifest:
            if page["parent"] is not None:
                self.assertIn(page["parent"], seen)
            seen.add(page["path"])

    def test_manifest_is_written(self):
        _, output = self.build({"index.md": "# Home\n\nHello.\n"})
        pages = json.loads((output / "manifest.json").read_text())["pages"]
        self.assertEqual(len(pages), 1)
        self.assertTrue(pages[0]["front_page"])
        self.assertNotIn("_markup", pages[0])


class GuideTests(unittest.TestCase):
    """The guide in this repository must always build."""

    def test_the_guide_builds(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest = md2blocks.build(REPOSITORY / "guide", directory)
            written = {page["markup"] for page in manifest}
            self.assertGreaterEqual(len(manifest), 19)
            for name in written:
                self.assertTrue((Path(directory) / name).stat().st_size > 0, name)




class OrderTests(unittest.TestCase):
    def build(self, files):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        source = Path(directory.name) / "source"
        for name, text in files.items():
            (source / name).parent.mkdir(parents=True, exist_ok=True)
            (source / name).write_text(text, encoding="utf-8")
        return md2blocks.build(source, Path(directory.name) / "output")

    def test_front_page_comes_first(self):
        manifest = self.build({"index.md": "# Home\n\nHi.\n", "about.md": "# About\n\nA.\n"})
        self.assertEqual([page["path"] for page in manifest], ["", "about"])

    def test_order_file_beats_front_page_links(self):
        manifest = self.build({
            "index.md": "# Home\n\n[a](a.md) [b](b.md)\n",
            "a.md": "# A\n\nA.\n",
            "b.md": "# B\n\nB.\n",
            "order.txt": "# menu order\nb.md\na.md\n",
        })
        self.assertEqual([page["path"] for page in manifest], ["", "b", "a"])

    def test_a_section_comes_before_its_own_pages_when_nothing_links_to_them(self):
        # Ranked by name alone, "lab/index.md" falls after "lab/about.md".
        manifest = self.build({
            "index.md": "# Home\n\nHi.\n",
            "lab/about.md": "# About\n\nA.\n",
            "lab/index.md": "# Lab\n\nL.\n",
            "lab/people.md": "# People\n\nP.\n",
        })
        self.assertEqual([page["path"] for page in manifest], ["", "lab", "lab/about", "lab/people"])
        self.assertEqual([page["order"] for page in manifest], [0, 1, 2, 3])

    def test_a_section_comes_before_a_page_of_its_own_the_front_page_links_first(self):
        manifest = self.build({
            "index.md": "# Home\n\n[people](lab/people.md)\n",
            "lab/index.md": "# Lab\n\nL.\n",
            "lab/people.md": "# People\n\nP.\n",
            "zebra.md": "# Zebra\n\nZ.\n",
        })
        self.assertEqual([page["path"] for page in manifest], ["", "lab", "lab/people", "zebra"])

    def test_no_page_of_the_guide_comes_before_the_page_it_sits_under(self):
        with tempfile.TemporaryDirectory() as directory:
            seen = set()
            for page in md2blocks.build(REPOSITORY / "guide", directory):
                self.assertTrue(page["parent"] is None or page["parent"] in seen, page["path"])
                seen.add(page["path"])

    def test_order_file_naming_a_missing_page_stops_the_build(self):
        with self.assertRaises(md2blocks.ConversionError):
            self.build({"index.md": "# Home\n\nHi.\n", "order.txt": "gone.md\n"})

    def test_the_starter_pages_build(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest = md2blocks.build(REPOSITORY / "platform" / "starter", directory)
            self.assertTrue(manifest[0]["front_page"])
            self.assertEqual(manifest[1]["path"], "research")


if __name__ == "__main__":
    unittest.main()
