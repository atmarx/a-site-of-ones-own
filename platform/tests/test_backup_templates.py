"""The nightly backup script in each template, and how it hands over to restic."""

import fnmatch
import re
import subprocess
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "platform" / "bin"))
import site_backups as backups  # noqa: E402

SCRIPTS = {
    "your own VM": REPO / "templates" / "proxmox" / "bootstrap" / "virtualmin-backup.sh",
    "Azure": REPO / "templates" / "azure" / "bootstrap" / "virtualmin-backup.sh",
}
BOOTSTRAP = (REPO / "templates" / "proxmox" / "bootstrap" / "virtualmin-bootstrap.sh").read_text(encoding="utf-8")
START = "# ------------------------------------------------------------------- restic --\n"
END = "# --------------------------------------------------------------- end restic --\n"


def block(text):
    return text[text.index(START):text.index(END) + len(END)]


class BothTemplates(unittest.TestCase):
    def test_each_script_is_valid_shell(self):
        for name, path in SCRIPTS.items():
            done = subprocess.run(["bash", "-n", str(path)], capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, "%s: %s" % (name, done.stderr))

    def test_the_restic_handover_is_the_same_text_in_both(self):
        # One was proven at home.  The other runs somewhere it cannot be
        # rehearsed, so it must be the same lines and not a retelling.
        blocks = {name: block(path.read_text(encoding="utf-8")) for name, path in SCRIPTS.items()}
        self.assertEqual(blocks["your own VM"], blocks["Azure"])

    def test_it_comes_after_the_failure_trap_and_before_the_older_way(self):
        for name, path in SCRIPTS.items():
            text = path.read_text(encoding="utf-8")
            self.assertLess(text.index("trap on_error ERR"), text.index(START), name)
            self.assertLess(text.index(END), text.index("virtualmin backup-domain"), name)

    def test_it_hands_over_to_the_platforms_tool_and_passes_its_verdict_on(self):
        handover = block(SCRIPTS["Azure"].read_text(encoding="utf-8"))
        self.assertIn("restic_runner='/opt/research-web-hosting/bin/backup-sites'", handover)
        self.assertIn('"${restic_runner}" || restic_status=$?', handover)
        self.assertIn('exit "${restic_status}"', handover)
        failed = handover[handover.index("if (( restic_status != 0 ))"):]
        self.assertLess(failed.index("last-backup-failed"), failed.index("last-backup-success"))

    def test_a_folder_on_the_hosts_own_disk_is_not_a_backup(self):
        handover = block(SCRIPTS["Azure"].read_text(encoding="utf-8"))
        self.assertIn('findmnt -n -o SOURCE --target "${BACKUP_RESTIC}"', handover)
        self.assertIn("--target /home", handover)

    def test_unset_it_changes_nothing(self):
        for name, path in SCRIPTS.items():
            self.assertIn('if [[ -n "${BACKUP_RESTIC:-}" ]]; then', block(path.read_text(encoding="utf-8")), name)

    def test_the_key_is_outside_what_the_older_way_sweeps_into_the_backup(self):
        for name, path in SCRIPTS.items():
            pattern = re.search(r"find /etc -maxdepth 1 -type f -name '([^']+)'", path.read_text(encoding="utf-8")).group(1)
            self.assertFalse(fnmatch.fnmatch(backups.KEY_FILE.name, pattern), name)

    def test_no_script_carries_a_placeholder_or_a_password(self):
        for name, path in SCRIPTS.items():
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("RESTIC_PASSWORD", text, name)
            self.assertEqual(re.findall(r"__[A-Z0-9_]+__", text), [], name)


class YourOwnVm(unittest.TestCase):
    TEXT = SCRIPTS["your own VM"].read_text(encoding="utf-8")

    def test_exactly_one_kind_of_destination_is_accepted(self):
        self.assertIn('for destination_setting in "${BACKUP_DIRECTORY}" "${BACKUP_SFTP}" "${BACKUP_RESTIC}"; do', self.TEXT)
        self.assertIn("if (( destinations == 0 )); then", self.TEXT)
        self.assertIn("if (( destinations > 1 )); then", self.TEXT)

    def test_the_bootstrap_records_the_setting_and_installs_restic_only_when_asked(self):
        self.assertIn("BACKUP_RESTIC=${BACKUP_RESTIC}\n", BOOTSTRAP)
        self.assertEqual(BOOTSTRAP.count("dnf install -y restic"), 1)
        asked = BOOTSTRAP[:BOOTSTRAP.index("dnf install -y restic")]
        self.assertTrue(asked.rstrip().endswith("# restic comes from EPEL, which the panel's installer has switched on."))
        self.assertIn('if [[ -n "${BACKUP_RESTIC}" ]]; then', asked[-200:])

    def test_the_bootstrap_schedules_the_backup_for_any_of_the_three(self):
        self.assertIn('if [[ -n "${BACKUP_DIRECTORY}" || -n "${BACKUP_SFTP}" || -n "${BACKUP_RESTIC}" ]]; then', BOOTSTRAP)

    def test_the_bootstrap_says_the_key_is_still_to_be_made(self):
        self.assertIn("backup-key mint", BOOTSTRAP)


if __name__ == "__main__":
    unittest.main()
