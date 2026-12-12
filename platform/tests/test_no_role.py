"""A person taken off a site is nobody on it: no sign-in, no session, and no account left behind if they wrote nothing (site-sso, the platform's rules)."""

import contextlib
import importlib.machinery
import importlib.util
import io
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
_loader = importlib.machinery.SourceFileLoader("site_sso_for_no_role", str(PLATFORM / "bin" / "site-sso"))
site_sso = importlib.util.module_from_spec(importlib.util.spec_from_loader("site_sso_for_no_role", _loader))
_loader.exec_module(site_sso)

RULES = (PLATFORM / "mu-plugin" / "research-web-hosting.php").read_text(encoding="utf-8")
SAM = "sam@example.test"


class Site:
    """A site that remembers what it was asked, and answers how much an account wrote."""

    def __init__(self, wrote="0", deletes=True):
        self.domain, self.is_connected = "lab.chem.example.test", True
        self.accounts = {SAM: ("7", "sam")}
        self.wrote, self.deletes, self.commands = wrote, deletes, []

    def account(self, email):
        return self.accounts.get(email, ("", ""))[0]

    def login_of(self, identifier):
        return next((login for number, login in self.accounts.values() if number == identifier), "")

    def wp(self, *arguments, environment=None, check=True):
        self.commands.append((arguments, environment))
        if arguments[:1] == ("eval",):
            return self.wrote
        if arguments[:2] == ("user", "delete") and self.deletes:
            self.accounts = {email: pair for email, pair in self.accounts.items() if pair[0] != arguments[2]}
        return ""

    def asked(self, *start):
        return [arguments for arguments, _ in self.commands if arguments[:len(start)] == start]


def take_off(site):
    with contextlib.redirect_stdout(io.StringIO()) as said:
        site_sso.revoke(site, SAM)
    return said.getvalue()


class TheAccountLeftBehind(unittest.TestCase):
    """Found on a group's site: a name in an editor's form that its owner had not put there and could not explain."""

    def test_someone_who_wrote_nothing_is_gone_altogether(self):
        site = Site(wrote="0")
        said = take_off(site)
        self.assertEqual(site.asked("user", "delete"), [("user", "delete", "7", "--yes")])
        self.assertEqual(site.account(SAM), "")
        self.assertIn("They had written nothing there, so their account is gone too.", said)
        # From review: a plugin's "agreed by" stamp holds the number and outlives the account.
        self.assertIn("It was account 7, signed in as sam.", said)

    def test_someone_who_wrote_anything_keeps_the_account_so_it_keeps_its_author(self):
        for wrote in ("1", "37"):
            site = Site(wrote=wrote)
            said = take_off(site)
            self.assertEqual(site.asked("user", "delete"), [], wrote)
            self.assertEqual(site.account(SAM), "7")
            self.assertIn("cannot sign in to it", said)
            self.assertIn("keep their name", said)

    def test_an_answer_that_is_not_a_plain_nought_removes_nothing(self):
        """Not knowing is not "wrote nothing"."""
        for wrote in ("", "Error: ...", "0\nWarning", "00", "-0", " "):
            site = Site(wrote=wrote)
            take_off(site)
            self.assertEqual(site.asked("user", "delete"), [], repr(wrote))

    def test_the_role_and_the_sessions_go_first_whatever_comes_after(self):
        site = Site(wrote="5")
        take_off(site)
        order = [arguments[:3] for arguments, _ in site.commands]
        self.assertEqual(order[0], ("user", "set-role", "7"))
        self.assertEqual(order[1], ("user", "session", "destroy"))

    def test_an_account_that_would_not_go_is_not_said_to_be_gone(self):
        site = Site(wrote="0", deletes=False)
        said = take_off(site)
        self.assertNotIn("gone too", said)
        self.assertIn("cannot sign in to it", said)

    def test_everything_of_theirs_is_counted_and_the_number_is_handed_over_beside_the_command(self):
        php = site_sso.WROTE_ANYTHING
        self.assertIn("{$wpdb->posts} WHERE post_author = %d AND post_status <> 'auto-draft'", php,
                      "every kind of thing, revisions and pictures too; but not the empty draft WordPress makes for whoever opens the dashboard")
        self.assertIn("{$wpdb->comments} WHERE user_id = %d", php)
        self.assertIn("(int) getenv( 'RWH_ACCOUNT' )", php)
        site = Site()
        take_off(site)
        arguments, environment = next(pair for pair in site.commands if pair[0][:1] == ("eval",))
        self.assertEqual(environment, {"RWH_ACCOUNT": "7"})


class NobodyOnTheSite(unittest.TestCase):
    """Found the same day: taken off at one hour, signed in at the next, and holding a session."""

    BLOCK = RULES[RULES.index(" * An account with no role is nobody here."):RULES.index(" * The way back")]

    def test_an_account_with_no_role_is_never_the_current_user(self):
        self.assertIn("'determine_current_user',", self.BLOCK)
        self.assertIn("return ( $user && empty( $user->roles ) ) ? 0 : $user_id;", self.BLOCK)
        self.assertIn("PHP_INT_MAX\n);", self.BLOCK, "after everything else that decides who is asking")

    def test_a_sign_in_as_one_ends_there_with_no_session_and_a_sentence(self):
        self.assertIn("'wp_login',", self.BLOCK)
        signed = self.BLOCK[self.BLOCK.index("'wp_login',"):]
        self.assertLess(signed.index("$sessions->destroy_all();"), signed.index("wp_die("))
        self.assertLess(signed.index("wp_clear_auth_cookie();"), signed.index("wp_die("))
        self.assertIn("array( 'response' => 403 )", signed)
        self.assertIn("You have signed in, but you have no place on this site.", signed)

    def test_it_is_written_down(self):
        self.assertIn("research_web_hosting_signal( 'signin_refused_no_role'", self.BLOCK)

    def test_it_holds_whether_or_not_the_site_uses_the_campus_sign_in(self):
        """Outside the block that is only for sites on the campus sign-in: a password site's leftover account is nobody too."""
        sso = RULES.index("if ( defined( 'RESEARCH_WEB_HOSTING_SSO' ) && RESEARCH_WEB_HOSTING_SSO ) {")
        self.assertGreater(RULES.index("An account with no role is nobody here."), sso)
        before = RULES[:RULES.index(" * An account with no role is nobody here.")]
        self.assertEqual(before.count("{") - before.count("}"), 0, "not inside another block")


class TheHostsOwnAccount(unittest.TestCase):
    """Seen on a throwaway site: a person whose campus address was the support account's arrived as its Administrator."""

    BLOCK = RULES[RULES.index(" * The support account is nobody's to sign in as."):RULES.index(" * The way back")]

    def test_it_is_never_the_current_user_through_the_web(self):
        self.assertIn("'determine_current_user',", self.BLOCK)
        self.assertIn("return research_web_hosting_is_support_account( get_userdata( (int) $user_id ) ) ? 0 : $user_id;", self.BLOCK)
        self.assertIn("PHP_INT_MAX\n\t);", self.BLOCK, "after everything else that decides who is asking")

    def test_it_is_known_by_its_name_and_by_nothing_a_site_can_change_from_a_dashboard(self):
        self.assertIn("'platform-support' === $user->user_login", self.BLOCK)
        self.assertIn("readonly SUPPORT_USER='platform-support'", (PLATFORM / "bin" / "new-site").read_text(encoding="utf-8"))

    def test_a_sign_in_as_it_ends_there_with_no_session_a_sentence_and_a_line(self):
        signed = self.BLOCK[self.BLOCK.index("'wp_login',"):]
        for first in ("$sessions->destroy_all();", "wp_clear_auth_cookie();", "research_web_hosting_signal( 'signin_refused_support_account' );"):
            self.assertLess(signed.index(first), signed.index("wp_die("), first)
        self.assertIn("array( 'response' => 403 )", signed)
        self.assertIn("nobody signs in as that one", signed)

    def test_the_host_still_acts_as_it_from_its_own_command_line(self):
        self.assertIn("if ( 'cli' !== PHP_SAPI ) {\n\tadd_filter(\n\t\t'determine_current_user',", self.BLOCK)

    def test_it_holds_whether_or_not_the_site_uses_the_campus_sign_in(self):
        before = RULES[:RULES.index(" * The support account is nobody's to sign in as.")]
        self.assertEqual(before.count("{") - before.count("}"), 0, "not inside another block")


if __name__ == "__main__":
    unittest.main()
