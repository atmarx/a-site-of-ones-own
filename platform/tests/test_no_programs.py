"""A site's PHP does not start programs on the host: switched off in its pool when it is made, and put back nightly."""

import re
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
ENFORCE = (PLATFORM / "bin" / "site-enforce").read_text(encoding="utf-8")
NEW_SITE = (PLATFORM / "bin" / "new-site").read_text(encoding="utf-8")
BLOCK = ENFORCE[ENFORCE.index("# --- a site's PHP does not start programs on the host"):ENFORCE.index("# --- the platform's Nginx rules are attached")]
LIST = re.search(r"^PHP_NO_PROGRAMS='([a-z_,]+)'$", ENFORCE, re.M).group(1)


class TheList(unittest.TestCase):
    def test_every_function_that_starts_a_program_is_on_it(self):
        self.assertEqual(LIST.split(","), ["exec", "passthru", "shell_exec", "system", "proc_open", "popen", "pcntl_exec"])

    def test_sending_mail_and_fetching_an_address_are_not_on_it(self):
        """WordPress sends mail with mail(); switching that off would be a different decision."""
        for name in ("mail", "curl_exec", "fsockopen", "eval"):
            self.assertNotIn(name, LIST.split(","))

    def test_a_new_site_is_given_the_same_list(self):
        self.assertIn("--ini-name disable_functions --ini-value '%s'" % LIST, NEW_SITE)
        self.assertLess(NEW_SITE.index("--ini-name upload_max_filesize"), NEW_SITE.index("--ini-name disable_functions"))


class TheNightlyCheck(unittest.TestCase):
    def test_it_is_read_from_the_pool_file_where_the_site_cannot_change_it(self):
        self.assertIn("grep -E '^php_admin_value\\[disable_functions\\]' \"${pool_file}\"", BLOCK)
        self.assertNotIn("php_value[", BLOCK, "a value a site can override is not the one that counts")
        self.assertNotIn("php.ini", BLOCK)

    def test_anything_but_the_whole_list_is_put_right(self):
        self.assertIn('if [[ "${programs}" != "${PHP_NO_PROGRAMS}" ]]; then', BLOCK)
        self.assertIn('--ini-name disable_functions --ini-value "${PHP_NO_PROGRAMS}"', BLOCK)
        self.assertIn("--fpm-admin-value", BLOCK)

    def test_a_check_looks_and_changes_nothing(self):
        self.assertLess(BLOCK.index("if (( ! check_only )); then"), BLOCK.index("virtualmin modify-php-ini"))
        self.assertLess(BLOCK.index('report "the site\'s PHP could start programs on the host'), BLOCK.index("if (( ! check_only )); then"))

    def test_a_pool_that_will_not_take_it_is_a_failure_and_not_a_note(self):
        self.assertIn('problem "the PHP pool would not switch them off', BLOCK)

    def test_it_comes_after_the_site_is_known_to_be_wordpress(self):
        self.assertLess(ENFORCE.index("not a WordPress site; nothing more to check"), ENFORCE.index("# --- a site's PHP does not start programs on the host"))


if __name__ == "__main__":
    unittest.main()
