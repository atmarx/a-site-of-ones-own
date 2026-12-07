"""An address shut out of signing in is said on the signal log, without the address."""
import datetime
import importlib.machinery
import importlib.util
import unittest
from pathlib import Path

BIN = Path(__file__).resolve().parents[1] / "bin"
_loader = importlib.machinery.SourceFileLoader("shut_out_signal", str(BIN / "shut-out-signal"))
tool = importlib.util.module_from_spec(importlib.util.spec_from_loader("shut_out_signal", _loader))
_loader.exec_module(tool)
SOURCE = (BIN / "shut-out-signal").read_text(encoding="utf-8")
PREPARE = (BIN / "host-prepare").read_text(encoding="utf-8")
WHEN = datetime.datetime(2026, 12, 7, 3, 0, 0, tzinfo=datetime.timezone.utc)


class WhatIsSaid(unittest.TestCase):
    def one(self, address="198.51.100.7", failures="20"):
        return tool.records(address, failures, now=WHEN, make_id=lambda: "0123456789abcdef")

    def test_the_signal_says_that_it_happened_and_after_how_many_tries(self):
        signal, _ = self.one()
        self.assertEqual(signal, {"time": "2026-12-07T03:00:00Z", "id": "0123456789abcdef",
                                  "event": "address_shut_out", "origin": "limit", "count": 20})

    def test_the_address_is_in_the_kept_line_and_nowhere_in_the_signal(self):
        signal, kept = self.one()
        self.assertEqual(kept["address"], "198.51.100.7")
        self.assertNotIn("198.51.100.7", repr(signal))
        self.assertEqual({key: value for key, value in kept.items() if key != "address"}, signal)

    def test_the_two_lines_share_an_id(self):
        signal, kept = self.one()
        self.assertEqual(signal["id"], kept["id"])

    def test_it_names_no_site(self):
        # Failed sign-ins are counted across every site together.
        self.assertNotIn("site", self.one()[0])

    def test_an_ipv6_address_is_one_too(self):
        signal, kept = self.one("2001:db8::17")
        self.assertEqual(kept["address"], "2001:db8::17")
        self.assertNotIn("2001", repr(signal))

    def test_something_that_is_not_an_address_files_nothing(self):
        for bad in ("", "lab.example.test", "198.51.100.7; rm -r /", "198.51.100.7\n", "<ip>"):
            with self.assertRaises(ValueError, msg=bad):
                tool.records(bad.replace("\n", "\nx"), "20")

    def test_a_count_that_is_not_a_number_is_left_out(self):
        for bad in (None, "", "<failures>", "-3", "0", "999999999"):
            self.assertNotIn("count", tool.records("198.51.100.7", bad)[0])

    def test_a_made_id_is_the_shape_every_signal_has(self):
        signal, _ = tool.records("198.51.100.7", "20")
        self.assertRegex(signal["id"], r"^[0-9a-f]{16}$")


class HowItIsRun(unittest.TestCase):
    JAIL = PREPARE[PREPARE.index("readonly JAIL_FILE="):PREPARE.index('cat > "${SETTINGS_FILE}"')]

    def test_fail2ban_runs_it_beside_the_shut_out_and_not_instead(self):
        self.assertIn("""    echo "action   = nginx-block-map[blck_lst_file=\\"${BANNED_MAP}\\"]"\n    echo '           research-web-hosting-signal'""", self.JAIL)

    def test_it_is_given_the_address_and_the_number_of_tries(self):
        self.assertIn("actionban = ${PLATFORM_DIR}/bin/shut-out-signal <ip> <failures>", self.JAIL)

    def test_a_shut_out_put_back_after_a_restart_is_not_said_again(self):
        self.assertIn("norestored = 1", self.JAIL)

    def test_a_host_prepared_before_the_signal_existed_gets_it(self):
        # A reload leaves a running jail with the actions it started with.
        self.assertIn('''jail_actions=$(fail2ban-client get research-web-hosting-login actions 2>/dev/null || true)
    if ! grep -q 'research-web-hosting-signal' <<< "${jail_actions}"; then
      systemctl restart fail2ban''', self.JAIL)

    def test_it_never_stops_a_shut_out(self):
        main = SOURCE[SOURCE.index("def main("):]
        self.assertNotIn("return 1", main)
        self.assertIn("except Exception as problem:", main)

    def test_it_files_through_the_same_door_as_every_other_signal(self):
        self.assertIn('filing.file_it("rwh-signal", signal)', SOURCE)
        self.assertIn('filing.file_it("rwh-audit", kept)', SOURCE)
        self.assertIn('syslog.openlog("research-web-hosting", 0, syslog.LOG_LOCAL5)', SOURCE)

    def test_only_root(self):
        self.assertIn("if os.geteuid() != 0:", SOURCE)


if __name__ == "__main__":
    unittest.main()
