"""A site's PHP keeps no running note of an upload, and PHP's service follows a PHP update."""
import re
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
NEW_SITE = (PLATFORM / "bin" / "new-site").read_text(encoding="utf-8")
ENFORCE = (PLATFORM / "bin" / "site-enforce").read_text(encoding="utf-8")
PATCH = (PLATFORM / "bin" / "host-patch").read_text(encoding="utf-8")
BLOCK = ENFORCE[ENFORCE.index("# --- a site's PHP keeps no running note of an upload"):ENFORCE.index("# --- the platform's Nginx rules are attached")]


class ANewSite(unittest.TestCase):
    def test_it_is_switched_off_where_the_site_cannot_switch_it_on(self):
        # --fpm-admin-value writes php_admin_value, which no file or call of the site's can override.
        self.assertRegex(NEW_SITE, r"--fpm-admin-value \\\n  --ini-name session\.upload_progress\.enabled --ini-value Off")

    def test_after_the_programs_are_switched_off(self):
        self.assertLess(NEW_SITE.index("--ini-name disable_functions"), NEW_SITE.index("--ini-name session.upload_progress.enabled"))


class TheNightlyCheck(unittest.TestCase):
    def test_it_reads_the_pool_file_and_not_the_site(self):
        self.assertIn("grep -E '^php_admin_value\\[session\\.upload_progress\\.enabled\\]' \"${pool_file}\"", BLOCK)
        self.assertNotIn("wp ", BLOCK)

    def test_anything_but_off_is_reported_and_put_back(self):
        self.assertIn("if [[ \"${progress}\" != 'Off' ]]; then", BLOCK)
        self.assertIn("report \"the site's PHP could keep a running note of an upload", BLOCK)
        self.assertIn("--ini-name session.upload_progress.enabled --ini-value Off", BLOCK)

    def test_checking_only_changes_nothing(self):
        put_back = BLOCK.index("--ini-name session.upload_progress.enabled")
        self.assertLess(BLOCK.index("if (( ! check_only )); then"), put_back)

    def test_a_pool_that_will_not_take_it_is_a_problem(self):
        self.assertIn('problem "the PHP pool would not switch it off', BLOCK)

    def test_it_stays_beside_the_programs(self):
        self.assertLess(ENFORCE.index("# --- a site's PHP does not start programs on the host"), ENFORCE.index("# --- a site's PHP keeps no running note"))


class WhenPhpItselfIsUpdated(unittest.TestCase):
    def body(self, name):
        start = PATCH.index("\n%s() {" % name)
        return PATCH[start:PATCH.index("\n}\n", start)]

    def test_the_night_restarts_the_service_only_if_php_changed(self):
        night = self.body("nightly")
        self.assertLess(night.index("php_before=$(php_print)"), night.index("dnf -y upgrade --security"))
        self.assertLess(night.index("dnf -y upgrade --security"), night.index('restart_php_if_updated "${php_before}"'))
        self.assertIn('[[ "$(php_print)" != "$1" ]] || return 0', self.body("restart_php_if_updated"))

    def test_the_window_does_the_same(self):
        window = self.body("weekly")
        self.assertLess(window.index("php_before=$(php_print)"), window.index('dnf -y upgrade --repo'))
        self.assertLess(window.index('dnf -y upgrade --repo'), window.index('restart_php_if_updated "${php_before}"'))
        self.assertLess(window.index('restart_php_if_updated "${php_before}"'), window.index("restart_owed"))

    def test_it_restarts_only_a_service_that_is_running_and_only_that_one(self):
        restart = self.body("restart_php_if_updated")
        self.assertIn("systemctl try-restart php-fpm", restart)
        self.assertEqual(len(re.findall(r"systemctl (?:try-)?re(?:start|load)", PATCH)), 1)

    def test_a_service_that_will_not_restart_is_said(self):
        self.assertIn("would not restart", self.body("restart_php_if_updated"))

    def test_the_header_no_longer_says_nothing_restarts_at_night(self):
        self.assertNotIn("No restart happens at night.", PATCH)


if __name__ == "__main__":
    unittest.main()
