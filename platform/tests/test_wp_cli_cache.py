"""WP-CLI keeps no downloads in a site's home.

It would keep a copy of every archive it fetched, in the home of the account
that ran it: a site's own.  Measured on a rehearsal host, that was 46 MB of a
184 MB site, in every backup.
"""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

BIN = Path(__file__).resolve().parents[1] / "bin"
PREPARE = (BIN / "host-prepare").read_text(encoding="utf-8")
ENFORCE = (BIN / "site-enforce").read_text(encoding="utf-8")
WRAPPER = PREPARE[PREPARE.index("<<'WRAPPER'\n") + len("<<'WRAPPER'\n"):PREPARE.index("\nWRAPPER\n")] + "\n"


class TheCommandEveryToolRuns(unittest.TestCase):
    def test_it_is_put_in_place_whole(self):
        # A nightly job may be starting WP-CLI while host-prepare runs.
        self.assertIn("mv -f /usr/local/bin/wp.research-web-hosting-new /usr/local/bin/wp", PREPARE)

    def test_wp_cli_itself_is_still_checked_against_its_published_sum(self):
        self.assertIn("""printf '%s  %s\\n' "${WP_CLI_SHA512}" "${work_dir}/wp-cli.phar" | sha512sum --check --quiet""", PREPARE)
        self.assertIn("""installed_sum=$(sha512sum "${WP_CLI_PHAR}" | cut -d' ' -f1)""", PREPARE)

    def test_an_older_host_keeps_the_copy_it_has_only_if_it_is_the_right_one(self):
        moved = PREPARE[PREPARE.index("elif [[ -f /usr/local/bin/wp ]]; then"):PREPARE.index('if [[ "${installed_sum}" != "${WP_CLI_SHA512}" ]]; then')]
        self.assertIn('if [[ "${installed_sum}" == "${WP_CLI_SHA512}" ]]; then', moved)
        self.assertIn('install -D -m 0755 /usr/local/bin/wp "${WP_CLI_PHAR}"', moved)

    def run_wrapper(self, arguments):
        with tempfile.TemporaryDirectory() as folder:
            fake = os.path.join(folder, "wp-cli.phar")
            with open(fake, "w", encoding="utf-8") as handle:
                handle.write('#!/bin/sh\nprintf "cache=%s\\n" "$WP_CLI_CACHE_DIR"\nfor a in "$@"; do printf "arg=%s\\n" "$a"; done\nexit 7\n')
            os.chmod(fake, 0o755)
            wrapper = os.path.join(folder, "wp")
            with open(wrapper, "w", encoding="utf-8") as handle:
                handle.write(WRAPPER.replace("/usr/local/lib/research-web-hosting/wp-cli.phar", fake))
            os.chmod(wrapper, 0o755)
            return subprocess.run([wrapper, *arguments], capture_output=True, text=True, timeout=30,
                                  env={"PATH": os.environ["PATH"], "WP_CLI_CACHE_DIR": "/somewhere/a/site/chose"})

    def test_the_cache_is_pointed_at_a_folder_that_cannot_exist(self):
        done = self.run_wrapper(["plugin", "list"])
        cache = done.stdout.splitlines()[0]
        self.assertTrue(cache.startswith("cache=/nonexistent/"), cache)
        self.assertFalse(os.path.exists("/nonexistent"))

    def test_whoever_runs_it_cannot_choose_another_cache(self):
        self.assertNotIn("/somewhere/a/site/chose", self.run_wrapper([]).stdout)

    def test_arguments_and_the_answer_pass_through_untouched(self):
        done = self.run_wrapper(["post", "create", "--post_title=Two words; and $(a) `b`", ""])
        self.assertEqual(done.stdout.splitlines()[1:], ["arg=post", "arg=create", "arg=--post_title=Two words; and $(a) `b`", "arg="])
        self.assertEqual(done.returncode, 7)


class WhatWasAlreadyThere(unittest.TestCase):
    CLEARING = ENFORCE[ENFORCE.index("# --- no downloaded archives are kept in the site's home"):]

    def test_it_is_looked_for_and_cleared_as_the_sites_own_account(self):
        self.assertEqual(self.CLEARING.count('runuser -u "${site_user}" -- sh -c'), 2)
        self.assertNotIn("rm -rf -- \"${site_home}", self.CLEARING)

    def test_looking_changes_nothing(self):
        self.assertIn("if (( ! check_only )); then\n      runuser -u \"${site_user}\" -- sh -c 'cd -- \"$1\" && rm -rf -- .wp-cli/cache'", self.CLEARING)

    def test_a_linked_folder_is_left_alone(self):
        self.assertIn("[ ! -L .wp-cli ] && [ ! -L .wp-cli/cache ]", self.CLEARING)

    def test_clearing_a_real_folder(self):
        clear = "cd -- \"$1\" && rm -rf -- .wp-cli/cache"
        self.assertIn(clear, self.CLEARING)
        with tempfile.TemporaryDirectory() as home:
            os.makedirs(os.path.join(home, ".wp-cli", "cache", "core"))
            Path(home, ".wp-cli", "cache", "core", "wordpress.zip").write_bytes(b"x" * 1000)
            Path(home, ".wp-cli", "config.yml").write_text("kept: true\n", encoding="utf-8")
            os.makedirs(os.path.join(home, "public_html"))
            subprocess.run(["sh", "-c", clear, "sh", home], check=True, timeout=30)
            self.assertFalse(os.path.exists(os.path.join(home, ".wp-cli", "cache")))
            self.assertTrue(os.path.exists(os.path.join(home, ".wp-cli", "config.yml")))
            self.assertTrue(os.path.isdir(os.path.join(home, "public_html")))


if __name__ == "__main__":
    unittest.main()
