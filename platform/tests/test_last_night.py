"""Saying what the host's own jobs did overnight (platform/bin/last-night)."""

import importlib.machinery
import importlib.util
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
_loader = importlib.machinery.SourceFileLoader("last_night", str(PLATFORM / "bin" / "last-night"))
_spec = importlib.util.spec_from_loader("last_night", _loader)
tool = importlib.util.module_from_spec(_spec)
_loader.exec_module(tool)

ON = {"LoadState": "loaded", "UnitFileState": "enabled", "NextElapseUSecRealtime": "Sun 2026-12-06 04:41:59 EST"}
RAN = {"Result": "success", "ExecMainStatus": "0", "ExecMainExitTimestamp": "Sat 2026-12-05 04:44:10 EST"}
REPORT = "Fleet report, 2026-12-05T04:41:00-05:00\n\nlab.example.test\n  WordPress 7.1.5; 5 plugin(s); Administrators: support\n\n1 site(s); 0 updated; %d need a person.\n"
NOW = 1796490000


def describe(service, timer=ON, kept=(None, None)):
    return tool.describe("Updates to every site", "research-web-hosting-update", service, timer, NOW, kept)


class Jobs(unittest.TestCase):
    def test_a_job_that_worked_says_so_and_when_it_runs_next(self):
        line, needs = describe(RAN)
        self.assertFalse(needs)
        self.assertIn("worked, Sat 2026-12-05 04:44:10 EST; next Sun 2026-12-06 04:41:59 EST", line)

    def test_a_job_that_failed_says_where_to_look(self):
        line, needs = describe(dict(RAN, Result="exit-code", ExecMainStatus="1"))
        self.assertTrue(needs)
        self.assertIn("FAILED", line)
        self.assertIn("sudo journalctl -u research-web-hosting-update.service", line)

    def test_a_job_that_is_switched_off_is_not_a_failure(self):
        line, needs = describe({}, {"LoadState": "loaded", "UnitFileState": "disabled"})
        self.assertEqual((needs, "not switched on" in line), (False, True))
        self.assertFalse(describe({}, {"LoadState": "not-found"})[1])

    def test_a_job_that_has_not_run_since_the_host_started_is_said_plainly(self):
        line, needs = describe({"ExecMainExitTimestamp": ""})
        self.assertFalse(needs)
        self.assertIn("has not run since the host last started; next", line)

    def test_the_recorded_times_outlive_a_restart(self):
        line, needs = describe({}, kept=(NOW - 7200, NOW - 7200))
        self.assertEqual((needs, "worked, 2 hours ago" in line), (False, True))
        line, needs = describe({}, kept=(NOW - 7200, NOW - 90000))
        self.assertEqual((needs, "FAILED, 2 hours ago" in line), (True, True))
        self.assertTrue(describe({}, kept=(NOW - 7200, None))[1])

    def test_the_recorded_times_are_read_from_the_metric_file(self):
        text = ('rwh_task_last_run_timestamp_seconds{task="backup"} 1796482000\n'
                'rwh_task_last_success_timestamp_seconds{task="backup"} 0\n')
        self.assertEqual(tool.metric_times(text, "backup"), (1796482000, None))
        self.assertEqual(tool.metric_times(text, "update"), (None, None))

    def test_every_job_named_is_one_the_host_installs(self):
        prepare = (PLATFORM / "bin" / "host-prepare").read_text(encoding="utf-8")
        patch = (PLATFORM / "bin" / "host-patch").read_text(encoding="utf-8")
        backup = (PLATFORM.parent / "templates" / "proxmox" / "bootstrap" / "virtualmin-bootstrap.sh").read_text(encoding="utf-8")
        for _, unit, task in tool.JOBS:
            self.assertTrue(unit + ".timer" in prepare + patch + backup, unit)
            if task:
                self.assertIn("task-metric %s" % task, prepare)


class TheReport(unittest.TestCase):
    def test_a_fresh_report_that_asks_for_nobody_is_fine(self):
        lines, asks = tool.report_part(REPORT % 0, NOW - 3 * 3600, NOW)
        self.assertFalse(asks)
        self.assertEqual(lines[0], "The report below was written 3 hours ago.")
        self.assertIn("lab.example.test", lines)

    def test_a_report_that_needs_a_person_says_so_in_the_exit(self):
        self.assertTrue(tool.report_part(REPORT % 2, NOW - 3600, NOW)[1])
        self.assertTrue(tool.report_part(REPORT % 0 + "STOPPED EARLY: x\n", NOW - 3600, NOW)[1])

    def test_an_old_report_is_called_old(self):
        lines, asks = tool.report_part(REPORT % 0, NOW - 3 * 86400, NOW)
        self.assertTrue(asks)
        self.assertIn("THIS REPORT IS OLD: it was written 3 days ago", lines[0])

    def test_no_report_yet_is_not_an_alarm(self):
        lines, asks = tool.report_part(None, NOW, NOW)
        self.assertFalse(asks)
        self.assertIn("no nightly report yet", lines[0])

    def test_a_look_by_hand_does_not_replace_the_nightly_report(self):
        updater = (PLATFORM / "bin" / "fleet-update").read_text(encoding="utf-8")
        self.assertIn('if not arguments.report_only:\n        state.mkdir(parents=True, exist_ok=True)\n        (state / "fleet-report.json")', updater)


class StillAsItWasSet(unittest.TestCase):
    """What launch-check warns of is said every morning it is still so, to the person who reads this every day."""

    def test_an_open_dashboard_is_said_with_the_line_to_run(self):
        for settings in ("ADMIN_NETWORKS=''\n", "TLS_MODE='edge'\nADMIN_NETWORKS=\n", "TLS_MODE='edge'\n"):
            said = tool.standing(settings)
            self.assertEqual(said[0], "Still as it was set", settings)
            self.assertIn("Anyone on the internet can reach every site's sign-in page and dashboard.", said[1])
            self.assertIn("host-prepare --admin-networks 192.0.2.0/24,2001:db8::/32", said[2])

    def test_a_host_with_its_networks_named_is_told_nothing(self):
        self.assertEqual(tool.standing("ADMIN_NETWORKS='192.0.2.0/24,2001:db8::/32'\n"), [])

    def test_settings_that_cannot_be_read_are_not_this_tools_to_find(self):
        self.assertEqual(tool.standing(None), [])

    def test_it_never_makes_the_morning_check_fail(self):
        source = (PLATFORM / "bin" / "last-night").read_text(encoding="utf-8")
        ending = source[source.index("    still = standing(settings)"):]
        self.assertIn("return 1 if wrong or asks else 0", ending)
        self.assertNotIn("still else", ending)

    def test_it_says_what_launch_check_and_host_prepare_say(self):
        words = "nyone on the internet can reach every site's sign-in page and dashboard"
        for name in ("launch-check", "host-prepare", "last-night"):
            self.assertIn(words, (PLATFORM / "bin" / name).read_text(encoding="utf-8"), name)
        self.assertIn("WARNING: anyone on the internet", (PLATFORM / "bin" / "host-prepare").read_text(encoding="utf-8"))


class ADeskThatFilledItsRuns(unittest.TestCase):
    def test_an_ordinary_day_says_nothing(self):
        self.assertEqual(tool.hellos_part(0, 0), [])
        self.assertEqual(tool.hellos_part(0, 14), [], "new people are not news; a desk filling its runs is")

    def test_a_day_of_full_runs_is_said_with_the_count_and_the_command_to_read_them(self):
        lines = tool.hellos_part(3, 41)
        self.assertEqual(lines[0], "First sign-ins at the desk")
        self.assertIn("filled 3 of its runs in the last day, and reported 41 first sign-in(s)", lines[1])
        self.assertIn("site-tree --named-from-desk --since", "\n".join(lines))

    def test_it_is_read_from_roots_own_record_and_never_makes_the_morning_check_fail(self):
        source = (PLATFORM / "bin" / "last-night").read_text(encoding="utf-8")
        ending = source[source.index("    crowd = hellos_part("):]
        self.assertIn("desk_hellos.crowded(", ending)
        self.assertIn("return 1 if wrong or asks else 0", ending)
        self.assertNotIn("crowd else", ending)


if __name__ == "__main__":
    unittest.main()
