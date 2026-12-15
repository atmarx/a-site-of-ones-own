"""A picture a page names is carried by md2blocks and set in its place by import-pages."""

import contextlib
import importlib.machinery
import importlib.util
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLATFORM / "bin"))
import md2blocks  # noqa: E402


def load(name):
    loader = importlib.machinery.SourceFileLoader(name.replace("-", "_") + "_for_pictures", str(PLATFORM / "bin" / name))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


pages = load("import-pages")
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 40
ALT = "Drawing of a bench, standing in for a photograph of yours"


class Site:
    """Answers the questions the importers ask a site, and remembers what it was told."""

    def __init__(self, known=""):
        self.asked, self.known = [], known

    def run(self, *arguments, check=True):
        self.asked.append(arguments)
        if arguments[0] == "eval" and "get_posts" in arguments[1]:
            return "{}"
        if arguments[:2] == ("post", "list"):
            return self.known
        if arguments[:2] == ("media", "import"):
            return "41\n"
        if arguments[0] == "eval" and "wp_get_attachment_image_src" in arguments[1]:
            return "https://lab.example.edu/wp-content/uploads/2026/12/bench-1024x768.png"
        return ""


class Carried(unittest.TestCase):
    def build(self, folder, text, files=(), links=()):
        source, out = Path(folder) / "source", Path(folder) / "out"
        (source / "pictures").mkdir(parents=True)
        (source / "index.md").write_text(text)
        for name in files:
            (source / "pictures" / name).write_bytes(PNG)
        for name in links:
            os.symlink("/etc/hostname", source / "pictures" / name)
        return md2blocks.build(source, out), out

    def test_a_picture_a_page_names_goes_with_the_build(self):
        with tempfile.TemporaryDirectory() as folder:
            manifest, out = self.build(folder, "# Home\n\n![%s](pictures/bench.png)\n\nWords.\n" % ALT, files=["bench.png", "unused.png"])
            self.assertEqual(sorted(p.name for p in (out / "pictures").iterdir()), ["bench.png"])
            self.assertEqual(manifest[0]["images"], [{"alt": ALT, "source": "pictures/bench.png"}])

    def test_a_link_a_missing_file_and_a_name_from_elsewhere_are_not_carried(self):
        with tempfile.TemporaryDirectory() as folder:
            text = "# Home\n\n![%s](pictures/linked.png)\n\n![%s](pictures/absent.png)\n\n![%s](../elsewhere/a.png)\n\n![%s](https://example.org/a.png)\n" % ((ALT,) * 4)
            _, out = self.build(folder, text, links=["linked.png"])
            self.assertFalse((out / "pictures").exists())


class Placed(unittest.TestCase):
    def place(self, folder, slots, files=None, site=None, markup=None):
        build = Path(folder)
        (build / "pictures").mkdir(exist_ok=True)
        for name, data in (files or {}).items():
            (build / "pictures" / name).write_bytes(data)
        site = site or Site()
        markup = markup or "".join("<!-- sooo:image %d -->\n" % n for n in range(len(slots))) + "<!-- wp:paragraph --><p>Words.</p><!-- /wp:paragraph -->\n"
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            out = pages.with_pictures(site, build, {"images": slots}, markup, "/equipment", False, {})
        return out, site, said.getvalue()

    def test_it_is_added_to_the_sites_media_once_and_set_where_the_page_named_it(self):
        with tempfile.TemporaryDirectory() as folder:
            out, site, said = self.place(folder, [{"alt": ALT, "source": "pictures/bench.png"}], {"bench.png": PNG})
        self.assertIn("<!-- wp:image", out)
        self.assertIn('src="https://lab.example.edu/wp-content/uploads/2026/12/bench-1024x768.png"', out)
        self.assertIn('alt="%s"' % ALT, out)
        self.assertIn("wp-image-41", out)
        self.assertNotIn("sooo:image", out)
        imports = [asked for asked in site.asked if asked[:2] == ("media", "import")]
        self.assertEqual(len(imports), 1)
        self.assertIn("--alt=%s" % ALT, imports[0])
        self.assertIn("added    picture bench.png", said)

    def test_one_the_site_already_holds_is_not_added_again(self):
        with tempfile.TemporaryDirectory() as folder:
            out, site, _ = self.place(folder, [{"alt": ALT, "source": "pictures/bench.png"}], {"bench.png": PNG}, site=Site(known="41"))
        self.assertFalse([asked for asked in site.asked if asked[:2] == ("media", "import")])
        self.assertIn("wp-image-41", out)

    def test_one_the_build_does_not_carry_is_left_out_and_said_and_the_rest_keep_their_places(self):
        with tempfile.TemporaryDirectory() as folder:
            slots = [{"alt": ALT, "source": "pictures/absent.png"}, {"alt": ALT, "source": "pictures/bench.png"}, {"alt": ALT, "source": "../x.png"}]
            markup = "A<!-- sooo:image 0 -->\nB<!-- sooo:image 1 -->\nC<!-- sooo:image 2 -->\nD"
            out, _, said = self.place(folder, slots, {"bench.png": PNG}, markup=markup)
        self.assertNotIn("sooo:image", out)
        self.assertEqual(out.count("<!-- wp:image"), 1)
        self.assertLess(out.index("B"), out.index("<!-- wp:image"))
        self.assertLess(out.index("<!-- wp:image"), out.index("C"))
        self.assertIn("/equipment names a picture the build does not carry (pictures/absent.png); left out", said)
        self.assertIn("(../x.png); left out", said)

    def test_a_file_that_is_not_what_its_name_says_stops_the_load_with_a_sentence(self):
        for name, data, words in (("bench.png", b"GIF89a" + b"\x00" * 40, "not the kind of file its name says"),
                                  ("bench.png", PNG + b"\x00" * (1024 * 1024), "larger than a megabyte"),
                                  ("bench.png", PNG + b"eXIf", "camera's record")):
            with self.subTest(words=words), tempfile.TemporaryDirectory() as folder:
                with self.assertRaises(pages.ImportFailure) as raised:
                    self.place(folder, [{"alt": ALT, "source": "pictures/" + name}], {name: data})
                self.assertIn(words, str(raised.exception))
                self.assertIn("/equipment", str(raised.exception))
                self.assertNotIn("entries/", str(raised.exception))

    def test_a_picture_with_no_words_for_someone_who_cannot_see_it_stops_the_load(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(pages.ImportFailure) as raised:
                self.place(folder, [{"alt": "bench", "source": "pictures/bench.png"}], {"bench.png": PNG})
        self.assertIn("words that say what it shows", str(raised.exception))


if __name__ == "__main__":
    unittest.main()
