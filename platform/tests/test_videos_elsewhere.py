"""A video and its captions kept on a site of files can be shown on another site's page."""

import re
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
STATIC = (PLATFORM / "nginx" / "static.conf").read_text(encoding="utf-8")
RULES = (PLATFORM / "mu-plugin" / "research-web-hosting.php").read_text(encoding="utf-8")
PLACE = re.search(r"\nlocation ~\* \\\.\(mp4\|webm\|vtt\)\$ \{(.*?)\n\}", STATIC, re.S).group(1)
BLOCK = RULES[RULES.index(" * A video kept on another site, with captions kept beside it."):RULES.index(" * The way back.")]


class TheSiteThatKeepsThem(unittest.TestCase):
    """Seen in a browser: the video played on another site's page and its captions were refused."""

    def test_other_pages_may_read_these_kinds_of_file_and_no_others(self):
        self.assertIn('add_header Access-Control-Allow-Origin "*" always;', PLACE)
        self.assertEqual(STATIC.count("Access-Control-Allow-Origin"), 1, "nothing else on a site of files says so")
        self.assertNotIn("Access-Control-Allow-Credentials", STATIC)

    def test_a_captions_file_is_called_what_it_is(self):
        """The web server's own list handed it out as a download."""
        self.assertIn("text/vtt vtt;", PLACE)
        self.assertIn("video/mp4 mp4;", PLACE)

    def test_a_file_that_is_not_there_is_still_not_found(self):
        self.assertIn("try_files $uri =404;", PLACE)

    def test_a_script_with_a_videos_ending_tacked_on_is_not_run(self):
        self.assertNotIn("fastcgi", STATIC)

    def test_wordpress_sites_do_not_say_it(self):
        self.assertNotIn("Access-Control-Allow-Origin", (PLATFORM / "nginx" / "wordpress.conf").read_text(encoding="utf-8"))


class ThePageThatShowsThem(unittest.TestCase):
    def test_the_attribute_is_added_as_the_page_is_drawn(self):
        self.assertIn("'render_block_core/video',", BLOCK)
        self.assertIn("$tags->set_attribute( 'crossorigin', 'anonymous' );", BLOCK)

    def test_only_on_a_block_the_converter_marked(self):
        """The attribute makes a browser refuse the video too if the other site does not answer for it."""
        self.assertIn("in_array( 'captions-kept-elsewhere', preg_split(", BLOCK)
        self.assertIn("$block['attrs']['className']", BLOCK)

    def test_one_already_there_is_left_alone(self):
        self.assertIn("null === $tags->get_attribute( 'crossorigin' )", BLOCK)

    def test_never_with_the_readers_own_sign_in(self):
        self.assertNotIn("use-credentials", BLOCK)


if __name__ == "__main__":
    unittest.main()
