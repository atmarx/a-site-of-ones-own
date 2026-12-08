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

    def test_a_file_that_is_not_json_gives_nobody_anything(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "access.json")
            Path(path).write_text("{ not json", encoding="utf-8")
            record, dropped = site_access.load(path)
            self.assertEqual(record, site_access.empty())
            self.assertEqual(len(dropped), 1)

    def test_brackets_nested_past_what_python_reads_are_not_a_crash(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "access.json")
            Path(path).write_text("[" * 200000, encoding="utf-8")
            record, dropped = site_access.load(path)
            self.assertEqual(record, site_access.empty())
            self.assertTrue(dropped)

    def test_the_file_rides_with_the_hosts_other_settings(self):
        self.assertEqual(site_access.ACCESS_FILE, "/etc/research-web-hosting-access.json")
        json.dumps(site_access.empty())


if __name__ == "__main__":
    unittest.main()
