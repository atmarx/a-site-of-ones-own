"""Accepting the terms at sign-in, and recording a person's campus sign-in name."""

import contextlib
import importlib.machinery
import importlib.util
import io
import json
import re
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]


def load(name, filename):
    loader = importlib.machinery.SourceFileLoader(name, str(PLATFORM / "bin" / filename))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(module)
    return module


sso = load("site_sso_for_eppn", "site-sso")
sites = load("sites_for_eppn", "sites")
roster = load("list_sites_for_terms", "list-sites")
collect = load("event_collect_for_terms", "event-collect")
RULES = (PLATFORM / "mu-plugin" / "research-web-hosting.php").read_text(encoding="utf-8")
TERMS = RULES[RULES.index(" * The terms.  One file on the host"):]


class FakeSite:
    def __init__(self, accounts=None, names=None):
        self.domain = "alpha.chem.example.test"
        self.accounts = dict(accounts or {})   # email -> (id, login)
        self.names = dict(names or {})         # sign-in name -> id
        self.commands = []

    def connected(self):
        return True

    def account(self, email):
        return self.accounts.get(email, ("", ""))[0]

    def login_of(self, identifier):
        return next((login for number, login in self.accounts.values() if number == identifier), "")

    def holders_of(self, eppn):
        return [self.names[eppn]] if eppn in self.names else []

    def wp(self, *arguments, environment=None, check=True):
        self.commands.append(arguments)
        if arguments[:2] == ("user", "create"):
            self.accounts[arguments[3]] = ("7", arguments[2])
        if arguments[:3] == ("user", "meta", "update"):
            self.names[arguments[5]] = arguments[3]
        return ""


def quiet(function, *arguments):
    with contextlib.redirect_stdout(io.StringIO()) as out:
        function(*arguments)
    return out.getvalue()


class ASignInNameBesideTheAccount(unittest.TestCase):
    def test_a_new_person_gets_both(self):
        site = FakeSite()
        said = quiet(sso.grant, site, "a.person@example.edu", "editor", "A Person", "AP123@Example.edu")
        self.assertIn(("user", "meta", "update", "7", sso.EPPN_KEY, "ap123@example.edu"), site.commands)
        self.assertIn("ap123@example.edu", said)

    def test_without_one_nothing_is_recorded(self):
        site = FakeSite()
        quiet(sso.grant, site, "a.person@example.edu", "editor", "")
        self.assertFalse([command for command in site.commands if command[:2] == ("user", "meta")])

    def test_a_name_another_account_holds_is_refused_before_anything_is_made(self):
        site = FakeSite(accounts={"b@example.edu": ("3", "b")}, names={"ap123@example.edu": "3"})
        with self.assertRaises(sso.Problem) as refused:
            quiet(sso.grant, site, "a.person@example.edu", "editor", "", "ap123@example.edu")
        self.assertIn("One sign-in name, one account", str(refused.exception))
        self.assertFalse([command for command in site.commands if command[:2] == ("user", "create")])

    def test_an_existing_account_can_be_given_its_name_later(self):
        site = FakeSite(accounts={"a.person@example.edu": ("5", "a.person")})
        quiet(sso.grant, site, "a.person@example.edu", "editor", "", "ap123@example.edu")
        self.assertIn(("user", "meta", "update", "5", sso.EPPN_KEY, "ap123@example.edu"), site.commands)

    def test_recording_the_same_name_on_the_same_account_again_is_fine(self):
        site = FakeSite(accounts={"a.person@example.edu": ("5", "a.person")}, names={"ap123@example.edu": "5"})
        quiet(sso.grant, site, "a.person@example.edu", "editor", "", "ap123@example.edu")

    def test_something_that_is_not_a_sign_in_name_is_refused(self):
        for wrong in ("not a name", "name@", "@campus.edu", "two words@campus.edu", "x" * 70 + "@campus.edu"):
            with self.assertRaises(sso.Problem, msg=wrong):
                quiet(sso.grant, FakeSite(), "a.person@example.edu", "editor", "", wrong)

    def test_the_one_command_passes_it_on(self):
        plan = sites.plan_person("alpha.chem.example.test", "add", "a@example.edu", "editor", "A", "ap123@example.edu")
        self.assertEqual(plan[0][-2:], ["--eppn", "ap123@example.edu"])
        self.assertNotIn("--eppn", sites.plan_person("alpha.chem.example.test", "add", "a@example.edu")[0])


class TheRoster(unittest.TestCase):
    def test_a_recorded_acceptance_reads_as_a_day_and_a_version(self):
        self.assertEqual(roster.accepted({"version": "2026-12", "at": 1796428800}), "2026-12-05 (version 2026-12)")

    def test_anything_else_reads_as_nothing(self):
        for junk in (None, "", "yes", [], {"version": "x"}, {"at": "soon"}):
            self.assertEqual(roster.accepted(junk), "")

    def test_one_site_in_full_shows_both_and_only_when_there_is_something_to_show(self):
        source = (PLATFORM / "bin" / "list-sites").read_text(encoding="utf-8")
        self.assertIn("signs in as %s", source)
        self.assertIn("accepted the terms %s", source)
        self.assertIn('person["eppn"].lower() != person["email"].lower()', source)


class TheSignal(unittest.TestCase):
    def entry(self, **said):
        line = {"id": "0123456789abcdef", "event": "terms_accepted", "origin": "web"}
        line.update(said)
        return {"SYSLOG_IDENTIFIER": "rwh-signal", "_UID": "1001", "MESSAGE": json.dumps(line),
                "__REALTIME_TIMESTAMP": "1796428800000000"}

    def test_an_acceptance_is_filed_with_its_version_and_no_name(self):
        name, record = collect.accept(self.entry(version="2026-12", account="a.person", by="a.person"), {1001: "alpha.example.test"})
        self.assertEqual(name, "rwh-signal")
        self.assertEqual(record["version"], "2026-12")
        self.assertNotIn("account", record)

    def test_a_version_that_is_a_sentence_is_dropped(self):
        name, why = collect.accept(self.entry(version="call me at home"), {1001: "alpha.example.test"})
        self.assertIsNone(name)


class TheRuleOnEverySite(unittest.TestCase):
    def test_no_file_means_nobody_is_asked(self):
        self.assertIn("$terms = false;", TERMS)
        self.assertIn("'/etc/research-web-hosting-terms.json'", TERMS)

    def test_both_documents_or_nothing_and_only_over_https(self):
        self.assertIn("isset( $links['terms'], $links['privacy'] )", TERMS)
        self.assertIn("0 === strpos( $url, 'https://' )", TERMS)

    def test_the_bar_links_the_same_two_documents_and_only_when_the_terms_are_on(self):
        bar = RULES[RULES.index("function research_web_hosting_bar()"):RULES.index(" * The terms.  One file on the host")]
        self.assertIn("$asked  = research_web_hosting_terms();", bar)
        self.assertIn("if ( $asked ) {", bar)
        self.assertIn("esc_url( $asked['links']['terms'] )", bar)
        self.assertIn("esc_url( $asked['links']['privacy'] )", bar)
        self.assertIn("0 === strpos( $bar['accessibility'], 'https://' )", bar)

    def test_due_the_first_time_on_a_new_version_and_after_a_year(self):
        due = TERMS[TERMS.index("function research_web_hosting_terms_due"):TERMS.index("function research_web_hosting_terms_page")]
        self.assertIn("empty( $said['version'] ) || empty( $said['at'] )", due)
        self.assertIn("$said['version'] !== $terms['version']", due)
        self.assertIn("$terms['renew_days'] * DAY_IN_SECONDS", due)

    def test_the_hosting_teams_own_account_is_never_asked(self):
        self.assertIn("'platform-support' === $user->user_login", TERMS)

    def test_the_dashboard_is_shut_before_anything_else_runs(self):
        gate = TERMS[TERMS.index("'admin_init'"):TERMS.index("'admin_post_research_web_hosting_accept_terms'")]
        self.assertTrue(re.search(r"\},\s*1\s*\);", gate), "the gate should run at priority 1")
        self.assertIn("research_web_hosting_terms_page();", gate)
        self.assertIn("'response' => 403", gate)

    def test_accepting_needs_the_button_and_is_recorded_once(self):
        accept = TERMS[TERMS.index("'admin_post_research_web_hosting_accept_terms'"):TERMS.index("'rest_authentication_errors'")]
        self.assertIn("'POST' !==", accept)
        self.assertIn("check_admin_referer( 'research_web_hosting_accept_terms' )", accept)
        self.assertLess(accept.index("check_admin_referer"), accept.index("update_user_meta"))
        self.assertIn("research_web_hosting_terms_due( $user_id )", accept)
        self.assertIn("research_web_hosting_signal( 'terms_accepted'", accept)

    def test_the_editor_cannot_go_round_it(self):
        rest = TERMS[TERMS.index("'rest_authentication_errors'"):]
        self.assertIn("'status' => 403", rest)
        self.assertTrue(re.search(r"\},\s*101\s*\);", rest), "after WordPress has checked who is asking")

    def test_nothing_a_person_typed_is_kept(self):
        kept = TERMS[TERMS.index("update_user_meta("):TERMS.index("research_web_hosting_signal( 'terms_accepted'")]
        self.assertIn("'version' => $terms['version']", kept)
        self.assertIn("'at'      => time()", kept)
        self.assertNotIn("$_POST", kept)

    def test_the_example_file_is_one_the_rule_would_accept(self):
        example = json.loads((PLATFORM / "terms.example.json").read_text(encoding="utf-8"))
        self.assertTrue(re.match(r"^[A-Za-z0-9._-]{1,40}$", example["version"]))
        for key in ("terms", "privacy", "training"):
            self.assertTrue(example[key].startswith("https://"))


class WhatAnOwnerSees(unittest.TestCase):
    """Found by signing in as a site's owner in a real browser and looking."""

    TIDY = RULES[RULES.index(" * Three things a site's owner sees that are not true here"):]

    def test_the_comments_screen_and_counter_are_gone_where_comments_are_off(self):
        self.assertIn("remove_menu_page( 'edit-comments.php' )", self.TIDY)
        self.assertIn("remove_node( 'comments' )", self.TIDY)
        self.assertIn("add_filter( 'comments_open', '__return_false' )", RULES)

    def test_the_box_that_sends_a_persons_address_to_wordpress_org_is_gone(self):
        self.assertIn("remove_meta_box( 'dashboard_primary', 'dashboard', 'side' )", self.TIDY)

    def test_a_host_that_cannot_send_mail_does_not_offer_a_reset_by_mail(self):
        self.assertIn("ini_get( 'sendmail_path' )", self.TIDY)
        self.assertIn("'login_form_lostpassword', 'login_form_retrievepassword'", self.TIDY)
        self.assertIn("Ask the hosting team for a new link.", self.TIDY)

    def test_the_hosting_teams_own_link_is_left_alone(self):
        # The link site-sso makes goes through the "rp" and "resetpass" steps, and through
        # get_password_reset_key, which the allow_password_reset filter would break.
        self.assertNotIn("login_form_rp", self.TIDY)
        self.assertNotIn("login_form_resetpass", self.TIDY)
        self.assertNotIn("allow_password_reset", self.TIDY)

    def test_none_of_the_no_mail_handling_applies_on_campus_sign_in(self):
        self.assertIn("if ( ! ( defined( 'RESEARCH_WEB_HOSTING_SSO' ) && RESEARCH_WEB_HOSTING_SSO ) ) {", self.TIDY)

    def test_the_words_shown_are_the_platforms_own(self):
        message = self.TIDY[self.TIDY.index("'login_message'"):]
        self.assertIn("isset( $_GET['no-mail'] )", message)
        self.assertNotIn("$_GET['no-mail'] .", message)
        self.assertIn("esc_html( 'This service does not send email", message)


class MessagesKeptOnTheSite(unittest.TestCase):
    """A contact form on a host that cannot send mail.  Proven in a browser; these hold the shape."""

    KEPT = RULES[RULES.index(" * A contact form whose messages are kept on the site."):]

    def test_mail_is_skipped_only_where_the_message_will_be_kept(self):
        # Thanking a visitor for a message that went nowhere is worse than an error.
        self.assertIn("return $skip || ( research_web_hosting_keeps_messages() && ! research_web_hosting_can_mail() );", self.KEPT)
        self.assertIn("return class_exists( 'Flamingo_Inbound_Message' );", self.KEPT)

    def test_messages_are_counted_where_every_way_of_sending_arrives(self):
        # The form answers its usual address, a request whose route is in the
        # body, and a plain post to any page that names it.  Its own hook sees all three.
        self.assertIn("'wpcf7_before_send_mail',\n\tfunction ( $form, &$abort, $submission ) {", self.KEPT)
        self.assertIn("if ( ! $abort && research_web_hosting_form_over() ) {\n\t\t\t$abort = true;", self.KEPT)
        self.assertNotIn("rest_pre_dispatch", self.KEPT)

    def test_past_the_limits_spam_is_not_kept_either(self):
        self.assertIn("'wpcf7_flamingo_submit_if'", self.KEPT)
        self.assertIn("return research_web_hosting_form_over() ? array() : $kept_when;", self.KEPT)

    def test_one_request_counts_once_however_often_it_is_asked(self):
        over = self.KEPT[self.KEPT.index("function research_web_hosting_form_over() {"):self.KEPT.index("// A message the form would otherwise accept")]
        self.assertIn("static $over = null;\n\tif ( null !== $over ) {\n\t\treturn $over;", over)
        self.assertEqual(over.count("research_web_hosting_form_count( $mine_key"), 1)
        self.assertEqual(over.count("research_web_hosting_form_count( 'rwh_form_site_'"), 1)

    def test_the_windows_are_fixed_so_a_steady_trickle_never_adds_up_to_a_refusal(self):
        # A counter whose life is renewed by every message would climb for ever on a busy site.
        over = self.KEPT[self.KEPT.index("function research_web_hosting_form_over() {"):self.KEPT.index("// A message the form would otherwise accept")]
        self.assertIn("'rwh_form_site_' . gmdate( 'YmdH' )", over)
        self.assertIn("(int) floor( time() / 600 )", over)

    def test_an_address_past_its_own_limit_adds_nothing_to_the_sites_count(self):
        # Otherwise one address could close the form for everybody by being refused sixty times.
        over = self.KEPT[self.KEPT.index("function research_web_hosting_form_over() {"):self.KEPT.index("function research_web_hosting_form_who(")]
        mine, site = over.index("> RESEARCH_WEB_HOSTING_FORM_PER_ADDRESS"), over.index("research_web_hosting_form_count( 'rwh_form_site_'")
        self.assertLess(mine, site)
        self.assertIn("$over = true;\n\t\treturn $over;", over[mine:site])

    def test_messages_that_arrive_together_are_each_counted(self):
        # Reading a number and then writing it back lets six children all read the same one.
        over = self.KEPT[self.KEPT.index("function research_web_hosting_form_over() {"):self.KEPT.index("function research_web_hosting_form_who(")]
        self.assertNotIn("get_transient", over)
        self.assertNotIn("set_transient", over)
        count = self.KEPT[self.KEPT.index("function research_web_hosting_form_count("):self.KEPT.index("function research_web_hosting_forget_messages(")]
        self.assertIn("ON DUPLICATE KEY UPDATE option_value = LAST_INSERT_ID(option_value + 1)", count)
        self.assertIn("if ( 1 === (int) $wpdb->rows_affected ) {", count)
        self.assertIn("return (int) $wpdb->insert_id;", count)
        self.assertNotIn("SELECT", count)

    def test_wordpress_s_own_clean_up_removes_the_counts(self):
        count = self.KEPT[self.KEPT.index("function research_web_hosting_form_count("):self.KEPT.index("function research_web_hosting_forget_messages(")]
        self.assertIn("'_transient_' . $name", count)
        self.assertIn("'_transient_timeout_' . $name", count)
        self.assertIn("INSERT IGNORE", count)

    def test_the_host_is_told_once_by_the_one_request_that_crossed_the_ceiling(self):
        over = self.KEPT[self.KEPT.index("function research_web_hosting_form_over() {"):self.KEPT.index("function research_web_hosting_form_who(")]
        self.assertIn("if ( RESEARCH_WEB_HOSTING_FORM_PER_SITE + 1 === $site ) {\n\t\t\tresearch_web_hosting_signal( 'form_closed'", over)
        self.assertEqual(over.count("research_web_hosting_signal("), 1)

    def test_an_ipv6_address_is_counted_by_its_network(self):
        who = self.KEPT[self.KEPT.index("function research_web_hosting_form_who("):self.KEPT.index("function research_web_hosting_form_count(")]
        self.assertIn("return bin2hex( substr( $packed, 0, 8 ) );", who)
        # An IPv4 address written the long way is still one address, not everybody.
        self.assertIn("return (string) inet_ntop( substr( $packed, 12 ) );", who)

    def test_the_name_a_count_is_filed_under_needs_the_sites_own_secret(self):
        over = self.KEPT[self.KEPT.index("function research_web_hosting_form_over() {"):self.KEPT.index("function research_web_hosting_form_who(")]
        self.assertIn("wp_hash( research_web_hosting_form_who( $address )", over)
        self.assertNotIn("md5(", over)

    def test_the_limits_are_what_the_page_says(self):
        self.assertIn("const RESEARCH_WEB_HOSTING_FORM_PER_ADDRESS = 5;", self.KEPT)
        self.assertIn("const RESEARCH_WEB_HOSTING_FORM_PER_SITE    = 60;", self.KEPT)

    def test_a_message_is_kept_without_the_writers_network_address_or_browser(self):
        stripped = self.KEPT[self.KEPT.index("'flamingo_add_inbound'"):self.KEPT.index("// The address book refuses")]
        self.assertIn("unset( $message['meta']['remote_ip'], $message['meta']['user_agent'] );", stripped)
        self.assertIn("$message['akismet'] = array();", stripped)
        self.assertIn("return $message;", stripped)
        # What the writer typed, and who they said they were, is not touched.
        for kept in ("'fields'", "'from_email'", "'from_name'", "'subject'"):
            self.assertNotIn(kept, stripped)

    def test_no_address_book_is_kept(self):
        # Binning a message does not remove its sender from the companion
        # plugin's address book, so nothing is put in it to begin with.
        book = self.KEPT[self.KEPT.index("'flamingo_add_contact'"):self.KEPT.index("'admin_menu'")]
        self.assertIn("$entry['email'] = '';", book)
        self.assertIn("return $entry;", book)
        self.assertNotIn("flamingo_edit_contact", self.KEPT)

    def test_owners_may_read_messages_and_not_the_address_book(self):
        mapped = self.KEPT[self.KEPT.index("'flamingo_map_meta_cap'"):self.KEPT.index("// The address book refuses")]
        for permission in ("edit_inbound_message", "edit_inbound_messages", "delete_inbound_message",
                           "delete_inbound_messages", "spam_inbound_message", "unspam_inbound_message"):
            self.assertIn("'flamingo_%s'" % permission, mapped)
        # Those who may publish: an owner and an approver, and not a proposer, who may edit pages.
        self.assertIn("= 'publish_pages';", mapped)
        self.assertNotIn("= 'edit_pages';", mapped)
        self.assertNotIn("contact", mapped)
        self.assertNotIn("flamingo_edit_options", mapped)

    def test_the_menu_entry_says_what_it_is(self):
        self.assertIn("$menu[ $position ][0] = 'Messages';", self.KEPT)

    def test_everything_a_visitor_wrote_is_escaped_on_the_dashboard(self):
        box = self.KEPT[self.KEPT.index("function research_web_hosting_messages_box"):]
        self.assertIn("esc_html( get_the_date( '', $message ) . ' — ' . wp_strip_all_tags( $message->post_title ) )", box)
        for line in box.splitlines():
            if "echo" in line and "$message" in line:
                self.assertIn("esc_html(", line)

    def test_the_box_is_only_for_people_who_may_read_messages(self):
        self.assertIn("research_web_hosting_keeps_messages() && current_user_can( 'flamingo_edit_inbound_messages' )", self.KEPT)


if __name__ == "__main__":
    unittest.main()
