"""A listing asked for by someone other than its owner waits, out of the directory, until the owner says it is theirs."""

import importlib.machinery
import importlib.util
import json
import sys
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLATFORM / "bin"))
import site_listings  # noqa: E402
import site_tree  # noqa: E402


def load(name):
    loader = importlib.machinery.SourceFileLoader(name.replace("-", "_") + "_for_waiting", str(PLATFORM / "bin" / name))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
    loader.exec_module(module)
    return module


command = load("site-listings")
directory = load("build-directory")
SOURCE = (PLATFORM / "bin" / "site-listings").read_text(encoding="utf-8")

PAT, TEAM = "pat@example.edu", "webteam@example.edu"
WHEN, TODAY, UNTIL = "2026-12-12T09:00:00Z", "2026-12-12", "2027-08-30"
THERE = "https://sediments.example.org/"


def tree():
    made = site_tree.empty()
    site_tree.set_node(made, "sci", name="College of Science")
    site_tree.set_node(made, "geo", name="Geology", under="sci")
    return made


def listed(waits, record=None, where=THERE):
    record = site_listings.empty() if record is None else record
    return record, site_listings.add(record, where, "Coastal Sediments Group", "How estuaries move sand.", "geo", PAT, TEAM, WHEN,
                                     tree(), expires=UNTIL, waits=waits)


class UntilItsOwnerSaysSo(unittest.TestCase):
    def test_one_asked_for_by_somebody_else_is_kept_and_not_printed(self):
        record, made = listed(True)
        self.assertEqual(made["awaiting"], TODAY)
        self.assertTrue(site_listings.waiting(made))
        self.assertEqual(site_listings.for_the_directory(record, tree(), TODAY), ([], [], []))
        self.assertEqual(len(record["listings"]), 1, "kept, so the owner has something to answer about")

    def test_it_is_on_no_page_of_the_directory(self):
        record, _ = listed(True)
        elsewhere, _, _ = site_listings.for_the_directory(record, tree(), TODAY)
        settings = dict(directory.DEFAULT_SETTINGS)
        units, _ = directory.arrange([], settings, False, tree=tree(), elsewhere=elsewhere)
        for page in directory.render(units, settings).values():
            self.assertNotIn("sediments.example.org", page)
            self.assertNotIn("Coastal Sediments", page)

    def test_one_its_owner_asked_for_is_printed_at_once_as_before(self):
        record, made = listed(False)
        self.assertNotIn("awaiting", made)
        self.assertEqual([one["address"] for one in site_listings.for_the_directory(record, tree(), TODAY)[0]], [THERE])

    def test_the_owners_yes_puts_it_in_and_is_the_day_it_was_found_to_be_theirs(self):
        record, made = listed(True)
        theirs = site_listings.agreed(record, made["id"], "2026-12-20")
        self.assertNotIn("awaiting", theirs)
        self.assertEqual(theirs["seen"], "2026-12-20")
        self.assertEqual([one["address"] for one in site_listings.for_the_directory(record, tree(), "2026-12-20")[0]], [THERE])

    def test_a_yes_is_not_recorded_for_one_that_was_never_waiting(self):
        record, made = listed(False)
        with self.assertRaises(site_listings.Refused) as refused:
            site_listings.agreed(record, made["id"], TODAY)
        self.assertIn("is not waiting", str(refused.exception))
        self.assertEqual(made["seen"], TODAY)

    def test_it_counts_among_its_owners_five_and_its_address_is_taken(self):
        record = site_listings.empty()
        for number in range(site_listings.PER_OWNER):
            listed(True, record, "https://group%d.example.org/" % number)
        with self.assertRaises(site_listings.Refused):
            listed(False, record, "https://one-more.example.org/")
        waits, _ = listed(True)
        with self.assertRaises(site_listings.Refused) as twice:
            listed(False, waits)
        self.assertIn("listed already", str(twice.exception))


class InTheFile(unittest.TestCase):
    def test_the_wait_survives_being_written_and_read(self):
        record, _ = listed(True)
        again, dropped = site_listings.tidy(json.loads(json.dumps(record)))
        self.assertEqual(dropped, [])
        self.assertEqual(again["listings"][0]["awaiting"], TODAY)
        self.assertEqual(site_listings.for_the_directory(again, tree(), TODAY)[0], [])

    def test_a_wait_that_cannot_be_read_is_still_a_wait_and_never_a_yes(self):
        record, _ = listed(True)
        for nonsense in ("", "soon", None, 7, ["2026-12-12"], "2026-13-40"):
            raw = json.loads(json.dumps(record))
            raw["listings"][0]["awaiting"] = nonsense
            again, _ = site_listings.tidy(raw)
            self.assertEqual(len(again["listings"]), 1)
            self.assertTrue(site_listings.waiting(again["listings"][0]), repr(nonsense))
            self.assertEqual(site_listings.for_the_directory(again, tree(), TODAY)[0], [])

    def test_a_listing_made_before_any_could_wait_reads_as_it_did(self):
        record, made = listed(False)
        again, _ = site_listings.tidy(json.loads(json.dumps(record)))
        self.assertEqual(again["listings"][0], made)
        self.assertFalse(site_listings.waiting(again["listings"][0]))


class WhatTheMorningAsks(unittest.TestCase):
    def test_nothing_is_asked_while_the_owner_has_had_less_than_thirty_days(self):
        record, _ = listed(True)
        self.assertEqual(site_listings.due(record, "2027-01-10"), [])

    def test_after_thirty_days_a_person_is_asked_to_chase_it_or_take_it_out(self):
        record, made = listed(True)
        asked = site_listings.due(record, "2027-01-11")
        self.assertEqual(len(asked), 1)
        self.assertIs(asked[0][0], made)
        for words in (PAT, "was asked on 2026-12-12", "still out of the directory", "site-listings L1 --agreed", "site-listings L1 --remove"):
            self.assertIn(words, asked[0][1])

    def test_its_dates_ask_nothing_while_it_is_out_of_the_directory(self):
        """A domain's date or a year unlooked-at matters for what the directory prints, and this is not printed."""
        record, _ = listed(True)
        said = [sentence for _, sentence in site_listings.due(record, "2028-06-01")]
        self.assertEqual(len(said), 1)
        self.assertIn("has not said", said[0])

    def test_once_agreed_it_is_asked_about_like_any_other(self):
        record, made = listed(True)
        site_listings.agreed(record, made["id"], "2026-12-20")
        self.assertEqual(site_listings.due(record, "2027-01-11"), [])
        self.assertIn("its domain's registration runs out on 2027-08-30", site_listings.due(record, "2027-08-15")[0][1])


class TheTool(unittest.TestCase):
    def test_it_is_shown_as_waiting_with_what_to_do_when_the_owner_answers(self):
        _, made = listed(True)
        said = command.shown(made, tree(), TODAY)
        self.assertIn("WAITING for its owner since 2026-12-12, and not in the directory", said)
        self.assertIn("site-listings L1 --agreed", said)
        self.assertNotIn("WAITING", command.shown(listed(False)[1], tree(), TODAY))

    def test_asking_the_owner_is_said_when_adding_and_goes_with_nothing_else(self):
        self.assertIn("waits=arguments.ask_owner", SOURCE)
        self.assertIn("if arguments.ask_owner and not arguments.add:", SOURCE)
        self.assertIn('"Kept, and not in the directory until its owner says it is theirs," if arguments.ask_owner else "Listed"', SOURCE)

    def test_a_yes_is_for_one_listing_and_is_logged_with_whose_it_was(self):
        self.assertIn("if arguments.agreed and (changes or arguments.confirmed or arguments.remove or arguments.due or not arguments.listing):", SOURCE)
        self.assertIn('"%s: %s said on %s that it is theirs, so it is in the directory, at %s"', SOURCE)
        self.assertLess(SOURCE.index("elif arguments.agreed:"), SOURCE.index("for line in said:\n        record(line, by)"))

    def test_the_help_says_what_leaving_it_off_means(self):
        self.assertIn("Without --ask-owner you are saying the owner asked you\nthemselves.", command.__doc__)


class WhatTheAskerIsTold(unittest.TestCase):
    """Someone who asked for a group leader's site to be listed is not told it is in the directory while it waits."""
    REQUESTS = (PLATFORM / "bin" / "site-requests").read_text(encoding="utf-8")
    DESK = (PLATFORM / "bin" / "desk-refresh").read_text(encoding="utf-8")
    PAGE = (PLATFORM / "desk" / "dash.js").read_text(encoding="utf-8")

    def test_the_line_the_hosting_team_pastes_asks_the_owner_unless_the_owner_asked(self):
        self.assertIn('"" if one["owner"] == one["by"] else " --ask-owner"', self.REQUESTS)
        self.assertIn("did not ask for this themselves", self.REQUESTS)
        listing = self.REQUESTS[self.REQUESTS.index('"  before it is listed:"'):self.REQUESTS.index('"  and say which listing it became:"')]
        self.assertNotIn("knows they have been named", listing, "the hosting team is no longer the one who has to know that")

    def test_the_desk_reads_which_listings_wait_once_and_from_roots_own_record(self):
        self.assertEqual(self.DESK.count("    held = listings_waiting()\n    for address, account in sorted(accounts.items()):"), 1)
        self.assertIn("waiting_listings=held", self.DESK)
        self.assertIn('waits=bool(one["listing"]) and one["listing"] in held', self.DESK)

    def test_the_page_says_it_goes_in_when_its_owner_has_said_so(self):
        self.assertIn("a.waits ? 'The hosting team has it ready.  It goes in the directory when its owner has said it is theirs, like this:'", self.PAGE)

    def test_a_waiting_listing_is_found_by_its_id(self):
        import tempfile
        desk = load("desk-refresh")
        record, made = listed(True)
        listed(False, record, "https://other.example.org/")
        with tempfile.TemporaryDirectory() as folder:
            path = folder + "/listings.json"
            with open(path, "w", encoding="utf-8") as handle:
                json.dump(record, handle)
            self.assertEqual(desk.listings_waiting(path), {made["id"]})
            self.assertEqual(desk.listings_waiting(folder + "/none.json"), set())


if __name__ == "__main__":
    unittest.main()
