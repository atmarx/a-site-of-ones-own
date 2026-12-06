"""A search that stops at its first match must not be fed through a pipe.

Every shell tool here runs with pipefail.  `producer | grep -q wanted` lets
grep finish at the first match while the producer is still writing; the
producer is cut off, the pipeline counts as failed, and the check reads the
opposite of the truth.  It only happens once the list is long, which is the
day there are a hundred sites and not eight.
"""
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
QUIET_SEARCH = re.compile(r"\|\s*grep\s+-[A-Za-z]*q")


def shell_tools():
    found = []
    for path in sorted((ROOT / "platform" / "bin").iterdir()) + sorted(ROOT.glob("templates/*/bootstrap/*.sh")):
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        if text.startswith("#!") and "bash" in text.splitlines()[0] and "pipefail" in text:
            found.append((path, text))
    return found


class TheHazardIsReal(unittest.TestCase):
    def test_a_match_near_the_top_of_a_long_list_reads_as_absent(self):
        done = subprocess.run(
            ["bash", "-c", "set -o pipefail; if seq 1 200000 | grep -Fxq 5; then echo present; else echo absent; fi"],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(done.stdout.strip(), "absent")

    def test_the_same_list_taken_whole_first_reads_true(self):
        done = subprocess.run(
            ["bash", "-c", "set -o pipefail; all=$(seq 1 200000); if grep -Fxq 5 <<< \"$all\"; then echo present; else echo absent; fi"],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(done.stdout.strip(), "present")


class NoToolSearchesThroughAPipe(unittest.TestCase):
    def test_there_are_shell_tools_to_look_at(self):
        self.assertGreater(len(shell_tools()), 10)

    def test_no_quiet_search_reads_from_a_pipe(self):
        offenders = []
        for path, text in shell_tools():
            for number, line in enumerate(text.splitlines(), 1):
                if line.lstrip().startswith("#"):
                    continue
                if QUIET_SEARCH.search(line):
                    offenders.append("%s:%d: %s" % (path.relative_to(ROOT), number, line.strip()))
        self.assertEqual(offenders, [])


class RemoveSiteAgainstALongList(unittest.TestCase):
    """remove-site's first question, asked of a host with thousands of sites."""

    def test_a_site_that_exists_is_found(self):
        source = (ROOT / "platform" / "bin" / "remove-site").read_text(encoding="utf-8")
        start = source.index("real_sites=$(virtualmin list-domains --no-alias --name-only)")
        end = source.index("details=$(virtualmin list-domains --domain")
        script = (
            "set -Eeuo pipefail\n"
            "virtualmin() { seq -f 'site%g.example.edu' 1 60000; }\n"
            "fail() { echo \"REFUSED: $*\"; exit 1; }\n"
            "domain=site3.example.edu\n"
            + source[start:end] +
            "echo found\n")
        done = subprocess.run(["bash", "-c", script], capture_output=True, text=True, timeout=60)
        self.assertEqual(done.stdout.strip(), "found", done.stdout + done.stderr)

    def test_a_site_that_does_not_exist_is_refused(self):
        source = (ROOT / "platform" / "bin" / "remove-site").read_text(encoding="utf-8")
        start = source.index("real_sites=$(virtualmin list-domains --no-alias --name-only)")
        end = source.index("details=$(virtualmin list-domains --domain")
        script = (
            "set -Eeuo pipefail\n"
            "virtualmin() { seq -f 'site%g.example.edu' 1 60000; }\n"
            "fail() { echo \"REFUSED: $*\"; exit 1; }\n"
            "domain=nothere.example.edu\n"
            + source[start:end] +
            "echo found\n")
        done = subprocess.run(["bash", "-c", script], capture_output=True, text=True, timeout=60)
        self.assertIn("REFUSED: There is no site called nothere.example.edu", done.stdout)


if __name__ == "__main__":
    unittest.main()
