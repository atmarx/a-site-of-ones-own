"""A site's dashboard has a way back to the page its people came from, and does not ask them to do the host's updating."""

import re
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
RULES = (PLATFORM / "mu-plugin" / "research-web-hosting.php").read_text(encoding="utf-8")
PREPARE = (PLATFORM / "bin" / "host-prepare").read_text(encoding="utf-8")
BLOCK = RULES[RULES.index(" * The way back."):RULES.index("function research_web_hosting_can_mail()")]
SHAPE = re.search(r"preg_match\( '#(.+?)#', \$url \)", BLOCK).group(1)


class WhereTheDeskIs(unittest.TestCase):
    def test_the_host_tells_sites_in_a_file_of_its_own(self):
        """A site cannot read the host's settings, and should not be able to."""
        self.assertIn("DESK_ADDRESS_FILE=/etc/research-web-hosting-desk.json", PREPARE)
        self.assertIn("printf '{\"url\": \"https://%s/\"}\\n' \"${desk_site}\" > \"${DESK_ADDRESS_FILE}.new\"", PREPARE)
        self.assertIn("$file = '/etc/research-web-hosting-desk.json';", BLOCK)

    def test_it_is_written_whole_and_is_roots(self):
        wrote = PREPARE.index('"${DESK_ADDRESS_FILE}.new"')
        self.assertLess(wrote, PREPARE.index('mv -f "${DESK_ADDRESS_FILE}.new" "${DESK_ADDRESS_FILE}"'))
        self.assertIn('chown root:root "${DESK_ADDRESS_FILE}.new"', PREPARE)
        self.assertIn('chmod 0644 "${DESK_ADDRESS_FILE}.new"', PREPARE)

    def test_a_host_with_no_desk_or_a_desk_that_failed_leaves_no_file(self):
        self.assertEqual(PREPARE.count('rm -f "${DESK_ADDRESS_FILE}"'), 2)

    def test_only_a_bare_https_host_is_believed(self):
        shape = re.compile(SHAPE)
        for good in ("https://desk.example.edu/", "https://sites.research.example.edu/", "https://d.example/"):
            self.assertTrue(shape.match(good), good)
        for never in ("http://desk.example.edu/", "https://desk.example.edu", "https://desk.example.edu/wp-admin/", "https://desk.example.edu/?next=x",
                      "https://user@desk.example.edu/", "https://desk.example.edu:8443/", "javascript:alert(1)//", "//desk.example.edu/",
                      "https://Desk.example.edu/", "https://desk.example.edu/\nx", "https://-desk.example.edu/", "https:///"):
            self.assertIsNone(shape.match(never), never)

    def test_the_desk_does_not_point_at_itself(self):
        self.assertIn("wp_parse_url( $url, PHP_URL_HOST ) ) !== $here", BLOCK)


class TheWayBack(unittest.TestCase):
    def test_it_is_the_first_thing_in_the_menu_and_called_what_that_page_calls_itself(self):
        self.assertIn("array( 'Your sites', 'read', $desk,", BLOCK)
        self.assertIn("$place = 1;", BLOCK, "above Dashboard, which is at 2")
        self.assertIn("'title' => esc_html( 'Your sites' ),", BLOCK)
        self.assertIn("<h2>Your sites</h2>", (PLATFORM / "desk" / "dash.js").read_text(encoding="utf-8"))

    def test_it_takes_no_place_that_is_taken(self):
        self.assertIn("while ( isset( $menu[ $place ] ) && $place > -20 ) {", BLOCK)

    def test_anyone_signed_in_has_it_and_nobody_else(self):
        self.assertIn("'read', $desk,", BLOCK)
        self.assertIn("if ( ! $desk || ! is_user_logged_in() ) {", BLOCK)

    def test_it_is_a_link_and_carries_nothing(self):
        code = BLOCK.split("function research_web_hosting_desk()")[1]
        for never in ("nonce", "wp_create", "add_query_arg", "from=", "redirect_to", "wp_login_url", "$_GET", "$_COOKIE"):
            self.assertNotIn(never, code, never)
        self.assertIn("'href'  => esc_url( $desk ),", code, "the address as the host gave it, with nothing added")

    def test_nothing_is_added_where_there_is_no_desk(self):
        self.assertEqual(BLOCK.count("if ( ! $desk"), 2)


class NothingToNotifyAnyoneAbout(unittest.TestCase):
    def test_the_dashboard_does_not_ask_a_sites_people_to_report_an_update(self):
        self.assertIn("remove_action( 'admin_notices', 'update_nag', 3 );", RULES)
        self.assertIn("remove_action( 'admin_notices', 'maintenance_nag', 10 );", RULES)


if __name__ == "__main__":
    unittest.main()
