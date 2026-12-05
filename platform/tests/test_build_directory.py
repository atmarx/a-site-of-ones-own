import importlib.machinery
import importlib.util
import json
import os
import tempfile
import unittest
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[2]
_path = str(REPOSITORY / "platform" / "bin" / "build-directory")
_loader = importlib.machinery.SourceFileLoader("build_directory", _path)
_spec = importlib.util.spec_from_loader("build_directory", _loader)
tool = importlib.util.module_from_spec(_spec)
_loader.exec_module(tool)

LISTING = """alpha.chem.example.edu
    ID: 1
    Username: chem_alpha
    HTML directory: /home/chem_alpha/public_html
    Features: unix dir
guide.example.edu
    ID: 2
    Username: guide
    HTML directory: /home/guide/public_html
"""


def site(user, name, listed=True, description="", domain=None):
    domain = domain or "%s.example.edu" % user.replace("_", "-")
    return {"domain": domain, "user": user, "web_root": "/home/%s/public_html" % user,
            "name": name, "description": description, "address": "https://%s/" % domain, "listed": listed}


def settings(**changes):
    result = dict(tool.DEFAULT_SETTINGS)
    result.update(changes)
    return result


class ParseTests(unittest.TestCase):
    def test_reads_account_and_web_root(self):
        self.assertEqual(tool.parse_domains(LISTING), [
            {"domain": "alpha.chem.example.edu", "user": "chem_alpha", "web_root": "/home/chem_alpha/public_html", "title": ""},
            {"domain": "guide.example.edu", "user": "guide", "web_root": "/home/guide/public_html", "title": ""},
        ])


class ArrangeTests(unittest.TestCase):
    def test_unit_comes_from_the_account_name(self):
        self.assertEqual(tool.unit_of("chem_alpha"), "chem")
        self.assertEqual(tool.unit_of("env_sci_lab"), "env")
        self.assertIsNone(tool.unit_of("guide"))

    def test_unlaunched_sites_are_left_out(self):
        sites = [site("chem_a", "A Lab"), site("chem_b", "B Lab", listed=False)]
        units, _ = tool.arrange(sites, settings(), False)
        self.assertEqual([s["name"] for s in units[0]["sites"]], ["A Lab"])
        units, _ = tool.arrange(sites, settings(), True)
        self.assertEqual(len(units[0]["sites"]), 2)

    def test_units_are_named_and_sorted(self):
        sites = [site("cs_z", "Zed"), site("chem_b", "beta"), site("chem_a", "Alpha")]
        units, _ = tool.arrange(sites, settings(units={"chem": "Chemistry"}), False)
        self.assertEqual([unit["name"] for unit in units], ["Chemistry", "CS"])
        self.assertEqual([s["name"] for s in units[0]["sites"]], ["Alpha", "beta"])

    def test_a_site_with_no_unit_is_reported_not_listed(self):
        units, unassigned = tool.arrange([site("guide", "The Guide")], settings(), False)
        self.assertEqual(units, [])
        self.assertEqual(unassigned[0]["user"], "guide")

    def test_excluded_sites_never_appear(self):
        hidden = site("chem_a", "A Lab")
        units, _ = tool.arrange([hidden], settings(exclude=[hidden["domain"]]), True)
        self.assertEqual(units, [])


class RenderTests(unittest.TestCase):
    def test_every_unit_gets_a_section_and_a_page(self):
        units, _ = tool.arrange([site("chem_a", "A Lab", description="We make things.")],
                                settings(units={"chem": "Chemistry"}), False)
        pages = tool.render(units, settings(units={"chem": "Chemistry"}))
        self.assertEqual(set(pages), {"index.html", "chem/index.html"})
        self.assertIn('<h2 id="chem"><a href="chem/">Chemistry</a></h2>', pages["index.html"])
        self.assertIn("<span>We make things.</span>", pages["index.html"])
        self.assertIn("1 site in 1 unit.", pages["index.html"])

    def test_what_a_site_calls_itself_cannot_inject_markup(self):
        units, _ = tool.arrange([site("chem_a", '<script>x</script>', description='"><img src=x>')], settings(), False)
        index = tool.render(units, settings())["index.html"]
        self.assertNotIn("<script>x", index)
        self.assertNotIn("<img", index)
        self.assertIn("&lt;script&gt;", index)

    def test_an_empty_directory_says_so(self):
        self.assertIn("No sites have opened their doors yet.", tool.render([], settings())["index.html"])

    def test_unlaunched_site_is_marked(self):
        units, _ = tool.arrange([site("chem_a", "A Lab", listed=False)], settings(), True)
        self.assertIn("In preparation.", tool.render(units, settings())["index.html"])


class WriteTests(unittest.TestCase):
    def test_a_unit_that_empties_loses_its_page_and_nothing_else_is_touched(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            (output / "keep.txt").write_text("mine")
            tool.write({"index.html": "a", "chem/index.html": "b"}, output)
            self.assertTrue((output / "chem" / "index.html").exists())
            tool.write({"index.html": "c"}, output)
            self.assertFalse((output / "chem").exists())
            self.assertEqual((output / "index.html").read_text(), "c")
            self.assertEqual((output / "keep.txt").read_text(), "mine")


class SettingsTests(unittest.TestCase):
    def test_example_file_is_valid(self):
        loaded = tool.load_settings(REPOSITORY / "platform" / "directory.example.json")
        self.assertIn("chem", loaded["units"])

    def test_a_misspelt_setting_is_refused(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json") as handle:
            json.dump({"titel": "x"}, handle)
            handle.flush()
            with self.assertRaises(ValueError):
                tool.load_settings(handle.name)


class BarTests(unittest.TestCase):
    def test_no_bar_file_means_no_bar(self):
        self.assertIsNone(tool.load_bar("/nonexistent/bar.json"))
        self.assertNotIn("rwh-bar", tool.render([], settings())["index.html"])

    def test_bar_is_drawn_and_escaped(self):
        bar = {"label": "Sites <b>", "url": "https://sites.example.edu/", "notice": "Fictional & constructed.",
               "links": [{"text": "Guide", "url": "https://guide.example.edu/"}, {"text": "broken"}]}
        index = tool.render([], settings(_bar=bar))["index.html"]
        self.assertIn('<strong><a href="https://sites.example.edu/">Sites &lt;b&gt;</a></strong>', index)
        self.assertIn("Fictional &amp; constructed.", index)
        self.assertIn('<a href="https://guide.example.edu/">Guide</a>', index)
        self.assertNotIn("broken", index)
        self.assertLess(index.index("rwh-bar\""), index.index("<main>"))

    def test_example_bar_file_is_valid(self):
        self.assertEqual(tool.load_bar(REPOSITORY / "platform" / "bar.example.json")["label"], "Research Group Sites")


class HeldTests(unittest.TestCase):
    def test_a_site_on_hold_is_left_out_even_on_a_staging_host(self):
        kept, dropped = site("chem_a", "A Lab"), site("chem_b", "B Lab")
        units, _ = tool.arrange([kept, dropped], settings(), True, held={dropped["domain"]})
        self.assertEqual([entry["domain"] for unit in units for entry in unit["sites"]], [kept["domain"]])

    def test_a_missing_list_means_nothing_is_held(self):
        self.assertEqual(tool.load_held("/nonexistent/held.json"), set())


class StaticSiteTests(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.site = {"domain": "docs.unit.example.test", "user": "unit_docs", "web_root": self.root, "title": "The Example Docs"}

    def front(self, text):
        with open(os.path.join(self.root, "index.html"), "w", encoding="utf-8") as handle:
            handle.write(text)

    def test_a_static_site_is_named_by_the_title_the_hosting_team_gave_it(self):
        self.front("<h1>Our documentation</h1>")
        answer = tool.probe_static(self.site)
        self.assertEqual(answer["name"], "The Example Docs")
        self.assertEqual(answer["address"], "https://docs.unit.example.test/")
        self.assertTrue(answer["listed"])

    def test_it_is_not_listed_while_it_still_shows_the_placeholder(self):
        self.front("<!doctype html>\n%s\n<p>being set up</p>" % tool.PLACEHOLDER)
        self.assertFalse(tool.probe_static(self.site)["listed"])

    def test_an_empty_folder_is_not_a_site_yet(self):
        self.assertIsNone(tool.probe_static(self.site))

    def test_the_directory_does_not_list_itself(self):
        self.front("<h1>All sites</h1>")
        self.assertIsNone(tool.probe_static(self.site, own_output=self.root))

    def test_the_title_is_read_from_the_listing(self):
        listing = "docs.unit.example.test\n    Description: The Example Docs\n    Username: unit_docs\n    HTML directory: /home/unit_docs/public_html\n"
        self.assertEqual(tool.parse_domains(listing)[0]["title"], "The Example Docs")


if __name__ == "__main__":
    unittest.main()
