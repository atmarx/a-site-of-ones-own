"""Publications come in as a file a person chose: the plugin's fetch on a schedule and its lookups by number are off."""

import unittest
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[2]
RULES = (REPOSITORY / "platform" / "mu-plugin" / "research-web-hosting.php").read_text(encoding="utf-8")
ENFORCE = (REPOSITORY / "platform" / "bin" / "site-enforce").read_text(encoding="utf-8")
GUIDE = (REPOSITORY / "guide" / "site-pages" / "publications.md").read_text(encoding="utf-8")
BLOCK = RULES[RULES.index("Publications come in as a file a person here chose."):RULES.index("PHP checks who it is talking to.")]
CHECKED = RULES[RULES.index("PHP checks who it is talking to."):]


def piece(start, end=None):
    cut = BLOCK[BLOCK.index(start):]
    return cut[:cut.index(end)] if end else cut


class TheSchedule(unittest.TestCase):
    """Three locks and a wall: no handler, never on the calendar, an old one taken off, and no request while it runs."""

    def test_the_job_is_the_plugins_own_and_named_in_one_place(self):
        self.assertIn("return 'tp_source_update_cron_hook';", BLOCK)
        self.assertEqual(BLOCK.count("tp_source_update_cron_hook"), 1, "every lock asks the one function for the name")

    def test_its_handler_is_removed_after_the_plugin_has_given_it_one(self):
        removed = piece("// The job has no handler.", "// It cannot be put on the calendar")
        self.assertIn("'plugins_loaded'", removed)
        self.assertIn("remove_all_actions( research_web_hosting_publications_job() );", removed)
        self.assertIn("PHP_INT_MAX", removed, "after anything else that runs then")

    def test_it_cannot_be_scheduled_or_put_back_after_a_run(self):
        self.assertIn("add_filter( 'pre_schedule_event', 'research_web_hosting_publications_not_scheduled', PHP_INT_MAX, 2 );", BLOCK)
        self.assertIn("add_filter( 'pre_reschedule_event', 'research_web_hosting_publications_not_scheduled', PHP_INT_MAX, 2 );", BLOCK)
        refusal = piece("function research_web_hosting_publications_not_scheduled", "add_filter( 'pre_schedule_event'")
        self.assertIn("research_web_hosting_publications_job() === $event->hook", refusal)
        self.assertIn("return false;", refusal)
        self.assertIn("return $answer;", refusal, "every other job is left as it was")

    def test_one_already_on_the_calendar_is_taken_off_with_its_addresses(self):
        cleared = piece("// One already on the calendar is taken off", "/**\n * Empties the list of addresses")
        self.assertIn("'init'", cleared)
        self.assertIn("wp_clear_scheduled_hook( $job );", cleared)
        self.assertIn("research_web_hosting_publications_forget_addresses();", cleared)
        self.assertLess(cleared.index("if ( ! wp_next_scheduled( $job ) )"), cleared.index("wp_clear_scheduled_hook"),
                        "a site with nothing scheduled pays one look at what is already in memory")
        self.assertIn("remove_all_actions( $job );", cleared, "and the handler is removed a second time, in case it came back")

    def test_the_addresses_are_emptied_only_from_this_sites_own_table(self):
        forget = piece("function research_web_hosting_publications_forget_addresses", "// The screen is off the menu.")
        self.assertIn("$wpdb->prefix . 'teachpress_monitored_sources'", forget)
        self.assertIn("SHOW TABLES LIKE %s", forget, "a site without the plugin has no such table and is not an error")
        self.assertIn("if ( $saved && ! $look_only )", forget)
        self.assertNotIn("$_", forget, "nothing from a request reaches the statement")

    def test_php_makes_no_request_while_the_job_is_running(self):
        wall = piece("// The wall behind the doors.", "// The import screen offers what works here.")
        self.assertIn("'pre_http_request'", wall)
        self.assertIn("doing_action( research_web_hosting_publications_job() )", wall)
        self.assertIn("return new WP_Error(", wall)
        self.assertIn("return $answer;", wall, "every other request is left alone")


class TheScreen(unittest.TestCase):
    def test_it_is_off_the_menu(self):
        self.assertIn("remove_submenu_page( 'publications.php', research_web_hosting_publications_screen() );", BLOCK)
        self.assertIn("return 'teachpress/sources.php';", BLOCK)

    def test_its_address_is_refused_because_hiding_is_not_closing(self):
        refused = piece("// Taking it off the menu hides it and does not close it", "// Its route in the REST interface")
        self.assertIn("'admin_init'", refused)
        self.assertIn("global $plugin_page;", refused, "the name WordPress has already tidied, not the one typed")
        self.assertNotIn("$_GET", refused)
        self.assertIn("strcasecmp( $plugin_page, research_web_hosting_publications_screen() )", refused)
        self.assertIn("array( 'response' => 403 )", refused)
        self.assertNotIn("current_user_can", refused, "nobody is let through, the hosting team included")

    def test_it_is_refused_before_anything_else_that_runs_then(self):
        refused = piece("// Taking it off the menu hides it and does not close it", "// Its route in the REST interface")
        self.assertTrue(refused.rstrip().endswith("},\n\t0\n);"), "priority nought: before the plugin's own work on the same hook")

    def test_its_rest_route_is_removed(self):
        route = piece("// Its route in the REST interface is removed", "// The wall behind the doors.")
        self.assertIn("'rest_endpoints'", route)
        self.assertIn("stripos( (string) $route, '/teachpress/v1/autopublish' )", route)
        self.assertIn("unset( $routes[ $route ] );", route)


class TheLookups(unittest.TestCase):
    def test_a_request_that_carries_one_is_refused_wherever_it_is_sent(self):
        refused = piece("// Taking it off the menu hides it and does not close it", "// Its route in the REST interface")
        self.assertIn("return array( 'tp_pmid', 'tp_crossref' );", BLOCK)
        self.assertIn("isset( $_POST[ $field ] ) && '' !== $_POST[ $field ]", refused,
                      "the plugin acts on anything but the empty text, so a nought, a space and a list are refused too")
        self.assertNotIn("empty(", refused, "empty() would let a nought through")
        after = refused[refused.index("foreach ( research_web_hosting_publications_lookup_fields()"):]
        self.assertNotIn("$plugin_page", after, "not tied to one screen")

    def test_a_file_or_pasted_entries_are_not_refused(self):
        """The form sends both lookup fields empty with every file; an empty one is not a lookup."""
        self.assertNotIn("'bibtex_area'", BLOCK)
        self.assertNotIn("$_FILES", BLOCK)

    def test_php_does_not_call_the_lookup_services_for_anybody(self):
        wall = piece("// The wall behind the doors.", "// The import screen offers what works here.")
        self.assertIn("return array( 'api.crossref.org', 'eutils.ncbi.nlm.nih.gov', 'api.zotero.org' );", BLOCK)
        self.assertIn("in_array( $host, research_web_hosting_publications_lookups(), true )", wall, "the whole name, never part of one")
        self.assertIn("strtolower( rtrim(", wall, "a capital or a trailing dot is the same host")
        self.assertIn("PHP_URL_HOST", wall)

    def test_the_import_screen_does_not_offer_what_would_be_refused(self):
        screen = piece("// The import screen offers what works here.")
        self.assertIn("'teachpress/import.php' !== $plugin_page", screen)
        self.assertIn("option[value=doi]", screen)
        self.assertIn("option[value=pmid]", screen)
        self.assertNotIn("#div_import", screen, "the form's own script still finds the parts it switches between")

    def test_the_guide_does_not_send_an_owner_to_a_choice_that_is_gone(self):
        self.assertNotIn("crossref", GUIDE.lower())
        self.assertNotIn("paste them into the **DOI** box", GUIDE)
        self.assertIn("choose the file or paste the entries into the box", GUIDE)


class TheFeeds(unittest.TestCase):
    def test_one_option_is_not_offered_and_the_feeds_are_untouched(self):
        self.assertIn("unset( $_GET['use_bibtool'], $_REQUEST['use_bibtool'] );", BLOCK)
        self.assertNotIn("add_feed", BLOCK)
        self.assertNotIn("tp_pub_bibtex", BLOCK)

    def test_it_is_done_as_the_file_loads_before_anything_can_read_it(self):
        line = next(text for text in BLOCK.splitlines() if "use_bibtool" in text and "unset" in text)
        self.assertFalse(line.startswith(("\t", " ")), "not inside a hook that might run too late")


class WhoPhpIsTalkingTo(unittest.TestCase):
    """A request that asks for the certificate check to be skipped is not made, unless it is to this site."""

    def test_a_request_that_keeps_the_check_is_left_alone(self):
        self.assertIn("! array_key_exists( 'sslverify', $request ) || $request['sslverify']", CHECKED)
        first = CHECKED[CHECKED.index("function ( $answer, $request, $address )"):]
        self.assertLess(first.index("return $answer;"), first.index("wp_parse_url"), "the common case leaves before any work")

    def test_this_site_is_the_only_exception_and_is_compared_whole(self):
        self.assertIn("array( home_url(), site_url() )", CHECKED)
        self.assertIn("'' !== $host && in_array( $host, $own, true )", CHECKED, "an address with no host is not this site")
        self.assertNotIn("localhost", CHECKED)
        self.assertNotIn("127.0.0.1", CHECKED)

    def test_it_is_refused_for_everyone_and_runs_last(self):
        self.assertIn("return new WP_Error( 'http_request_not_executed'", CHECKED)
        self.assertNotIn("current_user_can", CHECKED)
        self.assertNotIn("doing_action", CHECKED, "it does not depend on what asked")
        self.assertIn("PHP_INT_MAX,\n\t3\n);", CHECKED)


class WhatIsLeftAlone(unittest.TestCase):
    def test_the_lists_and_the_other_screens_are_not_touched(self):
        for name in ("add_shortcode", "remove_shortcode", "teachpress/import.php' === ", "teachpress/authors.php", "teachpress/tags.php", "use_teachpress"):
            self.assertNotIn(name, BLOCK)

    def test_nothing_here_depends_on_noticing_the_plugin(self):
        """A rule that first asks whether the plugin is there is a rule that is off when the asking goes wrong."""
        for name in ("is_plugin_active", "class_exists", "defined( 'TEACHPRESS"):
            self.assertNotIn(name, BLOCK)


class TheNightlyCheck(unittest.TestCase):
    BLOCK = ENFORCE[ENFORCE.index("# --- no addresses are saved for a schedule this host does not run"):ENFORCE.index("# --- no downloaded archives")]

    def test_the_sites_own_rules_do_the_counting_and_the_emptying(self):
        self.assertIn('forget="research_web_hosting_publications_forget_addresses"', self.BLOCK)
        self.assertIn("function_exists( '${forget}' )", self.BLOCK, "a site with older rules answers nought and is not an error")
        self.assertIn('runuser -u "${site_user}"', self.BLOCK, "as the site's own account")

    def test_a_check_counts_and_removes_nothing(self):
        turn = self.BLOCK.index("\n  else\n")
        looking = self.BLOCK[self.BLOCK.index("if (( check_only )); then"):turn]
        self.assertIn("${forget}( true )", looking)
        self.assertNotIn("${forget}()", looking)
        self.assertIn("${forget}() : 0", self.BLOCK[turn:])

    def test_it_says_so_only_when_there_were_some(self):
        self.assertIn('[[ "${saved_addresses}" =~ ^[0-9]+$ ]] && (( saved_addresses > 0 ))', self.BLOCK)
        self.assertIn("which this host does not run", self.BLOCK)


if __name__ == "__main__":
    unittest.main()
