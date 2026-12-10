"""What a theme's stylesheet gets wrong as it comes is put right on every site that is on it, and on no other."""

import json
import re
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
RULES = (PLATFORM / "mu-plugin" / "research-web-hosting.php").read_text(encoding="utf-8")
CATALOG = json.loads((PLATFORM / "catalog.json").read_text(encoding="utf-8"))
BLOCK = RULES[RULES.index(" * What a theme's own stylesheet gets wrong as it comes."):RULES.index(" * The central off-switch.")]
TABLE = BLOCK[BLOCK.index("function research_web_hosting_theme_styles()"):BLOCK.index("add_action(")]
NAMED = re.findall(r"^\t\t'([a-z0-9-]+)' => ", TABLE, re.M)


def css(theme):
    """The rules for one theme, as the page would carry them."""
    entry = TABLE[TABLE.index("'%s' => " % theme):]
    return "".join(re.findall(r"'([^']*)'", entry[entry.index("=>"):entry.index(",\n")]))


class WhichThemes(unittest.TestCase):
    def test_every_theme_named_is_in_the_catalog_with_the_reason_beside_it(self):
        themes = {theme["slug"]: theme for theme in CATALOG["themes"]}
        self.assertTrue(NAMED)
        for name in NAMED:
            self.assertIn(name, themes)
            self.assertGreater(len(themes[name].get("styles_why", "")), 40, name)

    def test_and_the_catalog_gives_a_reason_for_none_that_is_not_named(self):
        self.assertEqual(sorted(theme["slug"] for theme in CATALOG["themes"] if "styles_why" in theme), sorted(NAMED))

    def test_a_site_on_another_theme_is_given_nothing(self):
        self.assertIn("if ( isset( $styles[ $theme ] ) ) {", BLOCK)
        self.assertEqual(BLOCK.count("echo "), 1)

    def test_a_child_of_a_named_theme_is_put_right_too(self):
        self.assertIn("$theme = (string) get_template();", BLOCK)
        self.assertNotIn("get_stylesheet()", BLOCK)


class WhatIsPrinted(unittest.TestCase):
    def test_only_plain_declarations(self):
        """Nothing fetched, nothing run, and no way out of the style element."""
        for name in NAMED:
            rules = css(name)
            for never in ("url(", "@import", "expression", "<", ">", "\\", "behavior", "javascript", "http"):
                self.assertNotIn(never, rules, name)
            self.assertEqual(rules.count("{"), rules.count("}"), name)

    def test_nothing_from_a_site_or_a_person_is_in_it(self):
        self.assertNotIn("$_", BLOCK)
        self.assertNotIn("get_option", BLOCK)
        self.assertNotIn("file_get_contents", BLOCK)

    def test_kadence_only_wide_blocks_inside_a_wider_one_and_only_on_a_wide_window(self):
        rules = css("kadence")
        self.assertTrue(rules.startswith("@media (min-width:1520px){"))
        selectors = re.findall(r"[{}]([^{}@]+)\{", rules)
        self.assertEqual(selectors, [".wp-site-blocks .content-container .alignfull .alignwide",
                                     ".wp-site-blocks .content-container .alignwide .alignwide"])

    def test_the_inner_rule_comes_after_the_outer_one(self):
        """Same weight, so the later one wins for a wide block inside a wide block inside a full-width one."""
        rules = css("kadence")
        self.assertLess(rules.index(".alignfull .alignwide{"), rules.index(".alignwide .alignwide{"))


if __name__ == "__main__":
    unittest.main()
