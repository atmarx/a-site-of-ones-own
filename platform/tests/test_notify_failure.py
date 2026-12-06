"""Telling the hosting team a nightly job failed: the hook's own answer is the one that counts."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

BIN = Path(__file__).resolve().parents[1] / "bin"
SOURCE = (BIN / "notify-failure").read_text(encoding="utf-8")


class TheHooksAnswer(unittest.TestCase):
    def run_with(self, hook_body):
        with tempfile.TemporaryDirectory() as folder:
            hook = os.path.join(folder, "hook")
            with open(hook, "w", encoding="utf-8") as handle:
                handle.write("#!/usr/bin/env bash\ncat > '%s/got'\nprintf '%%s' \"$1\" > '%s/subject'\n%s\n" % (folder, folder, hook_body))
            os.chmod(hook, 0o700)
            script = os.path.join(folder, "notify-failure")
            with open(script, "w", encoding="utf-8") as handle:
                handle.write(SOURCE.replace("/etc/research-web-hosting-notify", hook))
            done = subprocess.run(["bash", script, "no-such-unit-anywhere.service"], capture_output=True, text=True, timeout=90)
            subject = Path(folder, "subject").read_text(encoding="utf-8") if os.path.exists(os.path.join(folder, "subject")) else ""
            return done, subject

    def test_a_job_with_nothing_in_the_journal_is_still_reported_as_told(self):
        # Gathering the details used to decide the outcome: an empty journal made this say
        # it had failed to tell the team, straight after telling them.
        done, subject = self.run_with("exit 0")
        self.assertEqual(done.returncode, 0)
        self.assertIn("Told the hosting team:", done.stdout)
        self.assertIn("no-such-unit-anywhere.service failed", subject)

    def test_a_hook_that_fails_is_said_to_have_failed(self):
        done, _ = self.run_with("exit 7")
        self.assertEqual(done.returncode, 0)
        self.assertIn("Tried to tell the hosting team", done.stdout)

    def test_no_hook_means_nobody_was_told_and_it_says_so(self):
        with tempfile.TemporaryDirectory() as folder:
            script = os.path.join(folder, "notify-failure")
            with open(script, "w", encoding="utf-8") as handle:
                handle.write(SOURCE.replace("/etc/research-web-hosting-notify", os.path.join(folder, "absent")))
            done = subprocess.run(["bash", script, "x.service"], capture_output=True, text=True, timeout=30)
        self.assertEqual(done.returncode, 0)
        self.assertIn("Nobody was told", done.stdout)


if __name__ == "__main__":
    unittest.main()
