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

    def test_a_misspelled_setting_is_refused(self):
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

    def test_the_terms_are_in_the_bar_only_when_the_host_has_them_on(self):
        bar = {"label": "Sites"}
        pair = {"terms": "https://sites.example.edu/terms/", "privacy": "https://sites.example.edu/privacy/"}
        on = tool.render([], settings(_bar=bar, _terms=pair))["index.html"]
        self.assertIn('<a href="https://sites.example.edu/terms/">Terms</a>', on)
        self.assertIn('<a href="https://sites.example.edu/privacy/">Privacy</a>', on)
        self.assertLess(on.index("Terms</a>"), on.index("<main>"))
        off = tool.render([], settings(_bar=bar))["index.html"]
        self.assertNotIn("Terms</a>", off)
        self.assertNotIn("Privacy</a>", off)

    def test_the_accessibility_statement_is_in_the_bar_when_the_bar_names_it(self):
        bar = {"label": "Sites", "accessibility": "https://sites.example.edu/accessibility/"}
        with_it = tool.render([], settings(_bar=bar))["index.html"]
        self.assertIn('<a href="https://sites.example.edu/accessibility/">Accessibility</a>', with_it)
        self.assertNotIn("Terms</a>", with_it)
        for bad in ("http://sites.example.edu/a/", "javascript:alert(1)", 7, None):
            page = tool.render([], settings(_bar={"label": "Sites", "accessibility": bad}))["index.html"]
            self.assertNotIn("Accessibility</a>", page)

    def test_half_a_notice_or_an_address_without_https_shows_nothing(self):
        for body in ({"terms": "https://a.example.edu/t/"}, {"terms": "https://a/", "privacy": "http://a/p/"},
                     {"terms": "javascript:alert(1)", "privacy": "https://a/p/"}, [], "x"):
            with tempfile.NamedTemporaryFile("w", suffix=".json") as handle:
                json.dump(body, handle)
                handle.flush()
                self.assertIsNone(tool.load_terms(handle.name))
        self.assertIsNone(tool.load_terms("/nonexistent/terms.json"))

    def test_example_terms_file_gives_the_pair(self):
        self.assertEqual(sorted(tool.load_terms(REPOSITORY / "platform" / "terms.example.json")), ["privacy", "terms"])

    def test_example_bar_file_is_valid(self):
        self.assertEqual(tool.load_bar(REPOSITORY / "platform" / "bar.example.json")["label"], "Research Group Sites")


class HeldTests(unittest.TestCase):
    def test_a_site_on_hold_is_left_out_even_on_a_staging_host(self):
        kept, dropped = site("chem_a", "A Lab"), site("chem_b", "B Lab")
        units, _ = tool.arrange([kept, dropped], settings(), True, held={dropped["domain"]})
        self.assertEqual([entry["domain"] for unit in units for entry in unit["sites"]], [kept["domain"]])

    def test_a_missing_list_means_nothing_is_held(self):
        self.assertEqual(tool.load_held("/nonexistent/held.json"), set())

    def test_a_campus_only_site_is_left_out_like_any_other_in_the_list(self):
        """The directory is public.  A site kept to the campus network is in the same list, and being in it is what counts."""
        kept, dropped = site("chem_a", "A Lab"), site("chem_b", "B Lab")
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as handle:
            json.dump({"sites": {dropped["domain"]: {"reason": "the survey", "closed": False, "campus": True}}}, handle)
        self.addCleanup(os.unlink, handle.name)
        held = tool.load_held(handle.name)
        self.assertEqual(held, {dropped["domain"]})
        units, _ = tool.arrange([kept, dropped], settings(), False, held=held)
        self.assertEqual([entry["domain"] for unit in units for entry in unit["sites"]], [kept["domain"]])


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


def tree(nodes, sites=None):
    """A tree as the host keeps it: {code: (name, parent)} and {address: code}."""
    return {"nodes": {code: {"name": name, "parent": parent} for code, (name, parent) in nodes.items()},
            "sites": dict(sites or {}), "staff": {}}


CAMPUS = {"uni": ("The University", ""), "eng": ("College of Engineering", "uni"), "arts": ("College of Arts", "uni"),
          "chem": ("Chemistry", "eng"), "phys": ("Physics", "eng"), "hist": ("History", "arts"),
          "nmr": ("NMR Facility", "chem")}


class DepartmentsUnderColleges(unittest.TestCase):
    def build(self, sites, nodes=CAMPUS, placed=None, **changes):
        units, unassigned = tool.arrange(sites, settings(**changes), False, tree=tree(nodes, placed))
        return units, unassigned, tool.render(units, settings(**changes))

    def test_a_department_is_a_heading_inside_its_colleges(self):
        units, _, pages = self.build([site("chem_a", "A Lab"), site("phys_b", "B Lab"), site("hist_c", "C Lab")])
        index = pages["index.html"]
        self.assertEqual([unit["code"] for unit in units], ["hist", "chem", "phys"])
        order = [index.index(mark) for mark in (
            '<h2 id="arts"><a href="arts/">College of Arts</a></h2>', '<h3 id="hist"><a href="hist/">History</a></h3>',
            '<h2 id="eng"><a href="eng/">College of Engineering</a></h2>', '<h3 id="chem"><a href="chem/">Chemistry</a></h3>',
            '<h3 id="phys"><a href="phys/">Physics</a></h3>')]
        self.assertEqual(order, sorted(order))
        self.assertEqual(index.count('id="eng"'), 1, "a college is printed once, over both its departments")
        self.assertIn("3 sites in 3 units.", index)

    def test_the_institutions_own_node_is_not_a_heading_over_everything(self):
        _, _, pages = self.build([site("chem_a", "A Lab"), site("hist_c", "C Lab")])
        self.assertNotIn("The University", pages["index.html"])
        self.assertNotIn("uni/index.html", pages)

    def test_it_is_not_printed_even_while_one_college_has_the_only_sites(self):
        """Or the page would change shape the day a second college launches a site."""
        _, _, pages = self.build([site("chem_a", "A Lab")])
        self.assertNotIn("The University", pages["index.html"])
        self.assertIn('<h2 id="eng">', pages["index.html"])
        self.assertIn('<h3 id="chem">', pages["index.html"])

    def test_it_is_printed_when_a_site_sits_on_it(self):
        mine = site("press", "The Press")
        _, _, pages = self.build([mine, site("chem_a", "A Lab")], placed={mine["domain"]: "uni"})
        index = pages["index.html"]
        self.assertIn('<h2 id="uni"><a href="uni/">The University</a></h2>', index)
        self.assertIn('<h3 id="eng">', index)
        self.assertIn('<h4 id="chem">', index)
        self.assertLess(index.index("The Press"), index.index('<h3 id="eng">'))

    def test_it_is_printed_when_the_tree_has_another_beside_it(self):
        nodes = dict(CAMPUS, hospital=("The Hospital", ""))
        _, _, pages = self.build([site("chem_a", "A Lab")], nodes=nodes)
        self.assertIn('<h2 id="uni">', pages["index.html"])

    def test_every_heading_has_a_page_and_a_colleges_page_has_its_departments(self):
        _, _, pages = self.build([site("chem_a", "A Lab"), site("phys_b", "B Lab"), site("hist_c", "C Lab")])
        self.assertEqual(set(pages), {"index.html", "eng/index.html", "arts/index.html", "chem/index.html", "phys/index.html", "hist/index.html"})
        college = pages["eng/index.html"]
        self.assertIn("<h1>College of Engineering</h1>", college)
        self.assertIn('<h2 id="chem"><a href="../chem/">Chemistry</a></h2>', college)
        self.assertIn('<h2 id="phys"><a href="../phys/">Physics</a></h2>', college)
        self.assertIn("A Lab", college)
        self.assertNotIn("C Lab", college)
        department = pages["chem/index.html"]
        self.assertIn('<p class="lede"><a href="../">Research Group Sites</a> / <a href="../eng/">College of Engineering</a></p>', department)
        self.assertNotIn("<h2", department)
        self.assertNotIn("B Lab", department)

    def test_a_site_placed_on_a_college_is_listed_before_its_departments(self):
        center = site("center", "A Center")
        units, _, pages = self.build([center, site("chem_a", "A Lab")], placed={center["domain"]: "eng"})
        index = pages["index.html"]
        self.assertEqual([unit["code"] for unit in units], ["eng", "chem"])
        self.assertLess(index.index('<h2 id="eng">'), index.index("A Center"))
        self.assertLess(index.index("A Center"), index.index('<h3 id="chem">'))

    def test_where_the_tree_put_a_site_wins_over_its_account_name(self):
        moved = site("chem_a", "A Lab")
        units, _, _ = self.build([moved], placed={moved["domain"]: "hist"})
        self.assertEqual([unit["code"] for unit in units], ["hist"])

    def test_a_site_placed_at_the_top_is_reported_not_listed(self):
        ours = site("chem_a", "A Lab")
        units, unassigned, _ = self.build([ours], placed={ours["domain"]: "top"})
        self.assertEqual((units, [one["domain"] for one in unassigned]), ([], [ours["domain"]]))

    def test_a_facility_under_a_department_is_a_third_level(self):
        _, _, pages = self.build([site("nmr_x", "The Magnet"), site("chem_a", "A Lab")])
        index = pages["index.html"]
        self.assertIn('<h4 id="nmr"><a href="nmr/">NMR Facility</a></h4>', index)
        self.assertLess(index.index("A Lab"), index.index('<h4 id="nmr">'))
        self.assertIn('<a href="../eng/">College of Engineering</a> / <a href="../chem/">Chemistry</a></p>', pages["nmr/index.html"])

    def test_no_heading_goes_past_the_sixth_level(self):
        nodes = {"n%d" % depth: ("Level %d" % depth, "n%d" % (depth - 1) if depth else "") for depth in range(9)}
        nodes["other"] = ("Beside the first", "")
        deep = site("deep", "Deep")
        _, _, pages = self.build([deep], nodes=nodes, placed={deep["domain"]: "n8"})
        self.assertIn('<h6 id="n8">', pages["index.html"])
        self.assertNotIn("<h7", pages["index.html"])

    def test_a_unit_the_tree_does_not_know_is_one_level_named_by_the_settings(self):
        """An account whose prefix is no node: the old rule, beside the tree's."""
        _, _, pages = self.build([site("bio_z", "Z Lab"), site("chem_a", "A Lab")], units={"bio": "Biology"})
        index = pages["index.html"]
        self.assertIn('<h2 id="bio"><a href="bio/">Biology</a></h2>', index)
        self.assertIn('<h2 id="uni">', index, "with a unit beside it, the institution is no longer every site's heading")

    def test_what_the_tree_calls_a_unit_cannot_inject_markup(self):
        nodes = {"eng": ('<script>x</script>', ""), "chem": ('"><img src=x>', "eng"), "arts": ("Arts", "")}
        _, _, pages = self.build([site("chem_a", "A Lab")], nodes=nodes)
        for text in pages.values():
            self.assertNotIn("<script>x", text)
            self.assertNotIn("<img", text)

    def test_only_where_a_site_sits_is_read_from_the_tree(self):
        kept = tree(CAMPUS)
        kept["staff"] = {"eng": ["someone@example.edu"]}
        kept["nodes"]["eng"]["welcome"] = {"text": "Words for the desk only", "by": "someone@example.edu", "on": "2026-01-01"}
        units, _ = tool.arrange([site("chem_a", "A Lab")], settings(), False, tree=kept)
        text = "".join(tool.render(units, settings()).values())
        self.assertNotIn("someone@example.edu", text)
        self.assertNotIn("Words for the desk only", text)

    def test_a_host_with_no_tree_is_grouped_as_it_always_was(self):
        units, _ = tool.arrange([site("chem_a", "A Lab"), site("phys_b", "B Lab")], settings(units={"chem": "Chemistry"}), False)
        index = tool.render(units, settings())["index.html"]
        self.assertIn('<h2 id="chem"><a href="chem/">Chemistry</a></h2>', index)
        self.assertIn('<h2 id="phys"><a href="phys/">PHYS</a></h2>', index)
        self.assertNotIn("<h3", index)

    def test_the_tree_is_read_by_the_command_and_what_it_left_out_is_said(self):
        source = (Path(__file__).resolve().parents[1] / "bin" / "build-directory").read_text(encoding="utf-8")
        self.assertIn("tree, left_out = site_tree.load()", source)
        self.assertIn("load_held(), tree, elsewhere)", source)


if __name__ == "__main__":
    unittest.main()
