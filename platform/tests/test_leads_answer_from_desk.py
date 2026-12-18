"""What a lead does from the desk about the people named on their units: an answer, a yes taken back, someone taken off."""
import datetime
import importlib.machinery
import importlib.util
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
REPO = PLATFORM.parent
sys.path.insert(0, str(PLATFORM / "bin"))
import letter_count  # noqa: E402
import site_requests  # noqa: E402
import site_tree  # noqa: E402
import tree_letters  # noqa: E402


def load(name):
    loader = importlib.machinery.SourceFileLoader(name.replace("-", "_") + "_for_leads_answer", str(PLATFORM / "bin" / name))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
    loader.exec_module(module)
    return module


desk = load("desk-refresh")

MAY, LEE, SAM, PAT, KIT, NED = ("may@example.edu", "lee@example.edu", "sam@example.edu", "pat@example.edu", "kit@example.edu",
                                "ned@example.edu")
ACCOUNTS = {MAY: {"login": "may", "roles": ["subscriber"], "name": "May Okafor"},
            LEE: {"login": "lee", "roles": ["subscriber"], "name": "Lee Brandt"},
            SAM: {"login": "sam", "roles": ["subscriber"], "name": ""},
            PAT: {"login": "pat", "roles": ["subscriber"], "name": "Pat Quill"},
            KIT: {"login": "kit", "roles": ["subscriber"], "name": "Kit Moran"}}
NOW = datetime.datetime(2026, 12, 14, 9, 0, 0, tzinfo=datetime.timezone.utc)
STAMP = "2026-12-14T09:00:00Z"
SETTINGS = {"DESK_SITE": "desk.example.edu", "SERVICE_NAME": "Research Web Hosting", "SUPPORT_EMAIL": "web@example.edu"}


def tree():
    """Science over Geology and Chemistry.  May leads Science; Pat leads Chemistry; Kit is named on Geology by the hosting team."""
    kept = site_tree.empty()
    kept["nodes"]["sci"] = {"name": "College of Science", "parent": site_tree.TOP}
    kept["nodes"]["geo"] = {"name": "Geology", "parent": "sci"}
    kept["nodes"]["chem"] = {"name": "Chemistry", "parent": "sci"}
    site_tree.set_lead(kept, MAY, "sci", by="root", day="2026-03-02", label="web")
    site_tree.set_lead(kept, PAT, "chem", by="root", day="2026-03-02")
    site_tree.add_staff(kept, KIT, "geo", label="tech", by="root", day="2026-09-01")
    return kept


def ran(code=0, out="", err=""):
    return types.SimpleNamespace(returncode=code, stdout=out, stderr=err)


class ALeadAnswersSomeoneWhoAskedToHelp(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.requests = os.path.join(self.folder.name, "requests.json")
        with site_requests.changing(self.requests) as data:
            site_requests.ask_help(data, LEE, "geo", "comms", "I run the department's pages.", STAMP, tree())
            site_requests.ask(data, SAM, "static", "Coastal Sediments Group", "geo", SAM, "", "", STAMP)
        self.commands = []

    def run(self, result=None):
        def runner(command):
            self.commands.append(command)
            return result or ran(0, "asked\n")
        return runner

    def answer(self, answer, by=MAY, identifier="R1", results=(), result=None, **more):
        request = dict({"action": "help-answer", "by": by, "request": identifier, "answer": answer}, **more)
        return desk.take_help_answer(request, tree(), ACCOUNTS, list(results), NOW, path=self.requests, run=self.run(result))

    def kept(self, identifier="R1"):
        return site_requests.find(site_requests.load(self.requests)[0], identifier)

    def test_a_yes_names_nobody_and_hands_the_tree_a_naming_that_waits_a_day(self):
        one, refusal = self.answer("yes", label="comms")
        self.assertEqual(refusal, "")
        self.assertEqual((one["status"], one["answered_by"], one["counts"]), ("approved", MAY, "2026-12-15T09:00:00Z"))
        self.assertEqual(self.kept()["status"], "approved")
        self.assertEqual(self.commands, [[str(PLATFORM / "bin" / "site-tree"), "--ask-name", LEE, "--on", "geo", "--by", MAY,
                                          "--they-asked", "--from-desk", "--label=comms"]])

    def test_the_lead_may_give_another_word_or_none_and_nothing_else_is_carried(self):
        self.answer("yes", label="Web", note="ignore me", who="x@example.org", on="chem")
        self.assertEqual(self.commands[0][-1], "--label=web")
        self.assertNotIn("chem", self.commands[0])
        self.commands.clear()
        with site_requests.changing(self.requests) as data:
            site_requests.ask_help(data, NED, "geo", "tech", "", STAMP, tree())
        self.answer("yes", identifier="R3", label="")
        self.assertEqual(self.commands[0][-1], "--from-desk")
        self.assertEqual(self.kept("R3")["label"], "")

    def test_a_yes_the_tree_would_not_take_changes_nothing(self):
        before = Path(self.requests).read_text(encoding="utf-8")
        one, refusal = self.answer("yes", result=ran(1, "", "lee@example.edu was told of a naming within the past day.\n"))
        self.assertEqual((one, refusal), (None, "lee@example.edu was told of a naming within the past day."))
        self.assertEqual(Path(self.requests).read_text(encoding="utf-8"), before)
        one, refusal = self.answer("yes", result=ran(2, "", "Traceback: /root/secret\n"))
        self.assertEqual(refusal, "the yes could not be written down, so the request still waits; the hosting team has been told")
        self.assertEqual(self.kept()["status"], "waiting")

    def test_a_no_and_a_site_instead_close_it_and_run_nothing(self):
        one, _ = self.answer("no", label="comms")
        self.assertEqual((one["status"], one["answered_by"], one["counts"], self.commands), ("declined", MAY, "", []))
        with site_requests.changing(self.requests) as data:
            site_requests.ask_help(data, NED, "chem", "", "", STAMP, tree())
        one, _ = self.answer("other", by=PAT, identifier="R3")
        self.assertEqual((one["status"], one["answered_by"], self.commands), ("other", PAT, []))

    def test_whoever_may_not_answer_is_told_the_same_whatever_the_number_is(self):
        said = set()
        for by, identifier in ((PAT, "R1"), (KIT, "R1"), (MAY, "R2"), (MAY, "R99"), (MAY, "r1; rm"), (MAY, None)):
            one, refusal = self.answer("yes", by=by, identifier=identifier)
            self.assertIsNone(one)
            said.add(refusal)
        self.assertEqual(said, {desk.NO_SUCH_ASK})
        self.assertEqual((self.commands, self.kept()["status"]), ([], "waiting"))

    def test_nobody_answers_their_own_and_nobody_answers_twice(self):
        with site_requests.changing(self.requests) as data:
            site_requests.ask_help(data, MAY, "geo", "", "", STAMP, tree())
        one, refusal = self.answer("yes", identifier="R3")
        self.assertEqual((one, self.commands), (None, []))
        self.assertIn("Nobody answers their own request", refusal)
        self.answer("no")
        one, refusal = self.answer("yes")
        self.assertEqual((one, self.commands), (None, []))
        self.assertIn("already answered", refusal)

    def test_it_takes_an_account_on_the_desk_one_of_three_words_and_twenty_an_hour(self):
        self.assertEqual(self.answer("yes", by="stranger@example.edu")[1], "nobody with that address may ask for this")
        self.assertEqual(self.answer("maybe")[1], "an answer is yes, no, or a site of their own instead")
        self.assertEqual(desk.take_help_answer("yes", tree(), ACCOUNTS, [], NOW, path=self.requests)[1], "the request could not be read")
        done = [{"at": "2026-12-14T08:30:00Z", "action": "help-answer", "outcome": "done"}] * desk.HELP_ANSWERS_PER_HOUR
        self.assertIn("the limit for the whole host", self.answer("no", results=done)[1])
        self.assertEqual(self.answer("no", results=done[1:] + [{"at": "2026-12-14T07:30:00Z", "action": "help-answer", "outcome": "done"}])[1], "")
        self.assertEqual(self.commands, [])

    def test_what_became_of_it_is_personal_and_counted(self):
        for action in desk.TEAM_ACTIONS:
            self.assertIn(action, desk.PERSONAL_ACTIONS)
            self.assertIn(action, desk.LIMITED_ACTIONS)


class ALeadTakesBackOrTakesOff(unittest.TestCase):
    def judge(self, action, by=MAY, on="geo", who=KIT, results=()):
        return desk.judge_undoing({"action": action, "by": by, "on": on, "who": who}, tree(), ACCOUNTS, list(results), NOW)

    def test_each_is_the_trees_own_command_one_word_an_argument(self):
        tool = str(PLATFORM / "bin" / "site-tree")
        self.assertEqual(self.judge("unname"), ([tool, "--ask-unname", KIT, "--on", "geo", "--by", MAY, "--from-desk"], ""))
        self.assertEqual(self.judge("cancel-naming", who=" Lee@Example.edu "),
                         ([tool, "--ask-cancel", LEE, "--on", "geo", "--by", MAY, "--from-desk"], ""))

    def test_what_could_never_be_carried_out_is_refused_here(self):
        self.assertEqual(self.judge("unname", by=PAT)[1], "only a lead of that unit, or of a unit over it, does this")
        self.assertEqual(self.judge("unname", by=KIT)[1], "only a lead of that unit, or of a unit over it, does this")
        self.assertEqual(self.judge("unname", by="stranger@example.edu")[1], "nobody with that address may ask for this")
        self.assertEqual(self.judge("unname", on="--load")[1], "there is no such unit on this host")
        self.assertEqual(self.judge("unname", on="phys")[1], "there is no such unit on this host")
        self.assertEqual(self.judge("unname", who="--undo")[1], "say whom, by the address they sign in with")
        self.assertEqual(self.judge("name")[1], "the request could not be read")

    def test_twenty_an_hour_between_them(self):
        done = [{"at": "2026-12-14T08:30:00Z", "action": "unname", "outcome": "done"}] * 10 \
            + [{"at": "2026-12-14T08:40:00Z", "action": "cancel-naming", "outcome": "done"}] * 10
        self.assertIn("the limit for the whole host", self.judge("cancel-naming", results=done)[1])
        self.assertEqual(self.judge("cancel-naming", results=done[1:])[1], "")


class TheDayIsOver(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.requests = os.path.join(self.folder.name, "requests.json")
        self.tree = tree()
        with site_requests.changing(self.requests) as data:
            site_requests.ask_help(data, LEE, "geo", "comms", "", STAMP, self.tree)
            site_requests.answer_help(data, "R1", site_requests.YES, STAMP, self.tree, by=MAY)
        site_tree.ask_to_name(self.tree, MAY, LEE, "geo", STAMP, ["example.edu"], label="comms")
        self.commands = []

    def settle(self, now, result=None, after=None):
        def runner(command):
            self.commands.append(command)
            return result or ran(0, "lee@example.edu is now named on geo (comms), asked for by may@example.edu from the desk on 2026-12-14.\n")
        return desk.settle_namings(self.tree, now, path=self.requests, run=runner, load_tree=lambda: (after or self.tree, []))

    def status(self):
        return site_requests.load(self.requests)[0]["requests"][0]["status"]

    def test_before_the_day_is_over_nothing_is_run_and_the_yes_still_waits(self):
        kept, said = self.settle(NOW + datetime.timedelta(hours=23, minutes=59))
        self.assertEqual((said, self.commands, self.status()), ([], [], "approved"))
        self.assertIs(kept, self.tree)

    def test_when_it_is_over_the_tree_names_them_and_the_request_is_done(self):
        named = tree()
        site_tree.ask_to_name(named, MAY, LEE, "geo", STAMP, ["example.edu"], label="comms")
        site_tree.name_those_due(named, "2026-12-15T09:00:00Z")
        kept, said = self.settle(NOW + datetime.timedelta(hours=24), after=named)
        self.assertEqual(self.commands, [[str(PLATFORM / "bin" / "site-tree"), "--name-due", "--from-desk"]])
        self.assertIs(kept, named)
        self.assertEqual(said[-1], "R1: lee@example.edu, who asked to help look after geo, is named there now")
        self.assertEqual(self.status(), "made")

    def test_a_yes_taken_back_ends_the_request_as_a_no(self):
        site_tree.cancel_naming(self.tree, LEE, "geo")
        kept, said = self.settle(NOW + datetime.timedelta(hours=1))
        self.assertEqual(self.commands, [])
        self.assertEqual(said, ["R1: lee@example.edu, who asked to help look after geo, is not waiting to be named there any more, "
                                "so the request ends as a no"])
        self.assertEqual(self.status(), "declined")
        self.assertEqual(self.settle(NOW + datetime.timedelta(hours=2))[1], [])

    def test_a_tree_that_would_not_name_leaves_everyone_waiting_and_says_so(self):
        kept, said = self.settle(NOW + datetime.timedelta(hours=25), result=ran(1, "", "no"))
        self.assertTrue(said[0].startswith("PROBLEM: those whose day of waiting is over could not be named"))
        self.assertEqual(self.status(), "approved")

    def test_the_requests_follow_the_tree_and_only_a_yes_that_waits_is_touched(self):
        data = site_requests.load(self.requests)[0]
        site_requests.ask_help(data, NED, "chem", "", "", STAMP, self.tree)
        self.assertEqual(site_requests.settle_help(data, self.tree, STAMP), [])
        self.tree["staff"]["geo"].append(LEE)
        self.assertEqual([(one["id"], what) for one, what in site_requests.settle_help(data, self.tree, STAMP)], [("R1", "named")])
        self.assertEqual([one["status"] for one in data["requests"]], ["made", "waiting"])


class AfterADeskWasBrokenInto(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.requests = os.path.join(self.folder.name, "requests.json")
        kept = tree()
        with site_requests.changing(self.requests) as data:
            site_requests.ask_help(data, NED, "chem", "", "", "2026-12-09T09:00:00Z", kept)
            site_requests.ask_help(data, LEE, "geo", "comms", "", STAMP, kept)
            site_requests.ask_help(data, SAM, "geo", "", "", STAMP, kept)
            site_requests.answer_help(data, "R3", site_requests.YES, STAMP, kept, by=MAY)
            site_requests.ask_help(data, "ola@example.edu", "chem", "", "", STAMP, kept)
            site_requests.answer_help(data, "R4", site_requests.NO, STAMP, kept, by=PAT)
            site_requests.ask(data, SAM, "static", "Coastal Sediments Group", "geo", SAM, "", "", STAMP)
        self.tool = load("site-tree")

    def statuses(self):
        return [one["status"] for one in site_requests.load(self.requests)[0]["requests"]]

    def test_listing_shows_who_asked_since_the_day_and_changes_nothing(self):
        before = Path(self.requests).read_text(encoding="utf-8")
        self.assertEqual(self.tool.asks_since("2026-12-10", path=self.requests),
                         ["asking  lee@example.edu to help on geo, asked on 2026-12-14 (R2, waiting)",
                          "asking  sam@example.edu to help on geo, asked on 2026-12-14 (R3, approved)"])
        self.assertEqual(Path(self.requests).read_text(encoding="utf-8"), before)

    def test_the_undo_closes_each_one_still_open_since_the_day_and_nothing_else(self):
        said = self.tool.asks_since("2026-12-10", "2026-12-16T08:00:00Z", path=self.requests)
        self.assertEqual([sentence.split(":")[0] for sentence in said], ["R2", "R3"])
        self.assertIn("The request was closed as a no; they can ask again.", said[0])
        self.assertEqual(self.statuses(), ["waiting", "declined", "declined", "declined", "waiting"],
                         "one asked before the day, one already answered and a request for a site are left")
        self.assertEqual(self.tool.asks_since("2026-12-10", "2026-12-16T08:00:00Z", path=self.requests), [])

    def test_a_list_that_cannot_be_read_is_said_and_never_guessed(self):
        Path(self.requests).write_text("{not json", encoding="utf-8")
        self.assertTrue(self.tool.asks_since("2026-12-10", path=self.requests)[0].startswith("LOOK: the requests for sites could not be read"))
        self.assertIn("are not closed", self.tool.asks_since("2026-12-10", "2026-12-16T08:00:00Z", path=self.requests)[0])
        with self.assertRaises(site_requests.Refused):
            site_requests.let_go_since(site_requests.empty(), "last week", STAMP)

    def test_the_trees_undo_carries_it_and_the_listing_shows_it(self):
        source = (PLATFORM / "bin" / "site-tree").read_text(encoding="utf-8")
        undo = source.split("said = site_tree.undo_from_desk(tree, arguments.since.strip())", 1)[1].split("elif ", 1)[0]
        self.assertIn("said = said + asks_since(arguments.since.strip(), now)", undo)
        listing = source.split("found = site_tree.named_from_desk(tree, arguments.since.strip())", 1)[1].split("return 0", 1)[0]
        self.assertIn("asks = asks_since(arguments.since.strip())", listing)


class WhatEachPersonIsShownOfTheTeam(unittest.TestCase):
    def setUp(self):
        self.tree = tree()
        site_tree.ask_to_name(self.tree, MAY, SAM, "geo", "2026-12-14T09:40:00Z", ["example.edu"], label="tech")
        self.tree["staff"]["chem"].append(NED)
        self.tree["about"].setdefault("chem", {})[NED] = {"by": PAT, "on": "2026-11-20", "via": "desk", "label": "tech"}
        self.data = site_requests.empty()
        site_requests.ask_help(self.data, LEE, "geo", "comms", "I run the department's pages.", STAMP, self.tree)
        site_requests.ask_help(self.data, "ola@example.edu", "chem", "", "", STAMP, self.tree)

    def team(self, address):
        return desk.team_of(address, self.tree, ACCOUNTS, asking=site_requests.asking(self.data, self.tree, address), mail=True)

    def test_someone_named_nowhere_has_none(self):
        self.assertEqual(self.team(LEE), {})
        self.assertEqual(self.team("stranger@example.org"), {})

    def test_someone_named_who_leads_nothing_is_told_where_and_who_their_lead_is_and_no_more(self):
        self.assertEqual(self.team(KIT), {"me": {"on": "geo", "label": "tech", "by": "the hosting team", "day": "2026-09-01"},
                                          "leads": [{"address": MAY, "name": "May Okafor", "on": "sci"}]})
        self.assertEqual(self.team(NED)["me"]["by"], PAT)
        self.assertEqual(self.team(NED)["leads"], [{"address": PAT, "name": "Pat Quill", "on": "chem"}])

    def test_a_lead_is_shown_everyone_on_their_units_and_beneath_with_who_named_them(self):
        team = self.team(MAY)
        self.assertEqual(team["lead"], {"on": "sci", "affirmed": "2026-03-02"})
        self.assertEqual((team["labels"], team["mail"]), (["tech", "web"], True))
        self.assertEqual([(one["on"], one["address"], one["by"], one.get("lead", False), one.get("via", "")) for one in team["named"]],
                         [("chem", NED, PAT, False, "desk"), ("chem", PAT, "the hosting team", True, ""),
                          ("geo", KIT, "the hosting team", False, ""), ("sci", MAY, "the hosting team", True, "")])
        self.assertEqual(team["named"][2], {"address": KIT, "name": "Kit Moran", "on": "geo", "label": "tech", "by": "the hosting team",
                                            "day": "2026-09-01"})
        self.assertNotIn("root", str(team))

    def test_a_lead_is_shown_each_yes_that_waits_and_each_person_asking_on_what_they_lead_over(self):
        team = self.team(MAY)
        self.assertEqual(team["waiting"], [{"address": SAM, "name": "sam", "on": "geo", "label": "tech", "by": MAY,
                                            "asked": "2026-12-14 09:40", "counts": "2026-12-15 09:40"}])
        self.assertEqual(team["asking"], [
            {"address": LEE, "name": "Lee Brandt", "id": "R1", "on": "geo", "label": "comms", "asked": "2026-12-14",
             "note": "I run the department's pages."},
            {"address": "ola@example.edu", "name": "", "id": "R2", "on": "chem", "label": "", "asked": "2026-12-14", "note": ""}])
        chemistry = self.team(PAT)
        self.assertEqual(([one["id"] for one in chemistry["asking"]], chemistry["waiting"]), (["R2"], []))
        self.assertEqual([one["address"] for one in chemistry["named"]], [NED, PAT])

    def test_the_page_of_each_carries_it_and_nobody_elses_page_does(self):
        whole = {"generated": "2026-12-14T09:00:00Z", "desk": "desk.example.edu", "sites": []}
        files = desk.pages(whole, self.tree, ACCOUNTS, requests=self.data, mail=False, door="", others=set(), domains=["example.edu"])
        viewers = {address: files[desk.person_file(address)]["viewer"] for address in ACCOUNTS}
        self.assertEqual((viewers[MAY]["address"], viewers[MAY]["team"]["lead"]["on"], viewers[MAY]["team"]["mail"]), (MAY, "sci", False))
        self.assertEqual(len(viewers[MAY]["team"]["asking"]), 2)
        self.assertEqual(sorted(viewers[KIT]["team"]), ["leads", "me"])
        for address in (LEE, SAM):
            self.assertNotIn("team", viewers[address])
            self.assertNotIn("address", viewers[address])
            self.assertNotIn(MAY, str(files[desk.person_file(address)]))

    def test_whoever_asked_is_told_who_said_yes_and_never_who_said_no(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "requests.json")
            site_requests.answer_help(self.data, "R1", site_requests.YES, STAMP, self.tree, by=MAY)
            site_requests.answer_help(self.data, "R2", site_requests.NO, STAMP, self.tree, by=PAT)
            site_requests.save(self.data, path)
            mine, _ = desk.asks_of(LEE, False, ACCOUNTS, path=path, waiting_listings=set())
            self.assertEqual((mine[0]["status"], mine[0]["answered_by"], mine[0]["counts"]), ("approved", "May Okafor", "2026-12-15 09:00"))
            theirs, _ = desk.asks_of("ola@example.edu", False, ACCOUNTS, path=path, waiting_listings=set())
            self.assertEqual((theirs[0]["status"], theirs[0]["answered_by"], theirs[0]["counts"]), ("declined", "A lead over Chemistry", ""))
            self.assertNotIn(PAT, str(theirs))
            self.assertNotIn("Pat Quill", str(theirs))


class TheLettersAboutALeadsAnswer(unittest.TestCase):
    def test_a_yes_is_written_to_the_person_the_lead_and_every_other_lead_over_the_unit(self):
        kept = tree()
        site_tree.set_lead(kept, NED, "geo", by="root", day="2026-03-02")
        letters = tree_letters.asked(kept, SETTINGS, MAY, LEE, "geo", "comms", "2026-12-15T09:00:00Z", they_asked=True)
        self.assertEqual([to for to, _, _ in letters], [LEE, MAY, NED])
        to_them, to_lead, to_other = (words for _, _, words in letters)
        self.assertIn("You signed in at https://desk.example.edu/ and asked to be named on Geology (geo)", to_them)
        self.assertIn("may@example.edu has said yes, for comms.", to_them)
        self.assertIn("from 2026-12-15 at 09:00 UTC", to_them)
        self.assertIn("If you did not ask, somebody has asked in your name.  Tell the hosting team at once by replying to this message", to_them)
        self.assertIn("If you did not, somebody has answered in your name.  Take it back at https://desk.example.edu/", to_lead)
        self.assertIn("lee@example.edu signed in and asked to be named on Geology (geo), for comms, and may@example.edu has said yes.", to_other)
        self.assertEqual(letters[0][1], "You asked to help look after Geology, and the answer is yes")

    def test_the_letters_for_a_lead_naming_someone_who_did_not_ask_are_as_they_were(self):
        letters = tree_letters.asked(tree(), SETTINGS, MAY, LEE, "geo", "", "2026-12-15T09:00:00Z")
        self.assertEqual(letters[0][1], "You are to be named on Geology")
        self.assertIn("has asked for you to be named", letters[0][2])

    def test_a_no_and_a_site_instead_go_to_the_person_alone_and_do_not_say_who(self):
        for answer, words in (("no", "The answer is no."), ("other", "thought you meant to ask for a site of your own")):
            letters = tree_letters.answered(tree(), SETTINGS, LEE, "geo", answer)
            self.assertEqual([to for to, _, _ in letters], [LEE])
            self.assertIn(words, letters[0][2])
            self.assertIn("If you never asked, somebody asked in your name: tell the hosting team.", letters[0][2])
            self.assertNotIn("may@", letters[0][2])

    def test_a_lead_told_that_someone_asks_is_told_they_can_answer_and_what_a_yes_does(self):
        words = tree_letters.wants_to_help(tree(), SETTINGS, LEE, "geo")[0][2]
        self.assertIn("You can answer at https://desk.example.edu/: yes, no, or that they meant to ask for a site of their own.", words)
        self.assertIn("A yes counts a day later", words)
        self.assertNotIn("tell the hosting team", words)
        self.assertIn("You can answer at the desk:", tree_letters.wants_to_help(tree(), {}, LEE, "geo")[0][2])

    def test_no_line_of_any_of_them_begins_with_from_and_the_answer_is_a_counted_kind(self):
        every = tree_letters.asked(tree(), SETTINGS, MAY, LEE, "geo", "comms", "2026-12-15T09:00:00Z", they_asked=True) \
            + tree_letters.answered(tree(), SETTINGS, LEE, "geo", "no") + tree_letters.answered(tree(), {}, LEE, "geo", "other")
        for _, subject, words in every:
            self.assertLessEqual(len(subject), tree_letters.SUBJECT_LIMIT)
            self.assertFalse([line for line in words.splitlines() if line.startswith("From")])
        self.assertIn(letter_count.ANSWERED, letter_count.KINDS)


class TheDoorsOnThePage(unittest.TestCase):
    def setUp(self):
        self.forms = (PLATFORM / "desk" / "forms.js").read_text(encoding="utf-8")
        self.page = (PLATFORM / "desk" / "dash.js").read_text(encoding="utf-8")
        self.php = (PLATFORM / "mu-plugin" / "research-web-hosting-desk.php").read_text(encoding="utf-8")
        self.tool = (PLATFORM / "bin" / "desk-refresh").read_text(encoding="utf-8")
        self.tree_tool = (PLATFORM / "bin" / "site-tree").read_text(encoding="utf-8")

    def test_the_page_draws_the_three_doors_and_the_script_sends_each(self):
        for drawn in ('data-ask="help-answer" data-request="', 'data-ask="cancel-naming" data-on="', 'data-ask="unname" data-on="',
                      'name="answer" value="yes"', 'name="answer" value="no"', 'name="answer" value="other"'):
            self.assertIn(drawn, self.page)
        self.assertIn("send( { what: 'help-answer', request: form.dataset.request, answer: pressed.value, "
                      "label: 'yes' === pressed.value ? word : '' } );", self.forms)
        self.assertIn("event.submitter && 'answer' === event.submitter.name", self.forms)
        self.assertIn("send( { what: ask, on: button.dataset.on, who: button.dataset.who } );", self.forms)
        self.assertIn("'unname' === ask || 'cancel-naming' === ask", self.forms)

    def test_taking_off_and_taking_back_are_pressed_twice(self):
        undoing = self.forms.split("'unname' === ask || 'cancel-naming' === ask", 1)[1].split("} );", 2)[0]
        self.assertLess(undoing.index("'yes' !== button.dataset.sure"), undoing.index("send("))

    def test_the_desk_writes_down_who_is_signed_in_and_types_no_address_for_an_answer(self):
        self.assertIn("'help', 'help-answer', 'unname', 'cancel-naming' ), true )", self.php)
        answering = self.php.split("if ( $answering ) {\n\t\t\t$request = array(", 1)[1].split(");", 1)[0]
        self.assertIn("'by'      => wp_get_current_user()->user_email", answering)
        for field in ("'who'", "'unit'", "'on'", "'note'"):
            self.assertNotIn(field, answering)
        undoing = self.php.split("if ( $undoing ) {\n\t\t\t$request = array(", 1)[1].split(");", 1)[0]
        self.assertIn("'by'     => wp_get_current_user()->user_email", undoing)
        self.assertNotIn("$_POST['by']", self.php)
        self.assertIn("in_array( $answer, array( 'yes', 'no', 'other' ), true )", self.php)

    def test_a_leads_yes_is_carried_out_only_as_a_naming_that_waits(self):
        answering = self.tool.split("def take_help_answer(", 1)[1].split("\ndef ", 1)[0]
        self.assertIn('"--ask-name"', answering)
        for at_once in ('"--staff"', '"--lead"', "add_staff", "set_lead"):
            self.assertNotIn(at_once, answering)
        # Nothing in the desk's program makes a lead, anywhere.
        self.assertNotIn('"--lead"', self.tool)
        self.assertNotIn("set_lead(", self.tool)

    def test_the_tree_says_they_asked_only_with_a_naming_asked_from_the_desk(self):
        self.assertIn('if arguments.they_asked and not arguments.ask_name:', self.tree_tool)
        self.assertIn("they_asked=arguments.they_asked", self.tree_tool)

    def test_every_run_names_whoever_is_due_before_the_pages_are_cut(self):
        main = self.tool.split("\ndef main():", 1)[1]
        self.assertLess(main.index("settle_namings(tree, "), main.index("write_pages(pages("))
        self.assertIn("if requests_only and not asked and not settled and age <= STALE_AFTER:", main)

    def test_whoever_asked_to_help_is_shown_the_answer_to_that_and_not_the_words_for_a_site(self):
        # Found on the home desk: a lead's yes was drawn as "the hosting team is making it", with no word of who or when.
        for earlier in ("} else if ( 'waiting' === a.status && 'help' !== a.kind ) {", "} else if ( 'approved' === a.status && 'help' !== a.kind ) {"):
            self.assertLess(self.page.index(earlier), self.page.index("} else if ( 'help' === a.kind ) {"))
        self.assertNotIn("} else if ( 'approved' === a.status ) {", self.page)
        self.assertNotIn("} else if ( 'waiting' === a.status ) {", self.page)
        self.assertIn("' said yes on ' + esc( a.answered ) + '.  It counts from ' + esc( a.counts ) + ' UTC", self.page)
        # Also found there: someone named and then taken off was still told "You are named".  A request says what was done.
        self.assertIn("You were named on ' + esc( unitName( a.unit ) )", self.page)
        self.assertNotIn("You are named on ' + esc( unitName( a.unit ) ) + '.  Its sites are on this page.", self.page)

    def test_a_day_the_host_never_kept_is_left_out_and_not_printed_as_nothing(self):
        # Found on the home desk: someone named before days were kept read "You are named on ..., since ."
        for guarded in ("( t.me.day ? ', since ' + esc( t.me.day ) : '' )", "( p.day ? ', ' + esc( p.day ) : '' )",
                        "( t.lead.affirmed ? ', affirmed ' + esc( t.lead.affirmed ) : '' )"):
            self.assertIn(guarded, self.page)
        old = site_tree.empty()
        old["nodes"]["geo"] = {"name": "Geology", "parent": site_tree.TOP}
        old["staff"]["geo"] = [KIT]
        self.assertEqual(desk.team_of(KIT, old, ACCOUNTS), {"me": {"on": "geo", "label": "", "by": "the hosting team", "day": ""}})

    def test_the_page_has_words_for_each_thing_asked(self):
        for words in ("'help-answer': 'An answer to someone who asked to help'", "unname: 'Taking someone off a unit'",
                      "'cancel-naming': 'Taking back a yes'"):
            self.assertIn(words, self.page)
        self.assertEqual(self.page, (REPO / "design" / "dash" / "dash.js").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
