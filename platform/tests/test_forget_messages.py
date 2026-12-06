"""How long a site keeps what strangers wrote to it.

The number is the hosting team's promise in the privacy notice, so it is the
host's setting and no site's.  Unset, nothing is ever removed.
"""
import importlib.machinery
import importlib.util
import re
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
_loader = importlib.machinery.SourceFileLoader("fleet_update", str(PLATFORM / "bin" / "fleet-update"))
tool = importlib.util.module_from_spec(importlib.util.spec_from_loader("fleet_update", _loader))
_loader.exec_module(tool)

RULES = (PLATFORM / "mu-plugin" / "research-web-hosting.php").read_text(encoding="utf-8")
PREPARE = (PLATFORM / "bin" / "host-prepare").read_text(encoding="utf-8")
UPDATE = (PLATFORM / "bin" / "fleet-update").read_text(encoding="utf-8")
FORGET = RULES[RULES.index("function research_web_hosting_forget_messages("):RULES.index("// A message the form would otherwise accept")]


class Answer:
    def __init__(self, stdout="", returncode=0):
        self.stdout, self.returncode = stdout, returncode


class FakeSite:
    def __init__(self, answer):
        self.answer, self.asked = answer, []

    def wp(self, *arguments):
        self.asked.append(arguments)
        return self.answer


class TheHostsNumber(unittest.TestCase):
    def test_it_is_read_from_the_hosts_settings(self):
        self.assertEqual(tool.kept_days("CANARY=guide.example.test\nMESSAGES_KEPT_DAYS=365\n"), 365)
        self.assertEqual(tool.kept_days("MESSAGES_KEPT_DAYS='90'\n"), 90)

    def test_unset_means_nothing_is_ever_removed(self):
        for text in ("", "MESSAGES_KEPT_DAYS=\n", "MESSAGES_KEPT_DAYS=''\n", "MESSAGES_KEPT_DAYS=forever\n", "# MESSAGES_KEPT_DAYS=365\n"):
            self.assertIsNone(tool.kept_days(text), text)

    def test_a_number_too_small_to_be_meant_is_not_obeyed(self):
        # host-prepare refuses these; a file edited by hand still cannot mean "yesterday".
        for text in ("MESSAGES_KEPT_DAYS=1\n", "MESSAGES_KEPT_DAYS=29\n", "MESSAGES_KEPT_DAYS=-365\n", "MESSAGES_KEPT_DAYS=3.5\n"):
            self.assertIsNone(tool.kept_days(text), text)

    def test_host_prepare_takes_thirty_days_or_more_or_the_word_forever(self):
        check = re.search(r'\[\[ ! "\$\{messages_kept\}" =~ (\S+) \]\]', PREPARE).group(1)
        for good in ("30", "365", "1825"):
            self.assertRegex(good, check)
        for bad in ("7", "x", "365 days", "36500", "3 65", "365;rm"):
            self.assertNotRegex(bad, check)
        self.assertIn("(( 10#${messages_kept} < 30 ))", PREPARE)
        self.assertIn('[[ "${messages_kept}" == forever ]] && messages_kept=\'\'', PREPARE)

    def test_the_rules_refuse_a_small_number_too(self):
        self.assertIn("if ( $days < 30 || ! research_web_hosting_keeps_messages() ) {\n\t\treturn 0;", FORGET)


class AskingASite(unittest.TestCase):
    def test_the_count_comes_back(self):
        site = FakeSite(Answer("12\n"))
        self.assertEqual(tool.forget_messages(site, 365, look_only=False), 12)
        code = site.asked[0][1]
        self.assertEqual(site.asked[0][0], "eval")
        self.assertIn("research_web_hosting_forget_messages( 365, false )", code)

    def test_looking_asks_to_look(self):
        site = FakeSite(Answer("3\n"))
        self.assertEqual(tool.forget_messages(site, 90, look_only=True), 3)
        self.assertIn("research_web_hosting_forget_messages( 90, true )", site.asked[0][1])

    def test_a_site_that_cannot_answer_is_not_counted_as_nothing_to_remove(self):
        self.assertIsNone(tool.forget_messages(FakeSite(Answer("", 1)), 365, False))
        self.assertIsNone(tool.forget_messages(FakeSite(Answer("", 0)), 365, False))

    def test_a_site_whose_rules_predate_the_question_says_so(self):
        # Found by running it: two sites had not been given the new rules yet, and
        # "did not answer" sent the reader looking for a fault that was not there.
        self.assertEqual(tool.forget_messages(FakeSite(Answer("none\n")), 365, False), "old rules")
        self.assertIn("site-enforce puts that right", UPDATE)
        self.assertIsNone(tool.forget_messages(FakeSite(Answer("Fatal error: something\n")), 365, False))

    def test_warnings_before_the_answer_do_not_hide_it(self):
        self.assertEqual(tool.forget_messages(FakeSite(Answer("Deprecated: x in y\n4\n")), 365, False), 4)

    def test_nothing_but_the_number_of_days_goes_into_the_code_a_site_runs(self):
        site = FakeSite(Answer("0\n"))
        tool.forget_messages(site, "365", False)
        self.assertNotIn("365;", site.asked[0][1])
        with self.assertRaises(ValueError):
            tool.forget_messages(FakeSite(Answer("0\n")), "365); system('x'", False)


class WhatIsRemoved(unittest.TestCase):
    def test_only_kept_messages(self):
        self.assertIn("'post_type'        => 'flamingo_inbound',", FORGET)
        self.assertEqual(FORGET.count("'post_type'"), 1)

    def test_the_spam_folder_and_the_bin_go_too(self):
        self.assertIn("'post_status'      => array( 'publish', 'flamingo-spam', 'trash', 'draft', 'pending', 'private' ),", FORGET)

    def test_only_what_is_older(self):
        self.assertIn("'date_query'       => array( array( 'before' => $days . ' days ago' ) ),", FORGET)

    def test_looking_removes_nothing(self):
        self.assertLess(FORGET.index("if ( $look_only ) {\n\t\treturn count( $old );"), FORGET.index("wp_delete_post("))


class TheNightlyUpdate(unittest.TestCase):
    def test_nothing_is_removed_from_a_site_that_has_just_stopped_answering(self):
        self.assertIn("        if well_before and not well_after:", UPDATE)
        after = UPDATE[UPDATE.index("        if well_before and not well_after:"):]
        self.assertLess(after.index("elif keep_days:"), after.index("forget_messages(site, keep_days, look_only=False)"))

    def test_a_look_by_hand_only_counts(self):
        looked = UPDATE[UPDATE.index('if arguments.report_only or report["stopped"]:'):UPDATE.index("well_before, code_before = site.answers(address)")]
        self.assertIn("forget_messages(site, keep_days, look_only=True)", looked)
        self.assertNotIn("look_only=False", looked)

    def test_the_report_says_how_many(self):
        report = {"when": "2026-12-06T04:56:00-05:00", "stopped": None, "sites": [
            {"domain": "lab.unit.example.edu", "wordpress": "7.1.5", "plugins": [], "themes": [], "administrators": ["platform-support"],
             "concerns": [], "forgotten": "12 contact message(s) older than 365 days"}]}
        text = tool.render(report)
        self.assertIn("  removed   12 contact message(s) older than 365 days", text)
        self.assertIn("0 need a person.", text)

    def test_a_look_by_hand_says_what_is_old_and_does_not_say_removed(self):
        report = {"when": "2026-12-06T04:56:00-05:00", "stopped": None, "sites": [
            {"domain": "lab.unit.example.edu", "wordpress": "7.1.5", "plugins": [], "themes": [], "administrators": ["platform-support"],
             "concerns": [], "would_forget": "2 contact message(s) older than 30 days; the nightly update will remove them"}]}
        text = tool.render(report)
        self.assertIn("  old       2 contact message(s) older than 30 days", text)
        self.assertNotIn("removed  ", text)

    def test_a_site_that_could_not_say_needs_a_person(self):
        self.assertIn('after["failures"] = after["failures"] + ["old contact messages could not be removed', UPDATE)
        self.assertIn('after["failures"] = after["failures"] + ["old contact messages were not removed: the site\'s rules are older', UPDATE)


if __name__ == "__main__":
    unittest.main()
