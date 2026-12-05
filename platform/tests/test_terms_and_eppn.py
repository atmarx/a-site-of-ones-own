"""Accepting the terms at sign-in, and recording a person's campus sign-in name."""

import contextlib
import importlib.machinery
import importlib.util
import io
import json
import re
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]


def load(name, filename):
    loader = importlib.machinery.SourceFileLoader(name, str(PLATFORM / "bin" / filename))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(module)
    return module


sso = load("site_sso_for_eppn", "site-sso")
sites = load("sites_for_eppn", "sites")
roster = load("list_sites_for_terms", "list-sites")
collect = load("event_collect_for_terms", "event-collect")
RULES = (PLATFORM / "mu-plugin" / "research-web-hosting.php").read_text(encoding="utf-8")
TERMS = RULES[RULES.index(" * The terms.  One file on the host"):]


class FakeSite:
    def __init__(self, accounts=None, names=None):
        self.domain = "alpha.chem.example.test"
        self.accounts = dict(accounts or {})   # email -> (id, login)
        self.names = dict(names or {})         # sign-in name -> id
        self.commands = []

    def connected(self):
        return True

    def account(self, email):
        return self.accounts.get(email, ("", ""))[0]

    def login_of(self, identifier):
        return next((login for number, login in self.accounts.values() if number == identifier), "")

    def holders_of(self, eppn):
        return [self.names[eppn]] if eppn in self.names else []

    def wp(self, *arguments, environment=None, check=True):
        self.commands.append(arguments)
        if arguments[:2] == ("user", "create"):
            self.accounts[arguments[3]] = ("7", arguments[2])
        if arguments[:3] == ("user", "meta", "update"):
            self.names[arguments[5]] = arguments[3]
        return ""


def quiet(function, *arguments):
    with contextlib.redirect_stdout(io.StringIO()) as out:
        function(*arguments)
    return out.getvalue()


class ASignInNameBesideTheAccount(unittest.TestCase):
    def test_a_new_person_gets_both(self):
        site = FakeSite()
        said = quiet(sso.grant, site, "a.person@example.edu", "editor", "A Person", "AP123@Example.edu")
        self.assertIn(("user", "meta", "update", "7", sso.EPPN_KEY, "ap123@example.edu"), site.commands)
        self.assertIn("ap123@example.edu", said)

    def test_without_one_nothing_is_recorded(self):
        site = FakeSite()
        quiet(sso.grant, site, "a.person@example.edu", "editor", "")
        self.assertFalse([command for command in site.commands if command[:2] == ("user", "meta")])

    def test_a_name_another_account_holds_is_refused_before_anything_is_made(self):
        site = FakeSite(accounts={"b@example.edu": ("3", "b")}, names={"ap123@example.edu": "3"})
        with self.assertRaises(sso.Problem) as refused:
            quiet(sso.grant, site, "a.person@example.edu", "editor", "", "ap123@example.edu")
        self.assertIn("One sign-in name, one account", str(refused.exception))
        self.assertFalse([command for command in site.commands if command[:2] == ("user", "create")])

    def test_an_existing_account_can_be_given_its_name_later(self):
        site = FakeSite(accounts={"a.person@example.edu": ("5", "a.person")})
        quiet(sso.grant, site, "a.person@example.edu", "editor", "", "ap123@example.edu")
        self.assertIn(("user", "meta", "update", "5", sso.EPPN_KEY, "ap123@example.edu"), site.commands)

    def test_recording_the_same_name_on_the_same_account_again_is_fine(self):
        site = FakeSite(accounts={"a.person@example.edu": ("5", "a.person")}, names={"ap123@example.edu": "5"})
        quiet(sso.grant, site, "a.person@example.edu", "editor", "", "ap123@example.edu")

    def test_something_that_is_not_a_sign_in_name_is_refused(self):
        for wrong in ("not a name", "name@", "@campus.edu", "two words@campus.edu", "x" * 70 + "@campus.edu"):
            with self.assertRaises(sso.Problem, msg=wrong):
                quiet(sso.grant, FakeSite(), "a.person@example.edu", "editor", "", wrong)

    def test_the_one_command_passes_it_on(self):
        plan = sites.plan_person("alpha.chem.example.test", "add", "a@example.edu", "editor", "A", "ap123@example.edu")
        self.assertEqual(plan[0][-2:], ["--eppn", "ap123@example.edu"])
        self.assertNotIn("--eppn", sites.plan_person("alpha.chem.example.test", "add", "a@example.edu")[0])


class TheRoster(unittest.TestCase):
    def test_a_recorded_acceptance_reads_as_a_day_and_a_version(self):
        self.assertEqual(roster.accepted({"version": "2026-12", "at": 1796428800}), "2026-12-05 (version 2026-12)")

    def test_anything_else_reads_as_nothing(self):
        for junk in (None, "", "yes", [], {"version": "x"}, {"at": "soon"}):
            self.assertEqual(roster.accepted(junk), "")

    def test_one_site_in_full_shows_both_and_only_when_there_is_something_to_show(self):
        source = (PLATFORM / "bin" / "list-sites").read_text(encoding="utf-8")
        self.assertIn("signs in as %s", source)
        self.assertIn("accepted the terms %s", source)
        self.assertIn('person["eppn"].lower() != person["email"].lower()', source)


class TheSignal(unittest.TestCase):
    def entry(self, **said):
        line = {"id": "0123456789abcdef", "event": "terms_accepted", "origin": "web"}
        line.update(said)
        return {"SYSLOG_IDENTIFIER": "rwh-signal", "_UID": "1001", "MESSAGE": json.dumps(line),
                "__REALTIME_TIMESTAMP": "1796428800000000"}

    def test_an_acceptance_is_filed_with_its_version_and_no_name(self):
        name, record = collect.accept(self.entry(version="2026-12", account="a.person", by="a.person"), {1001: "alpha.example.test"})
        self.assertEqual(name, "rwh-signal")
        self.assertEqual(record["version"], "2026-12")
        self.assertNotIn("account", record)

    def test_a_version_that_is_a_sentence_is_dropped(self):
        name, why = collect.accept(self.entry(version="call me at home"), {1001: "alpha.example.test"})
        self.assertIsNone(name)


class TheRuleOnEverySite(unittest.TestCase):
    def test_no_file_means_nobody_is_asked(self):
        self.assertIn("$terms = false;", TERMS)
        self.assertIn("'/etc/research-web-hosting-terms.json'", TERMS)

    def test_both_documents_or_nothing_and_only_over_https(self):
        self.assertIn("isset( $links['terms'], $links['privacy'] )", TERMS)
        self.assertIn("0 === strpos( $url, 'https://' )", TERMS)

    def test_due_the_first_time_on_a_new_version_and_after_a_year(self):
        due = TERMS[TERMS.index("function research_web_hosting_terms_due"):TERMS.index("function research_web_hosting_terms_page")]
        self.assertIn("empty( $said['version'] ) || empty( $said['at'] )", due)
        self.assertIn("$said['version'] !== $terms['version']", due)
        self.assertIn("$terms['renew_days'] * DAY_IN_SECONDS", due)

    def test_the_hosting_teams_own_account_is_never_asked(self):
        self.assertIn("'platform-support' === $user->user_login", TERMS)

    def test_the_dashboard_is_shut_before_anything_else_runs(self):
        gate = TERMS[TERMS.index("'admin_init'"):TERMS.index("'admin_post_research_web_hosting_accept_terms'")]
        self.assertTrue(re.search(r"\},\s*1\s*\);", gate), "the gate should run at priority 1")
        self.assertIn("research_web_hosting_terms_page();", gate)
        self.assertIn("'response' => 403", gate)

    def test_accepting_needs_the_button_and_is_recorded_once(self):
        accept = TERMS[TERMS.index("'admin_post_research_web_hosting_accept_terms'"):TERMS.index("'rest_authentication_errors'")]
        self.assertIn("'POST' !==", accept)
        self.assertIn("check_admin_referer( 'research_web_hosting_accept_terms' )", accept)
        self.assertLess(accept.index("check_admin_referer"), accept.index("update_user_meta"))
        self.assertIn("research_web_hosting_terms_due( $user_id )", accept)
        self.assertIn("research_web_hosting_signal( 'terms_accepted'", accept)

    def test_the_editor_cannot_go_round_it(self):
        rest = TERMS[TERMS.index("'rest_authentication_errors'"):]
        self.assertIn("'status' => 403", rest)
        self.assertTrue(re.search(r"\},\s*101\s*\);", rest), "after WordPress has checked who is asking")

    def test_nothing_a_person_typed_is_kept(self):
        kept = TERMS[TERMS.index("update_user_meta("):TERMS.index("research_web_hosting_signal( 'terms_accepted'")]
        self.assertIn("'version' => $terms['version']", kept)
        self.assertIn("'at'      => time()", kept)
        self.assertNotIn("$_POST", kept)

    def test_the_example_file_is_one_the_rule_would_accept(self):
        example = json.loads((PLATFORM / "terms.example.json").read_text(encoding="utf-8"))
        self.assertTrue(re.match(r"^[A-Za-z0-9._-]{1,40}$", example["version"]))
        for key in ("terms", "privacy", "training"):
            self.assertTrue(example[key].startswith("https://"))


if __name__ == "__main__":
    unittest.main()
