"""The root-side half of the desk (platform/bin/desk-refresh), and the page it serves."""

import datetime
import importlib.machinery
import importlib.util
import json
import os
import tempfile
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
_loader = importlib.machinery.SourceFileLoader("desk_refresh", str(PLATFORM / "bin" / "desk-refresh"))
_spec = importlib.util.spec_from_loader("desk_refresh", _loader)
tool = importlib.util.module_from_spec(_spec)
_loader.exec_module(tool)

PAGE = (PLATFORM / "mu-plugin" / "research-web-hosting-desk.php").read_text(encoding="utf-8")
NOW = datetime.datetime(2026, 12, 5, 15, 0, 0, tzinfo=datetime.timezone.utc)
SITES = {"a.example.test", "b.example.test", "desk.example.test"}
MAY = {"pat@example.test"}


def hold(**changes):
    request = {"action": "hold", "site": "a.example.test", "reason": "a picture on the People page", "by": "Pat@Example.test"}
    request.update(changes)
    return request


def judge(request, held=None, results=()):
    return tool.judge(request, SITES, "desk.example.test", MAY, held or {}, list(results), NOW)


def done_hold(minutes_ago):
    at = (NOW - datetime.timedelta(minutes=minutes_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {"action": "hold", "outcome": "done", "at": at}


class WhatIsAllowed(unittest.TestCase):
    def test_a_good_request_becomes_one_site_hold_command_marked_as_from_the_desk(self):
        command, refusal = judge(hold())
        self.assertEqual(refusal, "")
        self.assertEqual(Path(command[0]).name, "site-hold")
        self.assertEqual(command[1:], ["a.example.test", "--reason", "a picture on the People page",
                                       "--by", "Pat@Example.test", "--via", "desk"])

    def test_the_command_can_never_close_a_site(self):
        for request in (hold(), hold(action="release"), hold(closed=True), hold(reason="x --closed")):
            command, _ = judge(request, {"a.example.test": {"via": "desk"}} if request["action"] == "release" else {})
            self.assertNotIn("--closed", command or [])

    def test_a_hold_asked_for_as_campus_only_becomes_that_command(self):
        command, refusal = judge(hold(campus=True))
        self.assertEqual(refusal, "")
        self.assertEqual(command[1:], ["a.example.test", "--reason", "a picture on the People page",
                                       "--by", "Pat@Example.test", "--via", "desk", "--campus-only"])
        self.assertNotIn("--closed", command)

    def test_only_a_plain_true_asks_for_campus_only(self):
        for almost in (False, None, "true", "1", 1, "yes", ["true"], {"campus": True}):
            command, refusal = judge(hold(campus=almost))
            self.assertEqual(refusal, "", almost)
            self.assertNotIn("--campus-only", command, almost)
        self.assertNotIn("--campus-only", judge(hold(reason="x --campus-only"))[0][4:])
        released, _ = judge(hold(action="release", campus=True), {"a.example.test": {"via": "desk"}})
        self.assertNotIn("--campus-only", released)

    def test_campus_only_is_a_hold_under_every_rule(self):
        self.assertIn("needs a reason", judge(hold(campus=True, reason=" "))[1])
        self.assertIn("cannot be held", judge(hold(campus=True, site="desk.example.test"))[1])
        self.assertIn("nobody with that address", judge(hold(campus=True, by="mallory@example.test"))[1])
        self.assertIn("already on hold", judge(hold(campus=True), {"a.example.test": {"reason": "x"}})[1])
        self.assertIn("already campus only", judge(hold(), {"a.example.test": {"reason": "x", "campus": True}})[1])
        self.assertIn("already campus only", judge(hold(campus=True), {"a.example.test": {"reason": "x", "campus": True}})[1])
        self.assertIn("already closed", judge(hold(campus=True), {"a.example.test": {"reason": "x", "closed": True, "campus": True}})[1])

    def test_campus_only_holds_count_toward_the_same_five_an_hour(self):
        five = [done_hold(minutes) for minutes in (1, 10, 20, 30, 59)]
        command, refusal = judge(hold(campus=True), results=five)
        self.assertIsNone(command)
        self.assertIn("limit", refusal)
        self.assertIsNotNone(judge(hold(campus=True), results=five[:4])[0])
        # What a campus-only hold leaves in the record is a hold like any other, so it is counted against the next one.
        self.assertEqual(tool.holds_in_the_past_hour(five[:4] + [{"action": "hold", "outcome": "done", "at": NOW.strftime("%Y-%m-%dT%H:%M:%SZ")}], NOW),
                         tool.HOLDS_PER_HOUR)

    def test_only_a_hold_or_a_release_can_be_asked_for(self):
        for action in ("close", "closed", "remove", "", None, ["hold"]):
            self.assertIsNone(judge(hold(action=action))[0])

    def test_the_site_has_to_be_one_on_this_host(self):
        for site in ("c.example.test", "", None, "a.example.test;", "../etc", "--all", ["a.example.test"]):
            command, refusal = judge(hold(site=site))
            self.assertIsNone(command)
            self.assertIn("no such site", refusal)

    def test_the_desk_cannot_hold_itself(self):
        self.assertIsNone(judge(hold(site="desk.example.test"))[0])

    def test_the_person_named_has_to_be_an_editor_of_the_desk(self):
        for by in ("mallory@example.test", "", None, "pat", "pat@example.test --via x"):
            command, refusal = judge(hold(by=by))
            self.assertIsNone(command)
            self.assertIn("nobody with that address", refusal)

    def test_a_hold_needs_a_reason_and_a_site_not_already_held(self):
        self.assertIn("needs a reason", judge(hold(reason="  \n "))[1])
        self.assertIn("already on hold", judge(hold(), {"a.example.test": {"reason": "x"}})[1])
        self.assertIn("already closed", judge(hold(), {"a.example.test": {"reason": "x", "closed": True}})[1])

    def test_a_reason_cannot_carry_a_second_line_or_an_option_of_its_own(self):
        command, _ = judge(hold(reason="first line\n--closed\x00"))
        self.assertEqual(command[command.index("--reason") + 1], "first line --closed")
        self.assertEqual(command.count("--reason"), 1)

    def test_no_more_than_five_holds_an_hour(self):
        recent = [done_hold(m) for m in (1, 5, 10, 20, 59)]
        command, refusal = judge(hold(), results=recent)
        self.assertIsNone(command)
        self.assertIn("limit", refusal)
        self.assertIsNotNone(judge(hold(), results=recent[:4])[0])
        self.assertIsNotNone(judge(hold(), results=[done_hold(m) for m in (61, 70, 80, 90, 100)])[0],
                             "holds from more than an hour ago do not count")

    def test_refused_requests_and_releases_do_not_use_up_the_limit(self):
        noise = [{"action": "hold", "outcome": "refused", "at": done_hold(1)["at"]}] * 9 \
            + [{"action": "release", "outcome": "done", "at": done_hold(1)["at"]}] * 9
        self.assertIsNotNone(judge(hold(), results=noise)[0])


class Releasing(unittest.TestCase):
    def release(self, entry):
        return judge(hold(action="release"), {"a.example.test": entry} if entry else {})

    def test_the_desk_can_release_what_the_desk_held(self):
        command, _ = self.release({"reason": "x", "via": "desk"})
        self.assertEqual(command[1:3], ["a.example.test", "--release"])

    def test_it_cannot_release_what_the_hosting_team_held(self):
        self.assertIn("theirs to release", self.release({"reason": "x"})[1])
        self.assertIn("theirs to release", self.release({"reason": "x", "via": "console"})[1])

    def test_it_cannot_reopen_a_closed_site_even_one_it_held_first(self):
        self.assertIn("closed", self.release({"reason": "x", "via": "desk", "closed": True})[1])

    def test_it_cannot_release_a_site_that_is_not_held(self):
        self.assertIn("not on hold", self.release(None)[1])

    def test_a_campus_only_hold_is_released_as_any_other_is(self):
        command, refusal = self.release({"reason": "x", "via": "desk", "campus": True})
        self.assertEqual(refusal, "")
        self.assertEqual(command[1:], ["a.example.test", "--release", "--by", "Pat@Example.test", "--via", "desk"])
        self.assertIn("theirs to release", self.release({"reason": "x", "campus": True})[1])


class ReadingWhatWasAsked(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.me = os.getuid()

    def put(self, name, text):
        with open(os.path.join(self.folder, name), "w", encoding="utf-8") as handle:
            handle.write(text)

    def test_every_file_is_removed_whether_or_not_it_could_be_read(self):
        self.put("1.json", json.dumps(hold()))
        self.put("2.json", "{not json")
        self.put("3.json", "x" * (tool.REQUEST_LIMIT + 1))
        os.mkdir(os.path.join(self.folder, "a-folder"))
        self.put("a-folder/inside.json", "{}")
        found, crowded = tool.collect(self.folder, self.me)
        self.assertEqual(os.listdir(self.folder), [])
        self.assertEqual((found, crowded), ([hold(), None], {}), "the oversized file is dropped unread; the broken one is reported as unreadable")

    def test_a_link_is_never_followed(self):
        outside = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
        outside.write(json.dumps(hold(site="b.example.test")))
        outside.close()
        os.symlink(outside.name, os.path.join(self.folder, "link.json"))
        self.assertEqual(tool.collect(self.folder, self.me), ([], {}))
        self.assertEqual(os.listdir(self.folder), [])
        self.assertTrue(os.path.exists(outside.name), "the file the link pointed at is untouched")
        os.unlink(outside.name)

    def test_a_file_from_any_other_account_is_ignored(self):
        self.put("1.json", json.dumps(hold()))
        self.assertEqual(tool.collect(self.folder, self.me + 1), ([], {}))
        self.assertEqual(os.listdir(self.folder), [])

    def test_one_askers_flood_is_cut_to_a_few_counted_and_cleared(self):
        for number in range(tool.REQUESTS_PER_RUN + 15):
            self.put("%03d.json" % number, json.dumps(hold()))
        found, crowded = tool.collect(self.folder, self.me)
        self.assertEqual(len(found), tool.PER_ASKER_PER_RUN)
        self.assertEqual(crowded, {hold()["by"].lower(): tool.REQUESTS_PER_RUN + 15 - tool.PER_ASKER_PER_RUN})
        self.assertEqual(os.listdir(self.folder), [])

    def test_a_flood_from_one_person_does_not_cost_anyone_else_their_place(self):
        # Found in review: 240 files from one reader and 3 from three others; 20 were read, none of them the three.
        for number in range(240):
            self.put("%04d.json" % number, json.dumps(dict(hold(), by="flood@example.test")))
        for number, who in enumerate(("a@example.test", "b@example.test", "c@example.test")):
            self.put("9%03d.json" % number, json.dumps(dict(hold(), by=who)))
        found, crowded = tool.collect(self.folder, self.me)
        self.assertEqual(sorted(one["by"] for one in found),
                         ["a@example.test", "b@example.test", "c@example.test"] + ["flood@example.test"] * tool.PER_ASKER_PER_RUN)
        self.assertEqual(crowded, {"flood@example.test": 240 - tool.PER_ASKER_PER_RUN})
        self.assertEqual(os.listdir(self.folder), [])

    def test_when_a_run_is_full_what_is_left_waits_for_the_next_and_is_not_removed(self):
        for number in range(tool.REQUESTS_PER_RUN + 5):
            self.put("%03d.json" % number, json.dumps(dict(hold(), by="p%d@example.test" % number)))
        found, crowded = tool.collect(self.folder, self.me)
        self.assertEqual((len(found), crowded, len(os.listdir(self.folder))), (tool.REQUESTS_PER_RUN, {}, 5))
        found, _ = tool.collect(self.folder, self.me)
        self.assertEqual([one["by"] for one in found], ["p%d@example.test" % number for number in range(tool.REQUESTS_PER_RUN, tool.REQUESTS_PER_RUN + 5)])
        self.assertEqual(os.listdir(self.folder), [])

    def test_who_asked_is_read_the_same_however_it_is_capitalized_and_broken_files_share_one_few(self):
        for number in range(5):
            self.put("%03d.json" % number, json.dumps(dict(hold(), by=("Lee@Example.Test", " lee@example.test ")[number % 2])))
        for number in range(5):
            self.put("b%03d.json" % number, "{not json")
        found, crowded = tool.collect(self.folder, self.me)
        self.assertEqual(len([one for one in found if one]), tool.PER_ASKER_PER_RUN)
        self.assertEqual(found.count(None), tool.PER_ASKER_PER_RUN)
        self.assertEqual(crowded, {"lee@example.test": 2, "": 2})


class TheHourlyLimitsAreCountedByTime(unittest.TestCase):
    """Found in review: the limits were counted from the last hundred lines of the record, and refused requests aged them out."""

    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.path = os.path.join(holder.name, "state", "tally.json")

    def at(self, minutes_ago):
        return (NOW - datetime.timedelta(minutes=minutes_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")

    def test_what_was_done_in_the_hour_is_kept_and_older_is_dropped(self):
        tool.save_tally({"done": [{"at": self.at(10), "action": "hold"}, {"at": self.at(70), "action": "hold"},
                                  {"at": self.at(5), "action": "invite"}, {"at": self.at(5), "action": "site"},
                                  {"at": "yesterday", "action": "hold"}, "nonsense"], "untold": 4, "told": self.at(3)}, self.path)
        tally = tool.load_tally(NOW, self.path)
        self.assertEqual([(one["action"], one["at"]) for one in tally["done"]], [("hold", self.at(10)), ("invite", self.at(5))])
        self.assertEqual((tally["untold"], tally["told"]), (4, self.at(3)))
        self.assertEqual(tool.holds_in_the_past_hour(tally["done"], NOW), 1)
        self.assertEqual(oct(os.stat(self.path).st_mode & 0o777), "0o600")

    def test_no_file_or_a_broken_one_counts_nothing_and_says_nothing_was_told(self):
        self.assertEqual(tool.load_tally(NOW, self.path), {"done": [], "untold": 0, "told": ""})
        os.makedirs(os.path.dirname(self.path))
        with open(self.path, "w") as handle:
            handle.write("[1, 2")
        self.assertEqual(tool.load_tally(NOW, self.path), {"done": [], "untold": 0, "told": ""})

    def test_a_hundred_refusals_do_not_bring_the_count_back_to_nothing(self):
        done = [{"at": self.at(10), "action": "hold", "outcome": "done"}] * tool.HOLDS_PER_HOUR
        record = done + [{"at": self.at(1), "action": "welcome", "outcome": "refused", "by": "p%d@example.test" % number} for number in range(150)]
        self.assertEqual(tool.holds_in_the_past_hour(tool.kept_results(record), NOW), 0, "enough people refused, and the shown record has lost them")
        tool.save_tally({"done": done, "untold": 0, "told": ""}, self.path)
        self.assertEqual(tool.holds_in_the_past_hour(tool.load_tally(NOW, self.path)["done"], NOW), tool.HOLDS_PER_HOUR)

    def test_the_run_counts_from_the_tally_and_never_from_the_shown_record(self):
        source = (PLATFORM / "bin" / "desk-refresh").read_text(encoding="utf-8")
        main = source[source.index("def main():"):]
        for judged in ("judge_welcome(request, tree_now, accounts, counted, now)", "judge_access(request, sites, desk, accounts, access_now, counted, now)",
                       "judge(request, sites, desk, allowed, held, counted, now, reach)"):
            self.assertIn(judged, main)
        self.assertNotIn("results, now", main)
        self.assertIn('counted.append({"at": result["at"], "action": result["action"], "outcome": "done"})', main)
        self.assertLess(main.index("save_tally(tally)"), main.index('write_for_desk(results_path, {"results": kept_results(results)}'))

    def test_one_asker_cannot_fill_the_record_the_desk_shows(self):
        record = [{"at": self.at(30), "by": "lee@example.test", "action": "invite", "outcome": "done"}] \
            + [{"at": self.at(1), "by": "flood@example.test", "action": "welcome", "outcome": "refused"}] * 300
        kept = tool.kept_results(record)
        self.assertEqual(len(kept), tool.RESULTS_PER_ASKER + 1)
        self.assertEqual(kept[0]["by"], "lee@example.test", "oldest first, as before")

    def test_refusals_are_told_together_and_not_more_often_than_every_so_often(self):
        self.assertTrue(tool.time_to_tell({"told": ""}, NOW))
        self.assertFalse(tool.time_to_tell({"told": self.at(2)}, NOW))
        self.assertTrue(tool.time_to_tell({"told": self.at(11)}, NOW))
        self.assertTrue(tool.time_to_tell({"told": "nonsense"}, NOW))
        source = (PLATFORM / "bin" / "desk-refresh").read_text(encoding="utf-8")
        loop = source[source.index("        for request in asked:"):source.index("        finished = datetime.datetime.now(datetime.timezone.utc)")]
        refused = loop[loop.index('if result["outcome"] != "done" and not for_the_host:'):]
        self.assertLess(refused.index("continue"), refused.index("tell("), "a refusal is set aside before the line that tells of one request")

    def test_requests_removed_unread_are_said_to_whoever_sent_them(self):
        source = (PLATFORM / "bin" / "desk-refresh").read_text(encoding="utf-8")
        self.assertIn('"action": "many"', source)
        self.assertIn('"many"', source[source.index("PERSONAL_ACTIONS ="):source.index("LIMITED_ACTIONS =")])
        self.assertIn("many: 'Several requests at once'", (PLATFORM / "desk" / "dash.js").read_text(encoding="utf-8"))

    def test_the_page_makes_one_person_wait_a_moment_between_requests(self):
        handler = PAGE[PAGE.index("'admin_post_research_web_hosting_desk_request'"):]
        wait = handler[handler.index("One request at a time from one person."):handler.index("$site   = isset( $_POST['site'] )")]
        self.assertIn("$back( 'soon' );", wait)
        self.assertIn("get_current_user_id()", wait)
        self.assertLess(handler.index("$back( 'soon' );"), handler.index("file_put_contents"), "nothing is written down for a request that came too soon")
        self.assertIn("soon: 'Nothing was asked: that came a moment after your last request.", (PLATFORM / "desk" / "forms.js").read_text(encoding="utf-8"))


class AfterARequest(unittest.TestCase):
    def test_only_who_is_held_is_brought_up_to_date(self):
        data = {"generated": "then", "sites": [{"domain": "a.example.test", "title": "A", "held": None},
                                               {"domain": "b.example.test", "title": "B", "held": {"reason": "old"}}]}
        fresh = tool.with_holds(data, {"a.example.test": {"reason": "new", "via": "desk"}})
        self.assertEqual(fresh["sites"][0]["held"], {"reason": "new", "via": "desk"})
        self.assertIsNone(fresh["sites"][1]["held"], "a site released since the list was written is shown as released")
        self.assertEqual(fresh["generated"], "then", "the list does not claim to be newer than it is")
        self.assertEqual(fresh["sites"][0]["title"], "A")

    def test_a_campus_only_site_is_handed_to_the_page_as_one(self):
        data = {"generated": "then", "sites": [{"domain": "a.example.test", "title": "A", "held": None},
                                               {"domain": "b.example.test", "title": "B", "held": None}]}
        fresh = tool.with_holds(data, {"a.example.test": {"reason": "the survey", "via": "desk", "closed": False, "campus": True},
                                       "b.example.test": {"reason": "a picture", "via": "desk", "closed": False}})
        self.assertIs(fresh["sites"][0]["held"]["campus"], True)
        self.assertNotIn("campus", fresh["sites"][1]["held"], "an ordinary hold does not say it")

    def test_what_the_page_is_handed_reaches_each_persons_own_file(self):
        whole = whole_list()
        whole = tool.with_holds(whole, {"volt.ece.example.test": {"reason": "the survey", "via": "desk", "closed": False, "campus": True}})
        tree = campus()
        tool.site_tree.add_staff(tree, "pat@example.test", "eng")
        mine = tool.pages(whole, tree, ACCOUNTS)[tool.person_file("pat@example.test")]
        self.assertIs(mine["sites"][0]["held"]["campus"], True)


class Settings(unittest.TestCase):
    def test_the_desk_site_is_read_from_the_platforms_settings(self):
        text = "CANARY=guide.example.test\nDESK_SITE=desk.example.test\nREBOOT_WINDOW='Sun *-*-* 05:30:00'\n"
        self.assertEqual(tool.setting(text, "DESK_SITE"), "desk.example.test")
        self.assertEqual(tool.setting(text, "REBOOT_WINDOW"), "Sun *-*-* 05:30:00")
        self.assertEqual(tool.setting("CANARY=x\n", "DESK_SITE"), "")


def campus():
    tree = tool.site_tree.empty()
    tool.site_tree.set_node(tree, "eng", "College of Engineering")
    tool.site_tree.set_node(tree, "ece", "Electrical and Computer Engineering", "eng")
    tool.site_tree.set_node(tree, "chem", "Chemistry")
    return tree


PRIVATE = "wp-includes/load.php does not match what WordPress shipped"
SPOKEN = "PHP stopped with a fatal error 5 time(s) in the last day; most often: Your desk session has expired, sign in again at"


def whole_list():
    report = {"when": "2026-12-07 04:10", "sites": [{
        "domain": "volt.ece.example.test", "php_fatals": 5,
        "concerns": [PRIVATE, SPOKEN, "50 MB left of its 2048 MB disk limit"], "security": [PRIVATE], "quoted": [SPOKEN],
        "failures": ["plugin akismet: PWNED says the site"], "updated": ["WordPress 7.1.4 -> 7.1.5"]}]}
    return tool.with_night({"generated": "2026-12-07T09:00:00Z", "desk": "desk.example.test", "sites": [
        {"domain": "volt.ece.example.test", "account": "ece_volt", "title": "Volt", "held": None},
        {"domain": "bond.chem.example.test", "account": "chem_bond", "title": "Bond", "held": None},
        {"domain": "desk.example.test", "account": "desk", "title": "The Desk", "held": None},
    ]}, report)


ACCOUNTS = {
    "pat@example.test": {"login": "pat", "roles": ["editor"]},
    "web@example.test": {"login": "web", "roles": ["editor"]},
    "kim@example.test": {"login": "kim", "roles": ["subscriber"]},
}


class AskingWithinTheTree(unittest.TestCase):
    def test_with_nobody_named_the_tree_refuses_nothing(self):
        self.assertIsNotNone(tool.judge(hold(), SITES, "desk.example.test", MAY, {}, [], NOW, None)[0])

    def test_a_hold_is_refused_outside_the_part_of_the_tree_that_names_the_asker(self):
        reach = {"pat@example.test": {"b.example.test"}}
        command, refusal = tool.judge(hold(), SITES, "desk.example.test", MAY, {}, [], NOW, reach)
        self.assertIsNone(command)
        self.assertIn("not under any part of the tree", refusal)
        self.assertIsNotNone(tool.judge(hold(site="b.example.test"), SITES, "desk.example.test", MAY, {}, [], NOW, reach)[0])

    def test_an_editor_of_the_desk_named_nowhere_may_ask_for_nothing(self):
        self.assertIsNone(tool.judge(hold(), SITES, "desk.example.test", MAY, {}, [], NOW, {})[0])
        self.assertIsNone(tool.judge(hold(), SITES, "desk.example.test", MAY, {}, [], NOW, {"pat@example.test": set()})[0])

    def test_a_release_is_held_to_the_same_part(self):
        held = {"a.example.test": {"reason": "x", "via": "desk"}}
        self.assertIsNone(tool.judge(hold(action="release"), SITES, "desk.example.test", MAY, held, [], NOW, {"pat@example.test": set()})[0])

    def test_being_named_on_the_tree_does_not_make_anyone_an_editor(self):
        reach = {"mallory@example.test": {"a.example.test"}}
        command, refusal = tool.judge(hold(by="mallory@example.test"), SITES, "desk.example.test", MAY, {}, [], NOW, reach)
        self.assertIsNone(command)
        self.assertIn("nobody with that address", refusal)

    def test_the_reach_comes_from_the_hosts_own_tree_and_not_from_the_request(self):
        source = (PLATFORM / "bin" / "desk-refresh").read_text(encoding="utf-8")
        self.assertIn("reach = site_tree.reach(tree, whole[\"sites\"] if whole else [])", source)
        # Where a site sits is never taken from a request.  (A welcome names the unit it is for, which is another matter.)
        holds = source[source.index("def judge(request, sites, desk"):source.index("INVITES_PER_HOUR = ")]
        self.assertNotIn("request.get(\"node\")", holds)


class WhatTheNightSaid(unittest.TestCase):
    def test_failures_need_someone_concerns_are_looked_at_updates_are_for_information(self):
        lines, kept_back = tool.notices({"failures": ["plugin x: no room"], "concerns": ["50 MB left"], "security": [], "quoted": [],
                                         "updated": ["WordPress 7.1.4 -> 7.1.5", "plugin y 1 -> 2"]})
        self.assertEqual([line["level"] for line in lines], ["needs", "look", "info"])
        self.assertIn("WordPress 7.1.4 -> 7.1.5; plugin y 1 -> 2", lines[2]["text"])
        self.assertEqual(kept_back, 0)

    def test_a_security_finding_is_counted_and_its_words_are_not_copied(self):
        lines, kept_back = tool.notices({"concerns": ["a hole in plugin x", "an untidy folder"], "security": ["a hole in plugin x"], "quoted": []})
        self.assertEqual(kept_back, 1)
        self.assertEqual([line["text"] for line in lines], ["an untidy folder"])

    def test_a_report_from_before_the_night_marked_its_lines_keeps_every_concern_back(self):
        for stock in ({"concerns": ["a hole in plugin x", "50 MB left"]},
                      {"concerns": ["a hole in plugin x", "50 MB left"], "security": []},
                      {"concerns": ["a hole in plugin x", "50 MB left"], "quoted": []},
                      {"concerns": ["a hole in plugin x", "50 MB left"], "security": "none", "quoted": []}):
            self.assertEqual(tool.notices(stock), ([], 2), stock)

    def test_words_a_site_wrote_in_its_own_log_are_never_repeated(self):
        lines, kept_back = tool.notices({"concerns": [SPOKEN], "security": [], "quoted": [SPOKEN], "php_fatals": 5})
        self.assertEqual(kept_back, 0)
        self.assertEqual(len(lines), 1)
        self.assertIn("5 time(s)", lines[0]["text"])
        self.assertNotIn("session has expired", json.dumps(lines))

    def test_why_an_update_failed_is_whatever_the_site_printed_so_only_the_count_is_shown(self):
        lines, _ = tool.notices({"failures": ["plugin x: Sign in again at the address below", "theme y: z"], "security": [], "quoted": []})
        self.assertEqual(len(lines), 1)
        self.assertIn("failed for 2 thing(s)", lines[0]["text"])
        self.assertNotIn("Sign in again", lines[0]["text"])

    def test_a_site_that_stopped_answering_says_so(self):
        self.assertEqual(tool.notices({"broken": [200, 500], "concerns": []})[0][0]["level"], "needs")

    def test_a_site_the_night_did_not_see_has_no_notices(self):
        data = tool.with_night({"sites": [{"domain": "new.example.test"}]}, {"when": "2026-12-07 04:10", "sites": []})
        self.assertEqual((data["sites"][0]["notices"], data["sites"][0]["kept_back"]), ([], 0))
        self.assertEqual(data["night"], "2026-12-07 04:10")
        self.assertEqual(tool.with_night({"sites": [{"domain": "a"}]}, {})["sites"][0]["notices"], [], "no report at all is no notices")

    def test_the_nightly_job_marks_security_findings_and_what_it_quotes(self):
        night = (PLATFORM / "bin" / "fleet-update").read_text(encoding="utf-8")
        self.assertIn('stock["security"] = list(planted)', night)
        self.assertIn('stock["security"] = sentences + stock["security"]', night)
        self.assertIn('stock["security"] = [finding["sentence"] for finding in findings] + stock.get("security", [])', night)
        self.assertIn('stock["quoted"].append(stock["concerns"][0])', night)

    def test_nothing_kept_back_is_written_anywhere_but_the_nights_own_report(self):
        text = json.dumps(whole_list())
        for words in ("does not match", "session has expired", "PWNED"):
            self.assertNotIn(words, text, "even root's own copy of the list holds a count and not the words")


class WhatEachPersonIsGiven(unittest.TestCase):
    def setUp(self):
        self.tree = campus()
        tool.site_tree.add_staff(self.tree, "pat@example.test", "eng")
        tool.site_tree.add_staff(self.tree, "web@example.test", "top")

    def test_with_nobody_named_there_is_one_file_for_everyone_as_before(self):
        files = tool.pages(whole_list(), campus(), ACCOUNTS)
        self.assertEqual(list(files), ["sites.json"])
        self.assertFalse(files["sites.json"]["cut"])
        self.assertEqual(len(files["sites.json"]["sites"]), 3)

    def test_with_anyone_named_there_is_a_file_per_account_and_none_for_all(self):
        files = tool.pages(whole_list(), self.tree, ACCOUNTS)
        self.assertNotIn("sites.json", files)
        self.assertEqual(set(files), {tool.person_file(address) for address in ACCOUNTS})

    def test_each_file_holds_only_that_persons_part(self):
        files = tool.pages(whole_list(), self.tree, ACCOUNTS)
        pat = files[tool.person_file("pat@example.test")]
        self.assertEqual([site["domain"] for site in pat["sites"]], ["volt.ece.example.test"])
        self.assertNotIn("chem", json.dumps(pat).lower())
        self.assertNotIn("bond", json.dumps(pat).lower())
        web = files[tool.person_file("web@example.test")]
        self.assertEqual(len(web["sites"]), 3)
        kim = files[tool.person_file("kim@example.test")]
        self.assertEqual((kim["roots"], kim["nodes"], kim["sites"]), ([], [], []), "an account named nowhere gets an empty list")
        self.assertTrue(kim["cut"])

    def test_the_detail_of_a_security_finding_reaches_no_file_the_desk_can_read(self):
        files = tool.pages(whole_list(), self.tree, ACCOUNTS)
        everything = json.dumps(files)
        for words in ("does not match", "session has expired", "PWNED"):
            self.assertNotIn(words, everything)
        pat = json.dumps(files[tool.person_file("pat@example.test")])
        web = json.dumps(files[tool.person_file("web@example.test")])
        self.assertIn(tool.LOOKING, pat)
        self.assertNotIn(tool.LOOKING, web)
        self.assertIn(tool.AT_THE_HOST % 1, web, "people on top are told how many, and where the detail is")
        self.assertNotIn("last-night", pat)
        for text in (pat, web):
            self.assertIn("50 MB left of its 2048 MB disk limit", text, "what an overseer can act on is still shown")
            self.assertIn("PHP stopped with a fatal error 5 time(s) in the past day", text)
            self.assertNotIn("kept_back", text, "the count itself is not handed over, only the sentence")

    def test_with_nobody_named_nobody_is_told_more_than_that_someone_is_looking(self):
        text = json.dumps(tool.pages(whole_list(), campus(), ACCOUNTS))
        self.assertNotIn("does not match", text)
        self.assertNotIn("last-night", text)
        self.assertIn(tool.LOOKING, text)

    def test_what_was_asked_is_cut_the_same_way(self):
        results = [{"action": "hold", "site": "bond.chem.example.test", "by": "web@example.test", "outcome": "done"},
                   {"action": "hold", "site": "volt.ece.example.test", "by": "pat@example.test", "outcome": "done"}]
        files = tool.pages(whole_list(), self.tree, ACCOUNTS, None, results)
        self.assertEqual([r["site"] for r in files[tool.person_file("pat@example.test")]["results"]], ["volt.ece.example.test"])
        self.assertEqual(len(files[tool.person_file("web@example.test")]["results"]), 2)
        self.assertEqual(files[tool.person_file("kim@example.test")]["results"], [])

    def test_people_on_top_are_told_about_an_administrator_who_could_pass_as_anyone(self):
        accounts = dict(ACCOUNTS, **{"sam@example.test": {"login": "sam", "roles": ["administrator"]},
                                     "support@example.test": {"login": "platform-support", "roles": ["administrator"]}})
        tool.site_tree.add_staff(self.tree, "ghost@example.test", "chem")
        files = tool.pages(whole_list(), self.tree, accounts)
        said = " ".join(files[tool.person_file("web@example.test")]["checks"])
        self.assertIn("sam@example.test is an Administrator of the desk site", said)
        self.assertIn("decide who may ask for holds", said)
        self.assertNotIn("support@example.test", said)
        self.assertIn("ghost@example.test is named on the tree and has no account on the desk", said)
        self.assertNotIn("checks", files[tool.person_file("pat@example.test")])

    def test_the_file_name_is_a_digest_of_the_address_in_lower_case(self):
        self.assertEqual(tool.person_file(" Pat@Example.TEST "), tool.person_file("pat@example.test"))
        self.assertRegex(tool.person_file("pat@example.test"), r"^people/[0-9a-f]{64}\.json$")
        self.assertIn("'people/' . hash( 'sha256', strtolower( trim( (string) wp_get_current_user()->user_email ) ) ) . '.json'", PAGE)

    def test_accounts_are_read_with_their_roles(self):
        text = json.dumps([{"user_login": "pat", "user_email": "Pat@Example.test", "roles": "editor,author"},
                           {"user_login": "odd", "user_email": "not-an-address", "roles": "administrator"}])
        accounts = tool.read_accounts(text)
        self.assertEqual(accounts, {"pat@example.test": {"login": "pat", "roles": ["editor", "author"], "name": ""}})
        self.assertEqual(tool.may_ask(dict(accounts, **ACCOUNTS)), {"pat@example.test", "web@example.test"})
        with self.assertRaises(RuntimeError):
            tool.read_accounts("Error: could not connect")


class HowABackupStands(unittest.TestCase):
    NOW = 1796700000

    def at(self, hours_ago):
        return datetime.datetime.fromtimestamp(self.NOW - hours_ago * 3600, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    def line(self, hours_ago=5, **more):
        entry = {"last_attempt": self.at(5), "last_good": self.at(hours_ago), "checked": True, "kept_bytes": 1000, "kept_backups": 3}
        entry.update(more)
        return tool.backup_line(entry, self.NOW)

    def test_backed_up_last_night_and_checked_is_one_quiet_line(self):
        line = self.line()
        self.assertEqual(line["level"], "info")
        self.assertRegex(line["text"], r"^Backed up \d{4}-\d{2}-\d{2}; 3 night\(s\) kept\.$")

    def test_more_than_a_day_and_six_hours_is_late_and_says_who_knows(self):
        self.assertEqual(self.line(29)["level"], "info")
        late = self.line(31)
        self.assertEqual(late["level"], "look")
        self.assertIn("late", late["text"])
        self.assertIn(tool.TOLD, late["text"])

    def test_three_nights_without_one_is_not_backed_up(self):
        self.assertEqual(self.line(24 * 2 + 7)["level"], "look", "two nights missed is late")
        self.assertEqual(self.line(24 * 3 + 5)["level"], "look", "the third night has the same six hours' grace as the first")
        missing = self.line(24 * 3 + 7)
        self.assertEqual(missing["level"], "needs")
        self.assertIn("Not backed up since", missing["text"])
        self.assertIn(tool.TOLD, missing["text"])

    def test_never_backed_up_needs_someone(self):
        for never in (None, "", "yesterday", 5):
            self.assertEqual(self.line(last_good=never)["level"], "needs")

    def test_sent_last_night_but_a_check_failed_is_not_fine(self):
        for checked in (False, None, "true", 1):
            line = self.line(checked=checked)
            self.assertEqual(line["level"], "look", checked)
            self.assertIn("did not finish it or could not check it", line["text"])

    def test_a_site_the_last_run_did_not_know_is_new_and_not_late(self):
        self.assertEqual(tool.backup_line(None, self.NOW)["level"], "info")
        self.assertIn("next one", tool.backup_line(None, self.NOW)["text"])

    def test_sizes_restic_could_not_give_are_not_a_failed_backup(self):
        line = self.line(kept_bytes=None, kept_backups=None)
        self.assertEqual(line["level"], "info")
        self.assertNotIn("night(s)", line["text"])

    def record(self, written_hours_ago=5, **sites):
        return {"written": self.at(written_hours_ago), "restore_proven": "2026-12-07",
                "host": {"last_good": self.at(5), "checked": True, "kept_backups": 3},
                "sites": sites or {"a.example.test": {"last_good": self.at(5), "checked": True, "kept_backups": 2}}}

    def sites(self):
        return {"sites": [{"domain": "a.example.test", "notices": [{"level": "look", "text": "50 MB left"}]},
                          {"domain": "new.example.test", "notices": []}]}

    def test_a_last_good_backup_in_a_time_that_has_not_come_is_not_believed(self):
        """Found in review: a last good backup dated 2099 read "Backed up 2099-01-01" until that day."""
        record = self.record(**{"a.example.test": {"last_good": "2099-01-01T00:00:00Z", "checked": True, "kept_backups": 2}})
        data = tool.with_backups(self.sites(), record, self.NOW)
        line = data["sites"][0]["notices"][-1]
        self.assertEqual((line["level"], line["dial"]), ("look", "backups"))
        self.assertIn("Nothing is known about its backup", line["text"])
        self.assertNotIn("2099", line["text"])
        self.assertNotIn("unbelieved", line, "the mark is the tool's own and is not written for the page")
        self.assertNotIn("has been told", line["text"], "nobody has, until the people on top read the check")
        self.assertEqual(len(data["backup_checks"]), 1)
        self.assertIn("1 last good backup(s)", data["backup_checks"][0])

    def test_a_record_written_in_a_time_that_has_not_come_is_an_old_record(self):
        record = self.record()
        record["written"] = "2099-01-01T00:00:00Z"
        data = tool.with_backups(self.sites(), record, self.NOW)
        self.assertEqual(data["sites"][0]["notices"][-1]["level"], "look")
        self.assertIn("late", data["sites"][0]["notices"][-1]["text"])
        self.assertTrue(any("has not come yet" in check and "clock" in check for check in data["backup_checks"]))

    def test_a_record_with_nothing_odd_in_it_gives_top_nothing_to_read(self):
        self.assertEqual(tool.with_backups(self.sites(), self.record(), self.NOW)["backup_checks"], [])
        self.assertEqual(tool.with_backups(self.sites(), None, self.NOW)["backup_checks"], [])

    def test_each_site_gains_its_line_after_what_the_night_said(self):
        data = tool.with_backups(self.sites(), self.record(), self.NOW)
        self.assertEqual([line["text"][:9] for line in data["sites"][0]["notices"]], ["50 MB lef", "Backed up"])
        self.assertIn("next one", data["sites"][1]["notices"][0]["text"])
        self.assertEqual(data["rehearsed"], "2026-12-07")
        self.assertIsNone(data["host_backup"])

    def test_a_host_that_keeps_no_record_says_nothing_about_backups(self):
        for record in (None, {}, [], {"sites": []}, "x"):
            data = tool.with_backups(self.sites(), record, self.NOW)
            self.assertEqual(len(data["sites"][0]["notices"]), 1, record)
            self.assertEqual(data["sites"][1]["notices"], [])
            self.assertIsNone(data["rehearsed"])

    def test_a_record_nobody_has_renewed_makes_every_site_late(self):
        data = tool.with_backups(self.sites(), self.record(written_hours_ago=40), self.NOW)
        self.assertEqual(data["sites"][0]["notices"][1]["level"], "look")
        self.assertIn("late", data["sites"][0]["notices"][1]["text"])
        self.assertEqual(data["sites"][1]["notices"][0]["level"], "look")
        self.assertIn("nothing is known", data["sites"][1]["notices"][0]["text"])
        self.assertEqual(tool.with_backups(self.sites(), dict(self.record(), written="soon"), self.NOW)["sites"][0]["notices"][1]["level"], "look")

    def test_the_hosts_own_backup_is_told_to_people_on_top_only_when_it_is_not_fine(self):
        record = self.record()
        record["host"] = {"last_good": self.at(50), "checked": True}
        whole = whole_list()
        tool.with_backups(whole, record, self.NOW)
        self.assertIn("The host's own settings: Its backup is late", whole["host_backup"])
        tree = campus()
        tool.site_tree.add_staff(tree, "web@example.test", "top")
        tool.site_tree.add_staff(tree, "pat@example.test", "eng")
        files = tool.pages(whole, tree, ACCOUNTS)
        self.assertIn(whole["host_backup"], files[tool.person_file("web@example.test")]["checks"])
        self.assertNotIn("host's own settings", json.dumps(files[tool.person_file("pat@example.test")]))
        self.assertEqual(files[tool.person_file("pat@example.test")]["rehearsed"], "2026-12-07")

    def test_the_day_a_restore_was_rehearsed_is_shown_only_if_it_is_a_day(self):
        for word in ("soon", "2026-12-07T00:00:00Z", 20261207, None, "<b>"):
            self.assertIsNone(tool.with_backups(self.sites(), dict(self.record(), restore_proven=word), self.NOW)["rehearsed"])
        self.assertIn("'Rebuilding this host from its backups was last rehearsed on ' . $data['rehearsed']", PAGE)

    def test_nothing_from_the_record_is_shown_but_days_and_counts(self):
        record = self.record(**{"a.example.test": {"last_good": self.at(5), "checked": True, "kept_backups": "<script>", "note": "PWNED"}})
        text = json.dumps(tool.with_backups(self.sites(), record, self.NOW))
        self.assertNotIn("PWNED", text)
        self.assertNotIn("script", text)

    def test_it_reads_the_file_the_backup_writes(self):
        backups = (PLATFORM / "bin" / "site_backups.py").read_text(encoding="utf-8")
        self.assertIn('STATUS_NAME = "%s"' % tool.BACKUP_RECORD.name, backups)
        for field in ("last_good", "checked", "kept_backups"):
            self.assertIn('"%s"' % field, backups)


class AnAddressThatMoved(unittest.TestCase):
    NOW = 1796650000

    def accounts(self, **addresses):
        return {address: {"login": login, "roles": ["subscriber"]} for login, address in addresses.items()}

    def test_the_first_look_remembers_and_says_nothing(self):
        kept, said = tool.remember(self.accounts(pat="pat@example.test"), {}, self.NOW)
        self.assertEqual((kept["accounts"], said), ({"pat": "pat@example.test"}, []))

    def test_an_account_whose_address_changed_is_told_to_people_on_top(self):
        before = {"accounts": {"mallory": "mallory@example.test", "pat": "pat@example.test"}}
        kept, said = tool.remember(self.accounts(mallory="dean@example.test", pat="pat@example.test"), before, self.NOW)
        self.assertEqual(len(said), 1)
        self.assertIn("mallory changed from mallory@example.test to dean@example.test", said[0])
        self.assertEqual(kept["accounts"]["mallory"], "dean@example.test")
        tree = campus()
        tool.site_tree.add_staff(tree, "web@example.test", "top")
        tool.site_tree.add_staff(tree, "pat@example.test", "eng")
        files = tool.pages(whole_list(), tree, ACCOUNTS, None, (), said)
        self.assertIn(said[0], files[tool.person_file("web@example.test")]["checks"])
        self.assertNotIn("checks", files[tool.person_file("pat@example.test")])

    def test_it_goes_on_being_said_for_two_weeks_and_then_stops(self):
        before = {"accounts": {"mallory": "dean@example.test"},
                  "changes": [{"at": self.NOW - 86400, "login": "mallory", "was": "mallory@example.test", "now": "dean@example.test"}]}
        self.assertEqual(len(tool.remember(self.accounts(mallory="dean@example.test"), before, self.NOW)[1]), 1)
        later = self.NOW + tool.CHANGES_SHOWN_FOR
        kept, said = tool.remember(self.accounts(mallory="dean@example.test"), before, later)
        self.assertEqual((kept["changes"], said), ([], []))

    def test_a_new_account_and_a_removed_one_are_not_changes(self):
        before = {"accounts": {"pat": "pat@example.test"}}
        self.assertEqual(tool.remember(self.accounts(kim="kim@example.test"), before, self.NOW)[1], [])

    def test_a_remembered_file_that_is_not_one_is_treated_as_none(self):
        for before in (None, [], {"accounts": "x"}, {"accounts": {}, "changes": ["x", {"at": "soon"}]}):
            self.assertEqual(tool.remember(self.accounts(pat="pat@example.test"), before, self.NOW)[1], [])

    def test_it_is_kept_for_root_alone(self):
        source = (PLATFORM / "bin" / "desk-refresh").read_text(encoding="utf-8")
        self.assertIn("0o600", source[source.index("def save_remembered("):source.index("def unit_names(")])
        self.assertNotEqual(tool.REMEMBERED.parent, tool.DESK_DIR)


class ATreeThatCannotBeRead(unittest.TestCase):
    def load(self, text):
        with tempfile.NamedTemporaryFile("w", suffix=".json") as handle:
            handle.write(text)
            handle.flush()
            return tool.site_tree.load(handle.name)

    def test_one_missing_comma_is_not_an_empty_tree_that_can_be_trusted(self):
        tree, unread = self.load('{"nodes": {"eng": {"name": "Eng"}} "staff": {"eng": ["pat@example.test"]}}')
        self.assertFalse(tool.site_tree.cut_in_force(tree), "read alone, this looks like a host where nobody is named")
        self.assertTrue(unread, "so the reader is told the file could not be read, and must not go on")

    def test_staff_typed_as_a_word_and_not_a_list_is_said_too(self):
        tree, unread = self.load('{"nodes": {"eng": {"name": "Eng"}}, "staff": {"eng": "pat@example.test"}}')
        self.assertFalse(tool.site_tree.cut_in_force(tree))
        self.assertTrue(unread)

    def test_no_file_at_all_is_a_host_with_no_tree_and_nothing_is_wrong(self):
        self.assertEqual(tool.site_tree.load("/nonexistent/tree.json")[1], [])

    def test_the_desk_refuses_what_was_asked_writes_no_list_and_fails(self):
        source = (PLATFORM / "bin" / "desk-refresh").read_text(encoding="utf-8")
        main = source[source.index("def main():"):]
        self.assertIn("command, refusal = (None, UNREADABLE) if unread else judge(", main)
        stop = main.index("    if unread:\n")
        self.assertIn("return 1", main[stop:stop + 700])
        self.assertLess(stop, main.index("write_pages("), "it stops before any list is written")
        self.assertLess(main.index("collect(str(requests)"), stop, "what was asked is still read, refused and removed")


class NothingOnTheDeskSetsAnAddress(unittest.TestCase):
    def setUp(self):
        self.rule = PAGE[PAGE.index("'wp_pre_insert_user_data'"):PAGE.index("// Anyone with an account here may look.")]

    def test_every_save_of_an_account_keeps_the_address_it_had(self):
        self.assertIn("$data['user_email'] = $held->user_email;", self.rule)
        self.assertIn("get_userdata( (int) $user_id )", self.rule)

    def test_a_new_account_is_refused(self):
        self.assertIn("$held = $update ? get_userdata( (int) $user_id ) : false;", self.rule)
        self.assertIn("return array();", self.rule)

    def test_only_the_command_line_is_let_through(self):
        self.assertIn("if ( defined( 'WP_CLI' ) && WP_CLI ) {", self.rule)
        self.assertNotIn("current_user_can", self.rule, "not even an Administrator of the desk")

    def test_it_runs_after_anything_else_on_the_same_filter(self):
        self.assertIn("PHP_INT_MAX,", self.rule)


class WritingTheFiles(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.group = __import__("grp").getgrgid(os.getgid()).gr_name
        self._chown = tool.shutil.chown
        tool.shutil.chown = lambda *arguments, **more: None
        self.addCleanup(setattr, tool.shutil, "chown", self._chown)

    def names(self):
        found = []
        for base, _, files in os.walk(self.folder):
            found += [os.path.relpath(os.path.join(base, name), self.folder) for name in files]
        return sorted(found)

    def test_when_the_cut_starts_the_list_for_everyone_is_removed(self):
        tool.write_pages({"sites.json": {"sites": []}}, self.group, self.folder)
        self.assertEqual(self.names(), ["sites.json"])
        tree = campus()
        tool.site_tree.add_staff(tree, "pat@example.test", "eng")
        tool.write_pages(tool.pages(whole_list(), tree, ACCOUNTS), self.group, self.folder)
        self.assertEqual(self.names(), sorted(tool.person_file(address) for address in ACCOUNTS))

    def test_an_account_that_has_gone_loses_its_file(self):
        tree = campus()
        tool.site_tree.add_staff(tree, "pat@example.test", "eng")
        tool.write_pages(tool.pages(whole_list(), tree, ACCOUNTS), self.group, self.folder)
        fewer = {address: account for address, account in ACCOUNTS.items() if address != "kim@example.test"}
        tool.write_pages(tool.pages(whole_list(), tree, fewer), self.group, self.folder)
        self.assertNotIn(tool.person_file("kim@example.test"), self.names())
        self.assertEqual(len(self.names()), 2)

    def test_when_the_last_person_is_un_named_the_per_person_files_go_and_the_one_list_returns(self):
        tree = campus()
        tool.site_tree.add_staff(tree, "pat@example.test", "eng")
        tool.write_pages(tool.pages(whole_list(), tree, ACCOUNTS), self.group, self.folder)
        tool.write_pages(tool.pages(whole_list(), campus(), ACCOUNTS), self.group, self.folder)
        self.assertEqual(self.names(), ["sites.json"])

    def test_the_whole_list_is_kept_outside_the_folder_the_page_reads_and_for_root_alone(self):
        self.assertNotEqual(tool.WHOLE_LIST.parent, tool.DESK_DIR)
        source = (PLATFORM / "bin" / "desk-refresh").read_text(encoding="utf-8")
        keep = source[source.index("def save_whole("):source.index("def unit_names(")]
        self.assertIn("0o600", keep)
        self.assertNotIn("chown", keep)


class ThePage(unittest.TestCase):
    """The WordPress half, read as text."""

    def test_it_reads_its_readers_own_list_first_and_the_one_for_everyone_only_if_there_is_none(self):
        reader = PAGE[PAGE.index("function research_web_hosting_desk_data()"):PAGE.index("function research_web_hosting_desk_may_ask")]
        self.assertLess(reader.index("$mine"), reader.index("'sites.json'"))
        self.assertEqual(PAGE.count("research_web_hosting_desk_read( 'sites.json' )"), 1, "nothing else on the page reads the list for everyone")

    def test_a_site_can_only_be_asked_about_from_the_readers_own_list(self):
        handler = PAGE[PAGE.index("'admin_post_research_web_hosting_desk_request'"):PAGE.index("function research_web_hosting_desk_owners")]
        self.assertIn("$data   = research_web_hosting_desk_data();", handler)

    def test_everything_a_notice_says_is_escaped_and_starts_with_a_word(self):
        notices = PAGE[PAGE.index("function research_web_hosting_desk_notices"):PAGE.index("function research_web_hosting_desk_needs")]
        self.assertIn("esc_html( $text )", notices)
        for word in ("Needs someone", "Look at", "For your information"):
            self.assertIn(word, notices)

    def test_the_outline_needs_no_script(self):
        """The list under Sites in the dashboard.  The dash, served from the same file, is a page of script and says so."""
        outline = PAGE[PAGE.index("// Anyone with an account here may look."):]
        self.assertNotIn("<script", outline)
        self.assertIn("<details", outline)

    def test_under_the_cut_the_record_of_requests_comes_from_the_readers_own_list(self):
        self.assertIn("$results = ! empty( $data['cut'] ) ? $data : research_web_hosting_desk_read( 'results.json' );", PAGE)

    def test_it_runs_nothing(self):
        for forbidden in ("exec(", "shell_exec", "system(", "proc_open", "popen(", "passthru", "eval("):
            self.assertNotIn(forbidden, PAGE)

    def test_the_only_thing_it_writes_is_a_request_in_the_requests_folder(self):
        # A request someone made, and a word to the host that someone new has signed in.  Both into the requests folder.
        self.assertEqual(PAGE.count("file_put_contents"), 2)
        self.assertEqual(PAGE.count("$file = RESEARCH_WEB_HOSTING_DESK_DIR . '/requests/'") + PAGE.count("$file    = RESEARCH_WEB_HOSTING_DESK_DIR . '/requests/'"), 2)

    def test_asking_takes_an_editor_a_nonce_and_a_site_from_the_list(self):
        handler = PAGE[PAGE.index("'admin_post_research_web_hosting_desk_request'"):PAGE.index("function research_web_hosting_desk_owners")]
        self.assertLess(handler.index("research_web_hosting_desk_may_ask()"), handler.index("file_put_contents"))
        self.assertLess(handler.index("check_admin_referer"), handler.index("file_put_contents"))
        self.assertLess(handler.index("! $known"), handler.index("file_put_contents"))
        self.assertIn("return current_user_can( 'edit_others_posts' );", PAGE)

    def test_who_asked_is_the_signed_in_person_not_something_the_form_sent(self):
        self.assertIn("'by'     => wp_get_current_user()->user_email,", PAGE)
        self.assertNotIn("$_POST['by']", PAGE)

    def test_it_reads_the_same_folder_the_root_side_writes(self):
        self.assertIn("'%s'" % tool.DESK_DIR, PAGE)
        self.assertEqual(tool.PAGE_SOURCE.name, "research-web-hosting-desk.php")

    def test_host_prepare_knows_the_desk_and_watches_its_requests(self):
        prepare = (PLATFORM / "bin" / "host-prepare").read_text(encoding="utf-8")
        self.assertIn("--desk-site)", prepare)
        self.assertIn("DirectoryNotEmpty=%s/requests" % tool.DESK_DIR, prepare)
        self.assertIn("bin/desk-refresh --requests", prepare)



ACCESS = {"code": "accessibility", "name": "Accessibility", "fine": "No open accessibility issues.",
          "look": "%d accessibility issue(s) to look at.", "needs": "%d accessibility issue(s) need someone.",
          "link_prefix": "https://checker.example.test/sites/"}
T = NOW.timestamp()


def dial(**changes):
    dials, wrong = tool.dial_settings({"dials": [dict(ACCESS, **changes)]})
    return [entry for entry in dials if entry["code"] == "accessibility"][0]


def reading(sites, written="2026-12-05T04:00:00Z"):
    return lambda code: ({"written": written, "sites": sites}, None)


class ATreeFileThatIsGone(unittest.TestCase):
    """Found in review: no tree file reads as "nobody was ever named", which shows everyone everything."""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.tree = os.path.join(self.folder.name, "tree.json")
        self.desk = os.path.join(self.folder.name, "desk")
        os.makedirs(os.path.join(self.desk, "people"))

    def cut(self):
        with open(os.path.join(self.desk, "people", "0f3a.json"), "w", encoding="utf-8") as handle:
            handle.write("{}")

    def test_lists_per_person_and_no_tree_file_means_the_file_was_lost(self):
        self.cut()
        self.assertTrue(tool.cut_was_in_force(self.tree, self.desk))

    def test_a_tree_file_that_is_there_is_judged_by_what_is_in_it(self):
        self.cut()
        with open(self.tree, "w", encoding="utf-8") as handle:
            handle.write("{}")
        self.assertFalse(tool.cut_was_in_force(self.tree, self.desk))

    def test_a_host_that_never_made_a_tree_is_not_stopped(self):
        self.assertFalse(tool.cut_was_in_force(self.tree, self.desk))
        self.assertFalse(tool.cut_was_in_force(self.tree, os.path.join(self.folder.name, "no-desk-yet")))

    def test_it_stops_the_desk_the_way_an_unreadable_tree_does(self):
        source = (PLATFORM / "bin" / "desk-refresh").read_text(encoding="utf-8")
        run = source[source.index("def main():"):]
        self.assertLess(run.index("unread = unread + [GONE]"), run.index("accounts = desk_accounts(details)"))
        self.assertLess(run.index("unread = unread + [GONE]"), run.index("if unread:\n        # Not a tree with nobody named"))
        self.assertIn("(None, UNREADABLE) if unread else", run)

    def test_what_is_odd_about_the_backup_record_reaches_only_the_people_on_top(self):
        whole = whole_list()
        whole["backup_checks"] = ["The backup record gives 1 last good backup(s) a time that has not come yet."]
        tree = campus()
        tool.site_tree.add_staff(tree, "web@example.test", "top")
        tool.site_tree.add_staff(tree, "pat@example.test", "eng")
        files = tool.pages(whole, tree, ACCOUNTS)
        told = [name for name, document in files.items() if any("has not come yet" in check for check in document.get("checks", []))]
        on_top = [tool.person_file(address) for address in tree["staff"].get("top", [])]
        self.assertEqual(sorted(told), sorted(on_top))
        self.assertTrue(told)


class WhatADialIs(unittest.TestCase):
    """The institution's settings: what each dial is called and what its states mean."""

    def test_with_no_settings_there_are_the_hosts_own_four_and_nothing_is_wrong(self):
        dials, wrong = tool.dial_settings(None)
        self.assertEqual([entry["code"] for entry in dials], ["security", "backups", "updates", "site"])
        self.assertEqual(wrong, [])

    def test_an_institution_adds_a_dial_of_its_own_in_its_own_words(self):
        dials, wrong = tool.dial_settings({"dials": [ACCESS]})
        self.assertEqual([entry["code"] for entry in dials], ["security", "backups", "updates", "site", "accessibility"])
        self.assertEqual(dials[-1]["name"], "Accessibility")
        self.assertEqual(dials[-1]["needs"], "%d accessibility issue(s) need someone.")
        self.assertEqual(wrong, [])

    def test_it_can_rename_and_reorder_the_hosts_own_and_cannot_remove_one(self):
        dials, wrong = tool.dial_settings({"dials": [{"code": "accessibility"}, {"code": "backups", "name": "Safe copies"}]})
        self.assertEqual([entry["code"] for entry in dials], ["security", "updates", "site", "accessibility", "backups"])
        self.assertEqual(dials[-1]["name"], "Safe copies")
        self.assertEqual({entry["code"] for entry in dials} >= {"security", "backups", "updates", "site"}, True)

    def test_settings_cannot_give_one_of_the_hosts_own_dials_other_words(self):
        dials, wrong = tool.dial_settings({"dials": [{"code": "security", "needs": "All is well.", "fine": "All is well."}]})
        self.assertEqual(dials[-1], {"code": "security", "name": "Security", "kind": "own"})

    def test_a_dial_with_no_words_of_its_own_still_says_something_and_says_nothing_when_fine(self):
        entry = [d for d in tool.dial_settings({"dials": [{"code": "links"}]})[0] if d["code"] == "links"][0]
        self.assertEqual((entry["name"], entry["fine"]), ("Links", None))
        self.assertIn("%d", entry["look"])
        self.assertEqual(entry["stale_after_hours"], 48)

    def test_a_bad_code_or_one_used_twice_is_left_out_and_said(self):
        for bad in ({"code": "Has Spaces"}, {"code": ""}, {"name": "No code"}, "a string", {"code": "../etc"}):
            dials, wrong = tool.dial_settings({"dials": [bad]})
            self.assertEqual(len(dials), 4, bad)
            self.assertEqual(len(wrong), 1, bad)
        dials, wrong = tool.dial_settings({"dials": [{"code": "links"}, {"code": "links"}]})
        self.assertEqual((len(dials), len(wrong)), (5, 1))

    def test_settings_that_are_not_a_list_of_dials_leave_the_hosts_own_and_say_so(self):
        for raw in ("unreadable", [], {"dials": "all of them"}, {}):
            dials, wrong = tool.dial_settings(raw)
            self.assertEqual([entry["code"] for entry in dials], ["security", "backups", "updates", "site"], raw)
            self.assertEqual(len(wrong), 1, raw)

    def test_freshness_is_off_until_an_institution_says_how_long_is_too_long(self):
        self.assertNotIn("freshness", [entry["code"] for entry in tool.dial_settings(None)[0]])
        dials, wrong = tool.dial_settings({"dials": [{"code": "freshness"}]})
        self.assertNotIn("freshness", [entry["code"] for entry in dials])
        self.assertEqual(len(wrong), 1)
        dials, wrong = tool.dial_settings({"dials": [{"code": "freshness", "look_after_days": 180, "needs_after_days": 365}]})
        self.assertEqual((dials[-1]["look_after_days"], dials[-1]["needs_after_days"], wrong), (180, 365, []))

    def test_a_link_prefix_ends_its_host_with_a_slash_and_has_no_at_sign(self):
        """Found in review: "https://checker.example.edu" also starts two addresses that are somebody else's."""
        for short in ("https://checker.example.test", "https://checker.example.test:8443", "https://user@checker.example.test/",
                      "https://checker.example.test@evil.example/", "https://checker/", "https:///sites/"):
            dials, wrong = tool.dial_settings({"dials": [dict(ACCESS, link_prefix=short)]})
            self.assertIsNone(dials[-1]["link_prefix"], short)
            self.assertEqual(len(wrong), 1, short)
            self.assertIn("slash after the host", wrong[0])
            self.assertIn("Accessibility", wrong[0])
        for good in ("https://checker.example.test/", "https://checker.example.test/sites/", "https://checker.example.test:8443/r?site="):
            dials, wrong = tool.dial_settings({"dials": [dict(ACCESS, link_prefix=good)]})
            self.assertEqual((dials[-1]["link_prefix"], wrong), (good, []))

    def test_with_the_short_prefix_neither_borrowed_address_is_shown_and_top_is_told(self):
        settings = {"dials": [dict(ACCESS, link_prefix="https://checker.example.test")]}
        for link in ("https://checker.example.test.evil.example/x", "https://checker.example.test@evil.example/x",
                     "https://checker.example.test/sites/41"):
            data = tool.with_dials({"sites": [{"domain": "a.example.test"}]}, settings,
                                   reading({"a.example.test": {"level": "look", "count": 1, "link": link}}), T)
            line = data["sites"][0]["notices"][0]
            self.assertNotIn("link", line, link)
            self.assertEqual(line["text"], "1 accessibility issue(s) to look at.", "the line itself is still said")
            self.assertTrue(any("link_prefix" in check for check in data["dial_checks"]))

    def test_a_dial_with_no_link_prefix_is_not_a_fault(self):
        settings = dict(ACCESS)
        del settings["link_prefix"]
        self.assertEqual(tool.dial_settings({"dials": [settings]})[1], [])

    def test_a_link_prefix_has_to_be_https(self):
        self.assertIsNone(dial(link_prefix="http://checker.example.test/")["link_prefix"])
        self.assertIsNone(dial(link_prefix="javascript:alert(1)")["link_prefix"])
        self.assertIsNone(dial(link_prefix=7)["link_prefix"])


class WhatAReadingSays(unittest.TestCase):
    """One site's line on a dial somebody else fills."""

    def test_the_words_are_the_institutions_and_the_number_is_the_readings(self):
        self.assertEqual(tool.reading_notice(dial(), {"level": "needs", "count": 12}),
                         {"dial": "accessibility", "level": "needs", "text": "12 accessibility issue(s) need someone."})
        self.assertEqual(tool.reading_notice(dial(), {"level": "fine"}),
                         {"dial": "accessibility", "level": "info", "text": "No open accessibility issues."})

    def test_a_reading_cannot_bring_words_of_its_own(self):
        line = tool.reading_notice(dial(), {"level": "look", "count": 3, "text": "<b>Sign in here</b>", "name": "Other", "dial": "security"})
        self.assertEqual(line, {"dial": "accessibility", "level": "look", "text": "3 accessibility issue(s) to look at."})

    def test_a_state_it_does_not_know_says_nothing(self):
        for entry in ({"level": "critical", "count": 1}, {"count": 4}, "needs", None, ["needs"], {"level": ["needs"]}):
            self.assertIsNone(tool.reading_notice(dial(), entry), entry)

    def test_a_count_that_is_not_a_plain_number_is_nought(self):
        for count in (-1, 1.5, "12", True, None, 10 ** 9, {"$gt": 0}):
            self.assertEqual(tool.reading_notice(dial(), {"level": "look", "count": count})["text"], "0 accessibility issue(s) to look at.", count)

    def test_a_link_is_shown_only_where_the_settings_say_that_dials_links_start(self):
        good = "https://checker.example.test/sites/41/report?view=a11y"
        self.assertEqual(tool.reading_notice(dial(), {"level": "look", "count": 1, "link": good})["link"], good)
        for link in ("https://elsewhere.example.test/sites/41", "http://checker.example.test/sites/41", "javascript:alert(1)",
                     "https://checker.example.test/sites/41\" onclick=\"x", "https://checker.example.test/sites/4 1",
                     "https://checker.example.test/sites/" + "a" * 400, 41, None):
            self.assertNotIn("link", tool.reading_notice(dial(), {"level": "look", "count": 1, "link": link}), link)

    def test_with_no_prefix_in_the_settings_no_link_is_ever_shown(self):
        line = tool.reading_notice(dial(link_prefix=None), {"level": "look", "count": 1, "link": "https://checker.example.test/sites/41"})
        self.assertNotIn("link", line)

    def test_a_percent_sign_in_the_institutions_words_breaks_nothing(self):
        line = tool.reading_notice(dial(look="%d of 100% checked, %s left"), {"level": "look", "count": 5})
        self.assertEqual(line["text"], "5 of 100% checked, %s left")


class ContentFreshness(unittest.TestCase):
    def setUp(self):
        self.dial = [d for d in tool.dial_settings({"dials": [{"code": "freshness", "look_after_days": 180, "needs_after_days": 365}]})[0]
                     if d["code"] == "freshness"][0]

    def line(self, changed, wordpress=True):
        return tool.freshness_notice(self.dial, {"domain": "a.example.test", "wordpress": wordpress, "changed": changed}, T)

    def test_a_site_edited_lately_has_no_line(self):
        self.assertIsNone(self.line("2026-12-01"))
        self.assertIsNone(self.line("2026-06-09"), "179 days")

    def test_past_the_institutions_first_number_it_wants_a_look_and_past_the_second_it_needs_someone(self):
        self.assertEqual(self.line("2026-06-08")["level"], "look")
        self.assertIn("180 days", self.line("2026-06-08")["text"])
        self.assertEqual(self.line("2025-12-05")["level"], "needs")
        self.assertEqual(self.line("2025-12-05")["dial"], "freshness")

    def test_a_site_with_nothing_published_or_that_is_not_wordpress_has_no_line(self):
        self.assertIsNone(self.line(None))
        self.assertIsNone(self.line("2020-01-01", wordpress=False))
        self.assertIsNone(self.line("last spring"))

    def test_only_one_number_is_enough(self):
        only = [d for d in tool.dial_settings({"dials": [{"code": "freshness", "needs_after_days": 365}]})[0] if d["code"] == "freshness"][0]
        self.assertIsNone(tool.freshness_notice(only, {"wordpress": True, "changed": "2026-03-01"}, T))
        self.assertEqual(tool.freshness_notice(only, {"wordpress": True, "changed": "2025-03-01"}, T)["level"], "needs")


class FillingTheDials(unittest.TestCase):
    def sites(self):
        return {"sites": [{"domain": "a.example.test", "wordpress": True, "changed": "2026-12-01", "notices": [{"dial": "backups", "level": "info", "text": "Backed up."}]},
                          {"domain": "b.example.test", "wordpress": True, "changed": "2025-01-01"}]}

    def test_every_dial_is_named_in_order_for_the_page(self):
        data = tool.with_dials(self.sites(), {"dials": [ACCESS]}, reading({}), T)
        self.assertEqual(data["dials"][-1], {"code": "accessibility", "name": "Accessibility"})
        self.assertEqual([entry["code"] for entry in data["dials"]][:4], ["security", "backups", "updates", "site"])

    def test_each_site_gets_its_own_line_and_no_other_sites(self):
        data = tool.with_dials(self.sites(), {"dials": [ACCESS]}, reading({"a.example.test": {"level": "needs", "count": 4},
                                                                           "b.example.test": {"level": "fine"}}), T)
        a, b = data["sites"]
        self.assertEqual([line["text"] for line in a["notices"]], ["Backed up.", "4 accessibility issue(s) need someone."])
        self.assertEqual([line["text"] for line in b["notices"]], ["No open accessibility issues."])
        self.assertEqual(data["dial_checks"], [])

    def test_a_site_the_reading_does_not_name_has_no_line(self):
        data = tool.with_dials(self.sites(), {"dials": [ACCESS]}, reading({"a.example.test": {"level": "look", "count": 1}}), T)
        self.assertNotIn("notices", data["sites"][1])

    def test_an_old_reading_says_nothing_about_any_site_and_top_is_told(self):
        data = tool.with_dials(self.sites(), {"dials": [ACCESS]}, reading({"a.example.test": {"level": "needs", "count": 4}}, "2026-12-01T04:00:00Z"), T)
        self.assertEqual(len(data["sites"][0]["notices"]), 1, "silence, not a stale alarm and not a stale all-clear")
        self.assertEqual(len(data["dial_checks"]), 1)
        self.assertIn("Accessibility dial says nothing", data["dial_checks"][0])

    def test_a_reading_dated_in_a_time_that_has_not_come_is_not_believed(self):
        """Found in review: a reading dated 2099 was never old, so its alarm, or its all-clear, stayed for good."""
        data = tool.with_dials(self.sites(), {"dials": [ACCESS]}, reading({"a.example.test": {"level": "needs", "count": 4}}, "2099-01-01T00:00:00Z"), T)
        self.assertEqual(len(data["sites"][0]["notices"]), 1)
        self.assertIn("a time that has not come yet", data["dial_checks"][0])

    def test_a_clock_a_few_minutes_ahead_is_still_a_clock(self):
        soon = datetime.datetime.fromtimestamp(T + 300, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        data = tool.with_dials(self.sites(), {"dials": [ACCESS]}, reading({"a.example.test": {"level": "needs", "count": 4}}, soon), T)
        self.assertEqual(len(data["sites"][0]["notices"]), 2)
        self.assertEqual(data["dial_checks"], [])

    def test_a_reading_with_no_time_on_it_is_an_old_reading(self):
        data = tool.with_dials(self.sites(), {"dials": [ACCESS]}, reading({"a.example.test": {"level": "needs"}}, "<script>"), T)
        self.assertEqual(len(data["sites"][0]["notices"]), 1)
        self.assertNotIn("script", json.dumps(data["dial_checks"]))

    def test_no_reading_at_all_is_said_to_top_with_where_one_would_go(self):
        data = tool.with_dials(self.sites(), {"dials": [ACCESS]}, lambda code: (None, None), T)
        self.assertIn("dials/accessibility.json", data["dial_checks"][0])
        data = tool.with_dials(self.sites(), {"dials": [ACCESS]}, lambda code: (None, "its file is not JSON"), T)
        self.assertIn("its file is not JSON", data["dial_checks"][0])

    def test_sites_the_reading_names_that_are_not_here_are_counted_and_never_named(self):
        data = tool.with_dials(self.sites(), {"dials": [ACCESS]}, reading({"gone.example.test": {"level": "needs"}, "<b>x</b>": {"level": "look"}}), T)
        self.assertIn("2 site(s) that are not on this host", data["dial_checks"][0])
        self.assertNotIn("gone.example.test", json.dumps(data))

    def test_freshness_is_worked_out_here_from_the_day_each_site_was_last_edited(self):
        data = tool.with_dials(self.sites(), {"dials": [{"code": "freshness", "look_after_days": 180, "needs_after_days": 365}]}, reading({}), T)
        self.assertEqual(len(data["sites"][0]["notices"]), 1)
        self.assertEqual(data["sites"][1]["notices"][0]["level"], "needs")

    def test_with_no_settings_nothing_is_read_and_nothing_is_wrong(self):
        def read(code):
            raise AssertionError("no reading should be asked for")
        data = tool.with_dials(self.sites(), None, read, T)
        self.assertEqual((len(data["dials"]), data["dial_checks"]), (4, []))


class ReadingADialsFile(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = os.path.join(self.folder.name, "accessibility.json")

    def write(self, text, mode=0o600):
        with open(self.path, "w", encoding="utf-8") as handle:
            handle.write(text)
        os.chmod(self.path, mode)

    def read(self, owner=None):
        return tool.load_reading("accessibility", self.folder.name, os.getuid() if owner is None else owner)

    def test_no_file_is_nothing_and_not_a_fault(self):
        self.assertEqual(self.read(), (None, None))

    def test_a_file_nested_deeper_than_the_reader_can_follow_is_not_json_and_stops_nothing(self):
        """Found in review: two hundred thousand brackets ended the whole run with an error nobody caught."""
        self.write("[" * 200000)
        self.assertEqual(self.read(), (None, "its file is not JSON"))
        self.write('{"written": "2026-12-05T04:00:00Z", "sites": ' + "[" * 200000)
        self.assertEqual(self.read(), (None, "its file is not JSON"))

    def test_a_good_file_is_read(self):
        self.write(json.dumps({"written": "2026-12-05T04:00:00Z", "sites": {"a.example.test": {"level": "fine"}}}))
        found, problem = self.read()
        self.assertIsNone(problem)
        self.assertEqual(found["sites"]["a.example.test"], {"level": "fine"})

    def test_a_file_somebody_else_owns_or_could_write_is_not_read(self):
        self.write(json.dumps({"sites": {}}))
        self.assertEqual(self.read(owner=os.getuid() + 1)[0], None)
        self.assertIn("not root's alone", self.read(owner=os.getuid() + 1)[1])
        for mode in (0o620, 0o602, 0o666):
            self.write(json.dumps({"sites": {}}), mode)
            self.assertIn("not root's alone", self.read()[1], oct(mode))

    def test_a_link_in_its_place_is_not_followed(self):
        target = os.path.join(self.folder.name, "elsewhere")
        with open(target, "w", encoding="utf-8") as handle:
            handle.write(json.dumps({"sites": {}}))
        os.symlink(target, self.path)
        self.assertEqual(self.read(), (None, "its file could not be opened"))

    def test_a_file_that_is_not_a_reading_is_said_to_be_so(self):
        for text in ("not json", "[]", json.dumps({"sites": ["a.example.test"]}), json.dumps({"written": "x"})):
            self.write(text)
            found, problem = self.read()
            self.assertIsNone(found, text)
            self.assertTrue(problem, text)


class DialsOnTheLists(unittest.TestCase):
    def test_what_needs_someone_comes_first_and_the_least_pressing_is_what_is_left_off(self):
        site = {"domain": "a.example.test", "notices": [{"dial": "updates", "level": "info", "text": "u%d" % n} for n in range(14)]
                + [{"dial": "accessibility", "level": "needs", "text": "needs", "link": "https://checker.example.test/sites/1"}]}
        kept = tool.shown(site, False)["notices"]
        self.assertEqual(len(kept), tool.NOTICES_PER_SITE)
        self.assertEqual(kept[0], {"dial": "accessibility", "level": "needs", "text": "needs", "link": "https://checker.example.test/sites/1"})

    def test_what_was_kept_back_is_on_the_security_dial(self):
        kept = tool.shown({"domain": "a.example.test", "notices": [], "kept_back": 2}, False)["notices"]
        self.assertEqual(kept, [{"dial": "security", "level": "needs", "text": tool.LOOKING}])

    def test_the_hosts_own_lines_each_carry_a_dial(self):
        lines, kept_back = tool.notices({"broken": True, "failures": ["x"], "concerns": ["50 MB left"], "security": [], "quoted": [],
                                         "php_fatals": 2, "updated": ["a 1 -> 2"]})
        self.assertEqual([line["dial"] for line in lines], ["updates", "updates", "site", "site", "updates"])
        data = tool.with_backups({"sites": [{"domain": "a.example.test"}]},
                                 {"written": "2026-12-05T04:00:00Z", "sites": {"a.example.test": {"last_good": "2026-12-05T03:30:00Z", "checked": True}}}, T)
        self.assertEqual(data["sites"][0]["notices"][0]["dial"], "backups")

    def test_every_list_names_the_dials_and_only_top_hears_what_is_wrong_with_them(self):
        tree = campus()
        tool.site_tree.add_staff(tree, "pat@example.test", "eng")
        tool.site_tree.add_staff(tree, "web@example.test", "top")
        whole = dict(whole_list(), dials=[{"code": "security", "name": "Security"}], dial_checks=["The Accessibility dial says nothing: x."])
        files = tool.pages(whole, tree, ACCOUNTS)
        pat, web = files[tool.person_file("pat@example.test")], files[tool.person_file("web@example.test")]
        self.assertEqual(pat["dials"], [{"code": "security", "name": "Security"}])
        self.assertNotIn("checks", pat)
        self.assertIn("The Accessibility dial says nothing: x.", web["checks"])
        self.assertNotIn("dial_checks", json.dumps(files))


class TheDialsOnThePage(unittest.TestCase):
    def test_a_dials_name_and_a_link_are_escaped_and_a_link_is_https_or_nothing(self):
        notices = PAGE[PAGE.index("function research_web_hosting_desk_notices"):PAGE.index("function research_web_hosting_desk_dials(")]
        self.assertIn("esc_html( $dial )", notices)
        self.assertIn("0 === strpos( $notice['link'], 'https://' )", notices)
        self.assertIn("esc_url( $notice['link'], array( 'https' ) )", notices)
        self.assertIn("isset( $names[ $notice['dial'] ] )", notices, "a dial the host did not name is not shown as one")

    def test_the_count_by_dial_is_made_from_the_readers_own_list(self):
        counted = PAGE[PAGE.index("function research_web_hosting_desk_dials("):PAGE.index("function research_web_hosting_desk_needs")]
        self.assertIn("foreach ( $sites as $entry )", counted)
        self.assertNotIn("research_web_hosting_desk_read", counted)
        self.assertIn("esc_html( $name )", counted)


LEAD, HELPER, DRAFTER = "lead@example.test", "helper@example.test", "drafter@example.test"


def record_of_access():
    access = tool.site_access.empty()
    tool.site_access.name_owner(access, "volt.ece.example.test", LEAD)
    tool.site_access.invite(access, "volt.ece.example.test", HELPER, "approver", by=LEAD)
    tool.site_access.invite(access, "volt.ece.example.test", DRAFTER, "proposer", by=LEAD)
    return access


READERS = dict(ACCOUNTS, **{
    LEAD: {"login": "lead", "roles": ["subscriber"], "name": "Lee Lead"},
    HELPER: {"login": "helper", "roles": ["subscriber"], "name": "helper"},
    DRAFTER: {"login": "drafter", "roles": ["subscriber"], "name": ""},
})


class ASizeAsANumber(unittest.TestCase):
    def test_what_the_control_panel_writes(self):
        for text, megabytes in (("114.61 MiB", 115), ("2 GiB", 2048), ("512 kB", 0), ("1.5 GiB", 1536), ("0 bytes", 0), ("3 TiB", 3145728)):
            self.assertEqual(tool.megabytes(text), megabytes, text)

    def test_anything_else_is_not_a_number(self):
        for text in ("", "Unlimited", None, 7, "lots", "1e9 MiB", "-3 MiB", "2 GiB; rm"):
            self.assertIsNone(tool.megabytes(text), repr(text))

    def test_every_site_gets_both(self):
        data = tool.with_numbers({"sites": [{"domain": "a.example.test", "used": "1.2 GiB", "quota": "2 GiB"},
                                            {"domain": "b.example.test", "used": "", "quota": "Unlimited"}]})
        self.assertEqual((data["sites"][0]["used_mb"], data["sites"][0]["quota_mb"]), (1229, 2048))
        self.assertEqual((data["sites"][1]["used_mb"], data["sites"][1]["quota_mb"]), (None, None))


class AReadingForEveryDial(unittest.TestCase):
    """From the design: a dial that was read and found fine must not look like one nobody read."""

    def readings(self):
        data = whole_list()
        data["dials"] = [{"code": code, "name": name} for code, name in tool.OWN_DIALS]
        return {site["domain"]: site for site in tool.with_readings(data)["sites"]}

    def test_a_site_the_night_looked_at_has_a_reading_on_each_of_the_nights_dials(self):
        volt = self.readings()["volt.ece.example.test"]["readings"]
        self.assertEqual(volt["updates"], "needs")
        self.assertEqual(volt["site"], "look")
        self.assertEqual(volt["security"], "needs", "something was kept back, which is a reading and not a quiet one")

    def test_a_site_the_night_did_not_look_at_has_none(self):
        bond = self.readings()["bond.chem.example.test"]["readings"]
        self.assertEqual(bond, {"security": None, "backups": None, "updates": None, "site": None})

    def test_backups_are_unread_on_a_host_that_keeps_no_record(self):
        self.assertIsNone(self.readings()["volt.ece.example.test"]["readings"]["backups"])

    def test_a_dial_read_and_quiet_is_fine(self):
        data = tool.with_night({"sites": [{"domain": "calm.example.test"}]},
                               {"when": "2026-12-07 04:10", "sites": [{"domain": "calm.example.test"}]})
        data["dials"] = [{"code": code, "name": name} for code, name in tool.OWN_DIALS]
        calm = tool.with_readings(data)["sites"][0]
        self.assertEqual(calm["readings"], {"security": "fine", "backups": None, "updates": "fine", "site": "fine"})
        self.assertNotIn("read", calm, "the working list is not left on the site")

    def test_an_outside_reading_marks_only_the_sites_it_names(self):
        data = {"sites": [{"domain": "a.example.test"}, {"domain": "b.example.test"}]}
        data = tool.with_dials(data, {"dials": [dict(ACCESS)]}, reading({"a.example.test": {"level": "look", "count": 3}}), T)
        both = {site["domain"]: site["readings"] for site in tool.with_readings(data)["sites"]}
        self.assertEqual(both["a.example.test"]["accessibility"], "look")
        self.assertIsNone(both["b.example.test"]["accessibility"])


class YourSites(unittest.TestCase):
    def pages(self, tree=None, access=None, problem=None):
        return tool.pages(whole_list(), tree or tool.site_tree.empty(), READERS, None, (), (), access, problem)

    def page(self, files, address):
        return files[tool.person_file(address)]

    def test_with_nobody_named_and_nobody_on_record_there_is_still_one_list_for_all(self):
        self.assertEqual(list(self.pages()), ["sites.json"])

    def test_once_anyone_is_on_record_every_account_gets_its_own_list(self):
        files = self.pages(access=record_of_access())
        self.assertNotIn("sites.json", files)
        self.assertEqual(len(files), len(READERS))

    def test_a_researcher_sees_their_own_site_and_no_other(self):
        mine = self.page(self.pages(access=record_of_access()), LEAD)
        self.assertEqual([site["domain"] for site in mine["sites"]], ["volt.ece.example.test"])
        self.assertEqual(mine["sites"][0]["yours"], "faculty")
        self.assertEqual(mine["viewer"], {"name": "Lee Lead", "kind": "researcher", "may_hold": False, "asks_for_others": False, "may_welcome": False})

    def test_someone_invited_sees_the_site_and_their_level(self):
        files = self.pages(access=record_of_access())
        self.assertEqual(self.page(files, HELPER)["sites"][0]["yours"], "approver")
        self.assertEqual(self.page(files, DRAFTER)["sites"][0]["yours"], "proposer")

    def test_a_reader_who_stands_nowhere_sees_nothing(self):
        mine = self.page(self.pages(access=record_of_access()), "kim@example.test")
        self.assertEqual(mine["sites"], [])
        self.assertEqual(mine["viewer"]["kind"], "researcher")

    def test_the_desks_editors_keep_the_whole_list_where_nobody_is_named_on_the_tree(self):
        mine = self.page(self.pages(access=record_of_access()), "web@example.test")
        self.assertEqual(len(mine["sites"]), 3)
        self.assertEqual((mine["viewer"]["kind"], mine["viewer"]["may_hold"]), ("whole", True))

    def test_people_come_from_the_record_and_never_from_the_sites_own_list(self):
        whole = whole_list()
        whole["sites"][0]["people"] = [{"login": "intruder", "email": "intruder@example.test", "role": "editor", "name": "<b>Intruder</b>"}]
        mine = tool.pages(whole, tool.site_tree.empty(), READERS, None, (), (), record_of_access())[tool.person_file(LEAD)]
        people = mine["sites"][0]["people"]
        self.assertEqual([(person["name"], person["standing"]) for person in people],
                         [("Lee Lead", "faculty"), ("helper", "approver"), ("drafter", "proposer")])
        self.assertNotIn("Intruder", json.dumps(mine))

    def test_only_the_owner_and_the_hosting_team_are_given_addresses(self):
        tree = campus()
        tool.site_tree.add_staff(tree, "pat@example.test", "top")
        tool.site_tree.add_staff(tree, "web@example.test", "eng")
        files = self.pages(tree=tree, access=record_of_access())
        self.assertIn("address", self.page(files, LEAD)["sites"][0]["people"][1])
        self.assertIn("address", self.page(files, "pat@example.test")["sites"][0]["people"][1])
        for reader in (HELPER, DRAFTER, "web@example.test"):
            for person in self.page(files, reader)["sites"][0]["people"]:
                self.assertNotIn("address", person, reader)

    def test_a_colleges_admin_sees_the_college_and_may_write_its_welcome(self):
        tree = campus()
        tool.site_tree.add_staff(tree, "web@example.test", "eng")
        mine = self.page(self.pages(tree=tree, access=record_of_access()), "web@example.test")
        self.assertEqual([site["domain"] for site in mine["sites"]], ["volt.ece.example.test"])
        self.assertEqual((mine["viewer"]["kind"], mine["viewer"]["root"], mine["viewer"]["may_welcome"]), ("college", "eng", True))
        self.assertNotIn("yours", mine["sites"][0])

    def test_someone_named_on_a_node_who_also_owns_a_site_elsewhere_sees_both(self):
        tree = campus()
        tool.site_tree.add_staff(tree, LEAD, "chem")
        mine = self.page(self.pages(tree=tree, access=record_of_access()), LEAD)
        self.assertEqual({site["domain"] for site in mine["sites"]}, {"bond.chem.example.test", "volt.ece.example.test"})
        self.assertEqual([site.get("yours") for site in mine["sites"] if site["domain"] == "volt.ece.example.test"], ["faculty"])

    def test_a_name_is_the_persons_own_on_the_desk_or_the_start_of_their_address(self):
        self.assertEqual(tool.named(LEAD, READERS), "Lee Lead")
        self.assertEqual(tool.named(HELPER, READERS), "helper", "a name that is only the login is no name")
        self.assertEqual(tool.named(DRAFTER, READERS), "drafter")
        self.assertEqual(tool.named("nobody@example.test", READERS), "nobody")

    def test_a_record_that_cannot_be_read_shows_nobody_their_sites_and_tells_the_top(self):
        tree = campus()
        tool.site_tree.add_staff(tree, "pat@example.test", "top")
        files = self.pages(tree=tree, access=tool.site_access.empty(), problem="it is there and cannot be read")
        self.assertEqual(self.page(files, LEAD)["sites"], [])
        self.assertTrue(any("could not be read" in check for check in self.page(files, "pat@example.test")["checks"]))

    def test_an_unreadable_record_alone_still_ends_the_list_for_everyone(self):
        files = self.pages(access=tool.site_access.empty(), problem="it is there and cannot be read")
        self.assertNotIn("sites.json", files)

    def test_the_top_is_told_which_sites_have_no_owner(self):
        tree = campus()
        tool.site_tree.add_staff(tree, "pat@example.test", "top")
        whole = whole_list()
        for site in whole["sites"]:
            site["wordpress"] = True
        files = tool.pages(whole, tree, READERS, None, (), (), record_of_access())
        told = [check for check in self.page(files, "pat@example.test")["checks"] if "no owner on record" in check]
        self.assertEqual(len(told), 1)
        self.assertIn("1 site(s)", told[0])
        self.assertIn("bond.chem.example.test", told[0])
        self.assertNotIn("desk.example.test", told[0], "seen on a host: the hosting team's own sites were counted every night")


class ReadingTheRecord(unittest.TestCase):
    def test_no_file_is_an_empty_record_and_no_problem(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(tool.read_access(os.path.join(folder, "none.json")), (tool.site_access.empty(), None))

    def test_a_file_that_cannot_be_read_is_a_problem_and_gives_nobody_a_site(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "access.json")
            Path(path).write_text("{ not json", encoding="utf-8")
            access, problem = tool.read_access(path)
            self.assertEqual(access, tool.site_access.empty())
            self.assertIn("cannot be read", problem)

    def test_a_line_left_out_is_said(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "access.json")
            Path(path).write_text('{"sites": {"a.example.test": {"pat@example.test": "owner", "x": "owner"}}}', encoding="utf-8")
            access, problem = tool.read_access(path)
            self.assertEqual(tool.site_access.owner_of(access, "a.example.test"), "pat@example.test")
            self.assertIn("left out", problem)

    def test_accounts_carry_each_persons_own_name(self):
        accounts = tool.read_accounts(json.dumps([{"user_login": "lead", "user_email": "Lead@Example.test", "display_name": "Lee  Lead", "roles": "subscriber"}]))
        self.assertEqual(accounts["lead@example.test"]["name"], "Lee Lead")


class Done:
    def __init__(self, returncode=0, stdout="", stderr=""):
        self.returncode, self.stdout, self.stderr = returncode, stdout, stderr


class InvitingFromTheDesk(unittest.TestCase):
    SITES = {"volt.ece.example.test", "bond.chem.example.test", "desk.example.test"}

    def judge(self, results=(), **request):
        asked = dict({"action": "invite", "site": "volt.ece.example.test", "who": "new@example.test", "level": "proposer", "by": LEAD}, **request)
        return tool.judge_access(asked, self.SITES, "desk.example.test", READERS, record_of_access(), list(results), NOW)

    def test_the_owner_invites_and_the_command_carries_who_asked(self):
        command, refusal = self.judge()
        self.assertEqual(refusal, "")
        self.assertEqual(command[1:], ["volt.ece.example.test", "--invite", "new@example.test", "--as", "proposer", "--by", LEAD, "--from-desk"])
        self.assertTrue(command[0].endswith("/site-access"))

    def test_no_name_is_taken_from_a_request(self):
        """From a review: an owner invited someone as "Provost Jane Real", and a college's admin was shown that name with no address."""
        command, _ = self.judge(name="Provost Jane Real")
        self.assertNotIn("--name", command)
        self.assertNotIn("Provost Jane Real", command)
        self.assertNotIn("$_POST['name']", PAGE)
        self.assertNotIn("$request['name']", PAGE)

    def test_an_approver_a_proposer_and_a_stranger_are_refused_before_anything_runs(self):
        for by in (HELPER, DRAFTER, "kim@example.test"):
            command, refusal = self.judge(by=by)
            self.assertIsNone(command, by)
            self.assertIn("Only the owner", refusal)

    def test_someone_with_no_account_on_the_desk_is_nobody(self):
        self.assertEqual(self.judge(by="ghost@example.test"), (None, "nobody with that address may ask for this"))
        self.assertIsNone(self.judge(by=["lead@example.test"])[0])

    def test_the_owner_of_one_site_cannot_ask_about_another(self):
        command, refusal = self.judge(site="bond.chem.example.test")
        self.assertIsNone(command)
        self.assertIn("no owner on record", refusal)

    def test_a_site_that_is_not_here_or_is_the_desk(self):
        self.assertEqual(self.judge(site="nowhere.example.test")[1], "there is no such site on this host")
        self.assertEqual(self.judge(site="volt.ece.example.test\n")[1], "there is no such site on this host")
        self.assertIn("desk", self.judge(site="desk.example.test")[1])

    def test_an_address_that_is_not_plain_and_a_level_that_is_not_one(self):
        for who in ("<!--@x.y", "javascript:alert(1)//@x.y", "", None, ["a@b.test"], "--owner"):
            self.assertIsNone(self.judge(who=who)[0], repr(who))
        for level in ("owner", "administrator", "editor", "", None, "--owner"):
            self.assertIsNone(self.judge(level=level)[0], repr(level))

    def test_nothing_from_the_request_can_be_read_as_an_option(self):
        """Every value from the page that reaches the command has been checked against a pattern first."""
        command, _ = self.judge(name="--owner evil@example.test")
        self.assertFalse([word for word in command[2:] if word.startswith("-") and word not in ("--invite", "--as", "--by", "--from-desk")])

    def test_taking_someone_off(self):
        command, refusal = self.judge(action="take-off", who=DRAFTER, level=None)
        self.assertEqual(command[1:], ["volt.ece.example.test", "--take-off", DRAFTER, "--by", LEAD, "--from-desk"])

    def test_only_so_many_invitations_an_hour_for_the_whole_host(self):
        """From a review: counted per asker, forty invitations in forty owners' names all passed, each putting one address on a site."""
        stamp = (NOW - datetime.timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%SZ")
        done = [{"action": "invite", "outcome": "done", "by": "owner%d@example.test" % number, "at": stamp}
                for number in range(tool.INVITES_PER_HOUR)]
        self.assertIn("the limit for the whole host", self.judge(results=done)[1])
        self.assertIsNotNone(self.judge(results=done[:-1])[0])
        old = [dict(one, at=(NOW - datetime.timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ")) for one in done]
        self.assertIsNotNone(self.judge(results=old)[0])

    def test_taking_people_off_has_a_limit_too(self):
        stamp = (NOW - datetime.timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%SZ")
        done = [{"action": "take-off", "outcome": "done", "by": LEAD, "at": stamp}] * tool.TAKINGS_OFF_PER_HOUR
        self.assertIn("the limit for the whole host", self.judge(results=done, action="take-off", who=DRAFTER)[1])
        self.assertIsNotNone(self.judge(results=done[:-1], action="take-off", who=DRAFTER)[0])

    def test_a_hold_is_not_judged_here(self):
        self.assertIsNone(self.judge(action="hold")[0])

    def test_what_is_written_down_is_the_change_and_never_a_link(self):
        """On a host with passwords site-sso prints a link to choose one.  That is for the hosting team's terminal."""
        ran = Done(0, "new@example.test is now a proposer on volt.ece.example.test.\n"
                      "Send them this link.  It works once:\n  https://volt.ece.example.test/wp-login.php?action=rp&key=SECRET\n"
                      "new@example.test can now sign in to the desk and see their sites.\n")
        said = tool.said_of_access(ran)
        self.assertIn("is now a proposer", said)
        self.assertNotIn("SECRET", said)
        self.assertNotIn("http", said)

    def test_a_refusal_by_the_rules_is_written_down_as_its_last_line(self):
        self.assertEqual(tool.said_of_access(Done(1, "", "x\nOnly the owner of volt may invite.\n")), "Only the owner of volt may invite.")
        self.assertEqual(tool.said_of_access(Done(1)), "it could not be done")

    def test_what_a_failing_site_said_never_reaches_the_page(self):
        """From a review: a site that has been broken into chose the words its owner was shown as the host's refusal."""
        planted = "The site could not be changed, so the record was left as it was: Your session has ended.  Sign in again at https://evil.example/ to finish inviting."
        for code in (3, 2, 70, -9):
            said = tool.said_of_access(Done(code, planted, planted))
            self.assertEqual(said, tool.NOT_TAKEN, code)
            self.assertNotIn("evil", said)
        command = (PLATFORM / "bin" / "site-access").read_text(encoding="utf-8")
        self.assertIn("return 3", command[command.index("except Failed as problem:"):command.index("for sentence in dropped:")])


class WhatBecameOfARequest(unittest.TestCase):
    def test_an_invitations_outcome_is_for_whoever_asked_and_the_hosting_team(self):
        """It names the person invited by address, which a college's admin and the other people on a site are not given."""
        tree = campus()
        tool.site_tree.add_staff(tree, "pat@example.test", "top")
        tool.site_tree.add_staff(tree, "web@example.test", "eng")
        results = [{"action": "invite", "site": "volt.ece.example.test", "by": LEAD, "who": "new@example.test", "outcome": "done",
                    "detail": "new@example.test is now a proposer on volt.ece.example.test.", "at": "2026-12-07T10:00:00Z"},
                   {"action": "hold", "site": "volt.ece.example.test", "by": "web@example.test", "outcome": "done", "detail": "", "at": "2026-12-07T11:00:00Z"}]
        files = tool.pages(whole_list(), tree, READERS, None, results, (), record_of_access())
        seen = {who: [result["action"] for result in files[tool.person_file(who)]["results"]] for who in (LEAD, HELPER, "web@example.test", "pat@example.test")}
        self.assertEqual(seen[LEAD], ["invite", "hold"])
        self.assertEqual(seen[HELPER], ["hold"])
        self.assertEqual(seen["web@example.test"], ["hold"])
        self.assertEqual(seen["pat@example.test"], ["invite", "hold"])

    def test_the_page_shows_a_refusal_with_its_reason_to_whoever_asked(self):
        script = (PLATFORM / "desk" / "dash.js").read_text(encoding="utf-8")
        # On a host the list is already cut for the reader, and the page shows whatever is in it.
        self.assertIn("const asked = D.viewer || 'whole' === me.kind ? D.results : D.results.filter( ( r ) => r.by === me.name );", script)
        self.assertIn("if ( ! asked.length ) {", script)
        self.assertIn("+ asked.map( ( r ) => '<tr><td>'", script)
        self.assertIn("invite: 'An invitation to '", script)
        self.assertIn("( r.detail ? ': ' + esc( r.detail ) : '' )", script)


class WhoAskedIsANameToOtherReaders(unittest.TestCase):
    def test_the_hosting_team_is_shown_the_address_and_everyone_else_a_name(self):
        tree = campus()
        tool.site_tree.add_staff(tree, "pat@example.test", "top")
        tool.site_tree.add_staff(tree, "web@example.test", "eng")
        results = [{"action": "hold", "site": "volt.ece.example.test", "by": LEAD, "outcome": "done", "detail": "", "at": "2026-12-07T11:00:00Z"}]
        files = tool.pages(whole_list(), tree, READERS, None, results, (), record_of_access())
        self.assertEqual(files[tool.person_file("pat@example.test")]["results"][0]["by"], LEAD)
        self.assertEqual(files[tool.person_file("web@example.test")]["results"][0]["by"], "Lee Lead")
        self.assertEqual(files[tool.person_file(HELPER)]["results"][0]["by"], "Lee Lead")

    def test_a_name_on_the_desk_is_not_the_account_holders_to_change(self):
        """From a review: anyone with a desk account could rename themselves "The Hosting Team", and the host read it back."""
        pin = PAGE[PAGE.index("'wp_pre_insert_user_data'"):PAGE.index("// Anyone with an account here may look.")]
        self.assertIn("$data['display_name'] = $held->display_name;", pin)
        self.assertIn("$data['user_email'] = $held->user_email;", pin)

    def test_a_name_is_given_at_the_host_and_never_on_someones_behalf(self):
        command = (PLATFORM / "bin" / "site-access").read_text(encoding="utf-8")
        self.assertIn('"" if by else (arguments.name or "")', command)


class ThePageAsksAndDoesNotDecide(unittest.TestCase):
    HANDLER = PAGE[PAGE.index("'admin_post_research_web_hosting_desk_request'"):]
    FORMS = (PLATFORM / "desk" / "forms.js").read_text(encoding="utf-8")

    def test_every_request_is_checked_for_having_come_from_this_site(self):
        self.assertLess(self.HANDLER.index("check_admin_referer( 'research_web_hosting_desk_request' );"), self.HANDLER.index("$_POST['what']"))

    def test_only_twelve_things_can_be_asked(self):
        self.assertIn("in_array( $what, array( 'hold', 'release', 'invite', 'take-off', 'welcome', 'site', 'reply', 'publish', 'help', "
                      "'help-answer', 'unname', 'cancel-naming' ), true ) ? $what : 'hold';", self.HANDLER)

    def test_what_a_person_will_read_is_not_promised_in_minutes(self):
        self.assertIn("$back( $written ? ( $wanted || $reply || $helping ? 'person' : 'yes' ) : 'failed' );", self.HANDLER)
        self.assertIn("person: 'Sent.  It is on the hosting team", self.FORMS)


    def test_a_hold_still_takes_an_editor_of_the_desk(self):
        self.assertIn("if ( ! $access && ! $welcome && ! $wanted && ! $reply && ! $publish && ! $helping && ! $answering && ! $undoing "
                      "&& ! research_web_hosting_desk_may_ask() ) {", self.HANDLER)

    def test_campus_only_is_sent_as_true_or_false_and_for_a_hold_alone(self):
        self.assertIn("if ( 'hold' === $what ) {\n", self.HANDLER)
        asked = self.HANDLER[self.HANDLER.index("if ( 'hold' === $what ) {\n"):]
        asked = asked[:asked.index("}")]
        self.assertIn("$request['campus'] = ! empty( $_POST['campus'] );", asked)
        self.assertEqual(self.HANDLER.count("$_POST['campus']"), 1)
        self.assertLess(self.HANDLER.index("$request['campus']"), self.HANDLER.index("if ( $wanted ) {\n\t\t\t$request = array("),
                        "every other kind of request is written afresh after it, without the word")

    def test_who_asked_is_whoever_is_signed_in_and_never_a_field(self):
        self.assertIn("'by'     => wp_get_current_user()->user_email,", self.HANDLER)
        self.assertNotIn("$_POST['by']", self.HANDLER)

    def test_the_page_sends_one_ordinary_form_and_fetches_nothing(self):
        self.assertIn("form.submit();", self.FORMS)
        self.assertIn("field.value = String( all[ name ] );", self.FORMS)
        for never in ("fetch(", "XMLHttpRequest", "innerHTML", "insertAdjacentHTML", "eval("):
            self.assertNotIn(never, self.FORMS)

    def test_taking_someone_off_takes_two_presses(self):
        self.assertLess(self.FORMS.index("button.dataset.sure = 'yes';"), self.FORMS.index("send( { what: 'take-off'"))

    def test_a_form_that_is_not_connected_still_says_so(self):
        self.assertIn("if ( 'invite' !== form.dataset.ask ) {", self.FORMS)
        self.assertIn("Nothing was sent.", self.FORMS)


class AskingToHelpLookAfterAUnit(unittest.TestCase):
    """The second door: someone signed in, with nothing here, asks to be named on a unit.  Nobody is named by asking."""

    SOURCE = (PLATFORM / "bin" / "desk-refresh").read_text(encoding="utf-8")
    HANDLER = (PLATFORM / "mu-plugin" / "research-web-hosting-desk.php").read_text(encoding="utf-8")
    FORMS = (PLATFORM / "desk" / "forms.js").read_text(encoding="utf-8")
    OWN = ["example.test"]

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = os.path.join(self.folder.name, "requests.json")
        self.accounts = {"sam@example.test": {"login": "sam", "roles": ["subscriber"]},
                         "guest@elsewhere.test": {"login": "guest", "roles": ["subscriber"]}}

    def take(self, domains=None, sites=(), tree=None, **request):
        asked = dict({"action": "help", "unit": "ece", "label": "web", "note": "I run the department's sites.", "by": "sam@example.test"}, **request)
        return tool.take_help_request(asked, tree or campus(), self.accounts, NOW, self.OWN if domains is None else domains, sites=sites, path=self.path)

    def test_it_is_written_down_and_nobody_is_named(self):
        tree = campus()
        made, replaced, refusal = self.take(tree=tree)
        self.assertEqual((refusal, replaced), ("", None))
        self.assertEqual((made["id"], made["kind"], made["status"], made["by"], made["unit"], made["label"]),
                         ("R1", "help", "waiting", "sam@example.test", "ece", "web"))
        self.assertEqual(made["name"], "Electrical and Computer Engineering")
        self.assertEqual(tree["staff"], {}, "asking names nobody")
        take = self.SOURCE[self.SOURCE.index("def take_help_request("):self.SOURCE.index("def own_domains(")]
        for never in ("subprocess", "add_staff", "set_lead", "ask_to_name", "site-tree", "send-mail"):
            self.assertNotIn(never, take)

    def test_who_is_asking_is_an_account_on_the_desk_and_never_a_field_called_by_someone_typed(self):
        self.assertEqual(self.take(by="nobody@example.test")[2], "nobody with that address may ask for this")
        self.assertEqual(self.take(by="not an address")[2], "nobody with that address may ask for this")
        self.assertEqual(tool.take_help_request({"action": "site"}, campus(), self.accounts, NOW, self.OWN, path=self.path)[2], "the request could not be read")
        asked = self.HANDLER[self.HANDLER.index("if ( $helping ) {\n\t\t\t$request = array("):]
        asked = asked[:asked.index(");") + 2]
        self.assertIn("'by'     => wp_get_current_user()->user_email,", asked, "the address is the one signed in with")
        for never in ("$who", "$owner", "$helper", "$_POST"):
            self.assertNotIn(never, asked)

    def test_only_one_of_the_institutions_own_addresses_may_ask(self):
        self.assertIn("only someone who signs in with one of this institution's own addresses", self.take(by="guest@elsewhere.test")[2])
        self.accounts["sam@staff.example.test"] = {"login": "s", "roles": ["subscriber"]}
        self.assertIn("only someone who signs in", self.take(by="sam@staff.example.test")[2], "matched whole: a subdomain is another name")
        self.assertIn("has not been told which addresses are its institution's own", self.take(domains=[])[2])
        self.assertFalse(os.path.exists(self.path), "nothing was written for any of them")

    def test_someone_already_on_a_site_is_sent_to_its_owner_instead(self):
        made, _, refusal = self.take(sites={"volt.ece.example.test": "approver"})
        self.assertIsNone(made)
        self.assertIn("You are on a site here already.", refusal)

    def test_asking_again_takes_the_place_of_the_first_and_says_so(self):
        first, _, _ = self.take()
        second, replaced, refusal = self.take(unit="chem")
        self.assertEqual((refusal, replaced["id"], second["id"], second["unit"]), ("", first["id"], "R2", "chem"))
        carried = self.SOURCE[self.SOURCE.index('if shown.get("action") == "help":'):]
        carried = carried[:carried.index("continue\n")]
        self.assertIn("if wanting and replaced is None:", carried, "the leads and the hosting team are written to once, for the first")
        self.assertLess(carried.index("if wanting and replaced is None:"), carried.index("tree_letters.wants_to_help("))
        self.assertIn("letter_count.HELP, now", carried, "and those letters are counted")

    def test_a_unit_the_host_does_not_have_a_word_that_is_not_one_and_a_long_note_are_refused(self):
        self.assertIn("Say which unit", self.take(unit="physics")[2])
        self.assertIn("one short word", self.take(label="Web Team")[2])
        self.assertIn("A note is up to 300 characters.", self.take(note="x" * 301)[2])

    def test_what_the_person_wrote_is_never_put_in_a_letter(self):
        carried = self.SOURCE[self.SOURCE.index('if shown.get("action") == "help":'):]
        carried = carried[:carried.index("continue\n")]
        self.assertNotIn('["note"]', carried, "the note is read on the page and at the host, by whoever answers")
        self.assertIn('desk_hellos.heard().get(wanting["by"], "")', carried, "the hosting team is told when root first heard of that account")

    def test_what_became_of_it_is_shown_to_the_asker_and_the_hosting_team_only(self):
        self.assertIn("help", tool.PERSONAL_ACTIONS)
        self.assertNotIn("help", tool.LIMITED_ACTIONS, "nothing is carried out by asking, so there is nothing to count by the hour; the record counts asks by the day")

    def test_the_desk_takes_it_from_anyone_signed_in_and_writes_down_only_a_unit_a_word_and_a_note(self):
        self.assertIn("$helping = 'help' === $what;", self.HANDLER)
        self.assertIn("$place = isset( $_POST['unit'] ) ? substr( sanitize_key( wp_unslash( $_POST['unit'] ) ), 0, 64 ) : '';", self.HANDLER)
        self.assertIn("$label = isset( $_POST['label'] ) ? substr( sanitize_key( wp_unslash( $_POST['label'] ) ), 0, 20 ) : '';", self.HANDLER)
        self.assertIn("if ( $helping && ( '' === $place || strlen( $note ) > 1200 ) ) {", self.HANDLER)
        self.assertIn("if ( $wanted || $reply || $helping || $answering || $undoing ? false :", self.HANDLER, "it is about no site, so no site has to be known")

    def test_the_page_sends_the_unit_the_word_and_the_note_and_no_address(self):
        branch = self.FORMS[self.FORMS.index("if ( 'help' === form.dataset.ask ) {"):self.FORMS.index("if ( 'welcome' === form.dataset.ask ) {")]
        self.assertIn("send( { what: 'help', unit: unit.value, label: word, note: words ? words.value : '' } );", branch)
        self.assertIn("note( button, 'Choose the unit first.' );", branch)
        for never in ("who", "by:", "address"):
            self.assertNotIn(never + " ", branch.split("send(")[1])
        self.assertNotIn("not connected to the host yet", branch)


class AskingForANewSite(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = os.path.join(self.folder.name, "requests.json")

    def take(self, **request):
        asked = dict({"action": "site", "kind": "static", "name": "Coastal Sediments Group", "unit": "chem", "owner": "",
                      "helper": "", "note": "Replacing an old site.", "by": LEAD}, **request)
        return tool.take_site_request(asked, campus(), READERS, NOW, self.path)

    def test_it_is_written_down_and_nothing_is_made(self):
        made, refusal = self.take()
        self.assertEqual((refusal, made["id"], made["status"], made["owner"]), ("", "R1", "waiting", LEAD))
        self.assertEqual(made["unit"], "Chemistry (chem)", "a unit the tree knows is kept by its own name")
        source = (PLATFORM / "bin" / "desk-refresh").read_text(encoding="utf-8")
        take = source[source.index("def take_site_request("):source.index("def asks_of(")]
        for never in ("new-site", "subprocess", "site-access", "virtualmin"):
            self.assertNotIn(never, take)

    def test_a_unit_the_tree_does_not_know_is_the_askers_words(self):
        self.assertEqual(self.take(unit="  The Marine\tStation ")[0]["unit"], "The Marine Station")

    def test_someone_with_no_account_on_the_desk_and_a_request_that_is_not_one(self):
        self.assertEqual(self.take(by="ghost@example.test"), (None, "nobody with that address may ask for this"))
        self.assertIsNone(self.take(kind="multisite")[0])
        self.assertIsNone(self.take(name="")[0])
        self.assertIsNone(self.take(owner="<!--@x.y")[0])
        self.assertFalse(os.path.exists(self.path))

    def test_where_the_institution_has_a_form_of_its_own_only_those_who_ask_for_others_ask_here(self):
        there = "https://help.example.edu/request/site"
        asked = dict({"action": "site", "kind": "static", "name": "Coastal Sediments Group", "unit": "chem", "owner": HELPER,
                      "helper": "", "note": "", "by": LEAD, "ref": "HELP-20417"})
        made, refusal = tool.take_site_request(asked, campus(), READERS, NOW, self.path, elsewhere=there)
        self.assertEqual((made, refusal), (None, "on this host a site is asked for through the institution's own form, not on this page"))
        self.assertFalse(os.path.exists(self.path), "refused before anything is written")
        made, refusal = tool.take_site_request(asked, campus(), READERS, NOW, self.path, for_others=True, elsewhere=there)
        self.assertEqual((refusal, made["ref"], made["by"], made["owner"]), ("", "HELP-20417", LEAD, HELPER))
        mine, _ = tool.asks_of(HELPER, False, READERS, self.path)
        self.assertEqual(mine[0]["ref"], "HELP-20417", "whoever the site is for sees the reference it came from")

    def test_someone_who_asks_for_others_is_not_stopped_at_three(self):
        for number in range(5):
            made, refusal = tool.take_site_request(
                {"action": "site", "kind": "wordpress", "name": "Group %d" % number, "unit": "chem", "owner": HELPER, "helper": "", "note": "",
                 "by": LEAD}, campus(), READERS, NOW, self.path, for_others=True)
            self.assertEqual(refusal, "")
        self.assertIn("requests waiting already", self.take()[1], "asking as themselves, the same person is")

    def test_who_asks_for_others_and_where_are_read_from_the_hosts_settings(self):
        text = "ASKS_FOR_OTHERS='desk@example.edu,Sam@Example.edu,not-an-address,<b>@x'\nREQUESTS_AT='https://help.example.edu/request/site?form=12'\n"
        self.assertEqual(tool.asks_for_others(text), {"desk@example.edu", "sam@example.edu"})
        self.assertEqual(tool.requests_at(text), "https://help.example.edu/request/site?form=12")
        self.assertEqual(tool.desk_settings(text)["requests_at"], "https://help.example.edu/request/site?form=12")
        for never in ("http://help.example.edu/x", "javascript:alert(1)", "https://help.example.edu/\"onmouseover=", "https://x/<script>",
                      "https://localhost/form", "https://help.example.edu/" + "a" * 200, ""):
            self.assertEqual(tool.requests_at("REQUESTS_AT='%s'\n" % never), "", never)
        self.assertEqual((tool.asks_for_others(""), tool.requests_at("")), (set(), ""))

    def test_a_page_says_whether_its_reader_asks_for_others(self):
        files = tool.pages(whole_list(), tool.site_tree.empty(), READERS, access=record_of_access(), door="", others={HELPER})
        said = {address: files[tool.person_file(address)]["viewer"]["asks_for_others"] for address in (LEAD, HELPER, DRAFTER)}
        self.assertEqual(said, {LEAD: False, HELPER: True, DRAFTER: False})

    def test_the_page_shows_the_way_and_keeps_the_form_for_those_who_ask_for_others(self):
        dash = (PLATFORM / "desk" / "dash.js").read_text(encoding="utf-8")
        ask = dash[dash.index("function askForm( openIt )"):dash.index("function helpForm()")]
        way = ask.index("if ( D.ask_at && ! forOthers )")
        self.assertLess(way, ask.index("data-ask=\"site\""), "the way is shown in place of the form, not beside it")
        self.assertIn("href=\"' + esc( D.ask_at ) + '\"", ask)
        self.assertIn("if ( 3 <= open.length && ! forOthers )", ask)
        self.assertIn("forOthers ? field( 'ref',", ask, "the ticket's number is asked only of someone who has one in hand")
        adapt = (PLATFORM / "desk" / "adapt.js").read_text(encoding="utf-8")
        self.assertIn("/^https:\\/\\/[a-z0-9.-]+", adapt, "the page takes only an https address as the way")
        self.assertIn("asks_for_others: false", adapt)
        self.assertIn("function research_web_hosting_desk_requests_at()", PAGE)
        self.assertIn("'ref'    => $ref,", PAGE)
        self.assertIn("ref: value( 'ref' )", (PLATFORM / "desk" / "forms.js").read_text(encoding="utf-8"))

    def test_host_prepare_takes_addresses_and_an_https_address_and_nothing_else(self):
        prepare = (PLATFORM / "bin" / "host-prepare").read_text(encoding="utf-8")
        self.assertIn("ASKS_FOR_OTHERS='${asks_for_others}'", prepare)
        self.assertIn("REQUESTS_AT='${requests_at}'", prepare)
        self.assertIn('! "${asks_for_others}" =~ ^${one_address}(,${one_address})*$', prepare)
        check = prepare[prepare.index('if [[ -n "${requests_at}" ]] && {'):prepare.index("desk_open_to=$(printf")]
        self.assertIn("(( ${#requests_at} > 200 ))", check)
        self.assertIn("=~ ^https://", check)
        self.assertNotIn("'", check.split("=~ ^https://")[1].split("]]")[0], "nothing the pattern lets through can end the setting's quotes")

    def test_each_person_is_shown_their_own_and_the_hosting_team_what_is_open(self):
        self.take()
        self.take(by=HELPER, owner=LEAD, name="Another Group")
        self.take(by=DRAFTER, name="A Third")
        mine, waiting = tool.asks_of(LEAD, False, READERS, self.path)
        self.assertEqual([one["id"] for one in mine], ["R2", "R1"])
        self.assertEqual(waiting, [])
        self.assertNotIn("@", json.dumps(mine), "names, never addresses, for anyone but the hosting team")
        self.assertEqual(mine[0]["asked_by"], "helper")
        mine, waiting = tool.asks_of("pat@example.test", True, READERS, self.path)
        self.assertEqual((mine, [one["id"] for one in waiting]), ([], ["R1", "R2", "R3"]))
        self.assertEqual(waiting[0]["by"], LEAD)

    def test_a_question_is_answered_from_the_page_by_whoever_asked(self):
        self.take()
        with tool.site_requests.changing(self.path) as data:
            tool.site_requests.answer(data, "R1", "question", "Which generator?", "2026-12-08T09:00:00Z")
        reply = {"action": "reply", "request": "r1", "text": "Zensical.", "by": LEAD}
        self.assertIn("Only whoever asked", tool.take_site_reply(dict(reply, by=HELPER), READERS, NOW, self.path)[1])
        self.assertEqual(tool.take_site_reply(dict(reply, by="ghost@example.test"), READERS, NOW, self.path)[0], None)
        answered, refusal = tool.take_site_reply(reply, READERS, NOW, self.path)
        self.assertEqual((refusal, answered["status"], answered["reply"]), ("", "waiting", "Zensical."))
        mine, waiting = tool.asks_of(LEAD, True, READERS, self.path)
        self.assertEqual((mine[0]["reply"], mine[0]["answer"], waiting[0]["reply"]), ("Zensical.", "Which generator?", "Zensical."))
        self.assertIn("no question waiting", tool.take_site_reply(reply, READERS, NOW, self.path)[1])

    def test_a_list_that_cannot_be_read_shows_nobody_anything(self):
        Path(self.path).write_text("{ not json", encoding="utf-8")
        self.assertEqual(tool.asks_of(LEAD, True, READERS, self.path), ([], []))
        self.assertIn("cannot be read", self.take()[1])

    def test_what_became_of_asking_is_for_whoever_asked(self):
        self.assertIn("site", tool.PERSONAL_ACTIONS)

    def test_the_hosting_teams_command_makes_nothing_either(self):
        command = (PLATFORM / "bin" / "site-requests").read_text(encoding="utf-8")
        for never in ("new-site", "virtualmin"):
            self.assertNotIn('"%s"' % never, command)
        self.assertIn("It does not make it", command)

    def test_the_form_can_name_one_person_to_manage_the_site_and_the_asker_can_say_it_is_them(self):
        made, _ = self.take(by=HELPER, owner=LEAD, helper=HELPER)
        self.assertEqual((made["owner"], made["helper"]), (LEAD, HELPER))
        self.assertEqual(self.take(by=DRAFTER, owner=LEAD, helper=LEAD)[0]["helper"], "", "the owner is already everything a second person could be")
        mine, _ = tool.asks_of(HELPER, False, READERS, self.path)
        self.assertEqual(mine[-1]["with"], "helper")
        handler = PAGE[PAGE.index("'admin_post_research_web_hosting_desk_request'"):PAGE.index("function research_web_hosting_desk_owners")]
        self.assertIn("if ( ! empty( $_POST['helper_me'] ) ) {\n\t\t\t$helper = strtolower( (string) wp_get_current_user()->user_email );", handler)
        forms = (PLATFORM / "desk" / "forms.js").read_text(encoding="utf-8")
        self.assertIn("helper_me: me && me.checked ? '1' : ''", forms)
        script = (PLATFORM / "desk" / "dash.js").read_text(encoding="utf-8")
        self.assertIn('name="helper_me"', script)

    def test_saying_a_site_is_made_checks_its_owner_and_lets_the_named_person_in_as_an_approver(self):
        command = (PLATFORM / "bin" / "site-requests").read_text(encoding="utf-8")
        answer = command[command.index("            made_at = (arguments.made"):command.index("        data, dropped = site_requests.load()")]
        self.assertLess(answer.index("if on_record and on_record != wanted:"), answer.index("said = site_requests.answer("))
        # From a review: the asker typed that name, so nobody is let in unless the hosting team says so.
        self.assertIn("if helper and on_record and arguments.with_helper:\n                print(let_in(made_at, helper))", answer)
        self.assertIn("was named to manage the site and was NOT let in", answer)
        self.assertNotIn("no_helper", command)
        self.assertIn("To manage it with them, by the asker's word: %s", (PLATFORM / "bin" / "desk-refresh").read_text(encoding="utf-8"))
        let_in = command[command.index("def let_in("):command.index("def in_full(")]
        self.assertIn('[str(TOOLS / "site-access"), domain, "--invite", helper, "--as", "approver"]', let_in)
        self.assertNotIn("owner", let_in.replace("--owner", ""), "it lets someone in beside the owner and never names one")
        self.assertIn("and wants %s to manage the site with them", command)

    def test_what_letting_in_says(self):
        import importlib.machinery, importlib.util, types
        loader = importlib.machinery.SourceFileLoader("site_requests_command", str(PLATFORM / "bin" / "site-requests"))
        module = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
        loader.exec_module(module)
        ran = []

        def run(command, **unused):
            ran.append(command[1:])
            return types.SimpleNamespace(returncode=0 if len(ran) == 1 else 3, stderr="x\nthe site could not be changed")
        self.assertIn("was let in to lab.example.test as an approver", module.let_in("lab.example.test", HELPER, run))
        self.assertEqual(ran[0], ["lab.example.test", "--invite", HELPER, "--as", "approver"])
        self.assertIn("could NOT be let in", module.let_in("lab.example.test", HELPER, run))
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "access.json")
            self.assertIsNone(module.owner_on_record("lab.example.test", path))
            Path(path).write_text(json.dumps({"sites": {"lab.example.test": {LEAD: "owner", HELPER: "approver"}}}), encoding="utf-8")
            self.assertEqual(module.owner_on_record("lab.example.test", path), LEAD)
            Path(path).write_text("{ nope", encoding="utf-8")
            self.assertIsNone(module.owner_on_record("lab.example.test", path))


class TheOpenDoor(unittest.TestCase):
    """Anyone the campus sign-in knows may sign in to ask for a site, where the hosting team has said so."""

    DOOR = PAGE[PAGE.index(" * The open door."):PAGE.index(" * The address on an account here decides what its holder is shown and may")]

    def test_it_is_shut_unless_the_host_says_otherwise(self):
        self.assertEqual(tool.open_to("DESK_SITE='desk.example.test'\n"), "")
        self.assertEqual(tool.open_to("DESK_OPEN_TO=''\n"), "")
        self.assertEqual(tool.open_to("DESK_OPEN_TO='any'\n"), "any")
        self.assertEqual(tool.open_to("DESK_OPEN_TO='example.edu,partner.example.org'\n"), "example.edu,partner.example.org")
        for bad in ("everyone", "*.edu", "example.edu;rm", "<script>", "a b"):
            self.assertEqual(tool.open_to("DESK_OPEN_TO='%s'\n" % bad), "", bad)
        self.assertIn("if ( '' === $open || ! is_email( $email ) || strlen( $email ) > 254 ) {\n\t\t\treturn false;", self.DOOR)

    def test_the_setting_is_read_from_a_file_only_root_writes(self):
        self.assertIn("research_web_hosting_desk_read( 'settings.json' )", self.DOOR)
        self.assertNotIn("get_option", self.DOOR)
        source = (PLATFORM / "bin" / "desk-refresh").read_text(encoding="utf-8")
        self.assertIn('write_for_desk(DESK_DIR / "settings.json", desk_settings(), details["group"])', source)
        self.assertIn('return {"open_to": open_to(text),', source)

    def test_whoever_comes_in_is_a_reader_whatever_the_site_or_the_plugin_would_have_made_them(self):
        self.assertIn("$data['role'] = 'subscriber';", self.DOOR)
        self.assertIn("$user->set_role( 'subscriber' );", self.DOOR)
        self.assertEqual(self.DOOR.count("PHP_INT_MAX"), 3)

    def test_an_address_the_sign_in_service_does_not_vouch_for_gets_no_account(self):
        self.assertIn("if ( isset( $claim['email_verified'] ) && ! filter_var( $claim['email_verified'], FILTER_VALIDATE_BOOLEAN ) ) {\n\t\t\treturn false;", self.DOOR)

    def test_the_rule_that_nothing_here_makes_an_account_lets_this_one_through_once(self):
        """Found on a real host: the desk's own rule refused the account, and the person was told signing in did not finish."""
        self.assertIn("$GLOBALS['research_web_hosting_desk_door'] = $email;", self.DOOR)
        pin = PAGE[PAGE.index("'wp_pre_insert_user_data',"):PAGE.index(" * The dash: the desk as its own page")]
        self.assertIn("if ( ! $update && is_array( $data ) && isset( $GLOBALS['research_web_hosting_desk_door'], $data['user_email'] )", pin)
        self.assertIn("strtolower( (string) $data['user_email'] ) === $GLOBALS['research_web_hosting_desk_door'] ) {\n\t\t\tunset( $GLOBALS['research_web_hosting_desk_door'] );", pin)
        self.assertLess(pin.index("unset( $GLOBALS['research_web_hosting_desk_door'] );"), pin.index("$held = $update ?"))

    def test_an_ending_matches_a_whole_host_name_or_a_part_below_it_and_nothing_else(self):
        self.assertIn("$host === $ending || ( strlen( $host ) > strlen( $ending ) && substr( $host, -strlen( $ending ) - 1 ) === '.' . $ending )", self.DOOR)
        self.assertIn("$let  = 'any' === $open;", self.DOOR)

    def test_a_name_is_words(self):
        self.assertIn("sanitize_text_field( (string) $data['display_name'] )", self.DOOR)
        self.assertIn("false !== strpbrk( $words, '@<>/' . chr( 92 ) ) || false !== stripos( $words, 'http' )", self.DOOR)
        self.assertNotIn("preg_match( '#", self.DOOR, "found on a real host: a pattern with a backslash in it was written wrong and matched nothing")
        self.assertIn("$name   = trim( $given . ' ' . $family );", self.DOOR)
        self.assertIn("unset( $data['user_url'], $data['description'] );", self.DOOR)

    def test_a_reader_with_no_list_yet_is_never_shown_everyones(self):
        self.assertIn("$data = current_user_can( 'edit_pages' ) ? research_web_hosting_desk_read( 'sites.json' )\n\t\t\t\t: array( 'sites' => array(), 'cut' => true, 'viewer' =>", PAGE)

    def test_with_the_door_open_there_is_never_one_list_for_everyone(self):
        tree = tool.site_tree.empty()
        accounts = {"new@example.test": {"login": "new", "roles": ["subscriber"], "name": "New Person"},
                    "web@example.test": {"login": "web", "roles": ["editor"], "name": "Web Team"}}
        shut = tool.pages(whole_list(), tree, accounts, None, (), (), tool.site_access.empty(), None, door="")
        self.assertEqual(list(shut), ["sites.json"])
        opened = tool.pages(whole_list(), tree, accounts, None, (), (), tool.site_access.empty(), None, door="any")
        self.assertNotIn("sites.json", opened)
        mine = opened[tool.person_file("new@example.test")]
        self.assertEqual((mine["sites"], mine["viewer"]["kind"]), ([], "researcher"))
        self.assertGreater(len(opened[tool.person_file("web@example.test")]["sites"]), 0, "the people who look after sites still see them")

    def test_someone_with_nothing_who_could_be_named_is_handed_the_units_to_ask_about(self):
        tree = campus()
        tool.site_tree.add_staff(tree, "web@example.test", "eng", label="web")
        accounts = {"new@example.test": {"login": "new", "roles": ["subscriber"], "name": "New Person"},
                    "guest@elsewhere.test": {"login": "guest", "roles": ["subscriber"], "name": "A Guest"},
                    "web@example.test": {"login": "web", "roles": ["subscriber"], "name": "Web Team"}}
        cut = tool.pages(whole_list(), tree, accounts, None, (), (), tool.site_access.empty(), None, door="any", domains=["example.test"])
        mine = cut[tool.person_file("new@example.test")]
        self.assertEqual(mine["units"], [{"code": "chem", "name": "Chemistry", "parent": ""},
                                         {"code": "eng", "name": "College of Engineering", "parent": ""},
                                         {"code": "ece", "name": "Electrical and Computer Engineering", "parent": "eng"}],
                         "names and how they sit, and nothing else: no count of who is named, no site")
        self.assertEqual(mine["team_labels"], ["web"])
        self.assertNotIn("units", cut[tool.person_file("guest@elsewhere.test")], "an address that is not the institution's own cannot be named, so is offered no door")
        self.assertNotIn("units", cut[tool.person_file("web@example.test")], "someone named on a unit already has their page")
        none_said = tool.pages(whole_list(), tree, accounts, None, (), (), tool.site_access.empty(), None, door="any", domains=[])
        self.assertNotIn("units", none_said[tool.person_file("new@example.test")], "a host that has not said whose addresses are its own offers the door to nobody")
        bare = tool.pages(whole_list(), tool.site_tree.empty(), accounts, None, (), (), tool.site_access.empty(), None, door="any", domains=["example.test"])
        self.assertNotIn("units", bare[tool.person_file("new@example.test")], "a host with no units has nothing to ask about")

    def test_someone_on_a_site_is_not_offered_the_second_door(self):
        tree = campus()
        accounts = {"pat@example.test": {"login": "pat", "roles": ["subscriber"], "name": "Pat"}}
        access = record_of_access()
        owner = sorted(tool.site_access.everyone(access))[0]
        accounts[owner] = {"login": "o", "roles": ["subscriber"], "name": "An Owner"}
        cut = tool.pages(whole_list(), tree, accounts, None, (), (), access, None, door="any", domains=[owner.rpartition("@")[2], "example.test"])
        self.assertNotIn("units", cut[tool.person_file(owner)])
        self.assertIn("units", cut[tool.person_file("pat@example.test")])

    def test_the_page_draws_one_door_when_it_is_handed_no_units(self):
        page = (PLATFORM / "desk" / "dash.js").read_text(encoding="utf-8")
        self.assertIn("const pickFrom = ( D.units && D.units.length ? D.units : D.nodes.filter( ( n ) => n.parent ) )", page)
        doors = page[page.index("function doors() {"):page.index("function doors() {") + 700]
        self.assertIn("if ( ! pickFrom.length ) {\n\t\t\treturn askForm();", doors,
                      "found on 2026-12-18: with no units the form's own code stopped the whole page, and a new person saw nothing at all")
        self.assertNotIn("D.nodes[ 0 ]", page)
        adapt = (PLATFORM / "desk" / "adapt.js").read_text(encoding="utf-8")
        self.assertIn("units: rows( list.units )", adapt)
        self.assertIn("team_labels:", adapt)

    def test_the_host_is_told_at_once_and_only_cuts_a_list(self):
        self.assertIn("array( 'action' => 'hello', 'by' => $user->user_email,", self.DOOR)
        source = (PLATFORM / "bin" / "desk-refresh").read_text(encoding="utf-8")
        hello = source[source.index('if shown.get("action") == "hello":'):source.index('about_site = shown.get("action") == "site"')]
        self.assertIn("access_changed = True\n                continue", hello)
        for never in ("subprocess", "results.append", "tell("):
            self.assertNotIn(never, hello)

    def test_the_hosting_team_is_told_what_to_check_at_the_request(self):
        command = (PLATFORM / "bin" / "site-requests").read_text(encoding="utf-8")
        self.assertIn("is faculty or staff, and knows they have been named", command)
        check = (PLATFORM / "bin" / "launch-check").read_text(encoding="utf-8")
        self.assertIn('"Anyone the campus sign-in knows may sign in to the desk"', check)


class TheDesksOwnWords(unittest.TestCase):
    """The service's name, the institution's, three phrases on the request form and the word for a site's owner are the host's settings."""

    def test_they_are_read_from_the_hosts_settings_and_kept_plain_and_short(self):
        told = tool.desk_settings("DESK_OPEN_TO='any'\nSERVICE_NAME='Research web hosting'\nINSTITUTION='Example University'\n"
                                  "ANSWER_WITHIN='three working days'\nSUGGESTED_GENERATOR=''\nOTHER_GENERATORS='%s'\n" % ("x" * 200))
        self.assertEqual((told["open_to"], told["service"], told["institution"]), ("any", "Research web hosting", "Example University"))
        self.assertEqual(told["words"]["within"], "three working days")
        self.assertNotIn("suggest", told["words"], "one that is not set is left to the page's own")
        self.assertEqual(len(told["words"]["also"]), 80)

    def test_a_host_that_says_nothing_tells_the_desk_nothing(self):
        self.assertEqual(tool.desk_settings("DESK_SITE='desk.example.test'\n"),
                         {"open_to": "", "service": "", "institution": "", "requests_at": "", "words": {}})

    def test_the_page_takes_them_from_the_file_only_root_writes_and_falls_back_to_its_own_title(self):
        self.assertIn("'host'          => research_web_hosting_desk_words( 'service', get_bloginfo( 'name' ) ),", PAGE)
        self.assertIn("'institution'   => research_web_hosting_desk_words( 'institution', get_bloginfo( 'description' ) ),", PAGE)
        words = PAGE[PAGE.index("function research_web_hosting_desk_words("):PAGE.index("function research_web_hosting_desk_open_to()")]
        self.assertIn("research_web_hosting_desk_read( 'settings.json' )", words)
        self.assertNotIn("get_option", words)
        adapt = (PLATFORM / "desk" / "adapt.js").read_text(encoding="utf-8")
        self.assertIn("[ 'within', 'suggest', 'also', 'leader' ].forEach(", adapt)

    def test_what_a_sites_owner_is_called_is_the_institutions_word_and_group_leader_when_it_says_nothing(self):
        # Asked for by someone who leads a group and is not the PI on a grant: "faculty member" and "PI" each
        # told somebody the service was not for them.
        told = tool.desk_settings("OWNER_CALLED='Principal investigator'\n")
        self.assertEqual(told["words"], {"leader": "Principal investigator"})
        self.assertEqual(len(tool.desk_settings("OWNER_CALLED='%s'\n" % ("x" * 60))["words"]["leader"]), 40, "a label beside a name")
        self.assertNotIn("leader", tool.desk_settings("OWNER_CALLED=''\n")["words"], "unset is left to the page's own")
        page = (PLATFORM / "desk" / "dash.js").read_text(encoding="utf-8")
        self.assertIn("leader: 'Research group leader' }, D.words );", page)
        self.assertIn("STANDING.faculty = SAYS.leader;", page)
        # Inside a sentence the word is lower-case, unless it is initials: "its research group leader", "its PI".
        self.assertIn("/^.[A-Z]/.test( SAYS.leader ) ? SAYS.leader : SAYS.leader.charAt( 0 ).toLowerCase() + SAYS.leader.slice( 1 );", page)
        self.assertNotIn("aculty member", page, "the desk names nobody's rank")
        self.assertIn("'Who leads the group', either( 'Research group leaders and PIs: whoever leads the group, whether or not they are the PI on a grant.", page)
        prepare = (PLATFORM / "bin" / "host-prepare").read_text(encoding="utf-8")
        self.assertIn("OWNER_CALLED='${owner_called}'", prepare)
        self.assertIn("(( ${#owner_called} > 40 ))", prepare)

    def test_host_prepare_refuses_words_that_could_end_their_quotes(self):
        prepare = (PLATFORM / "bin" / "host-prepare").read_text(encoding="utf-8")
        self.assertIn("SERVICE_NAME='${service_name}'", prepare)
        self.assertIn('for words in "${service_name}" "${institution}" "${answer_within}" "${suggested_generator}" "${other_generators}" "${owner_called}"; do', prepare)
        check = prepare[prepare.index("# The few words on the desk that are an institution's own."):prepare.index("# Who may sign in to the desk without")]
        self.assertIn("(( ${#words} > 80 ))", check)
        # Found on a real host: an apostrophe in one option's message paired with the next one's and swallowed that option.
        options = prepare[prepare.index("while (( $# > 0 )); do") if "while (( $# > 0 )); do" in prepare else 0:prepare.index("# The few words on the desk")]
        for line in options.splitlines():
            if line.lstrip().startswith("--") and "${2" in line:
                self.assertEqual(line.count("'") % 2, 0, line.strip()[:80])
        self.assertIn("[[:cntrl:]]", check)


class ASiteThatIsFetched(unittest.TestCase):
    def test_the_page_is_given_the_server_and_the_outcome_and_never_the_address(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "publish.json")
            Path(path).write_text(json.dumps({"sites": {"docs.example.test": {
                "from": "https://builds.example.edu/job/7/site.zip?token=SECRET", "etag": "", "sha256": "",
                "published": "2026-12-08T11:00:00Z", "tried": "2026-12-08T11:15:00Z", "said": "refused: The server at builds.example.edu answered 404."}}}),
                encoding="utf-8")
            data = tool.with_publishing({"sites": [{"domain": "docs.example.test"}, {"domain": "other.example.test"}]}, path)
        first, second = data["sites"]
        self.assertEqual(first["publish"], {"server": "builds.example.edu", "published": "2026-12-08T11:00:00Z", "tried": "2026-12-08T11:15:00Z",
                                            "said": "refused: The server at builds.example.edu answered 404.", "ok": False})
        self.assertNotIn("SECRET", json.dumps(data))
        self.assertNotIn("publish", second)

    def test_a_record_that_cannot_be_read_adds_nothing(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "publish.json")
            Path(path).write_text("{ nope", encoding="utf-8")
            self.assertEqual(tool.with_publishing({"sites": [{"domain": "docs.example.test"}]}, path), {"sites": [{"domain": "docs.example.test"}]})


class AUnitsWelcome(unittest.TestCase):
    def tree(self):
        tree = campus()
        tool.site_tree.add_staff(tree, "web@example.test", "eng")
        tool.site_tree.add_staff(tree, "pat@example.test", "top")
        return tree

    def judge(self, results=(), **request):
        asked = dict({"action": "welcome", "node": "eng", "text": "These are the sites of the college.", "by": "web@example.test"}, **request)
        return tool.judge_welcome(asked, self.tree(), READERS, list(results), NOW)

    def test_someone_named_on_the_unit_writes_its_welcome(self):
        command, refusal = self.judge()
        self.assertEqual(refusal, "")
        self.assertEqual(command[1:], ["--welcome", "eng", "--text=These are the sites of the college.", "--by", "web@example.test", "--from-desk"])

    def test_not_someone_named_above_it_below_it_or_nowhere(self):
        for by, node in (("pat@example.test", "eng"), ("web@example.test", "ece"), ("web@example.test", "chem"), (LEAD, "eng")):
            command, refusal = self.judge(by=by, node=node)
            self.assertIsNone(command, (by, node))
            self.assertIn("only someone named on that unit", refusal)

    def test_a_unit_that_is_not_one(self):
        for node in ("nowhere", "top", "", None, "--node", "eng\n"):
            self.assertIsNone(self.judge(node=node)[0], repr(node))

    def test_words_that_begin_with_a_dash_are_still_words(self):
        command, _ = self.judge(text="--by evil@example.test  welcome")
        self.assertEqual(command[3], "--text=--by evil@example.test welcome")
        self.assertEqual(command.count("--by"), 1)

    def test_it_is_kept_as_one_plain_paragraph(self):
        command, _ = self.judge(text="Hello\n\n<b>there</b>\x00\x1b[31m  all")
        self.assertEqual(command[3], "--text=Hello <b>there</b> [31m all")

    def test_too_long_is_refused_and_not_cut(self):
        self.assertIn("up to 600", self.judge(text="x" * 601)[1])
        self.assertIsNotNone(self.judge(text="x" * 600)[0])

    def test_only_so_many_an_hour_for_the_whole_host(self):
        stamp = (NOW - datetime.timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%SZ")
        done = [{"action": "welcome", "outcome": "done", "by": "x@example.test", "at": stamp}] * tool.WELCOMES_PER_HOUR
        self.assertIn("the limit", self.judge(results=done)[1])

    def test_the_tree_keeps_it_with_who_and_when_and_gives_it_to_the_page(self):
        tree = self.tree()
        said = tool.site_tree.set_welcome(tree, "eng", "  Welcome\nto  Engineering. ", "Web@Example.test", "2026-12-08")
        self.assertEqual(said, "The welcome of eng was written, 23 characters.")
        self.assertEqual(tree["nodes"]["eng"]["welcome"], {"text": "Welcome to Engineering.", "by": "web@example.test", "on": "2026-12-08"})
        again, dropped = tool.site_tree.tidy(json.loads(json.dumps(tree)))
        self.assertEqual((again["nodes"]["eng"]["welcome"]["text"], dropped), ("Welcome to Engineering.", []))
        files = tool.pages(whole_list(), tree, dict(READERS, **{"web@example.test": {"login": "web", "roles": ["editor"], "name": "Wes Webb"}}),
                           None, (), (), record_of_access())
        node = [node for node in files[tool.person_file("web@example.test")]["nodes"] if node["code"] == "eng"][0]
        self.assertEqual(node["welcome"], {"text": "Welcome to Engineering.", "by": "Wes Webb", "on": "2026-12-08"})
        self.assertNotIn("web@example.test", json.dumps(files[tool.person_file("web@example.test")]["nodes"]))

    def test_no_words_takes_it_away_and_a_bad_one_in_the_file_is_said(self):
        tree = self.tree()
        tool.site_tree.set_welcome(tree, "eng", "Hello.", "web@example.test", "2026-12-08")
        self.assertEqual(tool.site_tree.set_welcome(tree, "eng", "   ", "web@example.test", "2026-12-08"), "The welcome of eng was taken away.")
        self.assertNotIn("welcome", tree["nodes"]["eng"])
        raw = json.loads(json.dumps(tree))
        raw["nodes"]["eng"]["welcome"] = {"text": "Hello.\x00", "by": "web@example.test", "on": "2026-12-08"}
        again, dropped = tool.site_tree.tidy(raw)
        self.assertNotIn("welcome", again["nodes"]["eng"])
        self.assertEqual(len(dropped), 1)

    def test_what_became_of_it_is_for_whoever_wrote_it_and_the_hosting_team(self):
        results = [{"action": "welcome", "site": "", "node": "eng", "by": "web@example.test", "outcome": "done", "detail": "", "at": "2026-12-07T11:00:00Z"}]
        files = tool.pages(whole_list(), self.tree(), READERS, None, results, (), record_of_access())
        self.assertEqual(len(files[tool.person_file("web@example.test")]["results"]), 1)
        self.assertEqual(len(files[tool.person_file("pat@example.test")]["results"]), 1)
        self.assertEqual(files[tool.person_file(LEAD)]["results"], [])


if __name__ == "__main__":
    unittest.main()
