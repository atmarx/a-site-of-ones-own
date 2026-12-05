"""Taking one site out of public view (platform/bin/site-hold)."""

import importlib.machinery
import importlib.util
import re
import unittest
from pathlib import Path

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
        block = RULES[RULES.index("function research_web_hosting_hold()"):RULES.index("function research_web_hosting_hold_lets_in")]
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
        self.assertLess(apply.index("released = write_notices(held)"), apply.index('"reload", "nginx"'),
                        "a new hold reaches WordPress before the reload")
        self.assertLess(apply.index('"reload", "nginx"'), apply.index("for path in released:"),
                        "a released site's notice goes only after the reload")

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


class TheFileItKeeps(unittest.TestCase):
    def test_the_list_rides_in_the_backup_and_the_per_site_copies_do_not_need_to(self):
        # The backup takes every regular file in /etc whose name starts research-web-hosting.
        self.assertTrue(re.match(r"^/etc/research-web-hosting[^/]*$", str(tool.HOLD_FILE)))
        self.assertTrue(str(tool.NOTICE_DIR).startswith("/etc/research-web-hosting"))


if __name__ == "__main__":
    unittest.main()
