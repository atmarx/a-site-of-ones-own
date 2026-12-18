"""The host's roster of sites and people (platform/bin/list-sites)."""

import importlib.machinery
import importlib.util
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
_loader = importlib.machinery.SourceFileLoader("list_sites", str(PLATFORM / "bin" / "list-sites"))
_spec = importlib.util.spec_from_loader("list_sites", _loader)
roster = importlib.util.module_from_spec(_spec)
_loader.exec_module(roster)

LISTING = """alpha.chem.example.test
    Type: Top-level server
    Description: Alpha Lab
    Username: chem_alpha
    HTML directory: /home/chem_alpha/public_html
    Created Unix time: 1796436060
    Server quota: 2 GiB
    Server quota used: 193.96 MiB
    User quota used: 182.33 MiB
chem-alpha.example.test
    Type: Alias
    Real domain: alpha.chem.example.test
    Username: chem_alpha
    HTML directory: /home/chem_alpha/public_html
files.example.test
    Type: Top-level server
    Username: files
    HTML directory: /home/files/public_html
orphan.example.test
    Type: Alias
    Real domain: gone.example.test
"""

ANSWER = {
    "title": "Alpha Lab", "address": "https://alpha.chem.example.test/", "public": False, "campus": True,
    "changed": "2026-11-30 14:02:11",
    "people": [
        {"login": "zed", "name": "Zed", "email": "zed@example.test", "roles": ["editor"]},
        {"login": "platform-support", "name": "Support", "email": "support@example.test", "roles": ["editor", "administrator"]},
        {"login": "amy", "name": "Amy", "email": "Amy@example.test", "roles": ["editor"]},
        {"login": "left", "name": "Left", "email": "left@example.test", "roles": []},
    ],
}


class Listing(unittest.TestCase):
    def setUp(self):
        self.sites = roster.parse_listing(LISTING)

    def test_an_alias_is_an_old_name_of_its_site_and_not_a_site(self):
        self.assertEqual([site["domain"] for site in self.sites], ["alpha.chem.example.test", "files.example.test"])
        self.assertEqual(self.sites[0]["old_names"], ["chem-alpha.example.test"])

    def test_facts_come_from_virtualmin(self):
        site = self.sites[0]
        self.assertEqual((site["user"], site["used"], site["quota"]), ("chem_alpha", "193.96 MiB", "2 GiB"))
        self.assertRegex(site["created"], r"^2026-12-0[345]$")

    def test_an_alias_of_nothing_is_dropped_quietly(self):
        self.assertTrue(all("orphan.example.test" not in site["old_names"] for site in self.sites))


class Describing(unittest.TestCase):
    def setUp(self):
        sites = roster.parse_listing(LISTING)
        self.entry = roster.describe(sites[0], ANSWER)
        self.plain = roster.describe(sites[1], None)

    def test_people_are_ordered_by_what_they_can_do_then_by_login(self):
        self.assertEqual([person["login"] for person in self.entry["people"]], ["platform-support", "amy", "zed", "left"])

    def test_someone_with_two_roles_is_shown_by_the_stronger(self):
        self.assertEqual(self.entry["people"][0]["role"], "administrator")

    def test_an_account_with_no_role_is_shown_and_named_as_powerless(self):
        self.assertIsNone(self.entry["people"][-1]["role"])
        self.assertIn("No role (cannot edit)", roster.render_site(self.entry))

    def test_sign_in_and_public_are_read_from_the_site(self):
        self.assertEqual((self.entry["sign_in"], self.entry["public"]), ("campus", False))

    def test_a_site_that_is_not_wordpress_is_still_listed(self):
        self.assertFalse(self.plain["wordpress"])
        self.assertIn("not a WordPress site", roster.render_table([self.plain]))
        self.assertIn("not a WordPress site", roster.render_site(self.plain))

    def test_the_table_counts_people_by_role(self):
        table = roster.render_table([self.entry, self.plain])
        self.assertIn("1 administrator, 2 editors, 1 no role", table)
        self.assertIn("2 site(s); 0 public; 0 held; 1 also answer at an old address.", table)

    def test_one_site_in_full_names_its_old_address(self):
        text = roster.render_site(self.entry)
        self.assertIn("chem-alpha.example.test  (sent on to this address)", text)
        self.assertIn("193.96 MiB of 2 GiB", text)

    def test_a_site_is_found_by_its_old_address(self):
        self.assertIs(roster.find([self.entry], "chem-alpha.example.test"), self.entry)
        self.assertIsNone(roster.find([self.entry], "nowhere.example.test"))


class People(unittest.TestCase):
    def test_one_person_on_two_sites_is_one_entry_whatever_the_capitals(self):
        first = roster.describe(roster.parse_listing(LISTING)[0], ANSWER)
        second = dict(first, domain="beta.cs.example.test", people=[
            {"login": "amy2", "name": "Amy", "email": "amy@EXAMPLE.test", "role": "author"}])
        people = roster.by_person([first, second])
        self.assertEqual(people[0]["email"], "Amy@example.test")
        self.assertEqual([place["domain"] for place in people[0]["places"]],
                         ["alpha.chem.example.test", "beta.cs.example.test"])
        self.assertEqual(len(people), 3)
        self.assertIn("3 person(s) with an account on this host, not counting", roster.render_people(people))

    def test_the_hosting_teams_own_account_is_left_out_and_missed_when_gone(self):
        sites = roster.parse_listing(LISTING)
        held = roster.describe(sites[0], ANSWER)
        lost = roster.describe(sites[0], dict(ANSWER, people=ANSWER["people"][:1]))
        lost["domain"] = "beta.cs.example.test"
        plain = roster.describe(sites[1], None)
        people = roster.by_person([held, lost, plain])
        self.assertNotIn("support@example.test", [record["email"] for record in people])
        text = roster.render_people(people, [held, lost, plain])
        self.assertIn("CHECK: beta.cs.example.test has no working platform-support account", text)
        self.assertNotIn("CHECK: alpha.chem.example.test", text)
        self.assertNotIn("CHECK: files.example.test", text)


class Freshness(unittest.TestCase):
    def setUp(self):
        sites = roster.parse_listing(LISTING)
        self.fresh = roster.describe(sites[0], ANSWER)
        self.old = dict(roster.describe(sites[0], dict(ANSWER, changed="2024-03-01 09:00:00")), domain="old.example.test")
        self.empty = dict(roster.describe(sites[0], dict(ANSWER, changed=None)), domain="empty.example.test")
        self.plain = roster.describe(sites[1], None)

    def test_the_day_of_the_last_edit_is_shown(self):
        self.assertEqual(self.fresh["changed"], "2026-11-30")
        self.assertIn("2026-11-30", roster.render_table([self.fresh]))

    def test_a_site_with_nothing_published_says_so(self):
        self.assertIsNone(self.empty["changed"])
        self.assertIn("never", roster.render_table([self.empty]))
        self.assertIn("nothing published yet", roster.render_site(self.empty))

    def test_stale_puts_the_longest_untouched_first_and_other_kinds_of_site_last(self):
        order = [entry["domain"] for entry in roster.stalest_first([self.plain, self.fresh, self.old, self.empty])]
        self.assertEqual(order, ["empty.example.test", "old.example.test", "alpha.chem.example.test", "files.example.test"])


class Held(unittest.TestCase):
    def setUp(self):
        sites = roster.parse_listing(LISTING)
        hold = {"alpha.chem.example.test": {"reason": "a picture on the People page", "since": "2026-12-05T15:00:00Z",
                                            "by": "pat", "closed": False}}
        self.held = roster.describe(sites[0], dict(ANSWER, public=True), hold)
        self.free = roster.describe(sites[0], dict(ANSWER, public=True), {})
        self.closed = roster.describe(sites[1], None, {"files.example.test": {"reason": "broken into", "closed": True}})

    def test_a_held_site_is_not_counted_as_public(self):
        table = roster.render_table([self.held, self.closed])
        self.assertIn("0 public; 2 held", table)
        self.assertIn("1 public; 0 held", roster.render_table([self.free]))

    def test_the_table_says_held_or_closed_where_public_would_be(self):
        self.assertEqual(roster.in_view(self.held), "held")
        self.assertEqual(roster.in_view(self.closed), "closed")
        self.assertEqual(roster.in_view(self.free), "yes")

    def test_a_campus_only_site_is_said_to_be_that_and_not_held(self):
        sites = roster.parse_listing(LISTING)
        hold = {"alpha.chem.example.test": {"reason": "the survey closes on Friday", "since": "2026-12-05T15:00:00Z",
                                            "by": "pat", "closed": False, "campus": True}}
        campus = roster.describe(sites[0], dict(ANSWER, public=True), hold)
        self.assertEqual(roster.in_view(campus), "campus only")
        text = roster.render_site(campus)
        self.assertIn("campus only the survey closes on Friday", text)
        self.assertNotIn("on hold", text)
        self.assertIn("0 public; 1 held", roster.render_table([campus]), "it is in the list of holds, and not counted as public")
        almost = roster.describe(sites[0], dict(ANSWER, public=True), {"alpha.chem.example.test": {"reason": "r", "campus": "yes"}})
        self.assertEqual(roster.in_view(almost), "held", "only a plain true is campus only")

    def test_one_site_in_full_gives_the_reason_and_who_asked(self):
        text = roster.render_site(self.held)
        self.assertIn("a picture on the People page", text)
        self.assertIn("asked for by pat", text)
        self.assertNotIn("on hold", roster.render_site(self.free))

    def test_a_missing_or_broken_list_means_nothing_is_held(self):
        self.assertEqual(roster.load_held("/nonexistent/held.json"), {})


class WhatCountsAsASiteBeingEdited(unittest.TestCase):
    """A roster kept current is a site kept current, and a visitor's message is not."""

    def catalog(self, plugins):
        import json
        import tempfile
        handle = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
        json.dump({"plugins": plugins}, handle)
        handle.close()
        self.addCleanup(lambda: Path(handle.name).unlink())
        return handle.name

    def test_pages_and_posts_always_count(self):
        self.assertEqual(roster.kinds_that_count(self.catalog([])), ["page", "post"])

    def test_a_catalog_plugins_own_kind_of_content_counts(self):
        path = self.catalog([{"slug": "people", "content_types": ["people_person"]}, {"slug": "forms"}])
        self.assertEqual(roster.kinds_that_count(path), ["page", "post", "people_person"])

    def test_the_real_catalog_counts_the_people_plugins_roster(self):
        kinds = roster.kinds_that_count(str(PLATFORM / "catalog.json"))
        self.assertIn("labmates_person", kinds)
        self.assertNotIn("tmm", kinds)

    def test_a_plugin_kept_from_a_file_counts_as_one_from_the_directory_does(self):
        import json
        path = self.catalog([{"slug": "forms"}])
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        data["kept_from_a_file"] = [{"slug": "ours", "content_types": ["our_person"]}, "not-an-entry"]
        Path(path).write_text(json.dumps(data), encoding="utf-8")
        self.assertEqual(roster.kinds_that_count(path), ["page", "post", "our_person"])
        data["kept_from_a_file"] = "not-a-list"
        Path(path).write_text(json.dumps(data), encoding="utf-8")
        self.assertEqual(roster.kinds_that_count(path), ["page", "post"])

    def test_the_real_catalog_never_counts_a_visitors_message(self):
        kinds = roster.kinds_that_count(str(PLATFORM / "catalog.json"))
        for kept_for_visitors in ("flamingo_inbound", "flamingo_contact", "revision", "attachment"):
            self.assertNotIn(kept_for_visitors, kinds)

    def test_a_catalog_that_cannot_be_read_means_pages_and_posts(self):
        self.assertEqual(roster.kinds_that_count("/nonexistent/catalog.json"), ["page", "post"])
        broken = self.catalog([])
        Path(broken).write_text("{not json")
        self.assertEqual(roster.kinds_that_count(broken), ["page", "post"])

    def test_a_name_that_is_not_a_plain_one_is_left_out(self):
        path = self.catalog([{"content_types": ["fine_one", "bad') OR 1=1 -- ", "", 7, "x" * 21, "Capital"]},
                             {"content_types": "not-a-list"}, "not-a-plugin"])
        self.assertEqual(roster.kinds_that_count(path), ["page", "post", "fine_one"])

    def test_the_question_names_exactly_those_kinds(self):
        code = roster.probe_code(["page", "post", "tmm"])
        self.assertIn("post_type IN ('page', 'post', 'tmm')", code)
        self.assertIn("post_status = 'publish'", code)

    def test_the_question_never_carries_a_name_it_was_not_safe_to_write(self):
        code = roster.probe_code(["page", "x') OR ('1'='1"])
        self.assertIn("post_type IN ('page')", code)
        self.assertEqual(roster.probe_code(["'"]), roster.probe_code(["page", "post"]))

    def test_the_question_is_still_one_php_statement_with_its_quotes_paired(self):
        code = roster.probe_code(roster.kinds_that_count(str(PLATFORM / "catalog.json")))
        self.assertEqual(code.count('"') % 2, 0)
        self.assertNotIn("\\'", code)
        self.assertNotIn("%s", code)


if __name__ == "__main__":
    unittest.main()
