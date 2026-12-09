"""The command that changes who stands where (platform/bin/site-access): rules, then the site, then the record."""

import importlib.machinery
import importlib.util
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLATFORM / "bin"))
import site_access  # noqa: E402

_loader = importlib.machinery.SourceFileLoader("site_access_command", str(PLATFORM / "bin" / "site-access"))
_spec = importlib.util.spec_from_loader("site_access_command", _loader)
command = importlib.util.module_from_spec(_spec)
_loader.exec_module(command)

LAB, DESK = "lab.example.edu", "desk.example.edu"
PAT, SAM, LEE = "pat@example.edu", "sam@example.edu", "lee@example.edu"


class Done:
    def __init__(self, returncode=0, stdout="", stderr=""):
        self.returncode, self.stdout, self.stderr = returncode, stdout, stderr


class Host:
    """Stands in for site-sso, list-sites and desk-refresh: remembers what was asked and who is where."""

    def __init__(self, desk=None, refuse=None, files=()):
        self.calls, self.desk, self.refuse, self.files = [], dict(desk or {}), refuse, set(files)

    def __call__(self, argv, **_):
        tool, rest = Path(argv[0]).name, list(argv[1:])
        self.calls.append([tool] + rest)
        if tool == "site-sso":
            if self.refuse and self.refuse in rest:
                return Done(1, "", "Virtualmin has no site of that name.\n")
            if rest[0] == DESK and "--grant" in rest:
                self.desk[rest[rest.index("--grant") + 1]] = rest[rest.index("--role") + 1]
            if rest[0] == DESK and "--revoke" in rest:
                self.desk.pop(rest[rest.index("--revoke") + 1], None)
            if "--revoke" in rest and getattr(self, "removes", False):
                return Done(0, "sam@example.edu can no longer do anything on lab.example.edu.  They had written nothing there, so their account is gone too.  It was account 5, signed in as sam.who.\n")
            return Done(0, "may now sign in\n")
        if tool == "list-sites":
            if rest[0] == DESK:
                people = [{"login": who.split("@")[0], "email": who, "role": role} for who, role in self.desk.items()]
                people.append({"login": "platform-support", "email": "support@desk.example.edu", "role": "administrator"})
                return Done(0, json.dumps({"domain": DESK, "people": people}))
            if rest[0] in self.files:
                return Done(0, json.dumps({"domain": rest[0], "wordpress": False, "people": []}))
            return Done(1)
        return Done(0)

    def asked_of(self, tool):
        return [call[1:] for call in self.calls if call[0] == tool]


class Changing(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = os.path.join(self.folder.name, "access.json")
        self.log = os.path.join(self.folder.name, "log", "access.log")
        self.settings = os.path.join(self.folder.name, "platform.conf")
        Path(self.settings).write_text("DESK_SITE='%s'\n" % DESK, encoding="utf-8")
        self.tree = os.path.join(self.folder.name, "tree.json")

    def change(self, host, what, address, level="", name="", by=None):
        original = command.desk_reader

        def reader(address, has_standing, run=None, path=None, tree_file=None, name=""):
            return original(address, has_standing, run=run, path=path, tree_file=self.tree, name=name)
        command.desk_reader = reader
        self.addCleanup(setattr, command, "desk_reader", original)
        return command.change(LAB, what, address, level, name, by, run=host, path=self.path, settings=self.settings, log=self.log)

    def on_record(self):
        return site_access.load(self.path)[0]["sites"].get(LAB, {})

    def test_naming_an_owner_changes_the_site_then_the_record_and_logs_it(self):
        host = Host()
        said = self.change(host, "owner", "Pat@Example.edu", name="Pat Example")
        self.assertEqual(self.on_record(), {PAT: "owner"})
        self.assertIn([LAB, "--grant", PAT, "--role", "editor", "--name", "Pat Example"], host.asked_of("site-sso"))
        self.assertIn("%s is now the owner of %s." % (PAT, LAB), said)
        line = json.loads(Path(self.log).read_text(encoding="utf-8").splitlines()[0])
        self.assertEqual((line["site"], line["by"]), (LAB, "the hosting team, at the host"))
        self.assertEqual(os.stat(self.log).st_mode & 0o777, 0o600)

    def test_each_level_is_the_right_thing_on_the_site(self):
        host = Host()
        self.change(host, "owner", PAT)
        self.change(host, "invite", SAM, "approver", by=PAT)
        self.change(host, "invite", LEE, "proposer", by=PAT)
        asked = host.asked_of("site-sso")
        self.assertIn([LAB, "--grant", SAM, "--role", "editor"], asked)
        self.assertIn([LAB, "--grant", LEE, "--role", "proposer"], asked)
        self.assertEqual(self.on_record(), {PAT: "owner", SAM: "approver", LEE: "proposer"})

    def test_a_refusal_never_reaches_the_site(self):
        host = Host()
        self.change(host, "owner", PAT)
        self.change(host, "invite", SAM, "approver", by=PAT)
        before = len(host.calls)
        for attempt in (("invite", LEE, "proposer", "", SAM), ("take-off", SAM, "", "", LEE),
                        ("invite", "anyone@outside.example", "approver", "", PAT)):
            with self.assertRaises(site_access.Refused):
                self.change(host, *attempt[:4], by=attempt[4])
        self.assertEqual(len(host.calls), before)
        self.assertEqual(self.on_record(), {PAT: "owner", SAM: "approver"})

    def test_a_site_that_cannot_be_changed_leaves_the_record_as_it_was(self):
        host = Host(refuse=SAM)
        self.change(host, "owner", PAT)
        with self.assertRaises(command.Failed) as failed:
            self.change(host, "invite", SAM, "approver", by=PAT)
        self.assertIn("no site of that name", str(failed.exception))
        self.assertEqual(self.on_record(), {PAT: "owner"})
        self.assertEqual(len(Path(self.log).read_text(encoding="utf-8").splitlines()), 1)

    def test_taking_someone_off_revokes_them_on_the_site(self):
        host = Host()
        self.change(host, "owner", PAT)
        self.change(host, "invite", SAM, "approver", by=PAT)
        said = self.change(host, "take-off", SAM, by=PAT)
        self.assertIn([LAB, "--revoke", SAM, "--must-exist"], host.asked_of("site-sso"))
        self.assertEqual(self.on_record(), {PAT: "owner"})
        self.assertTrue(any("no longer an approver" in sentence for sentence in said))

    def test_the_site_is_told_the_record_says_they_are_there(self):
        """From review: someone who had changed their address was not found, "no account" was success, and the record said they were gone."""
        source = (Path(__file__).resolve().parents[1] / "bin" / "site-access").read_text(encoding="utf-8")
        self.assertIn('steps = ["--revoke", site_access.person(address) or address, "--must-exist"]', source)
        self.assertIn('on_the_site(desk, "--revoke", address, run=run)', source, "the desk's reader account may well not exist, and that is fine")

    def test_saying_what_the_record_already_says_touches_nothing(self):
        host = Host()
        self.change(host, "owner", PAT)
        before = len(host.calls)
        self.assertEqual(self.change(host, "owner", PAT), ["Nothing to change: the record already says so."])
        self.assertEqual(len(host.calls), before)

    def test_the_institutions_endings_come_from_the_hosts_settings(self):
        Path(self.settings).write_text("DESK_SITE=''\nOWNERS_MAY_INVITE='example.edu, @partner.example.org'\n", encoding="utf-8")
        self.assertEqual(command.endings(self.settings), ["example.edu", "partner.example.org"])
        host = Host()
        self.change(host, "owner", PAT)
        self.change(host, "invite", "kim@partner.example.org", "proposer", by=PAT)
        with self.assertRaises(site_access.Refused):
            self.change(host, "invite", "kim@elsewhere.example", "proposer", by=PAT)

    def test_a_record_that_cannot_be_read_stops_the_change_before_the_site(self):
        Path(self.path).write_text("{ not json", encoding="utf-8")
        host = Host()
        with self.assertRaises(site_access.Unreadable):
            self.change(host, "owner", PAT)
        self.assertEqual(host.calls, [])


class TheDesk(Changing):
    def test_someone_new_to_the_record_gets_a_readers_account(self):
        host = Host()
        said = self.change(host, "owner", PAT)
        self.assertEqual(host.desk, {PAT: "subscriber"})
        self.assertTrue(any("sign in to the desk" in sentence for sentence in said))
        self.assertIn(["--cut"], host.asked_of("desk-refresh"))

    def test_the_readers_account_carries_their_name_when_it_is_known(self):
        host = Host()
        self.change(host, "owner", PAT, name="Pat Example")
        self.assertIn([DESK, "--grant", PAT, "--role", "subscriber", "--name", "Pat Example"], host.asked_of("site-sso"))

    def test_someone_already_on_the_desk_keeps_what_they_have(self):
        host = Host(desk={PAT: "editor"})
        self.change(host, "owner", PAT)
        self.assertEqual(host.desk, {PAT: "editor"})

    def test_someone_who_stands_nowhere_any_more_loses_the_readers_account(self):
        host = Host()
        self.change(host, "owner", PAT)
        self.change(host, "invite", SAM, "proposer", by=PAT)
        self.assertEqual(host.desk.get(SAM), "subscriber")
        said = self.change(host, "take-off", SAM, by=PAT)
        self.assertNotIn(SAM, host.desk)
        self.assertTrue(any("closed" in sentence for sentence in said))

    def test_someone_named_on_the_tree_keeps_the_account(self):
        Path(self.tree).write_text(json.dumps({"nodes": {"eng": {"name": "Engineering", "parent": ""}}, "sites": {},
                                               "staff": {"eng": [SAM]}}), encoding="utf-8")
        host = Host()
        self.change(host, "owner", PAT)
        self.change(host, "invite", SAM, "proposer", by=PAT)
        self.change(host, "take-off", SAM, by=PAT)
        self.assertEqual(host.desk.get(SAM), "subscriber")

    def test_an_editor_on_the_desk_is_never_taken_off_it_from_here(self):
        host = Host(desk={SAM: "editor"})
        self.change(host, "owner", PAT)
        self.change(host, "invite", SAM, "approver", by=PAT)
        self.change(host, "take-off", SAM, by=PAT)
        self.assertEqual(host.desk.get(SAM), "editor")

    def test_a_host_with_no_desk_asks_nothing_of_one(self):
        Path(self.settings).write_text("DESK_SITE=''\n", encoding="utf-8")
        host = Host()
        self.change(host, "owner", PAT)
        self.assertEqual(host.asked_of("list-sites"), [[LAB, "--json"]], "what kind of site it is, and nothing of any desk")
        self.assertEqual(host.asked_of("desk-refresh"), [])


class WhichAccountWent(Changing):
    """From review: a plugin's "agreed by" stamp holds an account's number, and outlives the account."""

    def lines(self):
        return [json.loads(line) for line in Path(self.log).read_text(encoding="utf-8").splitlines()]

    def test_the_log_says_which_account_was_removed_when_one_was(self):
        host = Host()
        self.change(host, "owner", PAT)
        self.change(host, "invite", SAM, "approver", by=PAT)
        host.removes = True
        self.change(host, "take-off", SAM, by=PAT)
        last = self.lines()[-1]["change"]
        self.assertIn("is no longer", last)
        self.assertIn("(their account there, number 5, signed in as sam.who, was removed, having written nothing)", last)

    def test_and_says_nothing_of_the_kind_when_the_account_was_kept(self):
        host = Host()
        self.change(host, "owner", PAT)
        self.change(host, "invite", SAM, "approver", by=PAT)
        self.change(host, "take-off", SAM, by=PAT)
        self.assertNotIn("account there", self.lines()[-1]["change"])

    def test_only_a_number_and_a_plain_name_are_taken_from_what_the_site_said(self):
        source = (Path(__file__).resolve().parents[1] / "bin" / "site-access").read_text(encoding="utf-8")
        self.assertIn('r"It was account ([0-9]{1,10})(?:, signed in as ([A-Za-z0-9._@-]{1,60}))?\\."', source)


class ASiteOfFiles(Changing):
    """Found trying it: a site of files could have nobody on record, because naming someone began by changing accounts it does not have."""

    def setUp(self):
        super().setUp()
        self.host = Host(files=[LAB])

    def test_its_owner_is_named_in_the_record_and_nothing_is_asked_of_accounts_it_does_not_have(self):
        said = self.change(self.host, "owner", PAT)
        self.assertEqual(self.on_record(), {PAT: "owner"})
        self.assertEqual([call for call in self.host.asked_of("site-sso") if call[0] == LAB], [])
        self.assertTrue(any("owner" in sentence for sentence in said))

    def test_an_approver_is_invited_and_taken_off_the_same_way(self):
        self.change(self.host, "owner", PAT)
        self.change(self.host, "invite", SAM, "approver", by=PAT)
        self.assertEqual(self.on_record(), {PAT: "owner", SAM: "approver"})
        self.change(self.host, "take-off", SAM, by=PAT)
        self.assertEqual(self.on_record(), {PAT: "owner"})
        self.assertEqual([call for call in self.host.asked_of("site-sso") if call[0] == LAB], [])

    def test_nobody_is_a_proposer_there_and_the_record_is_left_as_it_was(self):
        self.change(self.host, "owner", PAT)
        with self.assertRaises(command.Failed) as failed:
            self.change(self.host, "invite", SAM, "proposer", by=PAT)
        self.assertIn("no drafts to propose", str(failed.exception))
        self.assertEqual(self.on_record(), {PAT: "owner"})

    def test_the_records_own_rules_are_asked_first_all_the_same(self):
        self.change(self.host, "owner", PAT)
        before = len(self.host.calls)
        with self.assertRaises(site_access.Refused):
            self.change(self.host, "invite", SAM, "approver", by=SAM)
        self.assertEqual(len(self.host.calls), before, "a refusal asks nothing of the host, not even what kind of site it is")

    def test_the_nightly_comparison_has_nothing_on_such_a_site_to_compare(self):
        source = (Path(__file__).resolve().parents[1] / "bin" / "site-access").read_text(encoding="utf-8")
        self.assertIn("if is_files(site, listing=listing):\n                # Nothing on the site to compare", source)
        self.assertLess(source.index("if is_files(site, listing=listing):"), source.index("people_on(site, listing=listing)"))
        self.assertIs(command.is_files(LAB, Host(files=[LAB])), True)
        self.assertIsNone(command.is_files(LAB, Host()), "a site that cannot be asked is not thereby a site of files")


class Comparing(unittest.TestCase):
    def test_the_record_against_what_a_site_really_has(self):
        access = site_access.empty()
        site_access.name_owner(access, LAB, PAT)
        site_access.invite(access, LAB, SAM, "proposer", by=PAT)
        site_access.invite(access, LAB, LEE, "approver", by=PAT)
        differs = command.compare(access, LAB, {PAT: "editor", SAM: "editor", "who@example.edu": "editor",
                                                "reader@example.edu": "subscriber", "support@example.edu": "administrator"})
        self.assertEqual(len(differs), 4)
        self.assertTrue(any(SAM in one and "has them as editor" in one for one in differs))
        self.assertTrue(any(LEE in one and "no account" in one for one in differs))
        self.assertTrue(any("who@example.edu is editor on the site and is not in the record" in one for one in differs))
        self.assertFalse(any("reader@" in one for one in differs))

    def test_a_site_that_matches_says_nothing(self):
        access = site_access.empty()
        site_access.name_owner(access, LAB, PAT)
        self.assertEqual(command.compare(access, LAB, {PAT: "editor"}), [])


class WhoIsReallyOnASite(unittest.TestCase):
    def test_the_hosting_teams_own_account_is_not_a_person_on_the_site(self):
        """Seen on a host: every site was reported as having an Administrator who is not in the record."""
        host = Host(desk={PAT: "subscriber"})
        self.assertEqual(command.people_on(DESK, host), {PAT: "subscriber"})

    def test_a_site_that_cannot_be_asked_is_not_an_empty_site(self):
        self.assertIsNone(command.people_on(LAB, Host()))

    def test_an_account_with_a_role_and_no_usable_address_is_named_and_not_skipped(self):
        """From review: such an account was left out of the comparison.  A broken-into site can make one in its own database."""
        import types
        listing = {"domain": LAB, "people": [
            {"login": "pat", "email": PAT, "role": "editor"},
            {"login": "ghost<b>", "email": "", "role": "administrator"},
            {"login": "odd", "email": "not an address", "role": "editor"},
            {"login": "reader", "email": "", "role": ""}]}
        run = lambda *a, **k: types.SimpleNamespace(returncode=0, stdout=json.dumps(listing), stderr="")
        found = command.people_on(LAB, run)
        self.assertEqual(found[PAT], "editor")
        self.assertEqual(found["the account ghostb, which has no usable address,"], "administrator")
        self.assertEqual(found["the account odd, which has no usable address,"], "editor")
        self.assertEqual(len(found), 3, "an account with no role and no address is nobody")
        access = site_access.empty()
        site_access.name_owner(access, LAB, PAT)
        differs = command.compare(access, LAB, found)
        self.assertIn("the account ghostb, which has no usable address, is administrator on the site and is not in the record", differs)
        self.assertEqual(len(differs), 2)

    def test_a_removed_sites_people_lose_the_desk_if_it_was_their_only_site(self):
        source = (PLATFORM / "bin" / "site-access").read_text(encoding="utf-8")
        removed = source[source.index("if arguments.removed or arguments.renamed:"):source.index("if asked:")]
        self.assertIn("nowhere = [who for who in people if not site_access.sites_of(access, who)]", removed)
        self.assertLess(removed.index("site_access.forget(access, gone)"), removed.index("desk_reader(who, False)"))


class TheCommandItself(unittest.TestCase):
    def test_naming_an_owner_is_never_done_on_someones_behalf(self):
        source = (PLATFORM / "bin" / "site-access").read_text(encoding="utf-8")
        self.assertIn("if arguments.owner and arguments.by:", source)

    def test_people_are_listed_under_their_site_by_level(self):
        access = site_access.empty()
        site_access.name_owner(access, LAB, PAT)
        site_access.invite(access, LAB, SAM, "proposer", by=PAT)
        self.assertEqual(command.show(access, [LAB, "empty.example.edu"]),
                         [LAB, "  owner     %s" % PAT, "  proposer  %s" % SAM, "empty.example.edu", "  nobody on record"])


class TheirCampusSignInName(unittest.TestCase):
    """Where a person's campus sign-in name is not their email address, the hosting team can give it, and it reaches the site."""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = os.path.join(self.folder.name, "access.json")
        self.settings = os.path.join(self.folder.name, "platform.conf")
        Path(self.settings).write_text("", encoding="utf-8")

    def change(self, what, level="", eppn=""):
        host = Host()
        command.change(LAB, what, PAT, level, "Pat Example", None, run=host, path=self.path, settings=self.settings,
                       log=os.path.join(self.folder.name, "access.log"), recut=False, eppn=eppn)
        return [call for call in host.asked_of("site-sso") if call[0] == LAB]

    def test_it_is_handed_to_the_site_with_the_account(self):
        (asked,) = self.change("owner", eppn="pexample@example.edu")
        self.assertEqual(asked[asked.index("--eppn") + 1], "pexample@example.edu")
        self.assertIn("--grant", asked)

    def test_none_given_none_sent(self):
        (asked,) = self.change("owner")
        self.assertNotIn("--eppn", asked)

    def test_it_is_the_hosting_teams_to_give_and_not_a_request_made_on_someones_behalf(self):
        source = (PLATFORM / "bin" / "site-access").read_text(encoding="utf-8")
        self.assertIn('eppn="" if by else (arguments.eppn or "")', source)


if __name__ == "__main__":
    unittest.main()
