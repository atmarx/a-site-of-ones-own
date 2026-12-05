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
        found = tool.collect(self.folder, self.me)
        self.assertEqual(os.listdir(self.folder), [])
        self.assertEqual(found, [hold(), None], "the oversized file is dropped unread; the broken one is reported as unreadable")

    def test_a_link_is_never_followed(self):
        outside = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
        outside.write(json.dumps(hold(site="b.example.test")))
        outside.close()
        os.symlink(outside.name, os.path.join(self.folder, "link.json"))
        self.assertEqual(tool.collect(self.folder, self.me), [])
        self.assertEqual(os.listdir(self.folder), [])
        self.assertTrue(os.path.exists(outside.name), "the file the link pointed at is untouched")
        os.unlink(outside.name)

    def test_a_file_from_any_other_account_is_ignored(self):
        self.put("1.json", json.dumps(hold()))
        self.assertEqual(tool.collect(self.folder, self.me + 1), [])
        self.assertEqual(os.listdir(self.folder), [])

    def test_a_flood_is_cut_off_and_still_cleared(self):
        for number in range(tool.REQUESTS_PER_RUN + 15):
            self.put("%03d.json" % number, json.dumps(hold()))
        self.assertEqual(len(tool.collect(self.folder, self.me)), tool.REQUESTS_PER_RUN)
        self.assertEqual(os.listdir(self.folder), [])


class AfterARequest(unittest.TestCase):
    def test_only_who_is_held_is_brought_up_to_date(self):
        data = {"generated": "then", "sites": [{"domain": "a.example.test", "title": "A", "held": None},
                                               {"domain": "b.example.test", "title": "B", "held": {"reason": "old"}}]}
        fresh = tool.with_holds(data, {"a.example.test": {"reason": "new", "via": "desk"}})
        self.assertEqual(fresh["sites"][0]["held"], {"reason": "new", "via": "desk"})
        self.assertIsNone(fresh["sites"][1]["held"], "a site released since the list was written is shown as released")
        self.assertEqual(fresh["generated"], "then", "the list does not claim to be newer than it is")
        self.assertEqual(fresh["sites"][0]["title"], "A")


class Settings(unittest.TestCase):
    def test_the_desk_site_is_read_from_the_platforms_settings(self):
        text = "CANARY=guide.example.test\nDESK_SITE=desk.example.test\nREBOOT_WINDOW='Sun *-*-* 05:30:00'\n"
        self.assertEqual(tool.setting(text, "DESK_SITE"), "desk.example.test")
        self.assertEqual(tool.setting(text, "REBOOT_WINDOW"), "Sun *-*-* 05:30:00")
        self.assertEqual(tool.setting("CANARY=x\n", "DESK_SITE"), "")


class ThePage(unittest.TestCase):
    """The WordPress half, read as text."""

    def test_it_runs_nothing(self):
        for forbidden in ("exec(", "shell_exec", "system(", "proc_open", "popen(", "passthru", "eval("):
            self.assertNotIn(forbidden, PAGE)

    def test_the_only_thing_it_writes_is_a_request_in_the_requests_folder(self):
        self.assertEqual(PAGE.count("file_put_contents"), 1)
        self.assertIn("RESEARCH_WEB_HOSTING_DESK_DIR . '/requests/'", PAGE)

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


if __name__ == "__main__":
    unittest.main()
