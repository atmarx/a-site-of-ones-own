"""Only the host sets a person's address, on every site; and the record of who stands where is compared with the sites each night."""

import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
RULES = (PLATFORM / "mu-plugin" / "research-web-hosting.php").read_text(encoding="utf-8")
DESK = (PLATFORM / "mu-plugin" / "research-web-hosting-desk.php").read_text(encoding="utf-8")
ENFORCE = (PLATFORM / "bin" / "site-enforce").read_text(encoding="utf-8")
BLOCK = RULES[RULES.index(" * Only the host sets a person's address."):RULES.index(' * "WordPress x.y is available!')]
NIGHTLY = ENFORCE[ENFORCE.index("# --- the record of who stands where still matches the sites"):ENFORCE.index("printf '\\n%d site(s) looked at")]


class OnEverySite(unittest.TestCase):
    """From review: the rule had gone into the desk's file only, and a lab's own site let anyone change theirs in one request."""

    def test_the_rule_is_in_the_rules_every_site_carries(self):
        self.assertIn("'wp_pre_insert_user_data',", BLOCK)
        self.assertIn("$data['user_email'] = $held->user_email;", BLOCK)

    def test_an_existing_account_keeps_the_address_it_has(self):
        self.assertIn("$held = get_userdata( (int) $user_id );", BLOCK)
        self.assertIn("if ( $held && isset( $data['user_email'] ) ) {", BLOCK)

    def test_the_command_line_is_the_one_hand_let_through(self):
        self.assertIn("if ( ( defined( 'WP_CLI' ) && WP_CLI ) || ! $update || ! is_array( $data ) ) {", BLOCK)
        for never in ("current_user_can", "is_super_admin", "manage_options", "$_POST", "$_GET", "$_REQUEST"):
            self.assertNotIn(never, BLOCK, "nobody signed in is let through, whatever they are: %s" % never)

    def test_it_runs_after_anything_else_has_had_its_say(self):
        self.assertIn("PHP_INT_MAX - 1,\n\t3\n);", BLOCK)
        self.assertIn("PHP_INT_MAX,\n\t3\n);", DESK, "and the desk's own rule, which also holds the name, runs after it")

    def test_a_name_on_a_groups_own_site_is_left_to_its_people(self):
        self.assertNotIn("display_name", BLOCK.split("add_filter(")[1])

    def test_the_profile_form_does_not_wait_for_a_mail_that_never_comes(self):
        self.assertIn("remove_action( 'personal_options_update', 'send_confirmation_on_profile_email' );", BLOCK)
        self.assertIn("add_filter( 'send_email_change_email', '__return_false' );", BLOCK)

    def test_the_profile_page_says_so(self):
        self.assertIn("It cannot be changed on this page.", BLOCK)
        self.assertIn("esc_html(", BLOCK)


class TheNightlyComparison(unittest.TestCase):
    def test_it_is_made_when_the_whole_host_is_checked(self):
        self.assertIn('if (( all_sites )) && [[ -x "${PLATFORM_DIR}/bin/site-access" ]]; then', NIGHTLY)
        self.assertIn('"${PLATFORM_DIR}/bin/site-access" --check', NIGHTLY)

    def test_a_difference_is_a_failure_and_is_never_put_right(self):
        self.assertIn('problem "the record and the site differ: ${line}"', NIGHTLY)
        self.assertNotIn("report ", NIGHTLY.replace("# ", ""), "report is for what was put right")
        for never in ("--owner", "--invite", "--take-off", "site-sso", "wp user"):
            self.assertNotIn(never, NIGHTLY, never)

    def test_the_summary_line_is_not_itself_a_difference(self):
        self.assertIn("grep -v ' site(s) compared, '", NIGHTLY)


if __name__ == "__main__":
    unittest.main()
