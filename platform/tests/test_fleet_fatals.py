"""The nightly job reading each site's PHP log for fatal errors (platform/bin/fleet-update)."""

import datetime
import importlib.machinery
import importlib.util
import os
import tempfile
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
_loader = importlib.machinery.SourceFileLoader("fleet_update", str(PLATFORM / "bin" / "fleet-update"))
_spec = importlib.util.spec_from_loader("fleet_update", _loader)
fleet = importlib.util.module_from_spec(_spec)
_loader.exec_module(fleet)

NOW = datetime.datetime(2026, 12, 5, 10, 0, 0)
LOG = """\
[05-Dec-2026 09:27:35 UTC] PHP Fatal error:  Uncaught Error: Call to undefined function gone() in /home/unit_lab/public_html/wp-content/plugins/some-forms/main.php:12
Stack trace:
#0 {main}
  thrown in /home/unit_lab/public_html/wp-content/plugins/some-forms/main.php on line 12
[05-Dec-2026 09:28:01 UTC] PHP Fatal error:  Uncaught Error: Call to undefined function gone() in /home/unit_lab/public_html/wp-content/plugins/some-forms/main.php:12
[05-Dec-2026 09:30:00 UTC] PHP Parse error:  syntax error, unexpected token ";" in /home/unit_lab/public_html/wp-content/themes/x/functions.php on line 3
[05-Dec-2026 09:31:00 UTC] PHP Warning:  Undefined variable $x in /home/unit_lab/public_html/index.php on line 1
[03-Dec-2026 09:00:00 UTC] PHP Fatal error:  Something from two days ago
[06-Dec-2026 09:00:00 UTC] PHP Fatal error:  Something stamped in the future
not a log line at all
""".splitlines()


class FatalTests(unittest.TestCase):
    def test_counts_fatal_and_parse_errors_from_the_last_day_only(self):
        seen = fleet.recent_fatals(LOG, NOW)
        self.assertEqual(sum(seen.values()), 3)

    def test_warnings_are_not_fatals(self):
        self.assertFalse([message for message in fleet.recent_fatals(LOG, NOW) if "Undefined variable" in message])

    def test_the_commonest_is_named_without_the_home_path(self):
        seen = fleet.recent_fatals(LOG, NOW, home="/home/unit_lab/public_html")
        sentence = fleet.fatal_concern(seen)
        self.assertIn("3 time(s) in the last day", sentence)
        self.assertIn("wp-content/plugins/some-forms/main.php:12", sentence)
        self.assertNotIn("/home/unit_lab", sentence)

    def test_a_quiet_log_raises_nothing(self):
        self.assertIsNone(fleet.fatal_concern(fleet.recent_fatals(["nothing here"], NOW)))


class LogReadingTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.addCleanup(lambda: [os.unlink(os.path.join(self.folder, name)) for name in os.listdir(self.folder)])

    def test_reads_a_plain_file(self):
        path = os.path.join(self.folder, "php_log")
        Path(path).write_text("one\ntwo\n")
        self.assertEqual(fleet.read_log_tail(path), ["one", "two"])

    def test_reads_only_the_end_of_a_huge_file(self):
        path = os.path.join(self.folder, "php_log")
        Path(path).write_text("x" * 5000 + "\nlast line\n")
        self.assertEqual(fleet.read_log_tail(path, limit=20)[-1], "last line")

    def test_a_link_planted_where_the_log_should_be_is_not_followed(self):
        secret = os.path.join(self.folder, "root-only")
        Path(secret).write_text("[05-Dec-2026 09:27:35 UTC] PHP Fatal error:  a secret\n")
        path = os.path.join(self.folder, "php_log")
        os.symlink(secret, path)
        self.assertEqual(fleet.read_log_tail(path), [])

    def test_a_missing_log_is_just_empty(self):
        self.assertEqual(fleet.read_log_tail(os.path.join(self.folder, "nope")), [])

    def test_a_pipe_planted_there_does_not_hang_the_job(self):
        path = os.path.join(self.folder, "php_log")
        os.mkfifo(path)
        self.assertEqual(fleet.read_log_tail(path), [])


if __name__ == "__main__":
    unittest.main()
