"""The platform's own mail: one relay, root only, and a list of where it may write."""
import importlib.machinery
import importlib.util
import smtplib
import unittest
from pathlib import Path

BIN = Path(__file__).resolve().parents[1] / "bin"
loader = importlib.machinery.SourceFileLoader("send_mail", str(BIN / "send-mail"))
spec = importlib.util.spec_from_loader("send_mail", loader)
tool = importlib.util.module_from_spec(spec)
loader.exec_module(tool)

HOST = {"MAIL_RELAY": "smtp.example.test:25", "MAIL_FROM": "web-hosting@example.test",
        "MAIL_DOMAINS": "example.test staff.example.test", "SUPPORT_EMAIL": "help@example.test"}


class FakeRelay:
    """Stands where smtplib.SMTP would: remembers what it was handed, or fails as told."""

    seen = []
    fail = None
    turn_away = {}

    def __init__(self, host, port, timeout=None):
        if FakeRelay.fail == "connect":
            raise ConnectionRefusedError("refused")
        FakeRelay.seen.append(("connect", host, port, timeout))

    def __enter__(self):
        return self

    def __exit__(self, *details):
        return False

    def ehlo(self):
        FakeRelay.seen.append(("ehlo",))

    def send_message(self, message, from_addr=None, to_addrs=None):
        if FakeRelay.fail == "refuse":
            raise smtplib.SMTPSenderRefused(550, b"no", from_addr)
        FakeRelay.seen.append(("send", from_addr, tuple(to_addrs), message))
        return dict(FakeRelay.turn_away)


class Settings(unittest.TestCase):
    def test_settings_are_read_as_host_prepare_writes_them(self):
        read = tool.read_settings("# note\nMAIL_RELAY=smtp.example.test:25\nMAIL_DOMAINS='example.test staff.example.test'\nSTAGING=\n")
        self.assertEqual(read["MAIL_DOMAINS"], "example.test staff.example.test")
        self.assertEqual(read["STAGING"], "")

    def test_no_relay_means_no_relay(self):
        self.assertIsNone(tool.relay_of({}))
        self.assertIsNone(tool.relay_of({"MAIL_RELAY": "smtp.example.test:25"}))
        self.assertIsNone(tool.relay_of({"MAIL_RELAY": "smtp.example.test", "MAIL_FROM": "a@example.test"}))
        self.assertEqual(tool.relay_of(HOST), ("smtp.example.test", 25))


class WhoItMayWriteTo(unittest.TestCase):
    def test_someone_inside(self):
        self.assertEqual(tool.refusal(HOST, ["a.person@example.test", "b@STAFF.example.test"], "Your site is on hold"), "")

    def test_someone_outside_is_refused_by_name(self):
        self.assertIn("someone@elsewhere.example", tool.refusal(HOST, ["a@example.test", "someone@elsewhere.example"], "x"))

    def test_a_lookalike_domain_is_outside(self):
        self.assertTrue(tool.refusal(HOST, ["a@example.test.evil.example"], "x"))
        self.assertTrue(tool.refusal(HOST, ["a@notexample.test"], "x"))

    def test_with_no_list_anyone_may_be_written_to(self):
        self.assertEqual(tool.refusal(dict(HOST, MAIL_DOMAINS=""), ["someone@elsewhere.example"], "x"), "")

    def test_things_that_are_not_addresses(self):
        for bad in ("", "no-at-sign", "a@b", "a b@example.test", "a@example.test\nBcc: x@example.test", "<a@example.test>"):
            self.assertTrue(tool.refusal(HOST, [bad], "x"), bad)
        self.assertTrue(tool.refusal(HOST, [], "x"))

    def test_a_subject_is_one_line(self):
        for bad in ("", "   ", "two\nlines", "tab\there", "x" * 201, "bell\x07"):
            self.assertTrue(tool.refusal(HOST, ["a@example.test"], bad), repr(bad))


class TheMessage(unittest.TestCase):
    def setUp(self):
        self.message = tool.compose(HOST, ["a@example.test", "b@example.test"], " Your site is on hold ", "It is on hold.", now=0)

    def test_it_is_from_the_one_address_and_replies_go_to_support(self):
        self.assertEqual(self.message["From"], "web-hosting@example.test")
        self.assertEqual(self.message["Reply-To"], "help@example.test")
        self.assertEqual(self.message["To"], "a@example.test, b@example.test")
        self.assertEqual(self.message["Subject"], "Your site is on hold")

    def test_it_says_a_machine_sent_it(self):
        self.assertEqual(self.message["Auto-Submitted"], "auto-generated")

    def test_it_has_a_date_and_an_identifier_of_its_own(self):
        self.assertEqual(self.message["Date"], "Thu, 01 Jan 1970 00:00:00 +0000")
        self.assertTrue(self.message["Message-ID"].endswith("@example.test>"))

    def test_no_reply_address_when_the_host_has_no_support_address(self):
        self.assertIsNone(tool.compose(dict(HOST, SUPPORT_EMAIL=""), ["a@example.test"], "x", "y")["Reply-To"])

    def test_the_body_arrives_as_written(self):
        self.assertEqual(self.message.get_content(), "It is on hold.\n")


class HandingItOver(unittest.TestCase):
    def setUp(self):
        FakeRelay.seen, FakeRelay.fail, FakeRelay.turn_away = [], None, {}
        self.message = tool.compose(HOST, ["a@example.test"], "x", "y")

    def test_a_check_greets_the_relay_and_sends_nothing(self):
        self.assertEqual(tool.hand_over(("smtp.example.test", 25), connect=FakeRelay), "")
        self.assertEqual([step[0] for step in FakeRelay.seen], ["connect", "ehlo"])

    def test_a_message_goes_from_the_one_address_to_the_people_named(self):
        self.assertEqual(tool.hand_over(("smtp.example.test", 25), self.message, "web-hosting@example.test", ["a@example.test"], connect=FakeRelay), "")
        sent = FakeRelay.seen[-1]
        self.assertEqual(sent[:3], ("send", "web-hosting@example.test", ("a@example.test",)))

    def test_it_does_not_wait_for_ever(self):
        tool.hand_over(("smtp.example.test", 25), connect=FakeRelay)
        self.assertEqual(FakeRelay.seen[0], ("connect", "smtp.example.test", 25, tool.TIMEOUT))

    def test_a_relay_that_cannot_be_reached_is_said_plainly(self):
        FakeRelay.fail = "connect"
        self.assertIn("could not be reached", tool.hand_over(("smtp.example.test", 25), self.message, "f@example.test", ["a@example.test"], connect=FakeRelay))

    def test_a_relay_that_refuses_is_said_plainly(self):
        FakeRelay.fail = "refuse"
        self.assertIn("the relay refused", tool.hand_over(("smtp.example.test", 25), self.message, "f@example.test", ["a@example.test"], connect=FakeRelay))

    def test_a_recipient_the_relay_turned_away_is_not_reported_as_sent(self):
        FakeRelay.turn_away = {"a@example.test": (550, b"no such user")}
        self.assertIn("turned away a@example.test", tool.hand_over(("smtp.example.test", 25), self.message, "f@example.test", ["a@example.test"], connect=FakeRelay))


class WhoCanUseIt(unittest.TestCase):
    SOURCE = (BIN / "send-mail").read_text(encoding="utf-8")
    PREPARE = (BIN / "host-prepare").read_text(encoding="utf-8")

    def test_only_root(self):
        self.assertIn("if os.geteuid() != 0:", self.SOURCE)

    def test_no_site_is_given_a_way_to_send(self):
        # The relay lives in the host's settings and in nothing a site loads.
        rules = (BIN.parent / "mu-plugin" / "research-web-hosting.php").read_text(encoding="utf-8")
        self.assertNotIn("MAIL_RELAY", rules)
        self.assertNotIn("send-mail", rules)

    def test_a_relay_needs_an_address_to_send_from(self):
        self.assertIn("A mail relay needs --mail-from", self.PREPARE)

    def test_what_host_prepare_accepts_as_a_relay(self):
        import re
        check = re.search(r'! "\$\{mail_relay\}" =~ (\S+) \]\]', self.PREPARE).group(1)
        self.assertRegex("smtp.example.test:25", check)
        for bad in ("smtp.example.test", "smtp.example.test:25 -oProxyCommand=x", "a b:25", "http://x:25"):
            self.assertNotRegex(bad, check)


if __name__ == "__main__":
    unittest.main()
