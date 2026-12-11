"""How large a file a site's owners may upload: one number, set by the platform on every site."""

import subprocess
import unittest
from pathlib import Path

BIN = Path(__file__).resolve().parents[1] / "bin"
ENFORCE = (BIN / "site-enforce").read_text(encoding="utf-8")
NEW_SITE = (BIN / "new-site").read_text(encoding="utf-8")
PREPARE = (BIN / "host-prepare").read_text(encoding="utf-8")


class TheNumber(unittest.TestCase):
    def test_it_starts_at_twenty_five_which_takes_a_photograph_from_a_phone(self):
        self.assertIn("|| UPLOAD_LIMIT_MB=25", ENFORCE)
        self.assertIn("|| UPLOAD_LIMIT_MB=25", NEW_SITE)
        self.assertIn("upload_limit=${UPLOAD_LIMIT_MB:-25}", PREPARE)

    def test_host_prepare_remembers_it(self):
        self.assertIn("UPLOAD_LIMIT_MB='${upload_limit}'", PREPARE)

    def test_host_prepare_takes_megabytes_within_what_the_web_server_allows(self):
        check = PREPARE[PREPARE.index('if [[ ! "${upload_limit}" =~'):PREPARE.index('if [[ "${site_limit}" =~ ^[0-9]{1,4}[Gg]$ ]]')]

        def read(value):
            done = subprocess.run(["bash", "-c", 'upload_limit="$1"\n%s\nprintf "%%s" "${upload_limit}"' % check, "bash", value],
                                  capture_output=True, text=True)
            return done.returncode, done.stdout

        self.assertEqual(read("25"), (0, "25"))
        self.assertEqual(read("08"), (0, "8"))
        self.assertEqual(read("56"), (0, "56"))
        for bad in ("1", "57", "200", "25M", "lots", "", "-3"):
            self.assertEqual(read(bad)[0], 2, bad)

    def test_a_whole_request_fits_inside_the_web_servers_own_limit(self):
        rules = (BIN.parent / "nginx" / "wordpress.conf").read_text(encoding="utf-8")
        self.assertIn("client_max_body_size 64m;", rules)
        self.assertLessEqual(56 + 8, 64)

    def test_both_tools_allow_the_same_room_for_the_form_round_the_file(self):
        self.assertIn("REQUEST_LIMIT_MB=$((UPLOAD_LIMIT_MB + 8))", ENFORCE)
        self.assertIn('"$((UPLOAD_LIMIT_MB + 8))M"', NEW_SITE)


class TheDesk(unittest.TestCase):
    """A group's whole site of files is sent to the desk as one archive, so the desk alone takes more."""

    RULE = ENFORCE[ENFORCE.index("  # --- uploads: as large as the platform says"):ENFORCE.index("  # --- a site's PHP does not start programs on the host")]

    def wanted(self, domain, desk, limit="25"):
        script = ('UPLOAD_LIMIT_MB=%s\nDESK_UPLOAD_LIMIT_MB=56\nDESK_SITE="$2"\ndomain="$1"\npool_file=""\ncheck_only=1\n'
                  'report() { :; }\nproblem() { :; }\nf() {\n%s\nprintf "%%s" "${wanted}"\n}\nf' % (limit, self.RULE))
        done = subprocess.run(["bash", "-c", script, "bash", domain, desk], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout

    def test_the_desk_takes_what_the_web_server_lets_a_request_carry(self):
        self.assertEqual(self.wanted("desk.example.edu", "desk.example.edu"),
                         "php_admin_value[post_max_size]=64M php_admin_value[upload_max_filesize]=56M")
        self.assertIn("readonly DESK_UPLOAD_LIMIT_MB=56", ENFORCE)

    def test_no_other_site_does_and_a_host_with_no_desk_has_none(self):
        ordinary = "php_admin_value[post_max_size]=33M php_admin_value[upload_max_filesize]=25M"
        self.assertEqual(self.wanted("lab.example.edu", "desk.example.edu"), ordinary)
        self.assertEqual(self.wanted("desk.example.edu", ""), ordinary)
        self.assertEqual(self.wanted("", ""), ordinary)
        # A name that only begins or ends like the desk's is another site.
        self.assertEqual(self.wanted("x-desk.example.edu", "desk.example.edu"), ordinary)
        self.assertEqual(self.wanted("desk.example.edu.lab.example.edu", "desk.example.edu"), ordinary)

    def test_a_host_whose_own_number_is_already_the_most_changes_nothing_for_the_desk(self):
        self.assertEqual(self.wanted("desk.example.edu", "desk.example.edu", "56"),
                         "php_admin_value[post_max_size]=64M php_admin_value[upload_max_filesize]=56M")

    def test_the_desks_number_is_never_more_than_host_prepare_lets_anyone_set(self):
        self.assertIn("megabytes, from 2 to 56.", PREPARE)

    def test_which_site_is_the_desk_is_read_from_the_hosts_own_settings(self):
        self.assertIn("DESK_SITE=$(sed -n 's/^DESK_SITE=//p' /etc/research-web-hosting-platform.conf", ENFORCE)
        self.assertIn("DESK_SITE='${desk_site}'", PREPARE)


class OnEverySite(unittest.TestCase):
    def test_a_new_site_is_given_it_after_its_php_pool_is_made(self):
        self.assertLess(NEW_SITE.index("--php-fpm-mode ondemand"), NEW_SITE.index("modify-php-ini"))
        self.assertLess(NEW_SITE.index("modify-php-ini"), NEW_SITE.index("step='checking the result'\nwp core verify-checksums"))

    def test_it_is_pinned_so_nothing_on_the_site_can_raise_it(self):
        for script in (ENFORCE, NEW_SITE):
            call = script[script.index("virtualmin modify-php-ini"):script.index("virtualmin modify-php-ini") + 320]
            self.assertIn("--fpm-admin-value", call)
            self.assertIn("--ini-name upload_max_filesize", call)
            self.assertIn("--ini-name post_max_size", call)

    def test_the_nightly_check_reads_the_pinned_lines_and_only_those(self):
        self.assertIn(r"'^php_admin_value\[(upload_max_filesize|post_max_size)\]'", ENFORCE)

    def test_checking_changes_nothing(self):
        block = ENFORCE[ENFORCE.index("# --- uploads:"):ENFORCE.index("# --- the platform's Nginx rules are attached")]
        self.assertLess(block.index("if (( ! check_only )); then"), block.index("virtualmin modify-php-ini"))
        self.assertIn("problem ", block, "a pool that will not take it is a failure, not a quiet miss")

    def test_a_static_site_has_no_php_and_is_not_asked(self):
        self.assertLess(ENFORCE.index("not a WordPress site; nothing more to check"), ENFORCE.index("# --- uploads:"))
        self.assertLess(NEW_SITE.index("  exit 0\nfi"), NEW_SITE.index("virtualmin modify-php-ini"))


if __name__ == "__main__":
    unittest.main()
