"""A theme's drawn design, laid on its example (examples/wordpress/design.py, and the build's part in it).

The first eleven examples passed every check and were flat (2026-12-16).  The drawings
in design/examples/ are the answer; this is what holds the build to them.  What needs a WordPress
(lay-design.php) is read here for what it must and must not do, and run on a host.
"""

import contextlib
import datetime
import getpass
import importlib.machinery
import importlib.util
import io
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parents[2]
EXAMPLES = REPO / "examples" / "wordpress"
DRAWINGS = REPO / "design" / "examples"
THEMES = sorted(one.name for one in DRAWINGS.iterdir() if (one / "home.html").is_file())
LAY = (EXAMPLES / "lay-design.php").read_text(encoding="utf-8")


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, str(path))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode, before = True, sys.dont_write_bytecode
    try:
        sys.modules[name] = module
        loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = before
    return module


design = load("design", EXAMPLES / "design.py")
command = load("example_build_for_designs", EXAMPLES / "build")

FOLD = '<!-- wp:details -->\n<details class="wp-block-details"><summary>%s</summary>%s</details>\n<!-- /wp:details -->'
PARAGRAPH = "<!-- wp:paragraph -->\n<p>%s</p>\n<!-- /wp:paragraph -->"


class WhoseWordsAreShown(unittest.TestCase):
    """The layout is the drawing's.  The folded teaching is the assembled page's, so the words have one home."""

    def test_a_fold_of_the_same_title_takes_the_pages_words_and_keeps_the_drawings_opening(self):
        drawing = ('<!-- wp:details {"className":"quiet"} -->\n<details class="wp-block-details quiet"><summary>Keeping it true</summary>'
                   + PARAGRAPH % "Old words." + "</details>\n<!-- /wp:details -->")
        poured = design.pour(drawing, FOLD % ("Keeping it true", PARAGRAPH % "New words."))
        self.assertIn('<details class="wp-block-details quiet"><summary>Keeping it true</summary>', poured)
        self.assertIn("New words.", poured)
        self.assertNotIn("Old words.", poured)

    def test_the_pause_and_any_fold_the_page_does_not_have_are_left_as_drawn(self):
        pause = '<!-- wp:details {"className":"drift-still"} --><details class="wp-block-details drift-still"><summary>Pause</summary>' \
                + PARAGRAPH % "Paused." + "</details>\n<!-- /wp:details -->"
        poured = design.pour(pause + FOLD % ("Keeping it true", PARAGRAPH % "Old."), FOLD % ("Keeping it true", PARAGRAPH % "New."))
        self.assertTrue(poured.startswith(pause))

    def test_a_fold_the_drawing_left_out_follows_the_last_one_that_matched_so_no_paragraph_is_lost(self):
        page = FOLD % ("Laying it out in Ollie", PARAGRAPH % "Layout.") + "\n\n" + FOLD % ("Keeping it true", PARAGRAPH % "True.")
        poured = design.pour("<p>Before</p>" + FOLD % ("Keeping it true", PARAGRAPH % "Old.") + "<p>After</p>", page)
        self.assertLess(poured.index("True."), poured.index("Layout."))
        self.assertLess(poured.index("Layout."), poured.index("<p>After</p>"))

    def test_teaching_with_nowhere_to_go_stops_it(self):
        with self.assertRaises(design.Unfit) as unfit:
            design.pour("<p>No folds here.</p>", FOLD % ("Keeping it true", PARAGRAPH % "True."), "home.html")
        self.assertIn('no fold called "Keeping it true"', str(unfit.exception))

    def test_a_title_is_matched_as_it_reads_not_as_it_is_written(self):
        poured = design.pour(FOLD % ("Who&#8217;s here", PARAGRAPH % "Old."), FOLD % ("Who’s here", PARAGRAPH % "New."))
        self.assertIn("New.", poured)


class TheMarks(unittest.TestCase):
    HERO = ('<!-- wp:cover {"url":"{{ picture: bench.webp }}","id":0,"dimRatio":100} -->\n<div class="wp-block-cover">'
            '<img class="wp-block-cover__image-background wp-image-0" alt="" src="{{ picture: bench.webp }}" data-object-fit="cover"/>'
            '<!-- wp:image {"id":0,"sizeSlug":"full"} --><figure class="wp-block-image size-full">'
            '<img src="{{ picture: field.webp }}" alt="" class="wp-image-0"/></figure>\n<!-- /wp:image -->'
            '<!-- wp:button --><div class="wp-block-button"><a href="{{ site }}/join-us/">Join us</a></div><!-- /wp:button --></div>\n<!-- /wp:cover -->')
    HELD = {"bench.webp": (41, "https://ex.example.edu/wp-content/uploads/bench.webp"), "field.webp": (42, "https://ex.example.edu/wp-content/uploads/field.webp")}

    def test_each_picture_gets_its_own_number_in_the_comment_and_on_the_picture(self):
        # With 0 left in either place the editor calls the block invalid; with one picture's number on another, it is wrong quietly.
        laid = design.resolve(self.HERO, "https://ex.example.edu/", self.HELD)
        self.assertIn('<!-- wp:cover {"url":"https://ex.example.edu/wp-content/uploads/bench.webp","id":41,"dimRatio":100} -->', laid)
        self.assertIn('class="wp-block-cover__image-background wp-image-41"', laid)
        self.assertIn('<!-- wp:image {"id":42,"sizeSlug":"full"} -->', laid)
        self.assertIn('uploads/field.webp" alt="" class="wp-image-42"', laid)
        self.assertIn('href="https://ex.example.edu/join-us/"', laid)
        self.assertNotIn("{{", laid)

    def test_a_picture_the_site_was_not_given_and_a_mark_nobody_knows_each_stop_it(self):
        with self.assertRaises(design.Unfit) as unfit:
            design.resolve(self.HERO, "https://ex.example.edu", {"bench.webp": self.HELD["bench.webp"]}, "home.html")
        self.assertIn("home.html names field.webp", str(unfit.exception))
        with self.assertRaises(design.Unfit):
            design.resolve("<p>{{ sight }}</p>", "https://ex.example.edu", {})

    def test_a_file_whose_place_is_not_known_is_named_and_nothing_is_laid(self):
        with tempfile.TemporaryDirectory() as folder:
            for name in ("home.html", "sidebar.html", "README.md"):
                (Path(folder) / name).write_text("<p>x</p>")
            with self.assertRaises(design.Unfit) as unfit:
                design.holds(folder)
        self.assertIn("sidebar.html", str(unfit.exception))


class EveryDrawingFitsTheWordsAsTheyAreToday(unittest.TestCase):
    """Each theme's drawing, laid from the pages as assembled now.  A fold renamed, or a file added, fails here and not on a host."""

    def test_all_of_them(self):
        self.assertGreaterEqual(len(THEMES), 7)
        for theme in THEMES:
            with self.subTest(theme=theme), tempfile.TemporaryDirectory() as work:
                work = Path(work)
                for words in ([EXAMPLES / "assemble", theme, work / "kit"], [REPO / "platform" / "bin" / "md2blocks.py", work / "kit" / "pages", work / "blocks"]):
                    subprocess.run([sys.executable, "-B"] + [str(word) for word in words], check=True, capture_output=True)
                named = design.pictures_named(DRAWINGS / theme)
                self.assertIn("bench.webp", named, "a hero has a picture")
                held = {name: (500 + at, "https://ex.example.edu/wp-content/uploads/" + name) for at, name in enumerate(named)}
                said = design.lay_out(DRAWINGS / theme, theme, work / "blocks", "https://ex.example.edu", held, work / "design")
                self.assertEqual(said["pages"][0 if said["pages"][0]["path"] == "/" else 1]["path"], "/")
                self.assertEqual([label for label, _ in said["menu"]], ["Research", "People", "Publications", "Join us", "Contact"])
                home = (work / "design" / "home.html").read_text(encoding="utf-8")
                converted = (work / "blocks" / "index.html").read_text(encoding="utf-8")
                for title, _, inside in design.folds(converted):
                    self.assertIn(inside, home, "%s: Home's \"%s\" is the assembled page's" % (theme, title))
                for file in (work / "design").iterdir():
                    text = file.read_text(encoding="utf-8")
                    self.assertNotIn("{{", text, file.name)
                    self.assertNotIn("wp-image-0", text, file.name)
                    self.assertIsNone(re.search(r'<!-- wp:(cover|image|media-text) [^>]*"id":0[,}]', text), file.name)
                    self.assertNotIn("Northwinds", text)
                # The short words are the drawing's own copy of the page's; if the page changes, the drawing follows or this says so.
                for line in ("One sentence on what your group studies, in words a neighbor would follow.",):
                    self.assertIn(line, home, theme)
                json.loads((work / "design" / "design.json").read_text())


class TheBuildsPart(unittest.TestCase):
    WORDS = ["--site", "theme-example.example.edu", "--account", "top_example", "--guide", "guide.example.edu"]

    def test_a_drawings_picture_the_host_does_not_hold_stops_it_before_anything_is_made(self):
        with self.assertRaises(command.Stopped) as stopped:
            command.plan(self.WORDS + ["twentytwentyfive"])
        self.assertIn("names bench.webp", str(stopped.exception))
        self.assertIn("nothing was made", str(stopped.exception))
        with tempfile.TemporaryDirectory() as pictures:
            for name in ("bench.webp", "field.webp", "scope.webp"):
                (Path(pictures) / name).write_bytes(b"x")
            with self.assertRaises(command.Stopped) as stopped:
                command.plan(self.WORDS + ["--pictures", pictures, "twentytwentyfive"])
            self.assertIn("names meeting.webp, and --pictures holds none of that name", str(stopped.exception))
            (Path(pictures) / "meeting.webp").write_bytes(b"x")
            command.plan(self.WORDS + ["--pictures", pictures, "twentytwentyfive"])

    def test_the_drawings_are_roots_alone_like_the_rest_of_what_runs_as_root(self):
        with tempfile.TemporaryDirectory() as top:
            here, drawings = Path(top) / "examples" / "wordpress", Path(top) / "design" / "examples"
            here.mkdir(parents=True)
            (drawings / "ollie").mkdir(parents=True)
            (drawings / "ollie" / "home.html").write_text("x")
            me = (Path(top).stat().st_uid,)
            for folder in [Path(top)] + list(Path(top).parents):
                if folder.stat().st_uid not in me + (0,) or folder.stat().st_mode & 0o022:
                    self.skipTest("the temporary folder is under one others can write to")
            self.assertIsNone(command.not_roots(here, command.INSTALLED, owners=me + (0,), designs=drawings))
            (drawings / "ollie" / "home.html").chmod(0o666)
            self.assertEqual(command.not_roots(here, command.INSTALLED, owners=me + (0,), designs=drawings), drawings / "ollie" / "home.html")

    def test_the_steps_for_a_theme_with_a_drawing(self):
        steps = []

        def run(step, words, user=None, quiet=False):
            words = [str(word) for word in words]
            steps.append((step, words, user))
            if words[1:2] and words[1].endswith("assemble"):
                subprocess.run([sys.executable, "-B"] + words[1:], check=True, capture_output=True)
            elif words[1:2] and words[1].endswith("md2blocks.py"):
                subprocess.run([sys.executable, "-B", str(REPO / "platform" / "bin" / "md2blocks.py")] + words[2:], check=True, capture_output=True)
            if "--login=%s" % command.WRITER in words:
                return "subscriber\n"
            if "import" in words and "media" in words:
                return "%d\n" % (70 + sum(1 for _, earlier, _ in steps if "media" in earlier))
            if step.startswith("asking where"):
                return "https://theme-example.example.edu/wp-content/uploads/2026/12/x.webp"
            if step.startswith("finding the pictures an earlier build"):
                return "12 13\n"
            return "41\n" if "--meta_value=news" in words else ""

        there, me = ("top_example", "/home/top_example/public_html", True), getpass.getuser()
        with tempfile.TemporaryDirectory() as work, tempfile.TemporaryDirectory() as pictures, contextlib.redirect_stdout(io.StringIO()), \
                mock.patch.object(command, "run", run), mock.patch.object(command, "site_of", lambda platform, domain: there), \
                mock.patch.object(command, "ordinary_account", lambda: me), mock.patch.object(command, "marked", lambda user, root: True), \
                mock.patch.object(command, "menu", lambda user, root: self.fail("the drawing has its own menu")):
            for name in design.pictures_named(DRAWINGS / "twentytwentyfive"):
                (Path(pictures) / name).write_bytes(b"x")
            given = command.plan(self.WORDS + ["--pictures", pictures, "twentytwentyfive"])
            command.build(given, Path("/opt/research-web-hosting"), Path(work))
        said = [step for step, _, _ in steps]
        # After the pages and posts are in, before the site is saved: the plugin, the pictures, the design.
        order = [said.index(step) for step in ("finding the posts an earlier build loaded", "loading the posts", "putting Slow drift on the example site, from the host's kept packages",
                                               "giving the site bench.webp", "laying the design", "saving the finished site as plain files")]
        self.assertEqual(order, sorted(order))
        plugin = [words for step, words, user in steps if step.startswith("putting Slow drift")][0]
        self.assertEqual(plugin[1:], ["--put", "sooo-slow-drift", "--on", "theme-example.example.edu"])
        # An earlier build's pictures are taken off first, and only ones this build marked.
        self.assertEqual([words[-2:] for step, words, _ in steps if step.startswith("taking an earlier")], [["12", "--force"], ["13", "--force"]])
        marks = [words for step, words, _ in steps if step.startswith("marking ") and "meta" in words]
        self.assertEqual(len(marks), 4)
        self.assertTrue(all(command.PICTURE_MARK in words for words in marks))
        laid = [(words, user) for step, words, user in steps if step == "laying the design"][0]
        self.assertEqual(laid[1], "top_example", "as the site's own account, never root")
        self.assertEqual(laid[0][2], "eval-file")

    def test_a_picture_whose_address_is_not_the_example_sites_stops_it(self):
        self.assertIn('if not address.startswith("https://%s/" % given.site):', (EXAMPLES / "build").read_text())

    def test_the_posts_are_dated_as_if_the_newest_were_written_last_week(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / "2026-08-18-a.md").write_text("---\ndate: 2026-08-18 10:00\n---\n# A\n\nWritten on date: 2026-08-18, it says.\n")
            (folder / "2026-09-08-b.md").write_text("---\ndate: 2026-09-08\n---\n# B\n")
            self.assertEqual(command.fresh_dates(folder, datetime.date(2027, 3, 1)), 2)
            # import-posts holds a file's name to its header's date, so both move.
            self.assertEqual(sorted(path.name for path in folder.iterdir()), ["2027-02-02-a.md", "2027-02-23-b.md"])
            self.assertEqual((folder / "2027-02-23-b.md").read_text(), "---\ndate: 2027-02-23\n---\n# B\n")
            # The older one keeps its three weeks' distance and its time of day; its words are not touched.
            self.assertEqual((folder / "2027-02-02-a.md").read_text(), "---\ndate: 2027-02-02 10:00\n---\n# A\n\nWritten on date: 2026-08-18, it says.\n")
        posts = (REPO / "platform" / "bin" / "import-posts").read_text()
        self.assertIn("does not match the file name", posts, "the rule this follows")

    def test_a_later_days_build_takes_the_earlier_days_posts_off_and_no_others(self):
        asked = []

        def run(step, words, user=None, quiet=False):
            words = [str(word) for word in words]
            asked.append((step, words, user))
            if "list" in words:
                return "7 8 9\n"
            if "get" in words:
                return {"7": "2026-12-01-old\n", "8": "2027-02-23-b\n", "9": "\n"}[words[words.index("get") + 1]]
            return ""

        with tempfile.TemporaryDirectory() as folder, mock.patch.object(command, "run", run), contextlib.redirect_stdout(io.StringIO()):
            (Path(folder) / "2027-02-23-b.md").write_text("x")
            self.assertEqual(command.earlier_posts_cleared("top_example", "/home/top_example/public_html", folder), 1)
        gone = [words for step, words, _ in asked if "delete" in words]
        self.assertEqual([words[-2:] for words in gone], [["7", "--force"]], "this build's own stays, and so does a post nobody loaded")
        self.assertIn("--meta_key=%s" % command.POST_KEY, asked[0][1])
        self.assertTrue(all(user == "top_example" for _, _, user in asked))


class WhatTheLoaderMayDo(unittest.TestCase):
    """lay-design.php runs on the example site as its own account.  Read here; run on a host."""

    def test_it_runs_only_from_the_command_line_and_only_for_the_theme_the_site_is_on(self):
        self.assertIn("if ( ! defined( 'WP_CLI' ) || ! WP_CLI ) {\n\texit;\n}", LAY)
        self.assertIn("if ( $plan['theme'] !== $theme ) {", LAY)

    def test_it_reads_only_plain_files_in_the_folder_it_was_given(self):
        self.assertIn("$path = $folder . '/' . basename( (string) $name );", LAY)
        self.assertIn("is_link( $path )", LAY)

    def test_what_it_replaces_is_this_themes_and_no_other(self):
        saver = LAY[LAY.index("$save          = static function"):LAY.index("// 1. The site's styles.")]
        self.assertIn("'tax_query'      => $of_this_theme,", saver)
        self.assertIn("wp_set_post_terms( $id, $theme, 'wp_theme' );", saver)

    def test_the_styles_keep_the_themes_name_or_wordpress_starts_an_empty_record(self):
        self.assertIn("wp_set_post_terms( $held, $theme, 'wp_theme' );", LAY)

    def test_a_settings_file_sets_the_themes_own_options_and_nothing_else(self):
        self.assertIn("if ( 0 === strpos( (string) $name, $theme . '_' ) ) {", LAY)
        self.assertIn("if ( 0 === strpos( (string) $key, '_kad_post_' ) ) {", LAY)
        self.assertEqual(LAY.count("update_option("), 3, "the theme's own option, and the foot's two")

    def test_home_loses_what_an_earlier_theme_left_on_it(self):
        self.assertIn("delete_post_meta( $home_id, '_wp_page_template' );", LAY)

    def test_it_is_gpl_like_the_rest_of_what_runs_inside_wordpress(self):
        self.assertIn("License: GPL-2.0-or-later.", LAY)


if __name__ == "__main__":
    unittest.main()
