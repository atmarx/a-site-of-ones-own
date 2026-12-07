"""The tree of units (platform/bin/site_tree.py) and the command that keeps it (platform/bin/site-tree)."""

import importlib.machinery
import importlib.util
import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLATFORM / "bin"))
import site_tree  # noqa: E402

_loader = importlib.machinery.SourceFileLoader("site_tree_command", str(PLATFORM / "bin" / "site-tree"))
_spec = importlib.util.spec_from_loader("site_tree_command", _loader)
command = importlib.util.module_from_spec(_spec)
_loader.exec_module(command)


def campus():
    """A university, two colleges, three departments; one lab placed by hand."""
    tree = site_tree.empty()
    site_tree.set_node(tree, "eng", "College of Engineering")
    site_tree.set_node(tree, "cas", "College of Arts and Sciences")
    site_tree.set_node(tree, "ece", "Electrical and Computer Engineering", "eng")
    site_tree.set_node(tree, "mse", "Materials", "eng")
    site_tree.set_node(tree, "chem", "Chemistry", "cas")
    return tree


SITES = [
    {"domain": "volt.ece.example.test", "account": "ece_volt"},
    {"domain": "alloy.mse.example.test", "account": "mse_alloy"},
    {"domain": "bond.chem.example.test", "account": "chem_bond"},
    {"domain": "library.example.test", "account": "library"},
    {"domain": "hist.example.test", "account": "hist_past"},
]


def domains(view):
    return sorted(site["domain"] for site in view["sites"])


class WhereASiteSits(unittest.TestCase):
    def test_a_site_nobody_placed_sits_in_the_unit_its_account_name_starts_with(self):
        self.assertEqual(site_tree.node_of(campus(), "volt.ece.example.test", "ece_volt"), "ece")
        self.assertEqual(site_tree.node_of(site_tree.empty(), "volt.ece.example.test", "ece_volt"), "ece",
                         "with no tree file at all, the directory's rule still holds")

    def test_an_account_with_no_unit_in_its_name_sits_at_the_top(self):
        self.assertEqual(site_tree.node_of(campus(), "library.example.test", "library"), site_tree.TOP)

    def test_placing_a_site_wins_over_its_account_name(self):
        tree = campus()
        site_tree.place(tree, "bond.chem.example.test", "mse")
        self.assertEqual(site_tree.node_of(tree, "bond.chem.example.test", "chem_bond"), "mse")

    def test_a_site_placed_under_a_node_that_is_gone_falls_back_to_its_account_name(self):
        tree = campus()
        tree["sites"]["bond.chem.example.test"] = "nowhere"
        self.assertEqual(site_tree.node_of(tree, "bond.chem.example.test", "chem_bond"), "chem")

    def test_the_path_runs_from_the_top_down(self):
        self.assertEqual(site_tree.path_to(campus(), "ece"), ["top", "eng", "ece"])
        self.assertEqual(site_tree.path_to(campus(), "hist"), ["top", "hist"], "a unit nobody made a node for hangs from the top")
        self.assertEqual(site_tree.path_to(campus(), "top"), ["top"])

    def test_an_account_named_top_underscore_something_is_not_put_on_the_top_by_its_name(self):
        self.assertEqual(site_tree.node_of(campus(), "x.example.test", "top_secret"), site_tree.TOP)
        self.assertNotIn("top_secret", campus()["nodes"])


class WhatAPersonIsShown(unittest.TestCase):
    def setUp(self):
        self.tree = campus()
        site_tree.add_staff(self.tree, "Pat@Example.test", "eng")
        site_tree.add_staff(self.tree, "web@example.test", "top")

    def test_someone_named_on_a_college_sees_every_site_under_it_and_nothing_else(self):
        view = site_tree.view(self.tree, SITES, "pat@example.test")
        self.assertEqual(domains(view), ["alloy.mse.example.test", "volt.ece.example.test"])
        self.assertEqual([root["code"] for root in view["roots"]], ["eng"])
        codes = {node["code"] for node in view["nodes"]}
        self.assertEqual(codes, {"eng", "ece", "mse"})
        self.assertNotIn("Chemistry", json.dumps(view), "a unit outside their part is not so much as named")
        self.assertNotIn("Arts and Sciences", json.dumps(view))

    def test_their_tree_starts_at_their_node(self):
        view = site_tree.view(self.tree, SITES, "pat@example.test")
        by_code = {node["code"]: node for node in view["nodes"]}
        self.assertEqual(by_code["eng"]["parent"], "", "the node that names them is the root of what they are given")
        self.assertEqual(by_code["ece"]["parent"], "eng")

    def test_above_their_node_they_get_names_only(self):
        site_tree.add_staff(self.tree, "lee@example.test", "ece")
        view = site_tree.view(self.tree, SITES, "lee@example.test")
        self.assertEqual(view["roots"], [{"code": "ece", "name": "Electrical and Computer Engineering",
                                          "above": ["College of Engineering"]}])
        self.assertEqual(domains(view), ["volt.ece.example.test"])
        self.assertEqual({node["code"] for node in view["nodes"]}, {"ece"})

    def test_someone_on_the_top_sees_every_site(self):
        view = site_tree.view(self.tree, SITES, "web@example.test")
        self.assertEqual(len(view["sites"]), len(SITES))
        self.assertEqual([root["code"] for root in view["roots"]], ["top"])

    def test_someone_named_nowhere_sees_nothing(self):
        view = site_tree.view(self.tree, SITES, "mallory@example.test")
        self.assertEqual(view, {"roots": [], "nodes": [], "sites": []})

    def test_two_nodes_that_are_not_one_above_the_other_are_two_trees(self):
        site_tree.add_staff(self.tree, "sam@example.test", "ece")
        site_tree.add_staff(self.tree, "sam@example.test", "chem")
        view = site_tree.view(self.tree, SITES, "sam@example.test")
        self.assertEqual(sorted(root["code"] for root in view["roots"]), ["chem", "ece"])
        self.assertEqual(domains(view), ["bond.chem.example.test", "volt.ece.example.test"])

    def test_named_on_a_node_and_on_one_above_it_is_one_tree_from_the_higher(self):
        site_tree.add_staff(self.tree, "pat@example.test", "ece")
        view = site_tree.view(self.tree, SITES, "pat@example.test")
        self.assertEqual([root["code"] for root in view["roots"]], ["eng"])

    def test_the_address_is_matched_whatever_its_capitals(self):
        self.assertEqual(domains(site_tree.view(self.tree, SITES, " PAT@example.TEST ")),
                         ["alloy.mse.example.test", "volt.ece.example.test"])

    def test_with_nobody_named_anywhere_everyone_is_shown_the_whole_tree(self):
        view = site_tree.view(campus(), SITES, "anyone@example.test")
        self.assertEqual(len(view["sites"]), len(SITES))
        self.assertFalse(site_tree.cut_in_force(campus()))
        self.assertTrue(site_tree.cut_in_force(self.tree))

    def test_a_node_made_on_purpose_is_shown_even_with_no_sites_yet(self):
        site_tree.set_node(self.tree, "bme", "Biomedical Engineering", "eng")
        self.assertIn("bme", {node["code"] for node in site_tree.view(self.tree, SITES, "pat@example.test")["nodes"]})

    def test_a_site_placed_by_hand_moves_between_peoples_views(self):
        site_tree.place(self.tree, "bond.chem.example.test", "mse")
        self.assertIn("bond.chem.example.test", domains(site_tree.view(self.tree, SITES, "pat@example.test")))


class WhoMayAskAboutWhat(unittest.TestCase):
    def test_reach_is_none_until_someone_is_named(self):
        self.assertIsNone(site_tree.reach(campus(), SITES))

    def test_reach_lists_the_sites_under_each_persons_nodes(self):
        tree = campus()
        site_tree.add_staff(tree, "pat@example.test", "eng")
        site_tree.add_staff(tree, "web@example.test", "top")
        site_tree.add_staff(tree, "idle@example.test", "chem")
        reach = site_tree.reach(tree, SITES[:2])
        self.assertEqual(reach["pat@example.test"], {"volt.ece.example.test", "alloy.mse.example.test"})
        self.assertEqual(reach["web@example.test"], {"volt.ece.example.test", "alloy.mse.example.test"})
        self.assertEqual(reach["idle@example.test"], set(), "named, with no site under them: may ask about none")

    def test_oversees(self):
        tree = campus()
        site_tree.add_staff(tree, "pat@example.test", "eng")
        self.assertTrue(site_tree.oversees(tree, "pat@example.test", "volt.ece.example.test", "ece_volt"))
        self.assertFalse(site_tree.oversees(tree, "pat@example.test", "bond.chem.example.test", "chem_bond"))


class Changes(unittest.TestCase):
    def test_a_node_cannot_be_put_under_itself_or_under_something_beneath_it(self):
        tree = campus()
        for code, under in (("eng", "eng"), ("eng", "ece")):
            with self.assertRaises(ValueError):
                site_tree.set_node(tree, code, under=under)
        self.assertEqual(tree["nodes"]["eng"]["parent"], "")

    def test_top_cannot_be_made_renamed_moved_or_removed(self):
        tree = campus()
        with self.assertRaises(ValueError):
            site_tree.set_node(tree, "top", "Mine")
        with self.assertRaises(ValueError):
            site_tree.remove_node(tree, "top")

    def test_a_code_is_plain(self):
        for code in ("Eng Dept", "../etc", "", "a" * 41, "-x", "eng;rm"):
            with self.assertRaises(ValueError):
                site_tree.set_node(site_tree.empty(), code, "A name")

    def test_a_new_node_needs_a_name_and_a_parent_that_exists(self):
        with self.assertRaises(ValueError):
            site_tree.set_node(site_tree.empty(), "eng")
        with self.assertRaises(ValueError):
            site_tree.set_node(site_tree.empty(), "ece", "ECE", "eng")

    def test_a_node_can_be_moved_and_moved_back_to_the_top(self):
        tree = campus()
        site_tree.set_node(tree, "chem", under="eng")
        self.assertEqual(site_tree.path_to(tree, "chem"), ["top", "eng", "chem"])
        site_tree.set_node(tree, "chem", under="top")
        self.assertEqual(site_tree.path_to(tree, "chem"), ["top", "chem"])

    def test_a_node_with_anything_under_it_is_not_removed(self):
        tree = campus()
        with self.assertRaises(ValueError):
            site_tree.remove_node(tree, "eng")
        site_tree.place(tree, "library.example.test", "chem")
        with self.assertRaises(ValueError):
            site_tree.remove_node(tree, "chem")

    def test_removing_a_node_takes_its_staff_off_it(self):
        tree = campus()
        site_tree.add_staff(tree, "pat@example.test", "mse")
        self.assertIn("1 staff", site_tree.remove_node(tree, "mse"))
        self.assertNotIn("mse", tree["staff"])
        self.assertFalse(site_tree.cut_in_force(tree))

    def test_staff_go_only_on_a_node_that_exists_and_only_as_an_address(self):
        tree = campus()
        with self.assertRaises(ValueError):
            site_tree.add_staff(tree, "pat@example.test", "nowhere")
        with self.assertRaises(ValueError):
            site_tree.add_staff(tree, "pat", "eng")
        site_tree.add_staff(tree, "Pat@Example.test", "eng")
        self.assertEqual(tree["staff"]["eng"], ["pat@example.test"])
        with self.assertRaises(ValueError):
            site_tree.add_staff(tree, "pat@example.test", "eng")

    def test_taking_someone_off_one_node_or_off_all(self):
        tree = campus()
        for code in ("eng", "chem", "top"):
            site_tree.add_staff(tree, "pat@example.test", code)
        site_tree.remove_staff(tree, "pat@example.test", "chem")
        self.assertEqual(site_tree.nodes_naming(tree, "pat@example.test"), ["eng", "top"])
        site_tree.remove_staff(tree, "pat@example.test")
        self.assertEqual(site_tree.nodes_naming(tree, "pat@example.test"), [])
        with self.assertRaises(ValueError):
            site_tree.remove_staff(tree, "pat@example.test")

    def test_placing_needs_a_site_on_this_host_and_a_node_that_exists(self):
        tree = campus()
        with self.assertRaises(ValueError):
            site_tree.place(tree, "elsewhere.example.test", "eng", {"volt.ece.example.test"})
        with self.assertRaises(ValueError):
            site_tree.place(tree, "volt.ece.example.test", "nowhere", {"volt.ece.example.test"})
        site_tree.place(tree, "volt.ece.example.test", "top", {"volt.ece.example.test"})
        self.assertEqual(site_tree.node_of(tree, "volt.ece.example.test", "ece_volt"), "top")

    def test_a_renamed_site_keeps_its_place_and_an_unplaced_one_is_left_alone(self):
        tree = campus()
        site_tree.place(tree, "volt.ece.example.test", "mse")
        self.assertIn("keeps its place", site_tree.renamed(tree, "volt.ece.example.test", "volta.ece.example.test"))
        self.assertEqual(tree["sites"], {"volta.ece.example.test": "mse"})
        self.assertEqual(site_tree.renamed(tree, "bond.chem.example.test", "b.chem.example.test"), "")


class TheFile(unittest.TestCase):
    def test_it_is_written_for_root_alone_and_read_back_the_same(self):
        tree = campus()
        site_tree.add_staff(tree, "pat@example.test", "eng")
        site_tree.place(tree, "library.example.test", "cas")
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "tree.json")
            site_tree.save(tree, path)
            self.assertEqual(stat.S_IMODE(os.stat(path).st_mode), 0o600)
            self.assertEqual(site_tree.load(path), (tree, []))
            self.assertEqual(os.listdir(folder), ["tree.json"])

    def test_no_file_is_an_empty_tree_and_not_an_error(self):
        self.assertEqual(site_tree.load("/nonexistent/tree.json"), (site_tree.empty(), []))

    def test_a_file_that_is_not_a_tree_is_an_empty_tree_and_says_so(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json") as handle:
            handle.write("{not json")
            handle.flush()
            tree, dropped = site_tree.load(handle.name)
        self.assertEqual(tree, site_tree.empty())
        self.assertTrue(dropped)

    def test_a_hand_edited_loop_is_broken_and_said(self):
        tree, dropped = site_tree.tidy({"nodes": {"a": {"name": "A", "parent": "b"}, "b": {"name": "B", "parent": "a"}}})
        self.assertEqual(site_tree.path_to(tree, "a")[0], "top")
        self.assertEqual(site_tree.path_to(tree, "b")[0], "top")
        self.assertTrue(any("cannot be one" in sentence for sentence in dropped))
        self.assertLessEqual(len(site_tree.path_to(tree, "a")), 3)

    def test_hand_edited_staff_that_are_not_addresses_are_left_out_and_said(self):
        tree, dropped = site_tree.tidy({"nodes": {"eng": {"name": "Eng"}}, "staff": {"eng": ["Pat@Example.test", "everyone", 7]}})
        self.assertEqual(tree["staff"], {"eng": ["pat@example.test"]})
        self.assertTrue(dropped)

    def test_nothing_can_be_made_to_be_the_top(self):
        tree, dropped = site_tree.tidy({"nodes": {"top": {"name": "Mine"}, "eng": {"name": "Eng", "parent": "top"}}})
        self.assertNotIn("top", tree["nodes"])
        self.assertEqual(tree["nodes"]["eng"]["parent"], "")


class TheCommand(unittest.TestCase):
    def test_it_reads_accounts_from_the_control_panels_listing(self):
        listing = ("volt.ece.example.test\n    ID: 1\n    Username: ece_volt\n    HTML directory: /home/ece_volt/public_html\n"
                   "bond.chem.example.test\n    Username: chem_bond\n")
        self.assertEqual(command.parse_sites(listing), {"volt.ece.example.test": "ece_volt", "bond.chem.example.test": "chem_bond"})

    def test_the_outline_shows_nodes_sites_and_staff(self):
        tree = campus()
        site_tree.add_staff(tree, "pat@example.test", "eng")
        site_tree.place(tree, "library.example.test", "eng")
        sites = {site["domain"]: site["account"] for site in SITES}
        text = "\n".join(command.outline(tree, sites))
        self.assertIn("College of Engineering  (eng)  staff: pat@example.test", text)
        self.assertIn("    - volt.ece.example.test", text)
        self.assertIn("- library.example.test  (placed)", text)
        self.assertLess(text.index("College of Engineering"), text.index("Electrical and Computer Engineering"))

    def test_the_outline_for_one_person_is_their_part_only(self):
        tree = campus()
        site_tree.add_staff(tree, "lee@example.test", "ece")
        sites = {site["domain"]: site["account"] for site in SITES}
        text = "\n".join(command.outline(tree, sites, None, "lee@example.test"))
        self.assertIn("under College of Engineering:", text)
        self.assertNotIn("chem", text)
        self.assertIn("not named on any node", "\n".join(command.outline(tree, sites, None, "nobody@example.test")))

    def test_it_says_when_the_tree_and_the_host_have_drifted(self):
        tree = campus()
        tree["sites"]["gone.example.test"] = "eng"
        found = command.checks(tree, {"volt.ece.example.test": "ece_volt"}, [])
        self.assertTrue(any("gone.example.test" in sentence and "--unplace" in sentence for sentence in found))

    def test_a_file_it_could_not_read_whole_is_never_saved_over(self):
        source = (PLATFORM / "bin" / "site-tree").read_text(encoding="utf-8")
        self.assertLess(source.index("if asked and dropped:"), source.index("site_tree.save(tree)"))

    def test_every_change_is_recorded_and_the_desk_is_cut_again(self):
        source = (PLATFORM / "bin" / "site-tree").read_text(encoding="utf-8")
        change = source[source.index("site_tree.save(tree)"):]
        self.assertIn("record(said,", change)
        self.assertIn('"desk-refresh"), "--cut"]', change)
        self.assertIn("0o600", source[source.index("def record("):source.index("def desk_named")])

    def test_the_tools_that_make_move_and_remove_sites_tell_the_tree(self):
        self.assertIn('site-tree" --place "${domain}" --under "${under}"', (PLATFORM / "bin" / "new-site").read_text(encoding="utf-8"))
        self.assertIn('site-tree" --has-node "${under}"', (PLATFORM / "bin" / "new-site").read_text(encoding="utf-8"))
        self.assertIn('site-tree" --renamed "${old}" "${new}"', (PLATFORM / "bin" / "rename-site").read_text(encoding="utf-8"))
        self.assertIn('site-tree" --removed "${domain}"', (PLATFORM / "bin" / "remove-site").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
