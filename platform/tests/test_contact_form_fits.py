"""The contact form fits whichever catalog theme it is in: no field wider than a phone, and a button the theme draws."""

import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
RULES = (PLATFORM / "mu-plugin" / "research-web-hosting.php").read_text(encoding="utf-8")
BLOCK = RULES[RULES.index(" * The contact form fits the theme it is in."):RULES.index("function research_web_hosting_keeps_messages()")]


class NoFieldWiderThanItsColumn(unittest.TestCase):
    def test_the_rule_rides_on_the_forms_own_style_so_it_is_only_where_the_form_is(self):
        self.assertIn("wp_add_inline_style( 'contact-form-7', ", BLOCK)
        self.assertIn("wp_style_is( 'contact-form-7', 'registered' )", BLOCK)
        self.assertNotIn("wp_head", BLOCK)

    def test_it_runs_after_the_form_has_named_its_style(self):
        hook = BLOCK[BLOCK.index("'wp_enqueue_scripts'"):BLOCK.index("add_filter(")]
        self.assertRegex(hook, r"\},\s*20\s*\);")

    def test_a_field_is_held_to_its_column_and_a_tick_box_or_the_button_is_left_alone(self):
        self.assertIn(".wpcf7-form-control:not([type=checkbox]):not([type=radio]):not([type=submit])"
                      "{max-width:100%;box-sizing:border-box}", BLOCK)

    def test_the_rule_is_fixed_words_and_carries_nothing_from_a_site(self):
        style = BLOCK[BLOCK.index("wp_add_inline_style("):BLOCK.index("20\n);")]
        self.assertNotIn("$", style)
        self.assertNotIn("url(", style)
        self.assertNotIn("<", style)


class AButtonTheThemeDraws(unittest.TestCase):
    def test_the_button_is_given_wordpresss_own_class_as_the_form_is_read_not_as_it_is_saved(self):
        self.assertIn("'wpcf7_form_tag'", BLOCK)
        self.assertIn("$tag['options'][] = 'class:wp-element-button';", BLOCK)
        for never in ("update_post_meta", "wp_update_post", "update_option", "$wpdb"):
            self.assertNotIn(never, BLOCK)

    def test_only_the_button_and_only_one_nobody_gave_a_class(self):
        self.assertIn("'submit' !== $tag['basetype']", BLOCK)
        kept = BLOCK.index("0 === strpos( $option, 'class:' )")
        self.assertLess(kept, BLOCK.index("$tag['options'][] ="))
        self.assertIn("return $tag;", BLOCK[kept:BLOCK.index("$tag['options'][] =")])

    def test_a_tag_of_a_shape_it_does_not_know_is_handed_back_untouched(self):
        self.assertIn("! is_array( $tag ) || ! isset( $tag['basetype'], $tag['options'] )", BLOCK)
        self.assertIn("! is_array( $tag['options'] )", BLOCK)


if __name__ == "__main__":
    unittest.main()
