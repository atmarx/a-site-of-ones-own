"""Filing what sites report about changes to their own safety (platform/bin/event-collect)."""

import importlib.machinery
import importlib.util
import json
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
_loader = importlib.machinery.SourceFileLoader("event_collect", str(PLATFORM / "bin" / "event-collect"))
_spec = importlib.util.spec_from_loader("event_collect", _loader)
tool = importlib.util.module_from_spec(_spec)
_loader.exec_module(tool)

RULES = (PLATFORM / "mu-plugin" / "research-web-hosting.php").read_text(encoding="utf-8")
SITES = {1005: "alpha.chem.example.test", 1006: "beta.cs.example.test"}
SAID = {"id": "0123456789abcdef", "event": "role_set", "origin": "web", "role": "administrator", "was": "editor",
        "account": "pat", "by": "mallory"}


def entry(name="rwh-signal", uid="1005", said=None, **changes):
    made = {"SYSLOG_IDENTIFIER": name, "_UID": uid, "__REALTIME_TIMESTAMP": "1796482000000000",
            "MESSAGE": json.dumps(SAID if said is None else said)}
    made.update(changes)
    return made


class WhichSite(unittest.TestCase):
    def test_the_site_comes_from_the_account_that_wrote_the_line(self):
        _, record = tool.accept(entry(uid="1006"), SITES)
        self.assertEqual(record["site"], "beta.cs.example.test")

    def test_a_site_cannot_say_it_is_another_site(self):
        _, record = tool.accept(entry(said=dict(SAID, site="beta.cs.example.test")), SITES)
        self.assertEqual(record["site"], "alpha.chem.example.test")

    def test_a_line_from_anything_that_is_not_a_sites_account_is_dropped(self):
        for uid in ("0", "48", "99999", "", None, "root"):
            name, why = tool.accept(entry(uid=uid), SITES)
            self.assertIsNone(name, uid)
        self.assertIn("not written by a site", tool.accept(entry(uid="0"), SITES)[1])

    def test_only_the_two_names_are_read(self):
        self.assertIsNone(tool.accept(entry(name="research-web-hosting"), SITES)[0],
                          "its own output must never be read back in")
        self.assertIsNone(tool.accept(entry(name="sshd"), SITES)[0])


class NamesStayHome(unittest.TestCase):
    def test_the_signal_says_what_happened_and_not_who(self):
        name, record = tool.accept(entry(), SITES)
        self.assertEqual(name, "rwh-signal")
        self.assertEqual(record, {"time": "2026-12-05T14:46:40Z", "site": "alpha.chem.example.test",
                                  "id": "0123456789abcdef", "event": "role_set", "origin": "web",
                                  "role": "administrator", "was": "editor"})

    def test_the_kept_line_has_the_accounts_and_the_same_id(self):
        name, record = tool.accept(entry(name="rwh-audit"), SITES)
        self.assertEqual(name, "rwh-audit")
        self.assertEqual((record["account"], record["by"], record["id"]), ("pat", "mallory", "0123456789abcdef"))

    def test_the_rules_on_each_site_send_names_only_on_the_kept_line(self):
        emitter = RULES[RULES.index("function research_web_hosting_signal("):RULES.index("function research_web_hosting_signal_people")]
        self.assertIn("'rwh-signal' => $line, 'rwh-audit' => $line + $kept", emitter)
        self.assertNotIn("user_login", emitter)
        self.assertNotIn("user_email", RULES[RULES.index("Signals: watch the house"):RULES.index("A site on hold.")],
                         "no email address is ever sent, on either line")

    def test_the_site_does_not_name_itself(self):
        block = RULES[RULES.index("Signals: watch the house"):RULES.index("A site on hold.")]
        for word in ("home_url", "SERVER_NAME", "HTTP_HOST", "blogname"):
            self.assertNotIn(word, block)


class WhatIsDropped(unittest.TestCase):
    def dropped(self, **changes):
        said = dict(SAID)
        said.update(changes)
        return tool.accept(entry(said=said), SITES)[0] is None

    def test_a_contact_form_that_closed_for_the_hour(self):
        said = {"id": "0123456789abcdef", "event": "form_closed", "origin": "web", "kind": "hour"}
        name, record = tool.accept(entry(said=said), SITES)
        self.assertEqual(name, "rwh-signal")
        self.assertEqual((record["site"], record["event"], record["kind"]), ("alpha.chem.example.test", "form_closed", "hour"))
        # Nothing a visitor wrote can ride along: a fact has to have a fact's shape.
        self.assertIsNone(tool.accept(entry(said=dict(said, kind="hour <script>")), SITES)[0])

    def test_the_rules_say_so_once_an_hour_and_send_nothing_a_visitor_wrote(self):
        over = RULES[RULES.index("function research_web_hosting_form_over() {"):RULES.index("// A message the form would otherwise accept")]
        self.assertIn("research_web_hosting_signal( 'form_closed', array( 'kind' => 'hour' ) );", over)
        # Exactly one request is the first past the ceiling; a marker read and then written could be read by two.
        self.assertIn("if ( RESEARCH_WEB_HOSTING_FORM_PER_SITE + 1 === $site ) {\n\t\t\tresearch_web_hosting_signal(", over)
        self.assertEqual(over.count("research_web_hosting_signal("), 1)

    def test_an_event_nobody_defined(self):
        self.assertTrue(self.dropped(event="post_published"))
        self.assertTrue(self.dropped(event="role_set; rm -rf /"))

    def test_a_missing_or_malformed_id_or_origin(self):
        self.assertTrue(self.dropped(id="short"))
        self.assertTrue(self.dropped(id="0123456789ABCDEF"))
        self.assertTrue(self.dropped(origin="moon"))

    def test_a_value_that_is_long_or_not_plain(self):
        self.assertTrue(self.dropped(role="x" * 101))
        self.assertTrue(self.dropped(role="editor\nextra line"))
        self.assertTrue(self.dropped(role={"nested": True}))
        self.assertTrue(self.dropped(plugin="<script>"))

    def test_nothing_shaped_like_a_name_or_an_address_passes_as_a_fact(self):
        for smuggled in ("admin pat@example.test", "pat@example.test", "Pat Example", "editor "):
            self.assertTrue(self.dropped(role=smuggled), smuggled)
            self.assertTrue(self.dropped(was=smuggled), smuggled)
        self.assertTrue(self.dropped(plugin="pat@example.test"))
        self.assertTrue(self.dropped(kind="Pat Example"))
        self.assertFalse(self.dropped(role="editor", was="author,contributor", plugin="contact-form-7", theme="twentytwentyfive"))

    def test_the_kept_line_may_carry_an_account_name_with_a_space_or_an_at_sign(self):
        said = dict(SAID, account="pat example", by="pat@example.test")
        self.assertEqual(tool.accept(entry(name="rwh-audit", said=said), SITES)[0], "rwh-audit")

    def test_anything_that_is_not_one_record(self):
        for message in ("not json", "[]", '"text"', "x" * (tool.LINE_LIMIT + 1)):
            self.assertIsNone(tool.accept(entry(MESSAGE=message), SITES)[0])

    def test_extra_fields_are_left_behind_not_passed_on(self):
        _, record = tool.accept(entry(said=dict(SAID, title="My secret draft", content="...")), SITES)
        self.assertNotIn("title", record)
        self.assertNotIn("content", record)

    def test_bytes_the_journal_could_not_show_as_text_are_still_read(self):
        raw = list(json.dumps(SAID).encode("utf-8"))
        self.assertEqual(tool.accept(entry(MESSAGE=raw), SITES)[0], "rwh-signal")


class WhatIsWatched(unittest.TestCase):
    def test_every_event_the_sites_send_is_one_the_host_accepts(self):
        import re
        sent = set(re.findall(r"research_web_hosting_signal\(\s*'([a-z_]+)'", RULES))
        self.assertTrue(sent)
        self.assertEqual(sent, set(tool.EVENTS))

    def test_nothing_about_what_people_write_is_watched(self):
        block = RULES[RULES.index("Signals: watch the house"):RULES.index("A site on hold.")]
        for hook in ("save_post", "publish_", "wp_insert_post", "transition_post_status", "wp_login", "comment_post"):
            self.assertNotIn("'%s" % hook, block)

    def test_the_kept_record_is_root_only_and_thrown_away_after_thirty_days(self):
        prepare = (PLATFORM / "bin" / "host-prepare").read_text(encoding="utf-8")
        self.assertIn("rotate 30", prepare)
        self.assertIn("create 0600 root root", prepare)
        self.assertIn("0o600", (PLATFORM / "bin" / "event-collect").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
