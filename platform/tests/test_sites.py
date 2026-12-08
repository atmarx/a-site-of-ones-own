"""The question-asking front door to the other tools (platform/bin/sites)."""

import importlib.machinery
import importlib.util
import re
import contextlib
import io
import unittest
from pathlib import Path
from unittest import mock

BIN = Path(__file__).resolve().parents[1] / "bin"
_loader = importlib.machinery.SourceFileLoader("sites_tool", str(BIN / "sites"))
_spec = importlib.util.spec_from_loader("sites_tool", _loader)
tool = importlib.util.module_from_spec(_spec)
_loader.exec_module(tool)


def names(commands):
    return [Path(command[0]).name for command in commands]


class EveryPlanRunsARealTool(unittest.TestCase):
    def plans(self):
        return [
            tool.plan_look("sites"), tool.plan_look("stale"), tool.plan_look("people"), tool.plan_look("held"),
            tool.plan_look("off"), tool.plan_look("night"), tool.plan_look("site", "a.example.test"),
            tool.plan_look("ready"), tool.plan_look("backups"), tool.plan_look("key"),
            tool.plan_export("a.example.test"),
            tool.plan_add_site("a.unit.example.test", "unit_a", "A Lab", "pat@example.test", "Pat", "/tmp/x"),
            tool.plan_person("a.example.test", "add", "pat@example.test", "editor", "Pat"),
            tool.plan_standing("a.example.test", "owner", "pat@example.test", "Pat", "pat@campus.example.test"),
            tool.plan_standing("a.example.test", "approver", "sam@example.test"),
            tool.plan_standing("a.example.test", "proposer", "lee@example.test", "Lee"),
            tool.plan_take_off("a.example.test", "lee@example.test"),
            tool.plan_person("a.example.test", "remove", "pat@example.test"),
            tool.plan_person("a.example.test", "password", "pat@example.test"),
            tool.plan_rename("a.example.test", "b.example.test"),
            tool.plan_hold("a.example.test", "hold", "why"), tool.plan_hold("a.example.test", "close", "why"),
            tool.plan_hold("a.example.test", "release"),
            tool.plan_remove("a.example.test", "a.example.test"),
            tool.plan_switch("plugin", "some-plugin", "why"), tool.plan_switch("theme", "some-theme", lift=True),
            tool.plan_check(), tool.plan_check(True),
        ]

    def test_every_command_is_a_tool_that_exists_in_this_directory(self):
        for commands in self.plans():
            for command in commands:
                if command[0] == "rm":
                    continue
                self.assertTrue(Path(command[0]).is_file(), command[0])
                self.assertEqual(Path(command[0]).parent, BIN)

    def test_every_option_it_passes_is_one_the_tool_knows(self):
        for commands in self.plans():
            for command in commands:
                if command[0] == "rm":
                    continue
                source = Path(command[0]).read_text(encoding="utf-8")
                for word in command[1:]:
                    if word.startswith("--"):
                        self.assertIn(word, source, "%s does not know %s" % (Path(command[0]).name, word))

    def test_it_does_nothing_itself(self):
        source = (BIN / "sites").read_text(encoding="utf-8")
        for forbidden in ("virtualmin create-domain", "delete-domain", "/usr/local/bin/wp", "open(", "write_text", "os.remove", "shutil"):
            self.assertNotIn(forbidden, source)


class WhatEachChoiceRuns(unittest.TestCase):
    def test_a_new_site_builds_its_starter_pages_first_and_arrives_as_drafts(self):
        commands = tool.plan_add_site("a.unit.example.test", "unit_a", "A Lab", "pat@example.test", "Pat Example", "/tmp/build")
        self.assertEqual(names(commands), ["md2blocks.py", "new-site", "rm"])
        self.assertEqual(commands[2], ["rm", "-r", "/tmp/build"], "the built pages are cleared away afterwards")
        self.assertEqual(commands[0][2], "/tmp/build")
        create = commands[1]
        self.assertEqual(create[create.index("--content") + 1], "/tmp/build")
        self.assertIn("--drafts", create)
        self.assertEqual(create[create.index("--owner-name") + 1], "Pat Example")
        self.assertNotIn("--public", create, "a new site is not opened to search engines by default")

    def test_a_new_site_with_no_owner_and_no_starter_pages_is_one_command(self):
        commands = tool.plan_add_site("a.unit.example.test", "unit_a", "A Lab")
        self.assertEqual(names(commands), ["new-site"])
        self.assertNotIn("--owner", commands[0])
        self.assertNotIn("--content", commands[0])

    def test_a_new_site_placed_under_a_unit_says_so_to_the_tool_that_makes_it(self):
        commands = tool.plan_add_site("a.unit.example.test", "unit_a", "A Lab", under="eng")
        self.assertEqual(commands[-1][-2:], ["--under", "eng"])
        self.assertNotIn("--under", tool.plan_add_site("a.unit.example.test", "unit_a", "A Lab")[-1])

    def test_an_account_that_lands_on_a_unit_is_not_asked_where_it_goes(self):
        with mock.patch.object(tool, "misfit", return_value=""), mock.patch("builtins.print"), \
                mock.patch("builtins.input", side_effect=AssertionError("nothing to ask")):
            self.assertEqual(tool.ask_where("unit_a"), "")

    def test_an_account_in_no_unit_the_host_has_is_asked_where_until_a_real_unit_is_named(self):
        said = []
        with mock.patch.object(tool, "misfit", return_value="The account chme_a puts the site in the unit chme, and this "
                               "host's tree of units has no chme.  `site-tree` shows the units there are.  If the site belongs"), \
                mock.patch.object(tool, "is_node", side_effect=lambda code: code == "chem"), \
                mock.patch("builtins.print", side_effect=lambda *words: said.append(" ".join(str(word) for word in words))), \
                mock.patch("builtins.input", side_effect=["Not A Code", "chme", "chem"]):
            self.assertEqual(tool.ask_where("chme_a"), "chem")
        self.assertTrue(any("has no chme" in line for line in said))
        self.assertTrue(any("There is no unit chme" in line for line in said))

    def test_asking_the_tree_reads_and_never_changes(self):
        with mock.patch.object(tool.subprocess, "run") as run:
            run.return_value.returncode, run.return_value.stderr = 1, "No place for it.\n"
            self.assertEqual(tool.misfit("chme_a"), "No place for it.")
            run.return_value.returncode = 2          # the tree could not be asked: the tool that makes the site has the last word
            self.assertEqual(tool.misfit("chme_a"), "")
        for call in run.call_args_list:
            self.assertEqual(call.args[0][1], "--account-fits")

    def test_the_account_suggested_puts_the_unit_first(self):
        self.assertEqual(tool.suggest_account("alpha.chem.example.edu"), "chem_alpha")
        self.assertEqual(tool.suggest_account("big-lab.chem.example.edu"), "chem_big_lab")
        self.assertEqual(tool.suggest_account("example.edu"), "")
        self.assertEqual(tool.suggest_account("9lab.chem.example.edu"), "chem_9lab")
        self.assertEqual(tool.suggest_account("lab.9unit.example.edu"), "", "an account cannot start with a digit")

    def test_removing_passes_on_what_was_typed_the_second_time_not_the_first(self):
        command = tool.plan_remove("a.example.test", "b.example.test")[0]
        self.assertEqual(command[1], "a.example.test")
        self.assertEqual(command[command.index("--confirm") + 1], "b.example.test",
                         "the tool must be the one to notice a mismatch")

    def test_a_hold_carries_its_reason_and_closing_is_asked_for_by_name(self):
        hold = tool.plan_hold("a.example.test", "hold", "a picture", "pat")[0]
        self.assertEqual(hold[hold.index("--reason") + 1], "a picture")
        self.assertEqual(hold[hold.index("--by") + 1], "pat")
        self.assertNotIn("--closed", hold)
        self.assertIn("--closed", tool.plan_hold("a.example.test", "close", "broken into")[0])
        self.assertEqual(tool.plan_hold("a.example.test", "release")[0][1:], ["a.example.test", "--release"])

    def test_checking_changes_nothing_unless_asked(self):
        self.assertIn("--check", tool.plan_check()[0])
        self.assertNotIn("--check", tool.plan_check(True)[0])

    def test_a_rename_keeps_the_old_address_unless_told_otherwise(self):
        self.assertNotIn("--drop-old-name", tool.plan_rename("a.example.test", "b.example.test")[0])
        self.assertIn("--drop-old-name", tool.plan_rename("a.example.test", "b.example.test", False)[0])


class WhatThePersonIsShown(unittest.TestCase):
    def test_the_command_shown_is_one_that_could_be_pasted(self):
        shown = tool.as_typed(tool.plan_hold("a.example.test", "hold", "it's a picture; replace it")[0])
        self.assertTrue(shown.startswith("sudo "))
        self.assertIn("'it'\"'\"'s a picture; replace it'", shown)


class Running(unittest.TestCase):
    def test_a_dry_run_shows_the_command_and_runs_nothing(self):
        with mock.patch.object(tool.subprocess, "run") as run, mock.patch("builtins.print") as shown:
            tool.Runner(dry_run=True).change(tool.plan_remove("a.example.test", "a.example.test"))
        run.assert_not_called()
        text = " ".join(str(call.args[0]) for call in shown.call_args_list if call.args)
        self.assertIn("remove-site", text)
        self.assertIn("dry run", text)

    def test_nothing_runs_without_a_yes(self):
        with mock.patch.object(tool.subprocess, "run") as run, mock.patch("builtins.print"), \
                mock.patch("builtins.input", return_value=""):
            tool.Runner().change(tool.plan_remove("a.example.test", "a.example.test"))
        run.assert_not_called()

    def test_a_failed_first_command_stops_the_second(self):
        failed = mock.Mock(returncode=1)
        with mock.patch.object(tool.subprocess, "run", return_value=failed) as run, mock.patch("builtins.print"), \
                mock.patch("builtins.input", return_value="y"):
            tool.Runner().change(tool.plan_add_site("a.unit.example.test", "unit_a", "A", starter_dir="/tmp/x"))
        self.assertEqual(run.call_count, 1)

    def test_looking_is_not_asked_about(self):
        with mock.patch.object(tool.subprocess, "run") as run, mock.patch("builtins.print"), \
                mock.patch("builtins.input", side_effect=AssertionError("looking must not ask")):
            tool.Runner().look(tool.plan_look("sites"))
        self.assertEqual(run.call_count, 1)


class Asking(unittest.TestCase):
    def test_q_goes_back_from_any_question(self):
        for answer in ("q", "quit", "back"):
            with mock.patch("builtins.input", return_value=answer), mock.patch("builtins.print"):
                with self.assertRaises(tool.Leave):
                    tool.ask("Anything")
                with self.assertRaises(tool.Leave):
                    tool.yes("Anything?")
                with self.assertRaises(tool.Leave):
                    tool.choose("Which?", [("a", "A")])

    def test_an_empty_answer_at_a_list_asks_again_instead_of_leaving(self):
        with mock.patch("builtins.input", side_effect=["", "7", "1"]), mock.patch("builtins.print"):
            self.assertEqual(tool.choose("Which?", [("a", "A"), ("b", "B")]), "a")

    def test_an_answer_that_does_not_fit_is_asked_again(self):
        with mock.patch("builtins.input", side_effect=["Not A Domain", "a.example.test"]), mock.patch("builtins.print"):
            self.assertEqual(tool.ask("Address", pattern=tool.DOMAIN), "a.example.test")

    def test_no_is_the_default_for_anything_that_changes_something(self):
        source = (BIN / "sites").read_text(encoding="utf-8")
        self.assertIn('if not yes("Run it?"):', source)
        self.assertTrue(re.search(r"def yes\(question, default=False\)", source))


class PeopleGoThroughTheRecord(unittest.TestCase):
    """Adding or removing an owner, an approver or a proposer changes the site and the record of who stands where together."""

    def test_an_owner_is_named_and_the_others_are_invited_by_the_tool_that_keeps_the_record(self):
        (owner,) = tool.plan_standing("a.example.test", "owner", "pat@example.test", "Pat", "pat@campus.example.test")
        self.assertEqual(Path(owner[0]).name, "site-access")
        self.assertEqual(owner[1:], ["a.example.test", "--owner", "pat@example.test", "--name", "Pat", "--eppn", "pat@campus.example.test"])
        (invited,) = tool.plan_standing("a.example.test", "proposer", "lee@example.test")
        self.assertEqual(invited[1:], ["a.example.test", "--invite", "lee@example.test", "--as", "proposer"])

    def test_someone_in_the_record_is_taken_off_through_it(self):
        (removed,) = tool.plan_take_off("a.example.test", "lee@example.test")
        self.assertEqual((Path(removed[0]).name, removed[1:]), ("site-access", ["a.example.test", "--take-off", "lee@example.test"]))

    class Asked:
        def __init__(self, stdout, returncode=0):
            self.stdout, self.returncode, self.calls = stdout, returncode, []

        def __call__(self, argv, **_):
            self.calls.append(argv)
            return self

    def test_what_someone_is_on_a_site_is_read_from_the_record_and_nothing_is_changed(self):
        record = self.Asked('{"a.example.test": {"pat@example.test": "owner", "lee@example.test": "proposer"}}')
        self.assertEqual(tool.standing("a.example.test", "Pat@Example.test ", run=record), "owner")
        self.assertEqual(tool.standing("a.example.test", "lee@example.test", run=record), "proposer")
        self.assertEqual(tool.standing("a.example.test", "nobody@example.test", run=record), "")
        self.assertTrue(all(call[1:] == ["a.example.test", "--json"] for call in record.calls))

    def test_a_record_that_cannot_be_read_is_nobody_and_not_an_error(self):
        for answer in (self.Asked("not json"), self.Asked("[]"), self.Asked("{}", returncode=1),
                       self.Asked('{"a.example.test": {"pat@example.test": "emperor"}}')):
            self.assertEqual(tool.standing("a.example.test", "pat@example.test", run=answer), "")

    def menu(self, answers, standing=""):
        ran = []
        real = (tool.pick_site, tool.choose, tool.ask, tool.standing)
        chosen, typed = iter(answers["choose"]), iter(answers["ask"])
        tool.pick_site = lambda *a, **k: "a.example.test"
        tool.choose = lambda *a, **k: next(chosen)
        tool.ask = lambda *a, **k: next(typed)
        tool.standing = lambda domain, email: standing

        class Runner:
            def change(self, commands, warning=""):
                ran.append((commands, warning))
        try:
            with contextlib.redirect_stdout(io.StringIO()) as said:
                tool.do_person(Runner())
        finally:
            tool.pick_site, tool.choose, tool.ask, tool.standing = real
        return ran, said.getvalue()

    def test_adding_an_approver_from_the_menu_runs_the_record_keeping_tool(self):
        ran, _ = self.menu({"choose": ["add", "approver"], "ask": ["sam@example.test", "Sam", ""]})
        ((commands, warning),) = ran
        self.assertEqual(commands[0][1:], ["a.example.test", "--invite", "sam@example.test", "--as", "approver", "--name", "Sam"])
        self.assertEqual(warning, "")

    def test_naming_an_owner_says_what_happens_to_the_one_before(self):
        ran, _ = self.menu({"choose": ["add", "owner"], "ask": ["pat@example.test", "", ""]})
        self.assertIn("stays on it as an approver", ran[0][1])

    def test_another_kind_of_account_is_still_possible_and_says_it_is_not_in_the_record(self):
        ran, _ = self.menu({"choose": ["add", "other", "subscriber"], "ask": ["web@example.test", "", ""]})
        ((commands, warning),) = ran
        self.assertEqual(Path(commands[0][0]).name, "site-sso")
        self.assertEqual(commands[0][1:], ["a.example.test", "--grant", "web@example.test", "--role", "subscriber"])
        self.assertIn("writes nothing in the record", warning)

    def test_removing_someone_the_record_knows_goes_through_the_record(self):
        ran, _ = self.menu({"choose": ["remove"], "ask": ["lee@example.test"]}, standing="proposer")
        self.assertEqual(Path(ran[0][0][0][0]).name, "site-access")
        self.assertIn("--take-off", ran[0][0][0])

    def test_removing_someone_the_record_does_not_know_still_removes_the_account(self):
        ran, _ = self.menu({"choose": ["remove"], "ask": ["old@example.test"]}, standing="")
        self.assertEqual((Path(ran[0][0][0][0]).name, ran[0][0][0][2]), ("site-sso", "--revoke"))

    def test_an_owner_is_not_removed_and_the_menu_says_what_to_do_first(self):
        ran, said = self.menu({"choose": ["remove"], "ask": ["pat@example.test"]}, standing="owner")
        self.assertEqual(ran, [])
        self.assertIn("a site always has one", said)
        self.assertIn("Name the new owner first", said)


if __name__ == "__main__":
    unittest.main()


class LookingAtBackups(unittest.TestCase):
    def test_the_two_looks_only_look(self):
        # Fetching, minting, printing the sheet and deriving a password are not looks,
        # and none of them is anywhere in the menu.
        self.assertEqual(tool.plan_look("backups"), [[tool.tool("backup-fetch"), "--list"]])
        self.assertEqual(tool.plan_look("key"), [[tool.tool("backup-key"), "status"]])
        source = (Path(tool.tool("sites"))).read_text(encoding="utf-8")
        for word in ('"sheet"', '"mint"', '"derive"', '"install"'):
            self.assertNotIn(word, source, word)
