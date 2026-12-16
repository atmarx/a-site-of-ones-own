"""Root's own record of every first sign-in the desk tells it about (platform/bin/desk_hellos.py)."""

import datetime
import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLATFORM / "bin"))
import desk_hellos  # noqa: E402

DESK = (PLATFORM / "bin" / "desk-refresh").read_text(encoding="utf-8")
TREE = (PLATFORM / "bin" / "site-tree").read_text(encoding="utf-8")
MODULE = (PLATFORM / "bin" / "desk_hellos.py").read_text(encoding="utf-8")


def at(day, hour=9):
    return datetime.datetime(2026, 12, day, hour, 0, 2, tzinfo=datetime.timezone.utc)


class WrittenDown(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.log = os.path.join(self.folder.name, "log", "hellos.log")

    def lines(self):
        with open(self.log, encoding="utf-8") as handle:
            return [json.loads(line) for line in handle.read().splitlines()]

    def test_a_hello_is_kept_with_roots_own_time_and_the_desks_as_its_word(self):
        self.assertEqual(desk_hellos.hear(" Pat@Example.EDU ", "2026-12-15T09:00:00Z", at(15), self.log), "pat@example.edu")
        self.assertEqual(self.lines(), [{"heard": "2026-12-15T09:00:02Z", "by": "pat@example.edu", "said": "2026-12-15T09:00:00Z"}])

    def test_the_file_is_roots_alone_and_only_ever_added_to(self):
        desk_hellos.hear("pat@example.edu", "", at(15), self.log)
        desk_hellos.hear("sam@example.edu", "", at(16), self.log)
        self.assertEqual(stat.S_IMODE(os.stat(self.log).st_mode), 0o600)
        self.assertEqual([one["by"] for one in self.lines()], ["pat@example.edu", "sam@example.edu"])
        self.assertIn("os.O_APPEND | os.O_NOFOLLOW", MODULE)
        for never in ('"w"', "os.O_TRUNC", "os.replace", "os.remove", "os.unlink", "truncate"):
            self.assertNotIn(never, MODULE)

    def test_a_link_left_where_the_record_goes_is_not_written_through(self):
        os.mkdir(os.path.dirname(self.log))
        elsewhere = os.path.join(self.folder.name, "elsewhere")
        os.symlink(elsewhere, self.log)
        with self.assertRaises(OSError):
            desk_hellos.hear("pat@example.edu", "", at(15), self.log)
        self.assertFalse(os.path.exists(elsewhere))

    def test_one_that_names_nobody_is_written_down_as_that(self):
        for nobody in (None, "", "not an address", 7, {"by": "pat@example.edu"}):
            self.assertEqual(desk_hellos.hear(nobody, "2026-12-15T09:00:00Z", at(15), self.log), "")
        self.assertEqual({one["by"] for one in self.lines()}, {""})
        self.assertEqual(desk_hellos.heard(self.log), {})

    def test_the_desks_time_is_kept_only_if_it_is_the_length_of_one_and_plain(self):
        for said in ("soon", "2026-12-15T09:00:00Z\n{\"by\":\"x@y.z\"}", None, 9, "2026-12-15T09:00:0éZ", "x" * 4000):
            desk_hellos.hear("pat@example.edu", said, at(15), self.log)
        self.assertEqual({one["said"] for one in self.lines()}, {""})
        self.assertEqual(len(self.lines()), 6, "one line each: nothing the desk sent made a second")


class ReadBack(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.log = os.path.join(self.folder.name, "hellos.log")

    def test_no_record_is_nobody(self):
        self.assertEqual(desk_hellos.heard(self.log), {})
        self.assertEqual(desk_hellos.since("2026-12-01", self.log), [])

    def test_the_first_time_heard_is_the_one_that_counts(self):
        desk_hellos.hear("pat@example.edu", "", at(15), self.log)
        desk_hellos.hear("pat@example.edu", "", at(12), self.log)
        desk_hellos.hear("pat@example.edu", "", at(20), self.log)
        self.assertEqual(desk_hellos.heard(self.log), {"pat@example.edu": "2026-12-12T09:00:02Z"})

    def test_a_line_that_is_not_one_is_passed_over_and_the_rest_still_read(self):
        desk_hellos.hear("pat@example.edu", "", at(15), self.log)
        with open(self.log, "a", encoding="utf-8") as handle:
            handle.write('not json\n[1, 2]\n{"heard": 7, "by": "sam@example.edu"}\n{"heard": "2026-12-16T09:00:02Z", "by": "nobody"}\n')
        desk_hellos.hear("kim@example.edu", "", at(17), self.log)
        self.assertEqual(sorted(desk_hellos.heard(self.log)), ["kim@example.edu", "pat@example.edu"])

    def test_everyone_first_heard_of_since_a_day_earliest_first(self):
        desk_hellos.hear("old@example.edu", "", at(1), self.log)
        desk_hellos.hear("pat@example.edu", "", at(15, 11), self.log)
        desk_hellos.hear("sam@example.edu", "", at(15, 9), self.log)
        desk_hellos.hear("old@example.edu", "", at(16), self.log)
        self.assertEqual(desk_hellos.since("2026-12-15", self.log),
                         [("sam@example.edu", "2026-12-15T09:00:02Z"), ("pat@example.edu", "2026-12-15T11:00:02Z")])


class WhereItIsUsed(unittest.TestCase):
    def test_the_desk_tool_writes_each_hello_down_before_it_does_anything_else_with_it(self):
        hello = DESK[DESK.index('if shown.get("action") == "hello":'):DESK.index('about_site = shown.get("action") == "site"')]
        self.assertLess(hello.index('desk_hellos.hear(shown.get("by"), shown.get("at"), now)'), hello.index("access_changed = True"))
        self.assertIn("continue", hello)

    def test_the_time_written_is_roots_and_never_the_requests(self):
        self.assertIn('"heard": _moment(now)', MODULE)
        self.assertIn("now = datetime.datetime.now(datetime.timezone.utc)", DESK)

    def test_a_record_that_cannot_be_written_is_said_and_the_person_is_still_shown_their_page(self):
        hello = DESK[DESK.index('if shown.get("action") == "hello":'):DESK.index('about_site = shown.get("action") == "site"')]
        self.assertIn("except OSError as problem:", hello)
        self.assertIn("could not be written in root's record", hello)

    def test_after_a_break_in_the_listing_ends_with_everyone_who_first_signed_in_since(self):
        listing = TREE[TREE.index("if arguments.named_from_desk and not arguments.undo:"):TREE.index("    letters = []\n    if asked:")]
        self.assertIn("desk_hellos.since(arguments.since.strip())", listing)
        self.assertIn("by root's own record of what the desk said", listing)
        self.assertNotIn("remove", listing, "an account on the desk stands nowhere: these are read, not undone")


if __name__ == "__main__":
    unittest.main()
