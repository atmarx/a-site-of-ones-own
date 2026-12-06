"""Recording that a nightly task ran, for a monitoring system to read (platform/bin/task-metric)."""

import os
import re
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
TOOL = str(PLATFORM / "bin" / "task-metric")
PREPARE = (PLATFORM / "bin" / "host-prepare").read_text(encoding="utf-8")


class Recording(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()

    def run_tool(self, *arguments, result=None):
        environment = dict(os.environ, TASK_METRIC_DIRECTORY=self.folder)
        environment.pop("SERVICE_RESULT", None)
        if result is not None:
            environment["SERVICE_RESULT"] = result
        return subprocess.run([TOOL, *arguments], env=environment, capture_output=True, text=True)

    def read(self, task):
        text = Path(self.folder, "rwh_%s.prom" % task).read_text(encoding="utf-8")
        return {name: int(value) for name, value in re.findall(r'^(rwh_task_last_\w+)\{task="%s"\} (\d+)$' % task, text, re.M)}

    def test_a_good_run_moves_both_times(self):
        self.assertEqual(self.run_tool("backup", result="success").returncode, 0)
        values = self.read("backup")
        self.assertAlmostEqual(values["rwh_task_last_run_timestamp_seconds"], time.time(), delta=5)
        self.assertEqual(values["rwh_task_last_run_timestamp_seconds"], values["rwh_task_last_success_timestamp_seconds"])

    def test_a_failed_run_moves_only_the_run_and_keeps_the_last_success(self):
        Path(self.folder, "rwh_update.prom").write_text(
            'rwh_task_last_run_timestamp_seconds{task="update"} 1000\n'
            'rwh_task_last_success_timestamp_seconds{task="update"} 1000\n', encoding="utf-8")
        self.run_tool("update", result="exit-code")
        values = self.read("update")
        self.assertGreater(values["rwh_task_last_run_timestamp_seconds"], 1000)
        self.assertEqual(values["rwh_task_last_success_timestamp_seconds"], 1000)

    def test_a_task_that_has_never_worked_says_zero_not_nothing(self):
        self.run_tool("check", result="timeout")
        self.assertEqual(self.read("check")["rwh_task_last_success_timestamp_seconds"], 0)

    def test_the_file_is_whole_and_readable_by_the_collector_and_no_scraps_are_left(self):
        self.run_tool("check", "success")
        self.assertEqual(os.listdir(self.folder), ["rwh_check.prom"])
        self.assertEqual(os.stat(os.path.join(self.folder, "rwh_check.prom")).st_mode & 0o777, 0o644)

    def test_it_never_reports_failure_itself(self):
        self.assertEqual(self.run_tool().returncode, 0)
        self.assertEqual(self.run_tool("../../etc/passwd", "success").returncode, 0)
        self.assertEqual(os.listdir(self.folder), [])
        gone = subprocess.run([TOOL, "check", "success"], env=dict(os.environ, TASK_METRIC_DIRECTORY="/nonexistent/x"))
        self.assertEqual(gone.returncode, 0)


class Wiring(unittest.TestCase):
    def test_each_nightly_task_reports_under_the_agreed_name(self):
        self.assertIn("site-enforce --all\nExecStopPost=-${PLATFORM_DIR}/bin/task-metric check", PREPARE)
        self.assertIn("ExecStopPost=-${PLATFORM_DIR}/bin/task-metric update", PREPARE)
        self.assertIn("task-metric backup", PREPARE)

    def test_a_broken_recorder_cannot_fail_the_task(self):
        for line in re.findall(r"ExecStopPost=.*task-metric.*", PREPARE):
            self.assertTrue(line.startswith("ExecStopPost=-"), line)

    def test_only_the_named_address_reaches_the_exporter_and_the_rule_survives_a_restart(self):
        self.assertIn('ip saddr "${metrics_from}" tcp dport 9100 accept', PREPARE)
        self.assertIn("nft --check --file", PREPARE)
        # Reloading the whole firewall would forget every address fail2ban shut out.
        # The only file host-prepare ever loads is its own outbound table, which flushes nothing but itself.
        self.assertEqual(set(re.findall(r"nft --file (\S+)", PREPARE)), {"/etc/nftables/research-web-hosting-outbound.nft"})
        self.assertNotIn("flush ruleset", PREPARE)
        self.assertNotIn("restart nftables", PREPARE)


if __name__ == "__main__":
    unittest.main()
