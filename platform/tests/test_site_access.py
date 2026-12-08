"""Who stands where on each site (platform/bin/site_access.py): the record and its rules."""

import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLATFORM / "bin"))
import site_access  # noqa: E402

LAB = "lab.example.edu"
PAT, SAM, LEE, KIM = "pat@example.edu", "sam@example.edu", "lee@example.edu", "kim@example.edu"


def with_owner():
    record = site_access.empty()
    site_access.name_owner(record, LAB, PAT)
    return record


class TheOwner(unittest.TestCase):
    def test_a_site_starts_with_nobody(self):
        record = site_access.empty()
        self.assertIsNone(site_access.owner_of(record, LAB))
        self.assertEqual(site_access.sites_of(record, PAT), {})

    def test_naming_an_owner_says_so_once(self):
        record = site_access.empty()
        self.assertEqual(site_access.name_owner(record, LAB, "Pat@Example.edu "), ["%s is now the owner of %s" % (PAT, LAB)])
        self.assertEqual(site_access.name_owner(record, LAB, PAT), [])
        self.assertEqual(site_access.owner_of(record, LAB), PAT)

    def test_a_new_owner_leaves_the_old_one_an_approver(self):
        record = with_owner()
        changes = site_access.name_owner(record, LAB, SAM)
        self.assertEqual(site_access.owner_of(record, LAB), SAM)
        self.assertEqual(site_access.standing(record, LAB, PAT), site_access.APPROVER)
        self.assertEqual(len(changes), 2)
        self.assertIn("is now an approver", changes[0])

    def test_an_approver_made_owner_is_said_to_have_been_one(self):
        record = with_owner()
        site_access.invite(record, LAB, SAM, "approver", by=PAT)
        self.assertIn("(was approver)", site_access.name_owner(record, LAB, SAM)[-1])

    def test_an_owner_is_not_simply_removed(self):
        record = with_owner()
        with self.assertRaises(site_access.Refused):
            site_access.take_off(record, LAB, PAT)
        self.assertEqual(site_access.owner_of(record, LAB), PAT)

    def test_only_an_address_can_own(self):
        for bad in ("pat", "", None, "pat@", "a b@example.edu", 7):
            with self.assertRaises(site_access.Refused):
                site_access.name_owner(site_access.empty(), LAB, bad)

    def test_only_a_sites_address_can_be_owned(self):
        for bad in ("", "Lab.Example.edu", "../etc", "a b", None):
            with self.assertRaises(site_access.Refused):
                site_access.name_owner(site_access.empty(), bad, PAT)


class Inviting(unittest.TestCase):
    def test_the_owner_invites_at_either_level(self):
        record = with_owner()
        self.assertEqual(site_access.invite(record, LAB, SAM, "approver", by=PAT), ["%s is now an approver on %s" % (SAM, LAB)])
        self.assertEqual(site_access.invite(record, LAB, LEE, "proposer", by=PAT), ["%s is now a proposer on %s" % (LEE, LAB)])
        self.assertEqual(site_access.people_of(record, LAB), {"owner": [PAT], "approver": [SAM], "proposer": [LEE]})

    def test_an_approver_cannot_invite(self):
        record = with_owner()
        site_access.invite(record, LAB, SAM, "approver", by=PAT)
        with self.assertRaises(site_access.Refused) as refused:
            site_access.invite(record, LAB, LEE, "proposer", by=SAM)
        self.assertIn("Only the owner", str(refused.exception))
        self.assertIsNone(site_access.standing(record, LAB, LEE))

    def test_a_proposer_and_a_stranger_cannot_invite(self):
        record = with_owner()
        site_access.invite(record, LAB, LEE, "proposer", by=PAT)
        for by in (LEE, KIM, "", "not an address"):
            with self.assertRaises(site_access.Refused):
                site_access.invite(record, LAB, KIM, "proposer", by=by)

    def test_the_owner_of_one_site_cannot_invite_to_another(self):
        record = with_owner()
        site_access.name_owner(record, "other.example.edu", SAM)
        with self.assertRaises(site_access.Refused):
            site_access.invite(record, "other.example.edu", LEE, "approver", by=PAT)

    def test_a_site_with_no_owner_says_why_nobody_can_invite(self):
        with self.assertRaises(site_access.Refused) as refused:
            site_access.invite(site_access.empty(), LAB, SAM, "approver", by=PAT)
        self.assertIn("no owner on record", str(refused.exception))

    def test_the_hosting_team_at_the_host_needs_no_standing(self):
        record = site_access.empty()
        self.assertEqual(len(site_access.invite(record, LAB, SAM, "approver")), 1)

    def test_nobody_is_invited_as_an_owner_or_as_anything_else(self):
        record = with_owner()
        for level in ("owner", "administrator", "editor", "", None):
            with self.assertRaises(site_access.Refused):
                site_access.invite(record, LAB, SAM, level, by=PAT)

    def test_the_owner_is_not_invited_to_their_own_site(self):
        record = with_owner()
        with self.assertRaises(site_access.Refused):
            site_access.invite(record, LAB, PAT, "proposer", by=PAT)
        self.assertEqual(site_access.owner_of(record, LAB), PAT)

    def test_inviting_again_at_another_level_changes_the_level(self):
        record = with_owner()
        site_access.invite(record, LAB, SAM, "proposer", by=PAT)
        self.assertEqual(site_access.invite(record, LAB, SAM, "approver", by=PAT),
                         ["%s was a proposer on %s and is now an approver" % (SAM, LAB)])
        self.assertEqual(site_access.invite(record, LAB, SAM, "approver", by=PAT), [])

    def test_a_site_takes_only_so_many_people(self):
        record = with_owner()
        for number in range(site_access.PEOPLE_PER_SITE - 1):
            site_access.invite(record, LAB, "p%d@example.edu" % number, "proposer", by=PAT)
        with self.assertRaises(site_access.Refused):
            site_access.invite(record, LAB, "one.more@example.edu", "proposer", by=PAT)


class TakingSomeoneOff(unittest.TestCase):
    def test_the_owner_takes_an_invited_person_off(self):
        record = with_owner()
        site_access.invite(record, LAB, SAM, "approver", by=PAT)
        self.assertEqual(site_access.take_off(record, LAB, SAM, by=PAT), ["%s is no longer an approver on %s" % (SAM, LAB)])
        self.assertIsNone(site_access.standing(record, LAB, SAM))
        self.assertEqual(site_access.take_off(record, LAB, SAM, by=PAT), [])

    def test_an_approver_cannot_take_anyone_off(self):
        record = with_owner()
        site_access.invite(record, LAB, SAM, "approver", by=PAT)
        site_access.invite(record, LAB, LEE, "proposer", by=PAT)
        with self.assertRaises(site_access.Refused):
            site_access.take_off(record, LAB, LEE, by=SAM)
        self.assertEqual(site_access.standing(record, LAB, LEE), "proposer")

    def test_a_site_left_with_nobody_leaves_the_record(self):
        record = site_access.empty()
        site_access.invite(record, LAB, SAM, "approver")
        site_access.take_off(record, LAB, SAM)
        self.assertNotIn(LAB, record["sites"])


class WhereAPersonStands(unittest.TestCase):
    def test_every_site_of_one_person_with_the_level_on_each(self):
        record = with_owner()
        site_access.name_owner(record, "other.example.edu", SAM)
        site_access.invite(record, "other.example.edu", PAT, "proposer", by=SAM)
        self.assertEqual(site_access.sites_of(record, " PAT@example.edu"), {LAB: "owner", "other.example.edu": "proposer"})
        self.assertEqual(site_access.everyone(record), [PAT, SAM])

    def test_someone_not_in_the_record_stands_nowhere(self):
        self.assertEqual(site_access.sites_of(with_owner(), KIM), {})
        self.assertEqual(site_access.sites_of(with_owner(), "not an address"), {})

    def test_what_each_level_is_to_wordpress(self):
        self.assertEqual(site_access.WORDPRESS_ROLE, {"owner": "editor", "approver": "editor", "proposer": "proposer"})


class ASiteThatGoesOrMoves(unittest.TestCase):
    def test_a_removed_site_leaves_the_record(self):
        record = with_owner()
        self.assertTrue(site_access.forget(record, LAB))
        self.assertFalse(site_access.forget(record, LAB))
        self.assertEqual(site_access.sites_of(record, PAT), {})

    def test_a_renamed_site_keeps_its_people(self):
        record = with_owner()
        site_access.invite(record, LAB, SAM, "approver", by=PAT)
        self.assertTrue(site_access.renamed(record, LAB, "new.example.edu"))
        self.assertEqual(site_access.people_of(record, "new.example.edu")["owner"], [PAT])
        self.assertNotIn(LAB, record["sites"])
        self.assertFalse(site_access.renamed(record, LAB, "again.example.edu"))

    def test_a_rename_does_not_pour_one_sites_people_into_another(self):
        record = with_owner()
        site_access.name_owner(record, "taken.example.edu", SAM)
        with self.assertRaises(site_access.Refused):
            site_access.renamed(record, LAB, "taken.example.edu")
        self.assertEqual(site_access.owner_of(record, "taken.example.edu"), SAM)


class AFileSomeoneEdited(unittest.TestCase):
    def test_what_does_not_fit_is_left_out_and_said(self):
        record, dropped = site_access.tidy({"sites": {
            LAB: {PAT: "owner", "SAM@example.edu": "approver", "nobody": "approver", LEE: "administrator"},
            "Not A Site": {PAT: "owner"},
            "list.example.edu": [PAT],
        }})
        self.assertEqual(record["sites"], {LAB: {PAT: "owner", SAM: "approver"}})
        self.assertEqual(len(dropped), 4)

    def test_a_second_owner_written_in_by_hand_is_not_believed(self):
        record, dropped = site_access.tidy({"sites": {LAB: {PAT: "owner", SAM: "owner"}}})
        self.assertEqual(list(record["sites"][LAB].values()).count("owner"), 1)
        self.assertEqual(len(dropped), 1)

    def test_something_that_is_not_a_record_is_an_empty_one(self):
        for raw in (None, [], "sites", {"sites": []}, 3):
            record, dropped = site_access.tidy(raw)
            self.assertEqual(record, site_access.empty())
            self.assertTrue(dropped)

    def test_an_empty_file_of_the_right_shape_says_nothing(self):
        self.assertEqual(site_access.tidy({}), (site_access.empty(), []))
        self.assertEqual(site_access.tidy({"sites": {}}), (site_access.empty(), []))


class TheFile(unittest.TestCase):
    def test_no_file_is_an_empty_record(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(site_access.load(os.path.join(folder, "none.json")), (site_access.empty(), []))

    def test_it_is_written_whole_for_root_alone_and_read_back(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "access.json")
            record = with_owner()
            site_access.invite(record, LAB, SAM, "proposer", by=PAT)
            site_access.save(record, path)
            self.assertEqual(stat.S_IMODE(os.stat(path).st_mode), 0o600)
            self.assertEqual(os.listdir(folder), ["access.json"])
            self.assertEqual(site_access.load(path), (record, []))

    def test_a_file_that_cannot_be_read_is_never_an_empty_record(self):
        """From a review: one trailing comma, one invitation, and every other site's people were gone."""
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "access.json")
            for broken in ("{ not json", '{"sites": {"lab.example.edu": {"pat@example.edu": "owner"},}}', "[" * 200000):
                Path(path).write_text(broken, encoding="utf-8")
                with self.assertRaises(site_access.Unreadable):
                    site_access.load(path)
                with self.assertRaises(site_access.Unreadable):
                    with site_access.changing(path) as record:
                        site_access.invite(record, LAB, SAM, "approver")
                self.assertEqual(Path(path).read_text(encoding="utf-8"), broken, "the file is as the person left it")


class ChangingTheRecord(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = os.path.join(self.folder.name, "access.json")

    def test_a_change_is_saved_when_the_block_ends(self):
        with site_access.changing(self.path) as record:
            site_access.name_owner(record, LAB, PAT)
        self.assertEqual(site_access.load(self.path)[0]["sites"], {LAB: {PAT: "owner"}})
        self.assertEqual(stat.S_IMODE(os.stat(self.path).st_mode), 0o600)

    def test_a_refusal_saves_nothing(self):
        with site_access.changing(self.path) as record:
            site_access.name_owner(record, LAB, PAT)
        before = Path(self.path).read_bytes()
        with self.assertRaises(site_access.Refused):
            with site_access.changing(self.path) as record:
                site_access.invite(record, LAB, SAM, "approver", by=PAT)
                site_access.invite(record, LAB, LEE, "proposer", by=SAM)
        self.assertEqual(Path(self.path).read_bytes(), before)

    def test_a_line_left_out_stops_every_change(self):
        """The gentler case from the review: a level in the wrong case was dropped on reading and then dropped for good by the next save."""
        written = '{"sites": {"lab.example.edu": {"pat@example.edu": "owner", "sam@example.edu": "Approver"}}}'
        Path(self.path).write_text(written, encoding="utf-8")
        with self.assertRaises(site_access.Unreadable) as stopped:
            with site_access.changing(self.path) as record:
                site_access.invite(record, LAB, LEE, "proposer", by=PAT)
        self.assertIn("could not be read", str(stopped.exception))
        self.assertEqual(Path(self.path).read_text(encoding="utf-8"), written)

    def test_two_changes_at_once_do_not_save_over_each_other(self):
        """From a review: two readings, a take-off saved, an invitation saved, and the person taken off was back."""
        with site_access.changing(self.path) as record:
            site_access.name_owner(record, LAB, PAT)
            site_access.invite(record, LAB, SAM, "approver", by=PAT)
        import subprocess
        code = ("import sys; sys.path.insert(0, %r); import site_access\n"
                "with site_access.changing(%r) as record:\n"
                "    site_access.invite(record, %r, %r, 'proposer', by=%r)\n") % (str(PLATFORM / "bin"), self.path, LAB, LEE, PAT)
        with site_access.changing(self.path) as record:
            other = subprocess.Popen([sys.executable, "-I", "-c", code])
            self.addCleanup(other.kill)
            with self.assertRaises(subprocess.TimeoutExpired, msg="the second change waited for the first"):
                other.wait(0.6)
            site_access.take_off(record, LAB, SAM, by=PAT)
        self.assertEqual(other.wait(10), 0)
        self.assertEqual(site_access.load(self.path)[0]["sites"], {LAB: {PAT: "owner", LEE: "proposer"}})

    def test_a_block_that_changes_nothing_writes_nothing(self):
        with site_access.changing(self.path):
            pass
        self.assertFalse(os.path.exists(self.path))


class WhatAnAddressMayBe(unittest.TestCase):
    def test_a_sites_address_is_a_host_name_and_nothing_more(self):
        for bad in ("lab.example.edu\n", "a..example.edu", ".example.edu", "lab.example.edu.", "lab", "lab_x.example.edu",
                    "-lab.example.edu", "lab.example.edu/x", "x" * 250 + ".edu"):
            with self.assertRaises(site_access.Refused, msg=repr(bad)):
                site_access.name_owner(site_access.empty(), bad, PAT)

    def test_an_address_with_anything_but_plain_characters_is_not_a_person(self):
        for bad in ("<!--@x.y", "javascript:alert(1)//@x.y", 'a"b@example.edu', "a<b@example.edu", "pat@example.edu\nx",
                    "p\u0430t@example.edu", "pat@example.edu\u200b", "pat@exam ple.edu", ".pat@example.edu", "pat.@example.edu",
                    "pat@example", "pat@@example.edu", "pat@-example.edu"):
            self.assertIsNone(site_access.person(bad), repr(bad))
        for good in ("pat@example.edu", " Pat.O-Neil+web@Cs.Example.edu ", "p_1@a.b"):
            self.assertIsNotNone(site_access.person(good), good)
        # Space around an address is typing, and is taken off; what is kept is the plain address.
        self.assertEqual(site_access.person("  Pat@Example.edu\n"), "pat@example.edu")

    def test_two_spellings_of_one_person_in_a_hand_edit_are_said(self):
        record, dropped = site_access.tidy({"sites": {LAB: {"Pat@example.edu": "approver", "pat@example.edu": "owner"}}})
        self.assertEqual(len(record["sites"][LAB]), 1)
        self.assertEqual(len(dropped), 1)
        self.assertIn("written twice", dropped[0])


class WhomAnOwnerMayInvite(unittest.TestCase):
    def test_someone_at_the_owners_own_institution_by_default(self):
        record = with_owner()
        self.assertEqual(len(site_access.invite(record, LAB, SAM, "approver", by=PAT)), 1)

    def test_not_an_address_anywhere_else(self):
        """From a review: an owner could give an Editor's account to anyone at all."""
        record = with_owner()
        with self.assertRaises(site_access.Refused) as refused:
            site_access.invite(record, LAB, "anyone@outside.example", "approver", by=PAT)
        self.assertIn("ask the hosting team", str(refused.exception))
        self.assertIsNone(site_access.standing(record, LAB, "anyone@outside.example"))

    def test_the_institution_names_the_endings_an_owner_may_invite(self):
        record = with_owner()
        endings = ["example.edu", "@partner.example.org ", ""]
        site_access.invite(record, LAB, "kim@partner.example.org", "proposer", by=PAT, endings=endings)
        with self.assertRaises(site_access.Refused):
            site_access.invite(record, LAB, "kim@sub.partner.example.org", "proposer", by=PAT, endings=endings)
        with self.assertRaises(site_access.Refused):
            site_access.invite(record, LAB, "kim@notexample.edu", "proposer", by=PAT, endings=endings)

    def test_the_hosting_team_at_the_host_may_let_in_anyone(self):
        record = with_owner()
        self.assertEqual(len(site_access.invite(record, LAB, "anyone@outside.example", "proposer")), 1)

    def test_the_file_rides_with_the_hosts_other_settings(self):
        self.assertEqual(site_access.ACCESS_FILE, "/etc/research-web-hosting-access.json")
        json.dumps(site_access.empty())


if __name__ == "__main__":
    unittest.main()
