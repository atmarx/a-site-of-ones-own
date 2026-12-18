"""The host counts the letters it writes after something asked at the desk (platform/bin/letter_count.py)."""

import datetime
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
import letter_count  # noqa: E402


def load(name):
    loader = importlib.machinery.SourceFileLoader(name.replace("-", "_"), str(PLATFORM / "bin" / name))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


NOW = datetime.datetime(2026, 12, 18, 12, 0, 0, tzinfo=datetime.timezone.utc)


class Sent:
    def __init__(self, code=0, why=""):
        self.returncode, self.stderr = code, why


class TheCount(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.file = os.path.join(self.folder.name, "state", "letters.json")
        self.handed = []

    def send(self, to, subject, words):
        self.handed.append(to)
        return Sent()

    def letter(self, to):
        return (to, "s", "w\n")

    def test_one_of_a_kind_to_one_person_in_a_day(self):
        first = letter_count.deliver([self.letter("sam@example.test")], self.send, kind=letter_count.ASKED, now=NOW, path=self.file)
        self.assertEqual(first, ["Told by mail: sam@example.test."])
        later = NOW + datetime.timedelta(hours=5)
        again = letter_count.deliver([self.letter("Sam@Example.test"), self.letter("kim@example.test")], self.send,
                                     kind=letter_count.ASKED, now=later, path=self.file)
        self.assertEqual(self.handed, ["sam@example.test", "kim@example.test"], "the second to the same person was never handed over")
        self.assertEqual(again[0], "Told by mail: kim@example.test.")
        self.assertIn("Held back and not sent: Sam@Example.test (they were sent one of the same kind within a day).", again[1])
        self.assertIn("the morning report will say so", again[1])
        self.assertEqual(letter_count.held_back(later, self.file), [("sam@example.test", "asked", "day")])
        self.assertTrue(letter_count.told("sam@example.test", letter_count.ASKED, later, self.file))
        self.assertFalse(letter_count.told("sam@example.test", letter_count.TAKEN_BACK, later, self.file), "another kind is another letter")
        letter_count.deliver([self.letter("sam@example.test")], self.send, kind=letter_count.TAKEN_BACK, now=later, path=self.file)
        self.assertEqual(self.handed[-1], "sam@example.test")

    def test_a_day_later_the_person_can_be_written_to_again(self):
        letter_count.deliver([self.letter("sam@example.test")], self.send, kind=letter_count.HELP, now=NOW, path=self.file)
        tomorrow = NOW + datetime.timedelta(hours=24, seconds=1)
        self.assertFalse(letter_count.told("sam@example.test", letter_count.HELP, tomorrow, self.file))
        self.assertEqual(letter_count.deliver([self.letter("sam@example.test")], self.send, kind=letter_count.HELP, now=tomorrow, path=self.file),
                         ["Told by mail: sam@example.test."])
        self.assertEqual(len(letter_count.load(tomorrow, self.file)), 1, "the file keeps a day and no more")

    def test_so_many_an_hour_across_the_whole_host_and_the_rest_are_held(self):
        many = [self.letter("p%d@example.test" % number) for number in range(letter_count.PER_HOUR + 3)]
        said = letter_count.deliver(many, self.send, kind=letter_count.ASKED, now=NOW, path=self.file)
        self.assertEqual(len(self.handed), letter_count.PER_HOUR)
        self.assertIn("Held back and not sent: p40@example.test (the host had sent its 40 letters for the hour); p41@example.test", said[1])
        self.assertEqual([why for _, _, why in letter_count.held_back(NOW, self.file)], ["hour"] * 3)
        other = letter_count.deliver([self.letter("new@example.test")], self.send, kind=letter_count.TAKEN_OFF,
                                     now=NOW + datetime.timedelta(minutes=30), path=self.file)
        self.assertIn("Held back", other[0], "the hour's count is of every kind together")
        after = letter_count.deliver([self.letter("new@example.test")], self.send, kind=letter_count.TAKEN_OFF,
                                     now=NOW + datetime.timedelta(minutes=61), path=self.file)
        self.assertEqual(after, ["Told by mail: new@example.test."])

    def test_a_held_letter_is_not_counted_as_sent(self):
        letter_count.save([{"at": "2026-12-18T11:00:00Z", "to": "sam@example.test", "kind": "asked", "held": "hour"}], self.file)
        self.assertEqual(letter_count.may(letter_count.load(NOW, self.file), "sam@example.test", "asked", NOW), "")

    def test_what_the_hosting_team_does_at_the_host_is_not_counted(self):
        letters = [self.letter("sam@example.test")] * 3
        self.assertEqual(letter_count.deliver(letters, self.send), ["Told by mail: sam@example.test, sam@example.test, sam@example.test."])
        self.assertEqual(letter_count.deliver(letters, self.send, kind="named", now=NOW, path=self.file),
                         ["Told by mail: sam@example.test, sam@example.test, sam@example.test."], "a kind that is not the desk's is not counted")
        self.assertFalse(os.path.exists(self.file))

    def test_a_host_with_no_relay_tells_nobody_and_counts_nothing(self):
        said = letter_count.deliver([self.letter("sam@example.test")], lambda *_: Sent(3), kind=letter_count.ASKED, now=NOW, path=self.file)
        self.assertEqual(said, ["Nobody was told by mail: this host has no mail relay.  Tell them yourself."])
        self.assertFalse(os.path.exists(self.file))

    def test_a_letter_that_failed_is_said_and_is_not_counted_against_the_person(self):
        said = letter_count.deliver([self.letter("sam@example.test")], lambda *_: Sent(4, "Not sent: outside the domains\n"),
                                    kind=letter_count.ASKED, now=NOW, path=self.file)
        self.assertEqual(said, ["NOT told by mail, so tell them yourself: sam@example.test (Not sent: outside the domains)."])
        self.assertFalse(letter_count.told("sam@example.test", letter_count.ASKED, NOW, self.file))

    def test_the_file_is_roots_alone_and_a_bad_one_is_read_as_empty(self):
        letter_count.deliver([self.letter("sam@example.test")], self.send, kind=letter_count.ASKED, now=NOW, path=self.file)
        self.assertEqual(stat.S_IMODE(os.stat(self.file).st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(os.stat(os.path.dirname(self.file)).st_mode), 0o700)
        with open(self.file, "w", encoding="utf-8") as handle:
            json.dump({"letters": [{"at": "never", "to": "sam@example.test", "kind": "asked"}, {"at": "2026-12-18T11:59:00Z", "to": "not an address", "kind": "asked"},
                                   {"at": "2026-12-18T11:59:00Z", "to": "sam@example.test", "kind": "a word of the desk's"}, "words", 7,
                                   {"at": "2026-12-19T11:59:00Z", "to": "sam@example.test", "kind": "asked"}]}, handle)
        self.assertEqual(letter_count.load(NOW, self.file), [], "a time that cannot be read, no address, an unknown kind and a time to come are all passed over")
        with open(self.file, "w", encoding="utf-8") as handle:
            handle.write("{not json")
        self.assertEqual(letter_count.load(NOW, self.file), [])

    def test_a_count_that_cannot_be_written_is_said(self):
        blocked = os.path.join(self.folder.name, "a-file")
        Path(blocked).write_text("x", encoding="utf-8")
        said = letter_count.deliver([self.letter("sam@example.test")], self.send, kind=letter_count.ASKED, now=NOW, path=os.path.join(blocked, "letters.json"))
        self.assertEqual(said[0], "Told by mail: sam@example.test.")
        self.assertIn("The count of letters could not be written", said[1])


class WhereItIsUsed(unittest.TestCase):
    def test_the_trees_command_counts_only_what_was_asked_at_the_desk(self):
        source = (PLATFORM / "bin" / "site-tree").read_text(encoding="utf-8")
        for flag, kind in (("arguments.ask_name:", "letter_count.ASKED"), ("arguments.ask_unname:", "letter_count.TAKEN_OFF"), ("arguments.ask_cancel:", "letter_count.TAKEN_BACK")):
            branch = source[source.index("elif " + flag):]
            self.assertIn("kind = " + kind, branch[:branch.index("elif ", 5)])
        self.assertEqual(source.count("kind = letter_count."), 3, "naming, leading and cancelling at the host are the hosting team's own")
        self.assertIn("tell(letters, kind=kind, now=", source)

    def test_someone_told_of_a_naming_today_is_not_named_again_from_the_desk_today(self):
        source = (PLATFORM / "bin" / "site-tree").read_text(encoding="utf-8")
        branch = source[source.index("elif arguments.ask_name:"):source.index("elif arguments.ask_unname:")]
        self.assertLess(branch.index("letter_count.told(person, letter_count.ASKED"), branch.index("site_tree.ask_to_name("),
                        "refused before anyone is put on the waiting list: a naming nobody was told of is no check")

    def test_the_morning_report_says_who_was_not_told(self):
        report = load("last-night")
        self.assertEqual(report.letters_part([]), [])
        lines = report.letters_part([("sam@example.test", "asked", "day"), ("kim@example.test", "help", "hour")])
        self.assertEqual(lines[0], "Letters the host did not send")
        self.assertIn("  2 letter(s) that follow something asked at the desk were held back in the last day.", lines)
        self.assertIn("  1 of them were over the hour's limit.  That many asks in an hour is worth a look:", lines)
        self.assertIn("  not told: sam@example.test, about a naming asked for at the desk (they were sent one of the same kind within a day)", lines)
        self.assertIn("  not told: kim@example.test, about someone asking to help look after a unit (the host had sent its 40 letters for the hour)", lines)
        many = report.letters_part([("p%d@example.test" % number, "asked", "day") for number in range(14)])
        self.assertEqual(many[-1], "  and 4 more.")
        self.assertNotIn("worth a look", "\n".join(many))


if __name__ == "__main__":
    unittest.main()
