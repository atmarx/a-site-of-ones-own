"""The proposer: the bottom rung on a site, written in the platform's rules (mu-plugin)."""

import re
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
RULES = (PLATFORM / "mu-plugin" / "research-web-hosting.php").read_text(encoding="utf-8")
SECTION = RULES[RULES.index("function research_web_hosting_proposer_may()"):]
MAY = set(re.findall(r"'([a-z_]+)'\s*=> true,", SECTION[:SECTION.index("add_action(")]))


class WhatAProposerMayDo(unittest.TestCase):
    def test_drafts_pages_and_posts_and_uploads(self):
        for needed in ("read", "edit_pages", "edit_others_pages", "edit_posts", "edit_others_posts", "upload_files"):
            self.assertIn(needed, MAY)

    def test_nothing_that_makes_words_public(self):
        """Tried on a real site: with edit_published_pages and no publish_pages, a plain save of a live page is public at once."""
        for never in ("publish_pages", "publish_posts", "edit_published_pages", "edit_published_posts",
                      "delete_published_pages", "delete_published_posts"):
            self.assertNotIn(never, MAY)

    def test_nothing_of_anyone_elses_is_deleted_and_nothing_private_is_read(self):
        for never in ("delete_others_pages", "delete_others_posts", "read_private_pages", "read_private_posts",
                      "edit_private_pages", "edit_private_posts"):
            self.assertNotIn(never, MAY)

    def test_nothing_about_the_site_itself(self):
        for never in ("manage_options", "edit_theme_options", "list_users", "edit_users", "promote_users", "create_users",
                      "manage_categories", "moderate_comments", "unfiltered_html", "import", "export", "activate_plugins"):
            self.assertNotIn(never, MAY)

    def test_the_list_is_exactly_this(self):
        self.assertEqual(MAY, {"read", "edit_posts", "edit_others_posts", "delete_posts",
                               "edit_pages", "edit_others_pages", "delete_pages", "upload_files"})


class WhereTheRoleIsKept(unittest.TestCase):
    def test_a_stored_role_that_differs_is_put_back(self):
        self.assertIn("remove_role( 'proposer' );", SECTION)
        self.assertIn("add_role( 'proposer', 'Proposer', $may );", SECTION)
        self.assertLess(SECTION.index("if ( $has === $all )"), SECTION.index("remove_role( 'proposer' );"))

    def test_the_list_is_applied_to_every_request_whatever_the_database_says(self):
        self.assertIn("'user_has_cap'", SECTION)
        self.assertIn("array_intersect_key( (array) $allcaps, research_web_hosting_proposer_may() )", SECTION)
        self.assertIn("PHP_INT_MAX", SECTION)

    def test_only_someone_who_is_a_proposer_and_nothing_else_is_narrowed(self):
        self.assertIn("array( 'proposer' ) !== array_values( (array) $user->roles )", SECTION)


class WhatVisitorsWrote(unittest.TestCase):
    def test_messages_from_the_contact_form_are_for_those_who_may_publish(self):
        block = RULES[RULES.index("'flamingo_map_meta_cap'"):RULES.index("'flamingo_add_inbound'")]
        self.assertIn("$caps[ $cap ] = 'publish_pages';", block)
        self.assertNotIn("= 'edit_pages';", block)


class TheToolsKnowTheRole(unittest.TestCase):
    def test_a_person_can_be_let_in_as_one_and_is_listed_as_one(self):
        self.assertIn('"proposer"', (PLATFORM / "bin" / "site-sso").read_text(encoding="utf-8").split("ROLES = ")[1].split("\n")[0])
        self.assertIn('"proposer"', (PLATFORM / "bin" / "list-sites").read_text(encoding="utf-8").split("ROLE_ORDER = ")[1].split("\n")[0])


if __name__ == "__main__":
    unittest.main()
