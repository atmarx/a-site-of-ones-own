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
