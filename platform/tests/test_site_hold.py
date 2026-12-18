"""Taking one site out of public view (platform/bin/site-hold)."""

import contextlib
import importlib.machinery
import importlib.util
import io
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

PLATFORM = Path(__file__).resolve().parents[1]
_loader = importlib.machinery.SourceFileLoader("site_hold", str(PLATFORM / "bin" / "site-hold"))
_spec = importlib.util.spec_from_loader("site_hold", _loader)
tool = importlib.util.module_from_spec(_spec)
_loader.exec_module(tool)

EMPTY = {"sites": {}}
NOW = "2026-12-05T15:00:00Z"
RULES = (PLATFORM / "mu-plugin" / "research-web-hosting.php").read_text(encoding="utf-8")


class Holding(unittest.TestCase):
    def test_a_hold_records_why_when_and_who(self):
        updated, outcome = tool.change(EMPTY, "alpha.chem.example.test", " a picture on the People page ", "pat", False, False, NOW)
        self.assertEqual(updated["sites"]["alpha.chem.example.test"],
                         {"reason": "a picture on the People page", "since": NOW, "by": "pat", "closed": False})
        self.assertIn("on hold", outcome)
        self.assertEqual(EMPTY, {"sites": {}}, "the original list is not modified")

    def test_a_hold_needs_a_reason(self):
        for empty in (None, "", "   ", "\n\t"):
            with self.assertRaises(ValueError):
                tool.change(EMPTY, "alpha.chem.example.test", empty, "pat", False, False, NOW)

    def test_closing_is_recorded_as_closed(self):
        updated, outcome = tool.change(EMPTY, "alpha.chem.example.test", "broken into", "pat", True, False, NOW)
        self.assertTrue(updated["sites"]["alpha.chem.example.test"]["closed"])
        self.assertIn("answers nobody", outcome)

    def test_a_held_site_can_be_closed_and_a_closed_one_reopened_to_its_owners(self):
        held, _ = tool.change(EMPTY, "a.example.test", "first", "pat", False, False, NOW)
        closed, _ = tool.change(held, "a.example.test", "worse than we thought", "pat", True, False, NOW)
        self.assertTrue(closed["sites"]["a.example.test"]["closed"])
        again, _ = tool.change(closed, "a.example.test", "owners are back", "pat", False, False, NOW)
        self.assertFalse(again["sites"]["a.example.test"]["closed"])

    def test_release_removes_only_that_site(self):
        held = {"sites": {"a.example.test": {"reason": "x"}, "b.example.test": {"reason": "y"}}}
        updated, outcome = tool.change(held, "a.example.test", release=True)
        self.assertEqual(list(updated["sites"]), ["b.example.test"])
        self.assertIn("released", outcome)

    def test_releasing_a_site_that_is_not_held_changes_nothing(self):
        updated, outcome = tool.change(EMPTY, "a.example.test", release=True)
        self.assertEqual(updated, EMPTY)
        self.assertIn("was not on hold", outcome)

    def test_an_address_cannot_smuggle_a_path_or_nginx_syntax(self):
        for bad in ("../etc/passwd", "a/b", "a b", "a;b", "a{", "", "-a.example.test", "a.example.test;", "A.Example.Test", "~^."):
            with self.assertRaises(ValueError, msg=bad):
                tool.change(EMPTY, bad, "reason", "pat", False, False, NOW)

    def test_how_a_request_arrived_is_kept_and_has_to_be_a_plain_word(self):
        updated, _ = tool.change(EMPTY, "a.example.test", "why", "pat", False, False, NOW, "desk")
        self.assertEqual(updated["sites"]["a.example.test"]["via"], "desk")
        plain, _ = tool.change(EMPTY, "a.example.test", "why", "pat", False, False, NOW)
        self.assertNotIn("via", plain["sites"]["a.example.test"])
        for bad in ("Desk", "the desk", "desk;", "x" * 40):
            with self.assertRaises(ValueError):
                tool.change(EMPTY, "a.example.test", "why", "pat", False, False, NOW, bad)

    def test_a_reason_is_one_printable_line_of_bounded_length(self):
        self.assertEqual(tool.clean_reason("two\nlines\x00 here\x1b[31m"), "two lines here [31m")
        self.assertEqual(len(tool.clean_reason("x" * 5000)), tool.REASON_LIMIT)


class WhatTheWebServerIsTold(unittest.TestCase):
    def test_held_is_one_and_closed_is_two(self):
        held = {"sites": {"b.example.test": {"reason": "x", "closed": True}, "a.example.test": {"reason": "y"}}}
        lines = [line for line in tool.nginx_map(held).splitlines() if not line.startswith("#")]
        self.assertEqual(lines, ["a.example.test 1;", "b.example.test 2;"])

    def test_an_empty_list_is_a_valid_empty_file(self):
        self.assertEqual([line for line in tool.nginx_map(EMPTY).splitlines() if not line.startswith("#")], [])

    def test_a_bad_name_already_in_the_list_never_reaches_nginx(self):
        text = tool.nginx_map({"sites": {"x; } server {": {"reason": "planted"}, "ok.example.test": {"reason": "y"}}})
        self.assertNotIn("server", text.replace("web server", ""))
        self.assertIn("ok.example.test 1;", text)


class WhatTheSiteIsTold(unittest.TestCase):
    def test_the_site_learns_why_and_since_when_but_not_who_asked(self):
        entry = {"reason": "a picture", "since": NOW, "by": "pat@example.test", "closed": False}
        self.assertEqual(tool.notice(entry), {"reason": "a picture", "since": NOW, "closed": False})

    def test_the_list_itself_says_who_asked(self):
        line = tool.describe("a.example.test", {"reason": "a picture", "since": NOW, "by": "pat", "closed": False})
        self.assertIn("on hold", line)
        self.assertIn("asked for by pat", line)
        self.assertTrue(tool.describe("a.example.test", {"reason": "r", "closed": True}).startswith("closed"))


class TheRulesEverySiteCarries(unittest.TestCase):
    """The WordPress half, read as text: the points an attacker would try."""

    def test_the_site_is_named_by_the_web_server_not_by_the_request(self):
        block = RULES[RULES.index("function research_web_hosting_hold_notice()"):RULES.index("function research_web_hosting_hold_lets_in")]
        self.assertIn("$_SERVER['SERVER_NAME']", block)
        self.assertNotIn("HTTP_HOST", block)
        self.assertIn("/etc/research-web-hosting-held.d/", block)

    def test_only_people_who_can_write_on_the_site_get_past(self):
        self.assertIn("return is_user_logged_in() && current_user_can( 'edit_posts' );", RULES)

    def test_a_visitor_is_told_to_come_back_and_search_engines_to_wait(self):
        page = RULES[RULES.index("function research_web_hosting_hold_page()"):RULES.index("function research_web_hosting_hold_file()")]
        self.assertIn("status_header( 503 );", page)
        self.assertIn("Retry-After", page)
        self.assertIn("noindex", page)
        self.assertNotIn("reason", page, "the reason is for the owners, not for the public page")

    def test_a_visitor_is_turned_away_before_any_file_is_considered(self):
        handler = RULES[RULES.index("function research_web_hosting_hold_file()"):RULES.index("'rest_authentication_errors'")]
        self.assertLess(handler.index("research_web_hosting_hold_page();"), handler.index("X-Accel-Redirect"))

    def test_a_file_handed_to_an_owner_is_never_a_script_a_dotfile_or_outside_the_site(self):
        chooser = RULES[RULES.index("function research_web_hosting_hold_file()"):RULES.index("add_action(\n\t'template_redirect',\n\tfunction () {\n\t\tif ( ! research_web_hosting_hold() )")]
        self.assertIn("php|phar|phtml|pl|py|cgi|sql|bak|old|orig|swp", chooser)
        self.assertIn("preg_match( '#(^|/)\\.#', $path )", chooser)
        self.assertIn("realpath( ABSPATH", chooser)
        self.assertIn("0 !== strpos( $file, $root . '/' )", chooser)
        self.assertIn("return substr( $file, strlen( $root ) );", chooser, "the resolved path is what is handed over, not the one asked for")

    def test_the_other_ways_of_reading_a_site_are_closed_too(self):
        for hook in ("'rest_authentication_errors'", "'pre_comment_on_post'", "wp_doing_ajax()"):
            self.assertIn(hook, RULES)
        self.assertIn("'openid-connect-authorize' !== $action", RULES, "campus sign-in still has to come back")


class TheOrderThingsHappenIn(unittest.TestCase):
    def test_a_release_tells_the_web_server_before_it_tells_wordpress(self):
        source = (PLATFORM / "bin" / "site-hold").read_text(encoding="utf-8")
        apply = source[source.index("def apply(held):"):source.index("def answer_from")]
        self.assertLess(apply.index("released = write_notices(held, later=waiting)"), apply.index('"reload", "nginx"'),
                        "a new hold reaches WordPress before the reload")
        self.assertLess(apply.index('"reload", "nginx"'), apply.index("for path in released:"),
                        "a released site's notice goes only after the reload")
        self.assertLess(apply.index('"reload", "nginx"'), apply.index("if waiting:\n        write_notices(held)"),
                        "a held site made campus only is let go by WordPress only after the reload")

    def test_writing_notices_removes_nothing_itself(self):
        import tempfile
        folder = Path(tempfile.mkdtemp())
        (folder / "gone.example.test.json").write_text("{}", encoding="utf-8")
        original = tool.NOTICE_DIR
        tool.NOTICE_DIR = folder
        try:
            stale = tool.write_notices({"sites": {}}, details_of=lambda domain: None)
        finally:
            tool.NOTICE_DIR = original
        self.assertEqual([path.name for path in stale], ["gone.example.test.json"])
        self.assertTrue((folder / "gone.example.test.json").exists())


def settings(text):
    """A settings file as host-prepare writes one, somewhere a test may write."""
    folder = Path(tempfile.mkdtemp())
    path = folder / "research-web-hosting-platform.conf"
    path.write_text("# Written by host-prepare.  Read by new-site.\n" + text, encoding="utf-8")
    return path


NAMED = "TLS_MODE='host'\nFRONT_DOOR=''\nADMIN_NETWORKS='192.0.2.0/24,2001:db8::/32'\n"
UNNAMED = "TLS_MODE='host'\nFRONT_DOOR=''\nADMIN_NETWORKS=''\n"
BEHIND = "TLS_MODE='edge'\nFRONT_DOOR=''\nADMIN_NETWORKS='192.0.2.0/24'\n"
BELIEVED = "TLS_MODE='edge'\nFRONT_DOOR='198.51.100.7'\nADMIN_NETWORKS='192.0.2.0/24'\n"
CAMPUS = {"sites": {"b.example.test": {"reason": "y", "campus": True}, "a.example.test": {"reason": "x", "campus": True},
                    "c.example.test": {"reason": "z"}}}


class CampusOnly(unittest.TestCase):
    def test_it_is_kept_as_a_hold_that_says_campus(self):
        updated, outcome = tool.change(EMPTY, "a.example.test", "the survey closes on Friday", "pat", False, False, NOW, "", True)
        self.assertEqual(updated["sites"]["a.example.test"],
                         {"reason": "the survey closes on Friday", "since": NOW, "by": "pat", "closed": False, "campus": True})
        self.assertIn("campus only", outcome)
        self.assertNotIn("holding page", outcome)

    def test_an_ordinary_hold_says_nothing_of_campus(self):
        updated, _ = tool.change(EMPTY, "a.example.test", "why", "pat", False, False, NOW)
        self.assertNotIn("campus", updated["sites"]["a.example.test"])

    def test_it_cannot_be_asked_for_together_with_closed(self):
        with self.assertRaises(ValueError) as refused:
            tool.change(EMPTY, "a.example.test", "why", "pat", True, False, NOW, "", True)
        self.assertIn("--closed and --campus-only", str(refused.exception))

    def test_it_needs_a_reason_like_any_hold(self):
        with self.assertRaises(ValueError):
            tool.change(EMPTY, "a.example.test", " ", "pat", False, False, NOW, "", True)

    def test_it_is_released_like_any_hold_and_a_hold_placed_over_it_is_a_hold(self):
        campus, _ = tool.change(EMPTY, "a.example.test", "why", "pat", False, False, NOW, "", True)
        released, outcome = tool.change(campus, "a.example.test", release=True)
        self.assertEqual(released, EMPTY)
        self.assertIn("released", outcome)
        held, _ = tool.change(campus, "a.example.test", "worse than we thought", "pat", False, False, NOW)
        self.assertNotIn("campus", held["sites"]["a.example.test"])

    def test_the_web_server_is_told_three(self):
        lines = [line for line in tool.nginx_map(CAMPUS).splitlines() if not line.startswith("#")]
        self.assertEqual(lines, ["a.example.test 3;", "b.example.test 3;", "c.example.test 1;"])
        self.assertIn("3 is campus only", tool.nginx_map(EMPTY))

    def test_closed_wins_and_only_a_plain_true_is_campus(self):
        self.assertEqual(tool.state({"closed": True, "campus": True}), 2)
        for almost in ("true", "yes", 1, [True], {"a": 1}):
            self.assertEqual(tool.state({"campus": almost}), 1, almost)
        self.assertEqual(tool.state({"campus": True, "closed": False}), 3)

    def test_the_site_is_told_it_is_campus_only_and_still_not_who_asked(self):
        entry = {"reason": "the survey", "since": NOW, "by": "pat@example.test", "closed": False, "campus": True}
        self.assertEqual(tool.notice(entry), {"reason": "the survey", "since": NOW, "closed": False, "campus": True})
        self.assertNotIn("campus", tool.notice({"reason": "r", "closed": True, "campus": True}), "closed is closed")

    def test_the_list_and_the_history_say_campus_only(self):
        self.assertTrue(tool.describe("a.example.test", {"reason": "r", "campus": True}).startswith("campus only a.example.test"))
        self.assertEqual(tool.what_was_done(False, True), "campus only")
        self.assertEqual(tool.what_was_done(True, False), "closed")
        self.assertEqual(tool.what_was_done(False, False), "held")


class AHostThatCannotTellWhoIsOnCampus(unittest.TestCase):
    def test_a_host_that_names_its_networks_is_not_refused(self):
        self.assertEqual(tool.campus_refusal(settings(NAMED)), "")
        self.assertEqual(tool.campus_refusal(settings(BELIEVED)), "")

    def test_a_host_that_names_no_networks_is_refused_and_told_what_to_run(self):
        for text in (UNNAMED, "TLS_MODE='host'\n", "ADMIN_NETWORKS='any'\n", ""):
            refusal = tool.campus_refusal(settings(text))
            self.assertIn("names no networks", refusal, text)
            self.assertIn("host-prepare --admin-networks", refusal)

    def test_a_host_with_no_settings_file_is_refused(self):
        self.assertIn("names no networks", tool.campus_refusal(Path(tempfile.mkdtemp()) / "none.conf"))

    def test_a_host_behind_a_front_door_it_does_not_believe_is_refused(self):
        refusal = tool.campus_refusal(settings(BEHIND))
        self.assertIn("front door", refusal)
        self.assertIn("host-prepare --front-door", refusal)

    def test_the_settings_are_read_as_host_prepare_writes_them(self):
        path = settings(NAMED)
        self.assertEqual(tool.setting("ADMIN_NETWORKS", path), "192.0.2.0/24,2001:db8::/32")
        self.assertEqual(tool.setting("TLS_MODE", path), "host")
        self.assertEqual(tool.setting("FRONT_DOOR", path), "")
        self.assertEqual(tool.setting("NETWORKS", path), "", "a name is matched whole, from the start of the line")

    def test_a_host_that_un_names_its_networks_is_told_which_sites_are_open(self):
        check = tool.campus_check(CAMPUS, settings(UNNAMED))
        self.assertTrue(check.startswith("CHECK: "))
        self.assertIn("a.example.test, b.example.test", check)
        self.assertNotIn("c.example.test", check, "a site on hold is still on hold")
        self.assertIn("turning everyone away, campus included", check)
        self.assertNotIn("answering everyone", check)
        self.assertNotIn("\n", check)

    def test_so_is_one_whose_front_door_is_no_longer_believed(self):
        check = tool.campus_check(CAMPUS, settings(BEHIND))
        self.assertTrue(check.startswith("CHECK: "))
        self.assertIn("a.example.test, b.example.test", check)
        self.assertIn("front door", check)

    def test_nothing_is_said_when_there_is_nothing_to_say(self):
        self.assertEqual(tool.campus_check(CAMPUS, settings(NAMED)), "")
        self.assertEqual(tool.campus_check(EMPTY, settings(UNNAMED)), "")
        self.assertEqual(tool.campus_check({"sites": {"c.example.test": {"reason": "z"}}}, settings(UNNAMED)), "")

    def test_whether_this_host_is_itself_on_the_networks(self):
        networks = "192.0.2.0/24, 2001:db8::/32"
        self.assertTrue(tool.on_networks("192.0.2.9", networks))
        self.assertTrue(tool.on_networks("2001:db8::1", networks))
        for outside in ("198.51.100.9", "", None, "not an address"):
            self.assertFalse(tool.on_networks(outside, networks), outside)
        self.assertFalse(tool.on_networks("192.0.2.9", ""))
        self.assertFalse(tool.on_networks("192.0.2.9", "nonsense"))


class Asked:
    """main() with everything that needs root or a real host stood in for."""

    def __init__(self, held=None, wordpress=True, address="203.0.113.9", answer="503"):
        self.held, self.wordpress, self.address, self.answer = held or EMPTY, wordpress, address, answer
        self.applied, self.recorded = [], []

    def run(self, argv, text):
        out, err = io.StringIO(), io.StringIO()
        stand_ins = {"load": lambda: self.held, "apply": self.applied.append, "record": self.recorded.append,
                     "refresh_directory": lambda: None, "answer_from": lambda domain: self.answer,
                     "host_address": lambda: self.address,
                     "site_details": lambda domain: {"user": "u", "group": "g", "web_root": "/home/u/public_html"}}
        with contextlib.ExitStack() as stack:
            for name, stand_in in stand_ins.items():
                stack.enter_context(mock.patch.object(tool, name, stand_in))
            stack.enter_context(mock.patch.object(tool.os, "geteuid", lambda: 0))
            stack.enter_context(mock.patch.object(tool.site_kind, "is_wordpress", lambda web_root: self.wordpress))
            stack.enter_context(contextlib.redirect_stdout(out))
            stack.enter_context(contextlib.redirect_stderr(err))
            status = tool.main(argv, settings=settings(text))
        return status, out.getvalue(), err.getvalue()


class TheCommand(unittest.TestCase):
    def test_campus_only_is_placed_recorded_and_checked_as_a_visitor_elsewhere(self):
        asked = Asked()
        status, out, err = asked.run(["a.example.test", "--campus-only", "--reason", "the survey"], NAMED)
        self.assertEqual((status, err), (0, ""))
        self.assertTrue(asked.applied[0]["sites"]["a.example.test"]["campus"])
        self.assertEqual(asked.recorded[0]["what"], "campus only")
        self.assertIn("a.example.test is campus only", out)
        self.assertIn("now gets 503", out)

    def test_it_is_allowed_for_a_site_built_from_files_where_a_hold_is_not(self):
        asked = Asked(wordpress=False)
        status, _, err = asked.run(["a.example.test", "--campus-only", "--reason", "the survey"], NAMED)
        self.assertEqual((status, err), (0, ""))
        self.assertEqual(len(asked.applied), 1)
        refused = Asked(wordpress=False)
        status, _, err = refused.run(["a.example.test", "--reason", "the survey"], NAMED)
        self.assertEqual(status, 1)
        self.assertIn("not a WordPress site", err)
        self.assertIn("--campus-only", err)
        self.assertEqual(refused.applied, [])

    def test_host_prepare_can_ask_which_sites_are_campus_only(self):
        asked = Asked(held=CAMPUS)
        status, out, err = asked.run(["--campus-sites"], UNNAMED)
        self.assertEqual((status, out, err), (0, "a.example.test, b.example.test\n", ""), "one line, no CHECK, a site on hold left out")
        status, out, err = Asked().run(["--campus-sites"], UNNAMED)
        self.assertEqual((status, out, err), (0, "", ""), "nothing when none is")
        closed = {"sites": {"a.example.test": {"reason": "x", "campus": True, "closed": True}}}
        self.assertEqual(Asked(held=closed).run(["--campus-sites"], NAMED)[1], "", "closed wins")
        self.assertEqual((asked.applied, asked.recorded), ([], []))

    def test_it_is_refused_with_closed_and_nothing_is_applied(self):
        asked = Asked()
        status, _, err = asked.run(["a.example.test", "--campus-only", "--closed", "--reason", "x"], NAMED)
        self.assertEqual(status, 1)
        self.assertIn("--closed and --campus-only", err)
        self.assertEqual((asked.applied, asked.recorded), ([], []))

    def test_it_is_refused_on_a_host_that_cannot_tell_who_is_on_campus(self):
        for text, word in ((UNNAMED, "names no networks"), (BEHIND, "front door")):
            asked = Asked()
            status, _, err = asked.run(["a.example.test", "--campus-only", "--reason", "x"], text)
            self.assertEqual(status, 1, word)
            self.assertIn(word, err)
            self.assertEqual((asked.applied, asked.recorded), ([], []), word)

    def test_an_ordinary_hold_is_not_refused_there(self):
        asked = Asked()
        status, _, _ = asked.run(["a.example.test", "--reason", "x"], UNNAMED)
        self.assertEqual(status, 0)
        self.assertNotIn("campus", asked.applied[0]["sites"]["a.example.test"])
        self.assertEqual(asked.recorded[0]["what"], "held")

    def test_a_host_on_its_own_networks_says_it_could_not_check(self):
        asked = Asked(address="192.0.2.9", answer="200")
        status, out, err = asked.run(["a.example.test", "--campus-only", "--reason", "x"], NAMED)
        self.assertEqual(status, 0)
        self.assertIn("Not checked", err)
        self.assertNotIn("Checked:", out)

    def test_a_site_that_still_answers_a_visitor_elsewhere_is_a_check(self):
        asked = Asked(answer="200")
        status, _, err = asked.run(["a.example.test", "--campus-only", "--reason", "x"], NAMED)
        self.assertEqual(status, 1)
        self.assertIn("CHECK: ", err)

    def test_it_is_released_like_any_hold(self):
        asked = Asked(held=CAMPUS, answer="200")
        status, out, _ = asked.run(["a.example.test", "--release"], NAMED)
        self.assertEqual(status, 0)
        self.assertEqual(sorted(asked.applied[0]["sites"]), ["b.example.test", "c.example.test"])
        self.assertEqual(asked.recorded[0]["what"], "released")
        self.assertIn("released", out)

    def test_the_list_says_campus_only_and_names_the_sites_left_open(self):
        status, out, err = Asked(held=CAMPUS).run(["--list"], UNNAMED)
        self.assertEqual(status, 0)
        self.assertIn("campus only a.example.test", out)
        self.assertIn("on hold     c.example.test", out)
        self.assertTrue(err.startswith("CHECK: "))
        self.assertIn("a.example.test, b.example.test", err)
        self.assertEqual(Asked(held=CAMPUS).run(["--list"], NAMED)[2], "")

    def test_sync_says_it_too_and_changes_nothing(self):
        asked = Asked(held=CAMPUS)
        status, out, err = asked.run(["--sync"], UNNAMED)
        self.assertEqual(status, 0)
        self.assertEqual(asked.applied, [CAMPUS], "the list is copied as it is")
        self.assertIn("3 site(s) held.", out)
        self.assertTrue(err.startswith("CHECK: "))
        self.assertEqual(Asked(held=CAMPUS).run(["--sync"], NAMED)[2], "")


class AHeldSiteMadeCampusOnly(unittest.TestCase):
    def test_only_a_site_that_was_held_or_closed_and_is_now_campus_only_waits(self):
        before = {"sites": {"a.example.test": {"reason": "x"}, "b.example.test": {"reason": "y", "closed": True},
                            "c.example.test": {"reason": "z", "campus": True}, "d.example.test": {"reason": "w"}}}
        after = {"sites": {"a.example.test": {"reason": "x", "campus": True}, "b.example.test": {"reason": "y", "campus": True},
                           "c.example.test": {"reason": "z", "campus": True}, "d.example.test": {"reason": "w"},
                           "e.example.test": {"reason": "new", "campus": True}}}
        self.assertEqual(tool.softened(before, after), {"a.example.test", "b.example.test"})
        self.assertEqual(tool.softened(after, before), set(), "a campus-only site put on hold is told at once")

    def test_its_own_rules_go_on_holding_it_until_the_caller_writes_again(self):
        folder = Path(tempfile.mkdtemp())
        (folder / "a.example.test.json").write_text('{"closed": false, "reason": "x", "since": ""}\n', encoding="utf-8")
        asked = []
        original = tool.NOTICE_DIR
        tool.NOTICE_DIR = folder
        try:
            stale = tool.write_notices({"sites": {"a.example.test": {"reason": "x", "campus": True}}},
                                       details_of=lambda domain: asked.append(domain), later={"a.example.test"})
        finally:
            tool.NOTICE_DIR = original
        self.assertEqual(stale, [], "the file it has is not one to remove")
        self.assertEqual(asked, [])
        self.assertNotIn("campus", (folder / "a.example.test.json").read_text(encoding="utf-8"))


class WhatTheOwnersSeeOfCampusOnly(unittest.TestCase):
    """The WordPress half, read as text."""

    def test_a_campus_only_site_is_not_on_hold_so_nobody_is_shown_the_holding_page(self):
        self.assertIn("function research_web_hosting_hold() {\n\treturn research_web_hosting_campus_only() ? false : research_web_hosting_hold_notice();\n}", RULES)
        after = RULES[RULES.index("function research_web_hosting_hold_lets_in"):]
        self.assertNotIn("research_web_hosting_hold_notice()", after, "everything that holds a site asks whether it is on hold")
        self.assertEqual(after.count("research_web_hosting_campus_only()"), 1, "and one thing asks whether it is campus only: the notice")

    def test_only_a_plain_true_from_the_host_makes_it_so_and_closed_is_closed(self):
        self.assertIn("return is_array( $notice ) && isset( $notice['campus'] ) && true === $notice['campus'] && empty( $notice['closed'] ) ? $notice : false;", RULES)

    def test_the_owners_are_told_on_the_dashboard_with_the_day_and_the_reason(self):
        asks = RULES.index("$campus = research_web_hosting_campus_only();")
        self.assertIn("'admin_notices'", RULES[RULES.rindex("add_action(", 0, asks):asks], "it is said on the dashboard")
        told = RULES[asks:]
        told = told[:told.index("add_action(")]
        self.assertIn("'This site can be reached only from the campus network' . ( '' !== $since ? ' since ' . $since : '' );", told)
        self.assertIn("': ' . $reason", told)
        self.assertIn("esc_html( $said . '  The hosting team can lift it.' )", told)
        self.assertNotIn("status_header", told)
        self.assertNotIn("research_web_hosting_hold_page", told)


class WhenTheHostIsPreparedAgain(unittest.TestCase):
    """host-prepare, read as text: the run that takes the networks away is the one that has to say so."""

    PREPARE = (PLATFORM / "bin" / "host-prepare").read_text(encoding="utf-8")

    def test_the_question_is_asked_after_the_settings_it_reads_are_written(self):
        asks = '"${PLATFORM_DIR}/bin/site-hold" --list >/dev/null || true'
        self.assertEqual(self.PREPARE.count(asks), 1)
        self.assertLess(self.PREPARE.index("ADMIN_NETWORKS='${admin_networks}'"), self.PREPARE.index(asks))
        self.assertLess(self.PREPARE.index('"${PLATFORM_DIR}/bin/site-hold" --sync >/dev/null'), self.PREPARE.index("cat > \"${SETTINGS_FILE}\" <<SETTINGS"),
                        "the copy made for the web server comes before the settings are written, so it cannot be the one to say")

    def test_what_it_says_is_not_thrown_away_with_the_list(self):
        source = (PLATFORM / "bin" / "site-hold").read_text(encoding="utf-8")
        self.assertIn("    if check:\n        print(check, file=sys.stderr)", source)


class TheFileItKeeps(unittest.TestCase):
    def test_the_list_rides_in_the_backup_and_the_per_site_copies_do_not_need_to(self):
        # The backup takes every regular file in /etc whose name starts research-web-hosting.
        self.assertTrue(re.match(r"^/etc/research-web-hosting[^/]*$", str(tool.HOLD_FILE)))
        self.assertTrue(str(tool.NOTICE_DIR).startswith("/etc/research-web-hosting"))


if __name__ == "__main__":
    unittest.main()
