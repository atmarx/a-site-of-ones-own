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


if __name__ == "__main__":
    unittest.main()
