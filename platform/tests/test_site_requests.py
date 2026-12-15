"""Requests for a new site (platform/bin/site_requests.py): written down, read by a person, answered."""

import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLATFORM / "bin"))
import site_requests  # noqa: E402
import site_tree  # noqa: E402

SAM, PAT, LEE = "sam@example.edu", "pat@example.edu", "lee@example.edu"
NOW = "2026-12-08T09:00:00Z"


def asked(data=None, **changes):
    data = site_requests.empty() if data is None else data
    fields = dict(by=SAM, kind="static", name="Coastal Sediments Group", unit="geo", owner=PAT, helper="", note="Replacing an old site.", now=NOW)
    fields.update(changes)
    return data, site_requests.ask(data, **fields)


class Asking(unittest.TestCase):
    def test_a_request_is_written_down_and_waits(self):
        data, made = asked()
        self.assertEqual((made["id"], made["status"], made["by"], made["owner"]), ("R1", "waiting", SAM, PAT))
        self.assertEqual(asked(data)[1]["id"], "R2")

    def test_with_nobody_named_the_site_will_be_the_askers_own(self):
        self.assertEqual(asked(owner="")[1]["owner"], SAM)

    def test_every_typed_word_is_kept_plain_and_short(self):
        _, made = asked(name="  The <b>Allard</b>\n Lab\x00\x1b[31m ", note="x" * 2000, unit="College\tof  Arts")
        self.assertEqual(made["name"], "The <b>Allard</b> Lab [31m")
        self.assertEqual(len(made["note"]), site_requests.NOTE_LIMIT)
        self.assertEqual(made["unit"], "College of Arts")

    def test_what_is_refused(self):
        for changes in (dict(kind="multisite"), dict(kind=None), dict(name=""), dict(name="ab"), dict(owner="not an address"),
                        dict(owner="<!--@x.y"), dict(helper="nope"), dict(by="nobody")):
            with self.assertRaises(site_requests.Refused, msg=changes):
                asked(**changes)

    def test_one_person_has_only_so_many_waiting(self):
        data = site_requests.empty()
        for _ in range(site_requests.OPEN_PER_PERSON):
            asked(data)
        with self.assertRaises(site_requests.Refused):
            asked(data)
        self.assertEqual(asked(data, by=LEE)[1]["by"], LEE)

    def test_someone_who_asks_for_others_is_not_held_to_a_few_of_their_own(self):
        data = site_requests.empty()
        for _ in range(site_requests.OPEN_PER_PERSON + 4):
            asked(data, for_others=True)
        self.assertEqual(len(data["requests"]), site_requests.OPEN_PER_PERSON + 4)
        with self.assertRaises(site_requests.Refused, msg="and the same person, asking as themselves, still is"):
            asked(data)

    def test_the_day_count_holds_for_someone_who_asks_for_others_too(self):
        data = site_requests.empty()
        for _ in range(site_requests.PER_DAY):
            asked(data, for_others=True)
        with self.assertRaises(site_requests.Refused):
            asked(data, for_others=True)

    def test_a_reference_is_the_askers_words_kept_plain_and_short(self):
        _, made = asked(ref="  HELP-20417\x1b[31m <b> " + "9" * 80)
        self.assertEqual(made["ref"][:21], "HELP-20417 [31m <b> 9")
        self.assertEqual(len(made["ref"]), site_requests.REF_LIMIT)
        self.assertEqual(asked()[1]["ref"], "", "most requests have none")

    def test_a_request_written_before_there_were_references_still_reads(self):
        data, made = asked()
        old = dict(made)
        del old["ref"]
        kept, dropped = site_requests.tidy({"next": 2, "requests": [old]})
        self.assertEqual((dropped, kept["requests"][0]["ref"]), ([], ""))

    def test_only_so_many_a_day_for_the_whole_host(self):
        data = site_requests.empty()
        for number in range(site_requests.PER_DAY):
            asked(data, by="p%d@example.edu" % number)
        with self.assertRaises(site_requests.Refused):
            asked(data, by=LEE)
        self.assertEqual(asked(data, by=LEE, now="2026-12-09T09:00:00Z")[1]["at"][:10], "2026-12-09")


class Answering(unittest.TestCase):
    def test_a_question_needs_words_and_an_approval_does_not(self):
        data, made = asked()
        with self.assertRaises(site_requests.Refused):
            site_requests.answer(data, "R1", "question", "", NOW)
        said = site_requests.answer(data, "R1", "question", "Which college?", NOW)
        self.assertIn("we have a question", said)
        self.assertEqual((made["status"], made["answer"]), ("question", "Which college?"))
        site_requests.answer(data, "R1", "approved", "", NOW)
        self.assertEqual(made["status"], "approved")

    def test_made_names_the_site_and_ends_it(self):
        data, made = asked()
        with self.assertRaises(site_requests.Refused):
            site_requests.answer(data, "R1", "made", "", NOW, site="not a site")
        site_requests.answer(data, "R1", "made", "", NOW, site="sediments.geo.example.edu")
        self.assertEqual((made["status"], made["site"]), ("made", "sediments.geo.example.edu"))
        with self.assertRaises(site_requests.Refused):
            site_requests.answer(data, "R1", "declined", "Changed our minds.", NOW)

    def test_there_is_no_answering_a_request_that_is_not_there_or_back_to_waiting(self):
        data, _ = asked()
        for identifier, status in (("R9", "approved"), ("R1", "waiting"), ("R1", "deleted")):
            with self.assertRaises(site_requests.Refused):
                site_requests.answer(data, identifier, status, "x", NOW)


class AnsweringAQuestion(unittest.TestCase):
    def asked_a_question(self):
        data, made = asked()
        site_requests.answer(data, "R1", "question", "Which generator will you use?", NOW)
        return data, made

    def test_the_asker_answers_and_it_waits_for_a_person_again(self):
        data, made = self.asked_a_question()
        said = site_requests.reply(data, "R1", SAM, "  Zensical,\n as you <b>suggest</b>. ", "2026-12-08T10:00:00Z")
        self.assertIn("waiting for the hosting team again", said)
        self.assertEqual((made["status"], made["reply"], made["replied"]), ("waiting", "Zensical, as you <b>suggest</b>.", "2026-12-08T10:00:00Z"))
        self.assertEqual(made["answer"], "Which generator will you use?", "the question stays beside its answer")

    def test_so_does_whoever_the_site_will_belong_to_and_nobody_else(self):
        data, _ = self.asked_a_question()
        with self.assertRaises(site_requests.Refused):
            site_requests.reply(data, "R1", LEE, "Me too.", NOW)
        site_requests.reply(data, "R1", PAT, "Zensical.", NOW)

    def test_only_while_a_question_is_open(self):
        data, _ = asked()
        with self.assertRaises(site_requests.Refused):
            site_requests.reply(data, "R1", SAM, "Hello?", NOW)
        site_requests.answer(data, "R1", "declined", "No.", NOW)
        with self.assertRaises(site_requests.Refused):
            site_requests.reply(data, "R1", SAM, "Please?", NOW)

    def test_an_answer_is_words_of_a_bounded_length_about_a_request_that_is_there(self):
        data, _ = self.asked_a_question()
        for identifier, say in (("R1", ""), ("R1", "   "), ("R1", "x" * 601), ("R9", "Hello."), ("--all", "Hello."), (None, "Hello."), ("R1", None)):
            with self.assertRaises(site_requests.Refused, msg=(identifier, say)):
                site_requests.reply(data, identifier, SAM, say, NOW)

    def test_a_new_question_does_not_carry_the_answer_to_the_last(self):
        data, made = self.asked_a_question()
        site_requests.reply(data, "R1", SAM, "Zensical.", NOW)
        site_requests.answer(data, "R1", "question", "And who will keep it up?", NOW)
        self.assertEqual((made["reply"], made["replied"], made["status"]), ("", "", "question"))

    def test_it_is_kept_in_the_file(self):
        data, _ = self.asked_a_question()
        site_requests.reply(data, "R1", SAM, "Zensical.", "2026-12-08T10:00:00Z")
        import json
        again, dropped = site_requests.tidy(json.loads(json.dumps(data)))
        self.assertEqual((again["requests"][0]["reply"], again["requests"][0]["replied"], dropped), ("Zensical.", "2026-12-08T10:00:00Z", []))


class WhoIsShownWhat(unittest.TestCase):
    def test_the_asker_and_the_person_it_will_belong_to_see_it_and_nobody_else(self):
        data, _ = asked()
        asked(data, by=LEE, owner=LEE, name="Another Group")
        self.assertEqual([one["id"] for one in site_requests.of(data, SAM)], ["R1"])
        self.assertEqual([one["id"] for one in site_requests.of(data, PAT)], ["R1"])
        self.assertEqual([one["id"] for one in site_requests.of(data, LEE)], ["R2"])
        self.assertEqual(site_requests.of(data, "stranger@example.edu"), [])

    def test_the_hosting_team_sees_what_is_still_open_oldest_first(self):
        data, _ = asked()
        asked(data, by=LEE)
        site_requests.answer(data, "R1", "declined", "Not a research group.", NOW)
        self.assertEqual([one["id"] for one in site_requests.unanswered(data)], ["R2"])


class TheFile(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = os.path.join(self.folder.name, "requests.json")

    def test_it_is_written_for_root_alone_and_read_back(self):
        with site_requests.changing(self.path) as data:
            asked(data)
        self.assertEqual(stat.S_IMODE(os.stat(self.path).st_mode), 0o600)
        again, dropped = site_requests.load(self.path)
        self.assertEqual((again["requests"][0]["id"], again["next"], dropped), ("R1", 2, []))

    def test_a_file_that_cannot_be_read_is_never_written_over(self):
        Path(self.path).write_text("{ not json", encoding="utf-8")
        with self.assertRaises(site_requests.Unreadable):
            with site_requests.changing(self.path) as data:
                asked(data)
        self.assertEqual(Path(self.path).read_text(encoding="utf-8"), "{ not json")

    def test_an_entry_that_does_not_fit_stops_every_change(self):
        Path(self.path).write_text('{"requests": [{"id": "R1"}]}', encoding="utf-8")
        with self.assertRaises(site_requests.Unreadable):
            with site_requests.changing(self.path) as data:
                asked(data)

    def test_a_number_is_never_given_twice(self):
        with site_requests.changing(self.path) as data:
            asked(data)
            asked(data, by=LEE)
            data["requests"].pop()
        with site_requests.changing(self.path) as data:
            self.assertEqual(asked(data, by=LEE)[1]["id"], "R3")

    def test_a_refusal_saves_nothing(self):
        with self.assertRaises(site_requests.Refused):
            with site_requests.changing(self.path) as data:
                asked(data)
                asked(data, kind="nonsense")
        self.assertFalse(os.path.exists(self.path))


DEAN, KIM = "dean@example.edu", "kim@example.edu"


def led():
    """A college with one department: the dean leads the college, Pat leads the department, Lee leads another college."""
    tree = site_tree.empty()
    site_tree.set_node(tree, "eng", "College of Engineering")
    site_tree.set_node(tree, "ece", "Electrical and Computer Engineering", "eng")
    site_tree.set_node(tree, "cas", "College of Arts and Sciences")
    site_tree.set_lead(tree, DEAN, "eng", by="root", day="2026-12-01")
    site_tree.set_lead(tree, PAT, "ece", by="root", day="2026-12-01")
    site_tree.set_lead(tree, LEE, "cas", by="root", day="2026-12-01")
    return tree


class AskingToHelpAUnit(unittest.TestCase):
    """Someone who has signed in says they look after a unit's sites.  Nothing here names anyone."""

    def test_anyone_may_ask_of_any_unit_and_it_waits(self):
        data, tree = site_requests.empty(), led()
        made, replaced = site_requests.ask_help(data, SAM, " ECE ", "Tech", "I run the department's web pages.", NOW, tree)
        self.assertIsNone(replaced)
        self.assertEqual((made["kind"], made["status"], made["unit"], made["label"], made["name"], made["owner"]),
                         ("help", "waiting", "ece", "tech", "Electrical and Computer Engineering", SAM))
        self.assertEqual(site_requests.ask_help(site_requests.empty(), SAM, "top", "", "", NOW, tree)[0]["unit"], "top")
        self.assertEqual(site_requests.tidy(data), (data, []), "it is read back whole")
        self.assertEqual(tree["staff"].get("ece"), [PAT], "asking names nobody")

    def test_someone_already_on_a_site_is_sent_to_its_owner_or_the_hosting_team(self):
        data, tree = site_requests.empty(), led()
        with self.assertRaises(site_requests.Refused) as refused:
            site_requests.ask_help(data, SAM, "ece", "", "", NOW, tree, sites=["lab.ece.example.edu"])
        self.assertIn("ask its owner to add you", str(refused.exception))
        self.assertIn("the hosting team can name you", str(refused.exception))
        self.assertEqual(data["requests"], [], "nothing is kept, and nobody is told")

    def test_what_is_refused(self):
        tree = led()
        for changes in (dict(by="not an address"), dict(unit="nowhere"), dict(unit=""), dict(unit=None), dict(label="two words"),
                        dict(label="<b>"), dict(note="x" * 301), dict(now="today")):
            fields = dict(by=SAM, unit="ece", label="", note="", now=NOW)
            fields.update(changes)
            data = site_requests.empty()
            with self.assertRaises(site_requests.Refused, msg=changes):
                site_requests.ask_help(data, tree=tree, **fields)
            self.assertEqual(data["requests"], [])
        with self.assertRaises(site_requests.Refused, msg="someone named there already has nothing to ask"):
            site_requests.ask_help(site_requests.empty(), PAT, "ece", "", "", NOW, tree)
        with self.assertRaises(site_requests.Refused, msg="the door for a site does not take this kind"):
            asked(kind="help")

    def test_one_is_open_at_a_time_and_asking_again_replaces_it_quietly(self):
        data, tree = site_requests.empty(), led()
        first, _ = site_requests.ask_help(data, SAM, "ece", "", "", NOW, tree)
        second, replaced = site_requests.ask_help(data, SAM, "cas", "", "", NOW, tree)
        self.assertIs(replaced, first)
        self.assertEqual((first["status"], second["status"]), ("withdrawn", "waiting"))
        self.assertEqual(site_requests.asked_unit(data, SAM), "cas")
        self.assertEqual([one["id"] for one in site_requests.asking(data, tree, PAT)], [], "the lead of the first unit no longer has it")
        site_requests.ask_help(data, SAM, "eng", "", "", NOW, tree)
        with self.assertRaises(site_requests.Refused, msg="three in a day, so walking the tree is slow"):
            site_requests.ask_help(data, SAM, "ece", "", "", NOW, tree)
        site_requests.ask_help(data, SAM, "ece", "", "", "2026-12-09T09:00:00Z", tree)

    def test_it_takes_nothing_from_the_requests_for_sites_and_they_take_nothing_from_it(self):
        data, tree = site_requests.empty(), led()
        site_requests.ask_help(data, SAM, "ece", "", "", NOW, tree)
        for _ in range(site_requests.OPEN_PER_PERSON):
            asked(data)
        with self.assertRaises(site_requests.Refused):
            asked(data)
        self.assertEqual(site_requests.asked_unit(data, SAM), "ece")
        data = site_requests.empty()
        for count in range(site_requests.HELP_PER_DAY):
            site_requests.ask_help(data, "p%d@example.edu" % count, "ece", "", "", NOW, tree)
        with self.assertRaises(site_requests.Refused):
            site_requests.ask_help(data, SAM, "ece", "", "", NOW, tree)
        asked(data)

    def test_a_note_is_kept_plain_and_a_wrong_entry_in_the_file_is_said(self):
        data, tree = site_requests.empty(), led()
        made, _ = site_requests.ask_help(data, SAM, "ece", "", "  I <b>run</b>\n the pages\x00 ", NOW, tree)
        self.assertEqual(made["note"], "I <b>run</b> the pages")
        for wrong in (dict(unit="Not A Code"), dict(label="two words"), dict(answered_by="Pat@Example.edu"), dict(counts="tomorrow"),
                      dict(status="question")):
            raw = {"next": 2, "requests": [dict(made, **wrong)]}
            kept, dropped = site_requests.tidy(raw)
            self.assertEqual((kept["requests"], len(dropped)), ([], 1), wrong)
        site = asked()[1]
        self.assertEqual(site_requests.tidy({"next": 2, "requests": [dict(site, status="other")]})[1], ["a request could not be read"],
                         "only a request to help ends as 'a site instead'")


class AnsweringSomeoneWhoAskedToHelp(unittest.TestCase):
    """Yes, no, or a site of their own.  Who may say it is decided here; a lead's yes waits in the tree."""

    def waiting(self, by=SAM, unit="ece", label="tech"):
        data, tree = site_requests.empty(), led()
        made, _ = site_requests.ask_help(data, by, unit, label, "", NOW, tree)
        return data, tree, made

    def test_a_leads_yes_is_approved_and_says_when_it_counts(self):
        data, tree, made = self.waiting()
        self.assertEqual([one["id"] for one in site_requests.asking(data, tree, PAT)], ["R1"])
        self.assertEqual([one["id"] for one in site_requests.asking(data, tree, DEAN)], ["R1"], "a lead of the college over it too")
        self.assertEqual(site_requests.asking(data, tree, LEE), [], "not a lead of another college")
        one = site_requests.answer_help(data, "R1", "yes", NOW, tree, by=PAT, label="web")
        self.assertEqual((one["status"], one["answered_by"], one["counts"], one["label"]), ("approved", PAT, "2026-12-09T09:00:00Z", "web"))
        self.assertNotIn(SAM, tree["staff"].get("ece", []), "nothing here names anyone")
        self.assertEqual(site_requests.asked_unit(data, SAM), "ece", "still only asked, until the day is over")
        with self.assertRaises(site_requests.Refused, msg="a yes is waiting; one thing at a time"):
            site_requests.ask_help(data, SAM, "cas", "", "", "2026-12-08T10:00:00Z", tree)
        self.assertIs(site_requests.help_named(data, SAM, "ece", "2026-12-09T09:05:00Z"), one)
        self.assertEqual(one["status"], "made")
        self.assertEqual(site_requests.asked_unit(data, SAM), "")

    def test_the_hosting_teams_yes_counts_at_once(self):
        data, tree, _ = self.waiting()
        one = site_requests.answer_help(data, "R1", "yes", NOW, tree)
        self.assertEqual((one["status"], one["answered_by"], one["counts"], one["label"]), ("made", "", "", "tech"))

    def test_no_and_a_site_of_their_own_close_it_with_no_words(self):
        for answer, status in (("no", "declined"), ("other", "other")):
            data, tree, _ = self.waiting()
            one = site_requests.answer_help(data, "R1", answer, NOW, tree, by=DEAN)
            self.assertEqual((one["status"], one["answer"], one["answered_by"]), (status, "", DEAN))
            self.assertEqual(site_requests.asked_unit(data, SAM), "")
            with self.assertRaises(site_requests.Refused):
                site_requests.answer_help(data, "R1", "yes", NOW, tree, by=DEAN)
            site_requests.ask_help(data, SAM, "ece", "", "", NOW, tree)

    def test_who_may_not_answer(self):
        for by in (LEE, KIM, "not an address", ""):
            data, tree, _ = self.waiting()
            with self.assertRaises(site_requests.Refused, msg=by):
                site_requests.answer_help(data, "R1", "yes", NOW, tree, by=by)
        data, tree, _ = self.waiting(by=PAT, unit="eng", label="")
        self.assertEqual([one["id"] for one in site_requests.asking(data, tree, DEAN)], ["R1"])
        data, tree, _ = self.waiting(by=DEAN, unit="ece", label="")
        self.assertEqual(site_requests.asking(data, tree, DEAN), [], "their own asking is not theirs to answer")
        with self.assertRaises(site_requests.Refused, msg="a lead over the unit cannot say yes to themselves beneath it"):
            site_requests.answer_help(data, "R1", "yes", NOW, tree, by=DEAN)
        site_requests.answer_help(data, "R1", "yes", NOW, tree, by=PAT)

    def test_what_else_is_refused(self):
        data, tree, _ = self.waiting()
        for changes in (dict(answer="maybe"), dict(identifier="R9"), dict(identifier="../x"), dict(now="soon"), dict(label="two words")):
            fields = dict(identifier="R1", answer="yes", now=NOW, by=PAT, label=None)
            fields.update(changes)
            with self.assertRaises(site_requests.Refused, msg=changes):
                site_requests.answer_help(data, tree=tree, **fields)
        self.assertEqual(data["requests"][0]["status"], "waiting")
        site_tree.add_staff(tree, SAM, "ece")
        with self.assertRaises(site_requests.Refused, msg="already named there"):
            site_requests.answer_help(data, "R1", "yes", NOW, tree, by=PAT)
        del tree["nodes"]["ece"]
        with self.assertRaises(site_requests.Refused, msg="the unit is gone"):
            site_requests.answer_help(data, "R1", "yes", NOW, tree)
        _, site = asked(data)
        with self.assertRaises(site_requests.Refused):
            site_requests.answer_help(data, site["id"], "yes", NOW, led(), by=PAT)
        with self.assertRaises(site_requests.Refused, msg="the answers for a site do not fit a request to help"):
            site_requests.answer(data, "R1", "approved", "", NOW)

    def test_a_yes_taken_back_in_the_tree_ends_the_request_as_a_no(self):
        data, tree, _ = self.waiting()
        site_requests.answer_help(data, "R1", "yes", NOW, tree, by=PAT)
        self.assertIsNone(site_requests.help_let_go(data, SAM, "cas", NOW), "another unit's is not this one")
        one = site_requests.help_let_go(data, SAM, "ece", "2026-12-08T12:00:00Z")
        self.assertEqual((one["status"], one["answered"]), ("declined", "2026-12-08T12:00:00Z"))
        self.assertIsNone(site_requests.help_named(data, SAM, "ece", NOW))

    def test_nothing_here_names_anyone_or_writes_to_the_tree(self):
        source = (PLATFORM / "bin" / "site_requests.py").read_text(encoding="utf-8")
        for never in ("add_staff", "set_lead", "ask_to_name", "site_tree.save", "name_those_due"):
            self.assertNotIn(never, source, "a yes is carried to the tree by whoever called")


if __name__ == "__main__":
    unittest.main()
