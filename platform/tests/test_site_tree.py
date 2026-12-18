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
import tree_letters  # noqa: E402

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


UNITS = {"nodes": [
    {"id": "uni", "type": "university", "parent": None, "name": "Example University", "head": "single"},
    {"id": "engineering", "abbr": "eng", "parent": "uni", "name": "College of Engineering"},
    {"id": "arts-sciences", "abbr": "cas", "parent": "uni", "name": "College of Arts and Sciences"},
    {"id": "electrical", "abbr": "ece", "parent": "engineering", "name": "Electrical and Computer Engineering"},
    {"id": "chemistry", "abbr": "chem", "parent": "arts-sciences", "name": "Chemistry"},
]}


class AnInstitutionsOwnList(unittest.TestCase):
    """read_definition: a list of units kept for another purpose, read as it stands."""

    def test_each_unit_becomes_a_node_under_its_parent(self):
        wanted, problems = site_tree.read_definition(UNITS)
        self.assertEqual(problems, [])
        self.assertEqual(wanted["uni"], {"name": "Example University", "parent": "", "id": "uni"})
        self.assertEqual((wanted["eng"]["name"], wanted["eng"]["parent"]), ("College of Engineering", "uni"))
        self.assertEqual(wanted["ece"]["parent"], "eng", "a parent is named by id and kept by code")
        self.assertEqual(sorted(wanted), ["cas", "chem", "ece", "eng", "uni"])

    def test_the_code_is_the_abbr_and_the_id_when_there_is_none(self):
        wanted, _ = site_tree.read_definition([{"id": "law", "name": "School of Law"}, {"id": "LIB", "abbr": "Lib", "name": "Library"}])
        self.assertEqual(sorted(wanted), ["law", "lib"])

    def test_the_list_may_stand_alone_or_sit_under_nodes(self):
        self.assertEqual(site_tree.read_definition(UNITS["nodes"])[0], site_tree.read_definition(UNITS)[0])

    def test_what_else_a_unit_says_is_not_read(self):
        wanted, problems = site_tree.read_definition([{"id": "law", "name": "Law", "type": "school", "head": "single", "code": "0412"}])
        self.assertEqual((wanted, problems), ({"law": {"name": "Law", "parent": "", "id": "law"}}, []))

    def test_one_fault_and_nothing_is_taken(self):
        for bad, said in (
            ([{"id": "law", "name": "Law"}, {"id": "med", "name": "Medicine", "parent": "health"}], "not in the file"),
            ([{"id": "law", "name": "Law"}, {"id": "law", "name": "Law again"}], "two units have the id law"),
            ([{"id": "law", "abbr": "x", "name": "Law"}, {"id": "med", "abbr": "x", "name": "Medicine"}], "two units have the code x"),
            ([{"id": "law", "name": "  "}], "has no name"),
            ([{"id": "School of Law", "name": "Law"}], "cannot be a code"),
            ([{"id": "law_school", "name": "Law"}], "cannot be a code"),
            ([{"id": "top", "name": "Everything"}], "whole host"),
            ([{"name": "Nameless"}], "has no id"),
            (["law"], "not a set of fields"),
            ({"units": []}, "does not hold a list"),
            ([], "does not hold a list"),
        ):
            wanted, problems = site_tree.read_definition(bad)
            self.assertEqual(wanted, {}, bad)
            self.assertTrue(any(said in problem for problem in problems), (bad, problems))

    def test_a_value_yaml_read_as_a_number_or_a_yes_is_said_plainly(self):
        for value in (101, True, False):
            wanted, problems = site_tree.read_definition([{"id": value, "name": "A unit"}])
            self.assertEqual(wanted, {})
            self.assertIn("quotes", problems[0])

    def test_a_loop_in_the_list_is_refused(self):
        wanted, problems = site_tree.read_definition([{"id": "a", "name": "A", "parent": "b"}, {"id": "b", "name": "B", "parent": "a"}])
        self.assertEqual(wanted, {})
        self.assertTrue(all("sits under itself" in problem for problem in problems) and len(problems) == 2, problems)

    def test_a_parent_of_top_is_the_top(self):
        wanted, problems = site_tree.read_definition([{"id": "law", "name": "Law", "parent": "top"}])
        self.assertEqual((wanted["law"]["parent"], problems), ("", []))

    def test_every_fault_is_listed_not_only_the_first(self):
        _, problems = site_tree.read_definition([{"id": "a b", "name": "A"}, {"id": "c", "name": ""}, {"id": "d", "name": "D", "parent": "zz"}])
        self.assertEqual(len(problems), 3)


class ReadingTheListIn(unittest.TestCase):
    def wanted(self):
        return site_tree.read_definition(UNITS)[0]

    def test_into_an_empty_tree_every_unit_is_made_parents_first(self):
        changes, left = site_tree.plan_definition(site_tree.empty(), self.wanted())
        self.assertEqual(left, [])
        self.assertEqual(len(changes), 5)
        self.assertTrue(all(sentence.startswith("Made node ") for sentence in changes))
        self.assertLess(changes.index("Made node eng (College of Engineering), under uni."),
                        changes.index("Made node ece (Electrical and Computer Engineering), under eng."))

    def test_read_in_twice_the_second_changes_nothing(self):
        tree = site_tree.empty()
        site_tree.apply_definition(tree, self.wanted())
        self.assertEqual(site_tree.plan_definition(tree, self.wanted()), ([], []))

    def test_a_node_already_there_is_renamed_and_moved_to_match(self):
        tree = campus()                                   # chem under cas, ece under eng, both colleges at the top
        changes, left = site_tree.plan_definition(tree, self.wanted())
        self.assertIn("Moved node eng from under top to under uni.", changes)
        self.assertIn("Made node uni (Example University), under top.", changes)
        self.assertFalse(any("node chem" in sentence for sentence in changes), "it was right already")
        self.assertEqual(left, ["mse"], "the list does not have it, so it is left and said")
        site_tree.apply_definition(tree, self.wanted())
        self.assertEqual(site_tree.path_to(tree, "ece"), ["top", "uni", "eng", "ece"])
        self.assertEqual(site_tree.path_to(tree, "mse"), ["top", "uni", "eng", "mse"], "and it keeps the parent it had")

    def test_staff_and_placed_sites_are_not_touched(self):
        tree = campus()
        site_tree.add_staff(tree, "pat@example.test", "eng")
        site_tree.place(tree, "bond.chem.example.test", "mse")
        before = (json.dumps(tree["staff"], sort_keys=True), json.dumps(tree["sites"], sort_keys=True))
        site_tree.apply_definition(tree, self.wanted())
        self.assertEqual((json.dumps(tree["staff"], sort_keys=True), json.dumps(tree["sites"], sort_keys=True)), before)

    def test_turning_two_nodes_round_makes_no_loop(self):
        tree = site_tree.empty()
        site_tree.set_node(tree, "a", "A")
        site_tree.set_node(tree, "b", "B", "a")
        site_tree.set_node(tree, "c", "C", "b")           # not in the list; keeps its parent
        wanted, problems = site_tree.read_definition([{"id": "b", "name": "B"}, {"id": "a", "name": "A", "parent": "b"}])
        self.assertEqual(problems, [])
        site_tree.apply_definition(tree, wanted)
        self.assertEqual(site_tree.path_to(tree, "a"), ["top", "b", "a"])
        self.assertEqual(site_tree.path_to(tree, "c"), ["top", "b", "c"])
        self.assertEqual(site_tree.tidy(tree)[1], [], "what was written reads back whole")

    def test_what_is_written_reads_back_whole(self):
        tree = site_tree.empty()
        site_tree.apply_definition(tree, self.wanted())
        again, dropped = site_tree.tidy(json.loads(json.dumps(tree)))
        self.assertEqual((again, dropped), (tree, []))

    def test_a_code_no_account_name_can_start_with_is_said(self):
        wanted, _ = site_tree.read_definition([{"id": "research-computing", "name": "Research Computing"},
                                               {"id": "3d", "name": "3D Lab"}, {"id": "chem", "name": "Chemistry"}])
        self.assertEqual(site_tree.codes_no_account_starts_with(wanted), ["3d", "research-computing"])


class WhereANewSiteMayGo(unittest.TestCase):
    def test_a_host_with_no_nodes_takes_any_account_as_before(self):
        self.assertIsNone(site_tree.account_fits(site_tree.empty(), "chme_typo"))
        self.assertIsNone(site_tree.account_fits(site_tree.empty(), "library"))

    def test_an_account_in_a_unit_that_is_a_node_fits(self):
        self.assertIsNone(site_tree.account_fits(campus(), "chem_bond"))

    def test_a_mistyped_unit_is_refused_and_told_what_to_do(self):
        refusal = site_tree.account_fits(campus(), "chme_bond")
        self.assertIn("has no chme", refusal)
        self.assertIn("--under CODE", refusal)
        self.assertIn("site-tree --node chme", refusal)

    def test_an_account_with_no_unit_goes_to_the_top_only_by_saying_so(self):
        refusal = site_tree.account_fits(campus(), "library")
        self.assertIn("--under top", refusal)

    def test_a_site_in_a_unit_nobody_made_is_a_stray_once_there_are_nodes(self):
        self.assertEqual(site_tree.strays(campus(), SITES), [("hist.example.test", "hist")])
        self.assertEqual(site_tree.strays(site_tree.empty(), SITES), [], "with no nodes, an account name is all there is")

    def test_placing_a_stray_ends_it_and_an_account_with_no_unit_never_was_one(self):
        tree = campus()
        site_tree.place(tree, "hist.example.test", "cas")
        self.assertEqual(site_tree.strays(tree, SITES), [])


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
        self.assertIn("record(sentence, by)", change, "every sentence of a change is written down")
        self.assertEqual(change.count("cut_desk()"), 2, "once after reading a list in, once after any other change")
        self.assertIn('"desk-refresh"), "--cut"]', source[source.index("def cut_desk("):source.index("def main(")])
        self.assertIn("0o600", source[source.index("def record("):source.index("def desk_named")])

    def units_file(self, text, name="units.yaml"):
        folder = tempfile.mkdtemp()
        self.addCleanup(lambda: [os.remove(os.path.join(folder, each)) for each in os.listdir(folder)] and os.rmdir(folder))
        path = os.path.join(folder, name)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        return path

    def test_a_list_of_units_is_read_from_json(self):
        raw, fingerprint = command.read_units(self.units_file(json.dumps(UNITS), "units.json"))
        self.assertEqual(raw, UNITS)
        self.assertRegex(fingerprint, r"^[0-9a-f]{12}$")

    def test_json_is_read_whatever_the_file_is_called(self):
        self.assertEqual(command.read_units(self.units_file(json.dumps(UNITS), "units"))[0], UNITS)

    def test_a_list_of_units_is_read_from_yaml_in_the_shape_institutions_keep(self):
        try:
            import yaml  # noqa: F401
        except ImportError:
            self.skipTest("this Python cannot read YAML; the command says so and asks for JSON")
        text = ("# a comment\nnodes:\n"
                "  - { id: uni, type: university, parent: null, name: \"Example University\", head: single }\n"
                "  - { id: engineering, abbr: eng, parent: uni, name: \"College of Engineering\" }   # trailing\n"
                "  - id: chemistry\n    abbr: chem\n    parent: engineering\n    name: Chemistry\n")
        wanted, problems = site_tree.read_definition(command.read_units(self.units_file(text))[0])
        self.assertEqual(problems, [])
        self.assertEqual(wanted["chem"], {"name": "Chemistry", "parent": "eng", "id": "chemistry"})

    def test_yaml_that_asks_for_anything_but_plain_values_is_refused(self):
        try:
            import yaml  # noqa: F401
        except ImportError:
            self.skipTest("this Python cannot read YAML")
        with self.assertRaises(ValueError) as refused:
            command.read_units(self.units_file("nodes: !!python/object/apply:os.system ['true']\n"))
        self.assertIn("is not YAML", str(refused.exception))

    def test_the_example_this_repository_ships_reads_with_nothing_wrong(self):
        try:
            import yaml  # noqa: F401
        except ImportError:
            self.skipTest("this Python cannot read YAML")
        wanted, problems = site_tree.read_definition(command.read_units(PLATFORM / "units.example.yaml")[0])
        self.assertEqual(problems, [])
        self.assertEqual((wanted["ece"]["name"], wanted["ece"]["parent"]), ("Electrical and Computer Engineering", "eng"))
        self.assertEqual(site_tree.codes_no_account_starts_with(wanted), [], "every code in the example can start an account name")
        self.assertEqual(site_tree.plan_definition(site_tree.empty(), wanted)[1], [])

    def test_a_file_that_is_not_there_or_not_json_says_so(self):
        with self.assertRaises(ValueError) as refused:
            command.read_units("/nonexistent/units.json")
        self.assertIn("could not be read", str(refused.exception))
        with self.assertRaises(ValueError) as refused:
            command.read_units(self.units_file("{not json", "units.json"))
        self.assertIn("is not JSON", str(refused.exception))

    def test_a_list_with_a_fault_changes_nothing_and_lists_every_fault(self):
        path = self.units_file(json.dumps([{"id": "a b", "name": "A"}, {"id": "c", "name": ""}]), "units.json")
        tree = campus()
        before = json.dumps(tree, sort_keys=True)
        with self.assertRaises(ValueError) as refused:
            command.load_units(tree, path)
        self.assertIn("Nothing was changed", str(refused.exception))
        self.assertIn("2 things wrong", str(refused.exception))
        self.assertEqual(json.dumps(tree, sort_keys=True), before)

    def test_working_out_what_a_list_would_do_changes_nothing(self):
        tree = campus()
        before = json.dumps(tree, sort_keys=True)
        wanted, lines, changes, _ = command.load_units(tree, self.units_file(json.dumps(UNITS), "units.json"),
                                                       {entry["domain"]: entry["account"] for entry in SITES})
        self.assertEqual(json.dumps(tree, sort_keys=True), before)
        self.assertTrue(changes)
        self.assertTrue(any("left as they are: mse." in line for line in lines), lines)
        self.assertTrue(any(line.startswith("hist.example.test sits in the unit hist") for line in lines), lines)
        self.assertFalse(any("alloy.mse.example.test" in line for line in lines), "its unit is still a node, though the list lacks it")

    def test_a_list_is_read_in_only_after_a_file_it_could_not_read_whole_has_been_refused(self):
        source = (PLATFORM / "bin" / "site-tree").read_text(encoding="utf-8")
        self.assertLess(source.index("if asked and dropped:"), source.index("if arguments.load:"))
        self.assertIn('"load")', source[source.index("asked = ["):source.index("if len(asked) > 1")])

    def test_reading_a_list_in_dry_saves_and_records_nothing(self):
        source = (PLATFORM / "bin" / "site-tree").read_text(encoding="utf-8")
        block = source[source.index("if arguments.load:"):source.index("    if asked:\n        try:\n            if arguments.node:")]
        dry = block[block.index("elif arguments.dry_run:"):block.index("        else:\n            site_tree.apply_definition")]
        self.assertNotIn("save(", dry)
        self.assertNotIn("record(", dry)
        self.assertLess(block.index("site_tree.save(tree)"), block.index("record(sentence, by)"))

    def test_the_outline_names_a_site_whose_unit_is_not_a_node(self):
        found = command.checks(campus(), {entry["domain"]: entry["account"] for entry in SITES}, [])
        self.assertTrue(any(line.startswith("hist.example.test sits in the unit hist") for line in found), found)
        self.assertEqual(command.checks(site_tree.empty(), {entry["domain"]: entry["account"] for entry in SITES}, []), [])

    def test_new_site_asks_whether_an_account_lands_on_a_node(self):
        script = (PLATFORM / "bin" / "new-site").read_text(encoding="utf-8")
        self.assertIn('site-tree" --account-fits "${site_user}"', script)
        self.assertLess(script.index('--account-fits "${site_user}"'), script.index("virtualmin create-domain"),
                        "asked before anything is made")

    def test_the_tools_that_make_move_and_remove_sites_tell_the_tree(self):
        self.assertIn('site-tree" --place "${domain}" --under "${under}"', (PLATFORM / "bin" / "new-site").read_text(encoding="utf-8"))
        script = (PLATFORM / "bin" / "new-site").read_text(encoding="utf-8")
        static = script[script.index('if [[ "${kind}" == static ]]; then\n  step='):script.index("  exit 0\nfi")]
        self.assertIn("\n  place_in_tree\n", static, "a static site given --under was once made and never placed")
        self.assertIn("sits under ${placed}", static)
        self.assertEqual(script.count("\nplace_in_tree\n"), 1, "and a WordPress site is placed by the same function")
        self.assertLess(script.index("place_in_tree() {"), script.index('if [[ "${kind}" == static ]]; then\n  step='))
        self.assertIn('site-tree" --has-node "${under}"', (PLATFORM / "bin" / "new-site").read_text(encoding="utf-8"))
        self.assertIn('site-tree" --renamed "${old}" "${new}"', (PLATFORM / "bin" / "rename-site").read_text(encoding="utf-8"))
        self.assertIn('site-tree" --removed "${domain}"', (PLATFORM / "bin" / "remove-site").read_text(encoding="utf-8"))


class WhatIsKeptAboutAPerson(unittest.TestCase):
    """A label, a lead and its day, who named them and when: beside the name, changing nothing about what is seen."""

    def named(self):
        tree = campus()
        site_tree.add_staff(tree, "Pat@Example.test", "eng", label="web", by="root", day="2026-12-14")
        return tree

    def test_naming_keeps_the_label_who_named_them_and_the_day(self):
        tree = self.named()
        self.assertEqual(tree["staff"]["eng"], ["pat@example.test"], "who is named is still a plain list of addresses")
        self.assertEqual(site_tree.about(tree, "PAT@example.test", "eng"), {"label": "web", "by": "root", "on": "2026-12-14"})
        self.assertEqual(site_tree.labels(tree), ["web"])

    def test_someone_named_the_old_way_has_nothing_kept_and_is_no_lead(self):
        tree = campus()
        site_tree.add_staff(tree, "pat@example.test", "eng")
        self.assertEqual(tree["about"], {})
        self.assertEqual(site_tree.about(tree, "pat@example.test", "eng"), {})
        self.assertFalse(site_tree.is_lead(tree, "pat@example.test", "eng"))

    def test_a_label_is_one_short_plain_word(self):
        tree = campus()
        for bad in ("Web Team", "web_team", "9lives", "w" * 21, "<b>"):
            with self.assertRaises(ValueError, msg=bad):
                site_tree.add_staff(tree, "pat@example.test", "eng", label=bad)
        self.assertEqual(tree["staff"], {}, "a refused label names nobody")

    def test_a_label_is_changed_or_taken_away_by_naming_again_with_one(self):
        tree = self.named()
        self.assertIn("now marked it", site_tree.add_staff(tree, "pat@example.test", "eng", label="it"))
        with self.assertRaises(ValueError):
            site_tree.add_staff(tree, "pat@example.test", "eng", label="it")
        self.assertIn("no longer carries a label", site_tree.add_staff(tree, "pat@example.test", "eng", label=""))
        self.assertEqual(site_tree.about(tree, "pat@example.test", "eng"), {"by": "root", "on": "2026-12-14"})
        with self.assertRaises(ValueError) as refused:
            site_tree.add_staff(tree, "pat@example.test", "eng")
        self.assertIn("already named", str(refused.exception))

    def test_a_lead_is_made_with_a_day_and_affirmed_by_saying_it_again(self):
        tree = self.named()
        self.assertIn("now a lead on eng, affirmed 2026-12-14", site_tree.set_lead(tree, "pat@example.test", "eng", by="root", day="2026-12-14"))
        self.assertTrue(site_tree.is_lead(tree, "pat@example.test", "eng"))
        self.assertFalse(site_tree.is_lead(tree, "pat@example.test", "ece"), "a lead on a node, not on the ones beneath")
        self.assertIn("affirmed again", site_tree.set_lead(tree, "pat@example.test", "eng", by="root", day="2027-12-01"))
        self.assertEqual(site_tree.about(tree, "pat@example.test", "eng")["affirmed"], "2027-12-01")
        self.assertEqual(site_tree.about(tree, "pat@example.test", "eng")["on"], "2026-12-14", "the day they were named is not the day they were affirmed")
        with self.assertRaises(ValueError):
            site_tree.set_lead(tree, "pat@example.test", "eng", day="tomorrow")

    def test_making_a_lead_of_someone_not_named_there_names_them(self):
        tree = campus()
        said = site_tree.set_lead(tree, "sam@example.test", "chem", by="alex", day="2026-12-14", label="it")
        self.assertIn("now named on chem (it) and leads there", said)
        self.assertEqual(tree["staff"]["chem"], ["sam@example.test"])
        self.assertEqual(site_tree.leads(tree, "chem"), ["sam@example.test"])
        with self.assertRaises(ValueError):
            site_tree.set_lead(tree, "sam@example.test", "nowhere", day="2026-12-14")

    def test_a_lead_no_more_is_still_named(self):
        tree = self.named()
        site_tree.set_lead(tree, "pat@example.test", "eng", day="2026-12-14")
        self.assertIn("still named", site_tree.unset_lead(tree, "pat@example.test", "eng"))
        self.assertEqual(tree["staff"]["eng"], ["pat@example.test"])
        self.assertNotIn("affirmed", site_tree.about(tree, "pat@example.test", "eng"))
        with self.assertRaises(ValueError):
            site_tree.unset_lead(tree, "pat@example.test", "eng")

    def test_taking_someone_off_or_removing_the_node_takes_what_was_kept_with_them(self):
        tree = self.named()
        site_tree.set_lead(tree, "sam@example.test", "mse", day="2026-12-14")
        site_tree.remove_staff(tree, "pat@example.test")
        site_tree.remove_node(tree, "mse")
        self.assertEqual(tree["about"], {})
        self.assertEqual(site_tree.tidy(json.loads(json.dumps(tree))), (tree, []))

    def test_a_lead_nobody_has_affirmed_for_a_year_is_said(self):
        tree = self.named()
        site_tree.set_lead(tree, "pat@example.test", "eng", day="2025-12-14")
        site_tree.set_lead(tree, "sam@example.test", "chem", day="2026-06-01")
        self.assertEqual(site_tree.leads_to_affirm(tree, "2026-12-14"), [])
        self.assertEqual(site_tree.leads_to_affirm(tree, "2026-12-15"), [("eng", "pat@example.test", "2025-12-14")])
        tree["about"]["chem"]["sam@example.test"].pop("affirmed")
        self.assertIn(("chem", "sam@example.test", ""), site_tree.leads_to_affirm(tree, "2026-12-15"), "a lead with no day was never affirmed")
        found = command.checks(tree, {}, [], today="2026-12-15")
        self.assertTrue(any("pat@example.test leads eng" in line and "site-tree --lead pat@example.test --on eng" in line for line in found))

    def test_what_is_kept_changes_nothing_about_what_anyone_is_shown(self):
        plain, kept = campus(), campus()
        site_tree.add_staff(plain, "pat@example.test", "eng")
        site_tree.set_lead(kept, "pat@example.test", "eng", by="root", day="2026-12-14", label="web")
        self.assertEqual(site_tree.view(kept, SITES, "pat@example.test"), site_tree.view(plain, SITES, "pat@example.test"))
        self.assertEqual(site_tree.reach(kept, SITES), site_tree.reach(plain, SITES))

    def test_the_outline_shows_a_lead_and_a_label_beside_the_address(self):
        tree = self.named()
        site_tree.set_lead(tree, "pat@example.test", "eng", day="2026-12-14")
        site_tree.add_staff(tree, "sam@example.test", "eng")
        text = "\n".join(command.outline(tree, {site["domain"]: site["account"] for site in SITES}))
        self.assertIn("staff: pat@example.test (lead, web), sam@example.test", text)


class TheFileKeepsWhatIsKnown(unittest.TestCase):
    def test_a_file_from_before_reads_as_it_always_did(self):
        tree, dropped = site_tree.tidy({"nodes": {"eng": {"name": "Eng"}}, "staff": {"eng": ["pat@example.test"]}})
        self.assertEqual((tree["staff"], tree["about"], dropped), ({"eng": ["pat@example.test"]}, {}, []))

    def test_what_is_kept_reads_back_and_a_field_this_does_not_know_is_left_unread(self):
        raw = {"nodes": {"eng": {"name": "Eng", "id": "college-of-engineering"}}, "staff": {"eng": ["pat@example.test"]},
               "about": {"eng": {"Pat@Example.test": {"lead": True, "label": "web", "by": "root", "on": "2026-12-14",
                                                      "affirmed": "2026-12-14", "id": "a1b2", "shoe-size": 9}}}}
        tree, dropped = site_tree.tidy(raw)
        self.assertEqual(dropped, [])
        self.assertEqual(tree["nodes"]["eng"]["id"], "college-of-engineering")
        self.assertEqual(tree["about"]["eng"]["pat@example.test"],
                         {"lead": True, "label": "web", "by": "root", "on": "2026-12-14", "affirmed": "2026-12-14", "id": "a1b2"})

    def test_something_kept_about_a_person_the_file_does_not_name_is_said_and_gives_nothing(self):
        tree, dropped = site_tree.tidy({"nodes": {"eng": {"name": "Eng"}}, "staff": {"eng": ["pat@example.test"]},
                                        "about": {"eng": {"mallory@example.test": {"lead": True}}, "cas": {"pat@example.test": {"lead": True}}}})
        self.assertEqual(tree["about"], {})
        self.assertEqual(len(dropped), 2)
        self.assertEqual(site_tree.leads(tree, "eng"), [])

    def test_a_field_of_the_wrong_kind_is_not_guessed_at(self):
        for said in ({"lead": "yes"}, {"lead": 1}, {"label": "Web Team"}, {"on": "last week"}, {"by": "a\nb"}, {"id": ""}, "lead", ["lead"]):
            tree, dropped = site_tree.tidy({"nodes": {"eng": {"name": "Eng"}}, "staff": {"eng": ["pat@example.test"]},
                                            "about": {"eng": {"pat@example.test": said}}})
            self.assertEqual((tree["about"], len(dropped)), ({}, 1), said)
            self.assertFalse(site_tree.is_lead(tree, "pat@example.test", "eng"))
        tree, dropped = site_tree.tidy({"nodes": {}, "staff": {}, "about": ["pat"]})
        self.assertTrue(dropped)

    def test_an_id_on_a_node_that_is_not_plain_text_is_said(self):
        tree, dropped = site_tree.tidy({"nodes": {"eng": {"name": "Eng", "id": 7}}})
        self.assertNotIn("id", tree["nodes"]["eng"])
        self.assertTrue(dropped)

    def test_it_is_written_and_read_back_the_same(self):
        tree = campus()
        site_tree.set_lead(tree, "pat@example.test", "eng", by="root", day="2026-12-14", label="web")
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "tree.json")
        self.addCleanup(lambda: (os.path.exists(path) and os.remove(path), os.rmdir(folder)))
        site_tree.save(tree, path)
        self.assertEqual(site_tree.load(path), (tree, []))
        with open(path, encoding="utf-8") as handle:
            self.assertEqual(json.load(handle)["staff"], {"eng": ["pat@example.test"]}, "an earlier version reads who is named as it always did")


class AUnitKeepsItsOwnId(unittest.TestCase):
    """The plumbing a rename would need, and no rename."""

    LIST = [{"id": "college-of-engineering", "abbr": "eng", "name": "College of Engineering"},
            {"id": "chemistry", "abbr": "chem", "name": "Chemistry", "parent": "college-of-engineering"}]

    def test_reading_the_list_in_keeps_each_units_id_beside_its_code(self):
        tree = site_tree.empty()
        wanted, problems = site_tree.read_definition(self.LIST)
        self.assertEqual(problems, [])
        site_tree.apply_definition(tree, wanted)
        self.assertEqual(tree["nodes"]["chem"], {"name": "Chemistry", "parent": "eng", "id": "chemistry"})

    def test_a_tree_made_before_ids_were_kept_has_them_noted_once(self):
        tree = site_tree.empty()
        site_tree.set_node(tree, "eng", "College of Engineering")
        site_tree.set_node(tree, "chem", "Chemistry", "eng")
        wanted, _ = site_tree.read_definition(self.LIST)
        changes, _ = site_tree.plan_definition(tree, wanted)
        self.assertEqual(len(changes), 1)
        self.assertIn("id for 2 units", changes[0])
        site_tree.apply_definition(tree, wanted)
        self.assertEqual(site_tree.plan_definition(tree, wanted)[0], [], "and the second reading changes nothing")

    def test_reading_the_list_in_keeps_a_units_welcome(self):
        tree = site_tree.empty()
        site_tree.set_node(tree, "eng", "Engineering")
        site_tree.set_welcome(tree, "eng", "Hello from the college.", "pat@example.test", "2026-12-14")
        wanted, _ = site_tree.read_definition(self.LIST)
        site_tree.apply_definition(tree, wanted)
        self.assertEqual(tree["nodes"]["eng"]["name"], "College of Engineering")
        self.assertEqual(tree["nodes"]["eng"]["welcome"]["text"], "Hello from the college.")

    def test_a_unit_given_another_code_is_said_and_nothing_is_renamed(self):
        tree = site_tree.empty()
        site_tree.apply_definition(tree, site_tree.read_definition(self.LIST)[0])
        site_tree.add_staff(tree, "pat@example.test", "chem")
        site_tree.place(tree, "bond.chem.example.test", "chem", {"bond.chem.example.test": "chem_bond"})
        later = [dict(self.LIST[0]), dict(self.LIST[1], abbr="chm")]
        wanted, problems = site_tree.read_definition(later)
        self.assertEqual(problems, [])
        self.assertEqual(site_tree.recoded(tree, wanted), [("chemistry", "chem", "chm")])
        site_tree.apply_definition(tree, wanted)
        self.assertEqual(tree["staff"], {"chem": ["pat@example.test"]}, "the people stay on the code they were named on")
        self.assertEqual(tree["sites"], {"bond.chem.example.test": "chem"})
        self.assertIn("chm", tree["nodes"])
        self.assertIn("chem", tree["nodes"])

    def test_two_units_that_swap_codes_are_not_called_recoded(self):
        tree = site_tree.empty()
        site_tree.apply_definition(tree, site_tree.read_definition(self.LIST)[0])
        swapped = [dict(self.LIST[0], abbr="chem"), dict(self.LIST[1], abbr="eng", parent=None)]
        wanted, _ = site_tree.read_definition(swapped)
        self.assertEqual(site_tree.recoded(tree, wanted), [], "both codes are still in the list; there is no old node left beside a new one")

    def test_an_id_that_is_not_plain_is_a_fault_in_the_list(self):
        wanted, problems = site_tree.read_definition([{"id": "x" * 201, "abbr": "eng", "name": "Eng"}])
        self.assertEqual(wanted, {})
        self.assertTrue(problems)


class TheCommandForLeadsAndLabels(unittest.TestCase):
    def test_the_new_changes_are_one_at_a_time_like_the_rest_and_recorded_with_who_asked(self):
        source = (PLATFORM / "bin" / "site-tree").read_text(encoding="utf-8")
        asked = source[source.index("asked = ["):source.index("if len(asked) > 1")]
        for name in ('"lead"', '"unlead"'):
            self.assertIn(name, asked)
        self.assertIn("site_tree.set_lead(tree, arguments.lead, arguments.on, by=by, day=today, label=arguments.label)", source)
        self.assertIn("site_tree.add_staff(tree, arguments.staff, arguments.on, label=arguments.label, by=by, day=today)", source)
        self.assertIn("record(sentence, by)", source)

    def test_a_label_with_nothing_to_go_on_is_refused_before_anything_is_read(self):
        source = (PLATFORM / "bin" / "site-tree").read_text(encoding="utf-8")
        self.assertLess(source.index("--label goes with --staff or --lead."), source.index("tree, dropped = site_tree.load()"))

    def test_the_first_use_of_a_label_on_a_host_is_said(self):
        source = (PLATFORM / "bin" / "site-tree").read_text(encoding="utf-8")
        self.assertLess(source.index("known = site_tree.labels(tree)"), source.index("site_tree.set_lead(tree, arguments.lead"))
        self.assertIn("is a label nobody on this host carried until now", source)

    def test_a_unit_whose_code_changed_is_told_to_the_person_reading_the_list_in(self):
        tree = site_tree.empty()
        site_tree.apply_definition(tree, site_tree.read_definition(AUnitKeepsItsOwnId.LIST)[0])
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "units.json")
        self.addCleanup(lambda: (os.remove(path), os.rmdir(folder)))
        with open(path, "w", encoding="utf-8") as handle:
            json.dump({"nodes": [AUnitKeepsItsOwnId.LIST[0], dict(AUnitKeepsItsOwnId.LIST[1], abbr="chm")]}, handle)
        wanted, lines, changes, _ = command.load_units(tree, path)
        self.assertTrue(any("id chemistry is chem here and chm in the file" in line and "Nothing is renamed" in line for line in lines))
        self.assertTrue(any("Made node chm" in sentence for sentence in changes))


class ALeadNamesPeople(unittest.TestCase):
    """What a lead asks from the desk: a name and never a lead, an address of the institution's, a day's wait."""

    NOW = "2026-12-14T21:00:00Z"
    OURS = ["example.test"]

    def led(self):
        tree = campus()
        site_tree.set_lead(tree, "pat@example.test", "eng", by="root", day="2026-12-14")
        return tree

    def test_a_lead_asks_for_their_own_unit_or_one_beneath_and_nobody_is_named_yet(self):
        tree = self.led()
        said = site_tree.ask_to_name(tree, "Pat@Example.test", "Sam@Example.test", "ece", self.NOW, self.OURS, label="tech")
        self.assertIn("counts from 2026-12-15T21:00:00Z", said)
        self.assertNotIn("ece", tree["staff"])
        self.assertEqual(tree["pending"], [{"address": "sam@example.test", "node": "ece", "by": "pat@example.test",
                                            "asked": self.NOW, "label": "tech"}])
        site_tree.ask_to_name(tree, "pat@example.test", "kim@example.test", "eng", self.NOW, self.OURS)
        self.assertEqual(site_tree.view(tree, SITES, "sam@example.test")["sites"], [], "waiting shows a person nothing")

    def test_only_a_lead_over_the_unit_may_ask(self):
        tree = self.led()
        site_tree.add_staff(tree, "kim@example.test", "eng")
        for asker, where in (("kim@example.test", "eng"),          # named on it, and not its lead
                             ("pat@example.test", "chem"),         # a lead, of another college
                             ("pat@example.test", "top"),          # a lead, beneath the node asked about
                             ("nobody@example.test", "ece"), ("", "ece")):
            with self.assertRaises(ValueError, msg=(asker, where)):
                site_tree.ask_to_name(tree, asker, "sam@example.test", where, self.NOW, self.OURS)
        self.assertEqual(tree["pending"], [])

    def test_the_address_has_to_be_one_the_institutions_sign_in_gives_out(self):
        tree = self.led()
        for address, ours in (("sam@elsewhere.test", self.OURS), ("sam@sub.example.test", self.OURS),
                              ("sam@example.test.evil.test", self.OURS), ("sam@example.test", []), ("sam@example.test", None)):
            with self.assertRaises(ValueError, msg=(address, ours)):
                site_tree.ask_to_name(tree, "pat@example.test", address, "ece", self.NOW, ours)
        self.assertEqual(tree["pending"], [])
        site_tree.ask_to_name(tree, "pat@example.test", "sam@Sub.Example.test", "ece", self.NOW, ["Sub.Example.test"])

    def test_nobody_already_named_or_already_waiting_is_asked_for_again(self):
        tree = self.led()
        site_tree.add_staff(tree, "kim@example.test", "ece")
        with self.assertRaises(ValueError):
            site_tree.ask_to_name(tree, "pat@example.test", "kim@example.test", "ece", self.NOW, self.OURS)
        site_tree.ask_to_name(tree, "pat@example.test", "sam@example.test", "ece", self.NOW, self.OURS)
        with self.assertRaises(ValueError):
            site_tree.ask_to_name(tree, "pat@example.test", "sam@example.test", "ece", self.NOW, self.OURS)

    def test_a_naming_counts_a_day_after_it_was_asked_and_not_a_second_before(self):
        tree = self.led()
        site_tree.ask_to_name(tree, "pat@example.test", "sam@example.test", "ece", self.NOW, self.OURS, label="tech")
        self.assertEqual(site_tree.name_those_due(tree, "2026-12-15T20:59:59Z"), [])
        self.assertNotIn("ece", tree["staff"])
        said = site_tree.name_those_due(tree, "2026-12-15T21:00:00Z")
        self.assertEqual(len(said), 1)
        self.assertEqual(tree["staff"]["ece"], ["sam@example.test"])
        self.assertEqual(site_tree.about(tree, "sam@example.test", "ece"),
                         {"label": "tech", "by": "pat@example.test", "on": "2026-12-15", "via": "desk"})
        self.assertEqual(tree["pending"], [])
        self.assertFalse(site_tree.is_lead(tree, "sam@example.test", "ece"), "the desk never makes a lead")
        self.assertEqual(site_tree.name_those_due(tree, "2026-12-16T21:00:00Z"), [], "and once is once")

    def test_a_lead_who_stopped_being_one_while_it_waited_has_named_nobody(self):
        for undo in (lambda tree: site_tree.unset_lead(tree, "pat@example.test", "eng"),
                     lambda tree: site_tree.remove_staff(tree, "pat@example.test")):
            tree = self.led()
            site_tree.ask_to_name(tree, "pat@example.test", "sam@example.test", "ece", self.NOW, self.OURS)
            undo(tree)
            said = site_tree.name_those_due(tree, "2026-12-16T00:00:00Z")
            self.assertIn("no longer leads", said[0])
            self.assertNotIn("ece", tree["staff"])
            self.assertEqual(tree["pending"], [])

    def test_a_unit_removed_while_a_naming_waited_takes_the_naming_with_it(self):
        tree = self.led()
        site_tree.ask_to_name(tree, "pat@example.test", "sam@example.test", "mse", self.NOW, self.OURS)
        site_tree.remove_node(tree, "mse")
        self.assertEqual(tree["pending"], [])

    def test_a_waiting_naming_is_canceled_by_any_lead_over_it_or_by_the_hosting_team(self):
        tree = self.led()
        site_tree.set_lead(tree, "lee@example.test", "ece", day="2026-12-14")
        site_tree.set_lead(tree, "cas@example.test", "cas", day="2026-12-14")
        site_tree.ask_to_name(tree, "lee@example.test", "sam@example.test", "ece", self.NOW, self.OURS)
        with self.assertRaises(ValueError):
            site_tree.cancel_naming(tree, "sam@example.test", "ece", by="cas@example.test", now=self.NOW)
        with self.assertRaises(ValueError, msg="a take-back from the desk is kept with its moment, so it needs one"):
            site_tree.cancel_naming(tree, "sam@example.test", "ece", by="pat@example.test")
        self.assertEqual(tree["taken"], [])
        self.assertIn("canceled", site_tree.cancel_naming(tree, "sam@example.test", "ece", by="Pat@Example.test", now=self.NOW))
        self.assertEqual(tree["taken"], [{"address": "sam@example.test", "node": "ece", "by": "pat@example.test",
                                          "when": self.NOW, "what": "back"}])
        site_tree.ask_to_name(tree, "lee@example.test", "sam@example.test", "ece", self.NOW, self.OURS)
        self.assertIn("asked for by lee@example.test", site_tree.cancel_naming(tree, "sam@example.test", "ece"))
        with self.assertRaises(ValueError):
            site_tree.cancel_naming(tree, "sam@example.test", "ece")
        self.assertEqual(site_tree.name_those_due(tree, "2027-01-01T00:00:00Z"), [])

    def test_a_lead_takes_people_off_at_once_and_never_another_lead(self):
        tree = self.led()
        site_tree.add_staff(tree, "kim@example.test", "ece")
        site_tree.set_lead(tree, "lee@example.test", "ece", day="2026-12-14")
        site_tree.add_staff(tree, "top@example.test", "top")
        self.assertIn("taken off by pat@example.test", site_tree.unname_from_desk(tree, "pat@example.test", "kim@example.test", "ece", self.NOW))
        self.assertEqual(tree["staff"]["ece"], ["lee@example.test"])
        for lead, address, where in (("pat@example.test", "lee@example.test", "ece"),      # a lead, even one beneath
                                     ("pat@example.test", "pat@example.test", "eng"),      # themselves
                                     ("lee@example.test", "pat@example.test", "eng"),      # someone over them
                                     ("pat@example.test", "top@example.test", "top"),
                                     ("kim@example.test", "lee@example.test", "ece")):
            with self.assertRaises(ValueError, msg=(lead, address, where)):
                site_tree.unname_from_desk(tree, lead, address, where, self.NOW)

    def test_everything_named_from_the_desk_since_a_day_is_listed_and_can_be_undone(self):
        tree = self.led()
        site_tree.add_staff(tree, "root-named@example.test", "ece", by="root", day="2026-12-14")
        site_tree.ask_to_name(tree, "pat@example.test", "sam@example.test", "ece", "2026-12-10T09:00:00Z", self.OURS)
        site_tree.name_those_due(tree, "2026-12-11T09:00:00Z")
        site_tree.ask_to_name(tree, "pat@example.test", "kim@example.test", "mse", self.NOW, self.OURS)
        self.assertEqual(site_tree.named_from_desk(tree, "2026-12-12"), [("mse", "kim@example.test", "pat@example.test", "2026-12-14", "waiting")])
        found = site_tree.named_from_desk(tree, "2026-12-01")
        self.assertEqual([(one[1], one[4]) for one in found], [("sam@example.test", "named"), ("kim@example.test", "waiting")])
        said = site_tree.undo_from_desk(tree, "2026-12-01")
        self.assertEqual(len(said), 2)
        self.assertEqual(tree["staff"], {"eng": ["pat@example.test"], "ece": ["root-named@example.test"]},
                         "people the hosting team named, and the lead, are left")
        self.assertEqual(tree["pending"], [])
        with self.assertRaises(ValueError):
            site_tree.named_from_desk(tree, "last week")

    def test_the_undo_leaves_someone_the_hosting_team_has_since_made_a_lead(self):
        tree = self.led()
        site_tree.ask_to_name(tree, "pat@example.test", "alice@example.test", "mse", "2026-12-10T09:00:00Z", self.OURS)
        site_tree.name_those_due(tree, "2026-12-11T09:00:00Z")
        self.assertEqual(site_tree.about(tree, "alice@example.test", "mse").get("via"), "desk")
        site_tree.set_lead(tree, "alice@example.test", "mse", by="root", day="2026-12-12")
        self.assertNotIn("via", site_tree.about(tree, "alice@example.test", "mse"), "the hosting team has vouched for her")
        self.assertEqual(site_tree.named_from_desk(tree, "2026-12-01"), [])
        self.assertEqual(site_tree.undo_from_desk(tree, "2026-12-01"), [])
        self.assertTrue(site_tree.is_lead(tree, "alice@example.test", "mse"))

    def test_the_undo_never_takes_off_a_lead_whatever_the_file_says_of_them(self):
        tree = self.led()
        site_tree.ask_to_name(tree, "pat@example.test", "alice@example.test", "mse", "2026-12-10T09:00:00Z", self.OURS)
        site_tree.name_those_due(tree, "2026-12-11T09:00:00Z")
        tree["about"]["mse"]["alice@example.test"].update(lead=True, affirmed="2026-12-12")   # a file from before the fix
        said = site_tree.undo_from_desk(tree, "2026-12-01")
        self.assertEqual(len(said), 1)
        self.assertTrue(said[0].startswith("LOOK: alice@example.test on mse"))
        self.assertIn("alice@example.test", tree["staff"]["mse"])

    def test_what_a_lead_takes_off_from_the_desk_is_kept_and_the_undo_says_how_to_put_it_back(self):
        tree = self.led()
        site_tree.add_staff(tree, "kim@example.test", "ece", label="tech", by="root", day="2026-12-01")
        site_tree.add_staff(tree, "lou@example.test", "ece", by="root", day="2026-12-01")
        site_tree.unname_from_desk(tree, "pat@example.test", "kim@example.test", "ece", self.NOW)
        site_tree.unname_from_desk(tree, "pat@example.test", "lou@example.test", "ece", self.NOW)
        self.assertEqual(tree["taken"][0], {"address": "kim@example.test", "node": "ece", "by": "pat@example.test",
                                            "when": self.NOW, "what": "off", "label": "tech"})
        self.assertEqual(site_tree.tidy(json.loads(json.dumps(tree))), (tree, []), "it is in the file and read back whole")
        self.assertEqual([(one[1], one[4]) for one in site_tree.named_from_desk(tree, "2026-12-14")],
                         [("kim@example.test", "taken off"), ("lou@example.test", "taken off")])
        self.assertEqual(site_tree.named_from_desk(tree, "2026-12-15"), [])
        site_tree.add_staff(tree, "lou@example.test", "ece", by="root", day="2026-12-15")   # already put back by hand
        said = site_tree.undo_from_desk(tree, "2026-12-01")
        self.assertEqual(len(said), 1, said)
        self.assertIn("site-tree --staff kim@example.test --on ece --label tech", said[0])
        self.assertIn("Nothing is put back", said[0])
        self.assertNotIn("kim@example.test", tree["staff"]["ece"], "offered, never done: a person reads it first")

    def test_what_was_taken_off_is_a_short_list_and_a_wrong_line_in_it_is_said(self):
        tree = self.led()
        for count in range(site_tree.TAKEN_LIMIT + 3):
            site_tree._took(tree, "p%d@example.test" % count, "ece", "pat@example.test", self.NOW, "off")
        self.assertEqual(len(tree["taken"]), site_tree.TAKEN_LIMIT)
        self.assertEqual(tree["taken"][-1]["address"], "p%d@example.test" % (site_tree.TAKEN_LIMIT + 2), "the newest are the ones kept")
        for wrong in ({"address": "kim@example.test", "node": "ece", "by": "pat@example.test", "when": self.NOW, "what": "made lead"},
                      {"address": "kim@example.test", "node": "ece", "by": "pat@example.test", "when": "yesterday", "what": "off"},
                      {"address": "Kim@example.test", "node": "ece", "by": "pat@example.test", "when": self.NOW, "what": "off"},
                      "kim@example.test"):
            raw = json.loads(json.dumps(self.led()))
            raw["taken"] = [wrong]
            kept, dropped = site_tree.tidy(raw)
            self.assertEqual((kept["taken"], len(dropped)), ([], 1), wrong)
        raw = json.loads(json.dumps(self.led()))
        del raw["taken"]
        self.assertEqual(site_tree.tidy(raw)[1], [], "a file from before the list existed is read whole")

    def test_what_is_waiting_is_kept_in_the_file_and_a_wrong_entry_is_said(self):
        tree = self.led()
        site_tree.ask_to_name(tree, "pat@example.test", "sam@example.test", "ece", self.NOW, self.OURS, label="tech")
        self.assertEqual(site_tree.tidy(json.loads(json.dumps(tree))), (tree, []))
        for wrong in ({"address": "sam", "node": "ece", "by": "pat@example.test", "asked": self.NOW},
                      {"address": "sam@example.test", "node": "nowhere", "by": "pat@example.test", "asked": self.NOW},
                      {"address": "sam@example.test", "node": "ece", "by": "pat@example.test", "asked": "yesterday"},
                      {"address": "Sam@Example.test", "node": "ece", "by": "pat@example.test", "asked": self.NOW},
                      {"address": "sam@example.test", "node": "ece", "by": "pat@example.test", "asked": self.NOW, "label": "Tech Team"},
                      "sam@example.test"):
            raw = json.loads(json.dumps(self.led()))
            raw["pending"] = [wrong]
            kept, dropped = site_tree.tidy(raw)
            self.assertEqual((kept["pending"], len(dropped)), ([], 1), wrong)
        raw = json.loads(json.dumps(self.led()))
        raw["about"]["eng"]["pat@example.test"]["via"] = "the back door"
        self.assertEqual(len(site_tree.tidy(raw)[1]), 1)

    def test_the_outline_shows_who_is_waiting_and_from_when_it_counts(self):
        tree = self.led()
        site_tree.ask_to_name(tree, "pat@example.test", "sam@example.test", "ece", self.NOW, self.OURS, label="tech")
        text = "\n".join(command.outline(tree, {site["domain"]: site["account"] for site in SITES}))
        self.assertIn("waiting: sam@example.test (tech), asked for by pat@example.test, counts from 2026-12-15 21:00:00 UTC", text)


class TheCommandForWhatALeadAsks(unittest.TestCase):
    SOURCE = (PLATFORM / "bin" / "site-tree").read_text(encoding="utf-8")

    def test_the_host_reads_whose_addresses_are_its_own_from_its_settings(self):
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "platform.conf")
        self.addCleanup(lambda: (os.remove(path), os.rmdir(folder)))
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("DESK_SITE='desk.example.test'\nSIGN_IN_DOMAINS='Example.test, staff.example.test not_a_domain!'\n")
        self.assertEqual(command.sign_in_domains(path), ["example.test", "staff.example.test"])
        self.assertEqual(command.sign_in_domains(os.path.join(folder, "none")), [], "no setting is no domains, and nobody is named from the desk")

    def test_with_none_said_the_desks_door_says_whose_addresses_are_the_institutions_own(self):
        own = site_tree.own_domains
        self.assertEqual(own("DESK_OPEN_TO='example.test,partner.example.org'\nSIGN_IN_DOMAINS=''\n"), ["example.test", "partner.example.org"])
        self.assertEqual(own("DESK_OPEN_TO='any'\n"), [], "a door open to anyone the sign-in knows names no domain")
        self.assertEqual(own("DESK_OPEN_TO=''\n"), [])
        self.assertEqual(own("DESK_OPEN_TO='example.test,edu'\n"), [], "a door that does not read as a list of domains names none")
        self.assertEqual(own("DESK_OPEN_TO='example.test'\nSIGN_IN_DOMAINS='staff.example.test'\n"), ["staff.example.test"], "said outright, it alone speaks")
        self.assertEqual(own("DESK_OPEN_TO='example.test'\nSIGN_IN_DOMAINS='any'\n"), [], "and a word that is no domain is not a way round to the door")
        self.assertEqual(own(None), [])
        self.assertEqual(own("# SIGN_IN_DOMAINS='example.test'\nOTHER=1\n"), [])

    def test_what_comes_from_the_desk_says_who_asked_and_where(self):
        self.assertIn("What is asked from the desk says who asked and where", self.SOURCE)
        self.assertIn("site_tree.ask_to_name(tree, arguments.by, arguments.ask_name, arguments.on, now, sign_in_domains(),", self.SOURCE)
        self.assertIn("site_tree.unname_from_desk(tree, arguments.by, arguments.ask_unname, arguments.on, now)", self.SOURCE)
        self.assertIn("site_tree.cancel_naming(tree, arguments.ask_cancel, arguments.on, by=arguments.by.strip().lower(), now=now)", self.SOURCE)

    def test_nothing_the_desk_can_ask_makes_a_lead(self):
        desk = self.SOURCE[self.SOURCE.index("elif arguments.ask_name:"):self.SOURCE.index("elif arguments.name_due:")]
        self.assertNotIn("set_lead", desk)
        library = (PLATFORM / "bin" / "site_tree.py").read_text(encoding="utf-8")
        asked = library[library.index("def may_name("):library.index("# An institution's own list of its units")]
        self.assertNotIn("set_lead(", asked)
        self.assertNotIn("lead=True", asked)

    def test_each_is_one_change_at_a_time_and_refused_over_a_file_not_read_whole(self):
        asked = self.SOURCE[self.SOURCE.index("asked = ["):self.SOURCE.index("if len(asked) > 1")]
        for name in ('"cancel"', '"undo"', '"ask_name"', '"ask_unname"', '"ask_cancel"', '"name_due"'):
            self.assertIn(name, asked)

    def test_listing_what_was_named_from_the_desk_changes_nothing_and_undoing_needs_the_day(self):
        listing = self.SOURCE[self.SOURCE.index("if arguments.named_from_desk and not arguments.undo:"):self.SOURCE.index("    if asked:\n        try:")]
        self.assertNotIn("save(", listing)
        self.assertIn("--since and --undo go with --named-from-desk.", self.SOURCE)
        self.assertIn("Since which day?", self.SOURCE)

    def test_when_nobody_is_due_nothing_is_saved_or_written_down(self):
        self.assertLess(self.SOURCE.index("if not sentences:\n            return 0"), self.SOURCE.index("site_tree.save(tree)\n        for sentence in sentences:"))


class PeopleAreToldByMail(unittest.TestCase):
    """A name is an address nobody can check against a directory, so the person named and the leads over the unit are told."""

    NOW = "2026-12-14T21:00:00Z"
    SETTINGS = {"DESK_SITE": "desk.example.test", "SERVICE_NAME": "Research Sites", "SUPPORT_EMAIL": "help@example.test"}

    def led(self):
        tree = campus()
        site_tree.set_lead(tree, "dean@example.test", "eng", by="root", day="2026-12-14")
        site_tree.set_lead(tree, "pat@example.test", "ece", by="root", day="2026-12-14")
        site_tree.set_lead(tree, "other@example.test", "chem", by="root", day="2026-12-14")
        return tree

    def test_an_asking_from_the_desk_tells_the_person_and_the_other_leads_over_the_unit(self):
        tree = self.led()
        letters = tree_letters.asked(tree, self.SETTINGS, "pat@example.test", "sam@example.test", "ece", "tech", "2026-12-15T21:00:00Z")
        self.assertEqual([to for to, _, _ in letters], ["sam@example.test", "pat@example.test", "dean@example.test"],
                         "the lead who asked has a letter of their own, and a lead of another college has none")
        to, subject, words = letters[0]
        self.assertEqual(subject, "You are to be named on Electrical and Computer Engineering")
        for said in ("pat@example.test has asked for you to be named on Electrical and Computer Engineering (ece), for tech, on Research Sites.",
                     "You will be shown every site under it from 2026-12-15 at 21:00 UTC, when you sign in at https://desk.example.test/.",
                     "It waits a day on purpose.", "nothing checks an address against a directory",
                     "say so before then: to pat@example.test, or by replying to this message, which reaches the hosting team.  Either can take it back.",
                     "Someone named on a unit is one of the people who look after its sites."):
            self.assertIn(said, words)
        self.assertIn("It counts from 2026-12-15 at 21:00 UTC.", letters[2][2])
        self.assertIn("you can take it back before then at https://desk.example.test/", letters[2][2])

    def test_the_lead_who_asked_is_told_they_asked_so_an_ask_in_their_name_is_an_alarm(self):
        tree = self.led()
        to, subject, words = tree_letters.asked(tree, self.SETTINGS, "pat@example.test", "sam@example.test", "ece", "tech", "2026-12-15T21:00:00Z")[1]
        self.assertEqual((to, subject), ("pat@example.test", "You asked for sam@example.test to be named on Electrical and Computer Engineering"))
        for said in ("You asked, at the desk, for sam@example.test to be named on Electrical and Computer Engineering (ece), for tech.",
                     "It counts from 2026-12-15 at 21:00 UTC.", "If you did not, somebody has asked in your name.",
                     "Take it back at https://desk.example.test/, and tell the hosting team at once by replying to this message: the desk may not be safe."):
            self.assertIn(said, words)
        bare = tree_letters.asked(tree, {}, "pat@example.test", "sam@example.test", "ece", "", "2026-12-15T21:00:00Z")[1][2]
        self.assertIn("Take it back, and tell the hosting team at once: the desk may not be safe.", bare, "no desk address and no reply are made up")

    def test_someone_asking_to_help_is_told_to_the_units_leads_and_their_note_never_is(self):
        tree = self.led()
        letters = tree_letters.wants_to_help(tree, self.SETTINGS, "sam@example.test", "ece")
        self.assertEqual(sorted(to for to, _, _ in letters), ["dean@example.test", "pat@example.test"])
        to, subject, words = letters[0]
        self.assertEqual(subject, "Someone asks to help look after Electrical and Computer Engineering")
        for said in ("sam@example.test has signed in at https://desk.example.test/ and asked to be named on Electrical and Computer Engineering (ece), on Research Sites.",
                     "Nothing changes until someone says yes", "You are sent one of these in a day at most."):
            self.assertIn(said, words)
        self.assertEqual(tree_letters.wants_to_help(tree, self.SETTINGS, "pat@example.test", "ece")[0][0], "dean@example.test", "nobody is written to about their own ask")
        source = (PLATFORM / "bin" / "tree_letters.py").read_text(encoding="utf-8")
        signature = source[source.index("def wants_to_help("):source.index("def named(")]
        self.assertNotIn("note", signature.split('"""')[0], "what the person wrote is not handed to the letter at all")

    def test_a_letter_makes_no_promise_the_host_cannot_keep(self):
        tree = self.led()
        bare = tree_letters.asked(tree, {}, "pat@example.test", "sam@example.test", "ece", "", "2026-12-15T21:00:00Z")[0][2]
        self.assertIn("on the web hosting service.", bare)
        self.assertIn(", when you sign in.", bare, "no desk address is made up")
        self.assertIn("say so before then: to pat@example.test or to the hosting team.", bare, "no reply is promised where nobody reads one")
        self.assertNotIn("for ,", bare)
        source = (PLATFORM / "bin" / "tree_letters.py").read_text(encoding="utf-8")
        for never in ("change nothing", "read only", "read-only", "cannot change"):
            self.assertNotIn(never, source, "someone named on a unit can ask for a hold; a letter does not say otherwise")

    def test_the_hosting_teams_own_naming_counts_at_once_and_says_so(self):
        tree = self.led()
        (to, subject, words), = tree_letters.named(tree, self.SETTINGS, "sam@example.test", "ece", "web")
        self.assertEqual((to, subject), ("sam@example.test", "You are named on Electrical and Computer Engineering"))
        self.assertIn("The hosting team has named you on Electrical and Computer Engineering (ece), for web, on Research Sites.", words)
        self.assertIn("You are shown every site under it from now, when you sign in at https://desk.example.test/.", words)
        self.assertNotIn("a day", words)
        self.assertIn(", and you lead there.  Someone named", tree_letters.named(tree, self.SETTINGS, "sam@example.test", "ece", "", leads_too=True)[0][2])

    def test_a_take_back_and_a_take_off_are_told_too(self):
        tree = self.led()
        back = tree_letters.taken_back(tree, self.SETTINGS, "sam@example.test", "ece", "pat@example.test", "dean@example.test")
        self.assertEqual([to for to, _, _ in back], ["sam@example.test", "pat@example.test"], "the lead who asked hears it was taken back")
        self.assertIn("dean@example.test has taken that back before it counted", back[0][2])
        self.assertIn("named on Electrical and Computer Engineering (ece), and has taken that back", tree_letters.taken_back(tree, self.SETTINGS, "sam@example.test", "ece", "pat@example.test", "pat@example.test")[0][2])
        self.assertIn("the hosting team has taken that back", tree_letters.taken_back(tree, self.SETTINGS, "sam@example.test", "ece", "pat@example.test", "")[0][2])
        off = tree_letters.taken_off(tree, self.SETTINGS, "kim@example.test", "ece", "pat@example.test")
        self.assertEqual([to for to, _, _ in off], ["kim@example.test", "dean@example.test"])
        self.assertIn("pat@example.test has taken you off Electrical and Computer Engineering (ece)", off[0][2])
        self.assertIn("the hosting team keeps who was taken off", off[1][2])

    def test_no_line_of_a_letter_begins_with_from(self):
        tree = self.led()
        letters = (tree_letters.asked(tree, self.SETTINGS, "pat@example.test", "sam@example.test", "ece", "tech", "2026-12-15T21:00:00Z")
                   + tree_letters.named(tree, self.SETTINGS, "sam@example.test", "ece", "web", leads_too=True)
                   + tree_letters.taken_back(tree, self.SETTINGS, "sam@example.test", "ece", "pat@example.test", "")
                   + tree_letters.taken_off(tree, self.SETTINGS, "kim@example.test", "ece", "pat@example.test"))
        self.assertGreaterEqual(len(letters), 6)
        for to, _, words in letters:
            for line in words.splitlines():
                self.assertFalse(line.startswith("From "), "mail in transit marks such a line with a '>': %r" % line)

    def test_every_subject_is_one_line_the_mail_tool_takes(self):
        tree = self.led()
        tree["nodes"]["ece"]["name"] = "E" * site_tree.NAME_LIMIT
        letters = (tree_letters.asked(tree, self.SETTINGS, "pat@example.test", "s" * 150 + "@example.test", "ece", "tech", "2026-12-15T21:00:00Z")
                   + tree_letters.taken_off(tree, self.SETTINGS, "s" * 150 + "@example.test", "ece", "pat@example.test"))
        for _, subject, words in letters:
            self.assertLessEqual(len(subject), 200)
            self.assertNotIn("\n", subject)
            self.assertTrue(words.endswith("\n"))

    def test_a_letter_not_sent_is_said_and_never_stops_the_change(self):
        class Sent:
            def __init__(self, code, why=""):
                self.returncode, self.stderr = code, why
        letters = [("a@example.test", "s", "w"), ("b@example.test", "s", "w")]
        handed = []
        self.assertEqual(command.tell(letters, send=lambda to, subject, words: handed.append(to) or Sent(0)),
                         ["Told by mail: a@example.test, b@example.test."])
        self.assertEqual(handed, ["a@example.test", "b@example.test"], "one person at a time, so one address refused stops nobody else's")
        self.assertEqual(command.tell(letters, send=lambda *_: Sent(3)),
                         ["Nobody was told by mail: this host has no mail relay.  Tell them yourself."])
        mixed = command.tell(letters, send=lambda to, *_: Sent(0) if to.startswith("a") else Sent(4, "Not sent: b@example.test is outside the domains"))
        self.assertEqual(mixed[0], "Told by mail: a@example.test.")
        self.assertIn("NOT told by mail, so tell them yourself: b@example.test (Not sent: b@example.test is outside the domains)", mixed[1])
        self.assertEqual(command.tell([]), [])

    def test_the_command_tells_after_the_change_is_kept_and_writes_down_whom(self):
        source = (PLATFORM / "bin" / "site-tree").read_text(encoding="utf-8")
        self.assertLess(source.index("site_tree.save(tree)\n        for sentence in sentences:"), source.index("for sentence in tell(letters, kind=kind"))
        told = source[source.index("for sentence in tell(letters, kind=kind"):source.index("for word in site_tree.labels(tree):")]
        self.assertIn("record(sentence, by)", told)
        self.assertIn('"--to=" + to, "--subject=" + subject', source, "an address or a subject is never read as an option")
        for call in ("tree_letters.asked(tree, host_settings(), one[\"by\"], person, where,", "tree_letters.taken_off(tree, host_settings(), person, where,",
                     "tree_letters.taken_back(tree, host_settings(), person, where, asker, \"\")",
                     "tree_letters.named(tree, host_settings(), person, where,"):
            self.assertIn(call, source)
        self.assertIn("if fresh:\n                    letters = tree_letters.named(", source, "changing a label is not a naming, and tells nobody")

    def test_the_host_reads_its_settings_as_they_were_written(self):
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "platform.conf")
        self.addCleanup(lambda: (os.remove(path), os.rmdir(folder)))
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("# a comment\nDESK_SITE='desk.example.test'\nSERVICE_NAME='Research Sites'\nSUPPORT_EMAIL=''\n")
        self.assertEqual(command.host_settings(path), {"DESK_SITE": "desk.example.test", "SERVICE_NAME": "Research Sites", "SUPPORT_EMAIL": ""})
        self.assertEqual(command.host_settings(os.path.join(folder, "none")), {})


if __name__ == "__main__":
    unittest.main()
