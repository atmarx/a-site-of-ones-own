"""The hosting team switches a site to another theme from the catalog when its owners ask (site-theme)."""

import importlib.machinery
import importlib.util
import json
import tempfile
import types
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
_loader = importlib.machinery.SourceFileLoader("site_theme", str(PLATFORM / "bin" / "site-theme"))
tool = importlib.util.module_from_spec(importlib.util.spec_from_loader("site_theme", _loader))
_loader.exec_module(tool)

CATALOG = json.loads((PLATFORM / "catalog.json").read_text(encoding="utf-8"))
LAB = "lab.chem.example.edu"


class Site:
    """Stands in for WordPress's command line on one site: remembers what was asked and which themes are there."""

    def __init__(self, on="twentytwentyfive", installed=None, fail=(), wordpress=True):
        self.on, self.installed = on, set(installed or [on])
        self.fail, self.wordpress, self.asked = set(fail), wordpress, []

    def __call__(self, user, root, *command, environment=None):
        self.asked.append(command)
        if command[:1] == ("eval",) and "RWH_FOOTER" in environment:
            return types.SimpleNamespace(returncode=0, stdout="laid\n", stderr="")
        if command[:1] == ("eval",) and "RWH_SETTINGS" in environment:
            return types.SimpleNamespace(returncode=0, stdout="".join("laid %s\n" % name for name in json.loads(environment["RWH_SETTINGS"])), stderr="")
        if command[:1] == ("eval",):
            pairs = json.loads(environment["RWH_TEMPLATES"])
            return types.SimpleNamespace(returncode=0, stdout="".join("laid %s %s\n" % pair for pair in pairs.items()), stderr="")
        done = lambda code=0, out="", err="": types.SimpleNamespace(returncode=code, stdout=out, stderr=err)  # noqa: E731
        if command[:2] in self.fail:
            return done(1, err="Error: it did not go.\n")
        if command == ("core", "is-installed"):
            return done(0 if self.wordpress else 1)
        if command[:2] == ("theme", "list"):
            return done(0, self.on + "\n")
        if command[:2] == ("theme", "is-installed"):
            return done(0 if command[2] in self.installed else 1)
        if command[:2] == ("theme", "install"):
            self.installed.add(command[2])
        if command[:2] == ("theme", "activate"):
            self.on = command[2]
        if command[:2] == ("theme", "delete"):
            self.installed.discard(command[2])
        return done()


class Switching(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = folder.name
        (Path(self.root) / "wp-config.php").write_text("<?php\n", encoding="utf-8")
        self.said = []

    def switch(self, site, wanted, off=None, catalog=CATALOG):
        return tool.switch(LAB, "chem_lab", self.root, wanted, catalog, {} if off is None else off, wp=site, say=self.said.append)

    def test_a_catalog_theme_is_installed_and_made_the_sites(self):
        site = Site()
        status, done = self.switch(site, "twentytwentyfour")
        self.assertEqual((status, done), (0, {"site": LAB, "to": "twentytwentyfour", "from": "twentytwentyfive"}))
        self.assertIn(("theme", "install", "twentytwentyfour"), site.asked)
        self.assertEqual(site.on, "twentytwentyfour")
        self.assertIn("Its pages and their words are as they were.", " ".join(self.said))

    def test_only_a_catalog_theme(self):
        for never in ("astra", "generatepress", "hello-elementor", "twentytwenty"):
            site = Site()
            status, done = self.switch(site, never)
            self.assertEqual((status, done), (1, None), never)
            self.assertEqual([c for c in site.asked if c[:2] in (("theme", "install"), ("theme", "activate"))], [], never)
        self.assertIn("is not a theme in the catalog", self.said[0])

    def test_one_held_at_a_read_version_goes_on_at_that_version(self):
        site = Site()
        self.switch(site, "ollie")
        pin = next(theme["pin"] for theme in CATALOG["themes"] if theme["slug"] == "ollie")
        self.assertIn(("theme", "install", "ollie", "--version=%s" % pin), site.asked)

    def test_and_is_refused_if_the_catalog_does_not_say_which_version(self):
        """Never the newest of something nobody has read."""
        for odd in (None, "", "latest", "1.6.6 --force"):
            made = json.loads(json.dumps(CATALOG))
            for theme in made["themes"]:
                if theme["slug"] == "ollie":
                    theme["pin"] = odd
            site = Site()
            self.assertEqual(self.switch(site, "ollie", catalog=made), (1, None), odd)
            self.assertEqual([c for c in site.asked if c[:2] == ("theme", "install")], [], odd)

    def test_and_if_the_version_held_is_not_the_version_the_catalog_says_was_read(self):
        """From review: the entry carries who read it, when, and the print of what was read; moving the pin alone is not a reading."""
        made = json.loads(json.dumps(CATALOG))
        for theme in made["themes"]:
            if theme["slug"] == "ollie":
                theme["pin"] = "1.6.7"
        site = Site()
        self.assertEqual(self.switch(site, "ollie", catalog=made), (1, None))
        self.assertIn("does not say that version has been read", self.said[0])
        self.assertEqual([c for c in site.asked if c[:2] == ("theme", "install")], [])

    def test_the_catalog_says_who_read_it_when_and_the_print_of_what(self):
        entry = next(theme for theme in CATALOG["themes"] if theme["slug"] == "ollie")
        self.assertEqual(entry["read"]["version"], entry["pin"])
        self.assertRegex(entry["read"]["sha256"], r"\A[0-9a-f]{64}\Z")
        self.assertRegex(entry["read"]["on"], r"\A\d{4}-\d\d-\d\d\Z")
        self.assertTrue(entry["read"]["by"])

    def test_one_switched_off_for_the_whole_host_is_refused(self):
        site = Site()
        self.assertEqual(self.switch(site, "kadence", off={"kadence": "a hole, no fix yet"}), (1, None))
        self.assertEqual(site.on, "twentytwentyfive")
        self.assertIn("switched off on every site", self.said[0])

    def test_the_theme_it_was_on_goes_and_the_default_stays(self):
        site = Site(on="kadence", installed={"kadence", "twentytwentyfive"})
        self.switch(site, "extendable")
        self.assertEqual(site.installed, {"extendable", "twentytwentyfive"})
        site = Site()
        self.switch(site, "extendable")
        self.assertEqual(site.installed, {"extendable", "twentytwentyfive"}, "the default is what a site falls back to")

    def test_a_site_without_the_default_gets_it_back(self):
        site = Site(on="kadence", installed={"kadence"})
        self.switch(site, "extendable")
        self.assertIn("twentytwentyfive", site.installed)

    def test_already_on_it_changes_nothing(self):
        site = Site(on="extendable", installed={"extendable", "twentytwentyfive"})
        self.assertEqual(self.switch(site, "extendable"), (0, None))
        self.assertEqual([c for c in site.asked if c[0] == "theme" and c[1] not in ("list",)], [])

    def test_a_theme_that_will_not_install_leaves_the_site_as_it_was(self):
        site = Site(fail=[("theme", "install")])
        self.assertEqual(self.switch(site, "extendable"), (1, None))
        self.assertEqual(site.on, "twentytwentyfive")
        self.assertIn("nothing was changed", self.said[0])

    def test_one_that_will_not_activate_is_said_and_the_old_theme_is_not_removed(self):
        site = Site(on="kadence", installed={"kadence", "twentytwentyfive"}, fail=[("theme", "activate")])
        self.assertEqual(self.switch(site, "extendable"), (1, None))
        self.assertIn("kadence", site.installed)
        self.assertIn("It is still on kadence", self.said[0])

    def test_asked_with_no_theme_it_says_which_and_lists_the_catalogs(self):
        site = Site()
        self.assertEqual(self.switch(site, None), (0, None))
        self.assertIn("is on Twenty Twenty-Five", self.said[0])
        self.assertIn("ollie", self.said[2])
        self.assertEqual([c for c in site.asked if c[:2] in (("theme", "install"), ("theme", "activate"), ("theme", "delete"))], [])

    def test_a_site_of_files_has_no_theme(self):
        (Path(self.root) / "wp-config.php").unlink()
        (Path(self.root) / "index.html").write_text("<h1>x</h1>", encoding="utf-8")
        site = Site(wordpress=False)
        self.assertEqual(self.switch(site, "extendable"), (1, None))
        self.assertIn("has no WordPress in it", self.said[0])

    def test_a_reason_printed_in_colour_is_said_plainly(self):
        done = types.SimpleNamespace(stderr="\x1b[31;1mError:\x1b[0m No such theme.\n", stdout="")
        self.assertEqual(tool.last_line(done), "Error: No such theme.")


class WhatAThemeGetsWrongAsItComes(unittest.TestCase):
    """Seen by eye on three catalog themes: a stranger's sales page where a group's news should be, and pages drawn with no title."""

    def lay(self, entry, answer, code=0):
        asked, said = [], []

        def wp(user, root, *command, environment=None):
            asked.append((command, environment))
            return types.SimpleNamespace(returncode=code, stdout=answer, stderr="")
        return tool.lay_templates("u", "/r", entry, wp, said.append), asked, said

    def test_the_catalog_holds_the_pairs_and_says_why(self):
        pairs = {theme["slug"]: theme.get("templates") for theme in CATALOG["themes"] if theme.get("templates")}
        self.assertEqual(pairs, {"twentytwentyfour": {"home": "index"}, "twentytwentythree": {"home": "index"}, "extendable": {"page": "page-with-title"}})
        for theme in CATALOG["themes"]:
            if theme.get("templates"):
                self.assertTrue(theme.get("templates_why"), theme["slug"])

    def test_the_pairs_are_handed_over_beside_the_command_and_never_inside_it(self):
        well, asked, said = self.lay({"templates": {"home": "index"}}, "laid home index\n")
        self.assertTrue(well)
        command, environment = asked[0]
        self.assertEqual(command[0], "eval")
        self.assertEqual(json.loads(environment["RWH_TEMPLATES"]), {"home": "index"})
        self.assertNotIn("index", command[1].split("getenv")[0])
        self.assertIn('now has the words of the theme\'s own "index"', said[0])

    def test_only_plain_names_are_handed_over(self):
        for odd in ({"home": "../index"}, {"ho me": "index"}, {"home": 7}, {"home": "index; rm"}, "home", None, ["home"]):
            self.assertEqual(tool.template_pairs({"templates": odd}), {}, odd)
        well, asked, _ = self.lay({"templates": {"home": "../../wp-config"}}, "")
        self.assertTrue(well)
        self.assertEqual(asked, [], "nothing to lay, so the site is not asked")

    def test_a_theme_with_nothing_wrong_asks_the_site_nothing(self):
        well, asked, _ = self.lay({"slug": "twentytwentyfive"}, "")
        self.assertEqual((well, asked), (True, []))

    def test_one_changed_by_hand_since_is_left_and_said(self):
        well, _, said = self.lay({"templates": {"home": "index"}}, "kept home index\n")
        self.assertTrue(well)
        self.assertIn("changed by hand since, and was left as it is", said[0])

    def test_already_in_place_says_nothing(self):
        well, _, said = self.lay({"templates": {"home": "index"}}, "same home index\n")
        self.assertEqual((well, said), (True, []))

    def test_one_that_did_not_go_is_said_and_the_site_still_stands(self):
        for answer, code in (("missing home index\n", 0), ("failed home index\n", 0), ("", 0), ("laid home index\n", 1), ("laid home other\n", 0)):
            well, _, said = self.lay({"templates": {"home": "index"}}, answer, code)
            self.assertFalse(well, (answer, code))
            self.assertIn("could not be given the words", said[0])

    def test_what_is_written_is_what_the_editor_would_have_saved(self):
        php = tool.LAY_TEMPLATES
        self.assertIn("get_block_template( $theme . '//' . $from, 'wp_template' )", php)
        self.assertIn("'theme' !== $source->source", php, "the words come from the theme's own file, never from a record on the site")
        self.assertIn("wp_set_object_terms( $id, $theme, 'wp_theme' );", php, "without the theme's label WordPress never finds the record again")
        self.assertIn("$from !== get_post_meta( $there[0]->ID, $mark, true )", php, "only one this put there is put back")

    def test_a_record_is_looked_for_as_one_of_this_themes_and_never_taken_from_another(self):
        # Seen on the reference host: asked for by `name`, the query forgot the theme, and one record was
        # handed from theme to theme as a site was switched.
        for php in (tool.LAY_TEMPLATES, tool.LAY_FOOTER):
            self.assertNotIn("'name'  ", php)
            self.assertNotRegex(php, r"'name'\s+=> (\$to|'footer')")
            self.assertIn("'post_name__in'", php)
            self.assertIn("'tax_query'      => array( array( 'taxonomy' => 'wp_theme', 'field' => 'name', 'terms' => $theme ) )", php)

    def test_a_site_switched_gets_it_and_so_does_one_already_there_and_a_new_one(self):
        source = (PLATFORM / "bin" / "site-theme").read_text(encoding="utf-8")
        self.assertIn("return (0 if lay_all(user, root, themes[wanted], wp, say) else 1), None", source)
        self.assertIn("lay_all(user, root, themes[wanted], wp, say)\n    say(\"Its pages and their words are as they were.", source)
        self.assertIn("    templates = lay_templates(user, root, entry, wp, say)\n", source)
        new_site = (PLATFORM / "bin" / "new-site").read_text(encoding="utf-8")
        self.assertIn('"${PLATFORM_DIR}/bin/site-theme" "${domain}" "${theme}" >/dev/null 2>&1 || true', new_site)


class ThePlainFooter(unittest.TestCase):
    """Every block theme's own footer links somewhere that is not the group's.  The plain one takes its place, once."""

    WORDS = "<!-- wp:site-title /-->\n"

    def lay(self, answer, code=0, words=WORDS):
        asked, said = [], []

        def wp(user, root, *command, environment=None):
            asked.append((command, environment))
            return types.SimpleNamespace(returncode=code, stdout=answer, stderr="")
        return tool.lay_footer("u", "/r", wp, said.append, words), asked, said

    def test_the_host_holds_the_footer_as_it_was_drawn(self):
        drawn = (PLATFORM.parent / "design" / "themes" / "footer.html").read_bytes()
        self.assertEqual((PLATFORM / "themes" / "footer.html").read_bytes(), drawn, "change design/themes/footer.html first, then copy it")
        self.assertEqual(tool.footer_words(), drawn.decode("utf-8"))

    def test_the_words_are_handed_over_beside_the_command_and_never_inside_it(self):
        well, asked, said = self.lay("laid\n")
        self.assertTrue(well)
        command, environment = asked[0]
        self.assertEqual((command[0], environment), ("eval", {"RWH_FOOTER": self.WORDS}))
        self.assertNotIn("site-title", command[1])
        self.assertIn("Its footer is now the plain one", said[0])

    def test_one_changed_by_hand_is_left_and_said(self):
        well, _, said = self.lay("kept\n")
        self.assertTrue(well)
        self.assertEqual(said, ["Its footer has been changed by hand, and was left as it is."])

    def test_already_in_place_or_a_theme_with_no_such_part_says_nothing(self):
        for answer in ("same\n", "none\n"):
            self.assertEqual(self.lay(answer)[::2], (True, []), answer)

    def test_one_that_did_not_go_is_said_and_the_site_still_stands(self):
        for answer, code in (("failed\n", 0), ("", 0), ("laid\n", 1), ("Warning: something\n", 0)):
            well, _, said = self.lay(answer, code)
            self.assertFalse(well, (answer, code))
            self.assertIn("could not be made the plain one", said[0])

    def test_a_host_without_the_file_is_said_and_the_site_is_not_asked(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertIsNone(tool.footer_words(Path(folder) / "footer.html"))
            for odd in ("", "   \n", "<?php echo 1;", "<SCRIPT>x</script>", "x" * 9000):
                (Path(folder) / "footer.html").write_text(odd, encoding="utf-8")
                self.assertIsNone(tool.footer_words(Path(folder) / "footer.html"), odd[:20])

    def test_only_the_themes_own_footer_or_one_this_laid_and_nobody_changed_is_replaced(self):
        php = tool.LAY_FOOTER
        self.assertIn("wp_is_block_theme()", php)
        self.assertIn("get_block_template( $theme . '//footer', 'wp_template_part' )", php)
        self.assertIn("hash( 'sha256', $there[0]->post_content ) !== get_post_meta( $there[0]->ID, $mark, true )", php,
                      "a footer whose words no longer match the print kept beside them has been edited, and is theirs")
        self.assertLess(php.index("echo \"kept"), php.index("wp_update_post"))
        self.assertIn("update_post_meta( $id, $mark, hash( 'sha256', $saved ) );", php, "the print is of what was saved, not of what was sent")
        self.assertIn("wp_set_object_terms( $id, $theme, 'wp_theme' );", php)
        self.assertIn("wp_set_object_terms( $id, 'footer', 'wp_template_part_area' );", php)


class AThemesOwnSettings(unittest.TestCase):
    """A theme not made of blocks keeps its footer's credit in a setting.  The catalog holds what it should say."""

    def lay(self, entry, answer, code=0):
        asked, said = [], []

        def wp(user, root, *command, environment=None):
            asked.append((command, environment))
            return types.SimpleNamespace(returncode=code, stdout=answer, stderr="")
        return tool.lay_settings("u", "/r", entry, wp, said.append), asked, said

    def test_the_catalog_holds_one_and_says_why(self):
        held = {theme["slug"]: theme["settings"] for theme in CATALOG["themes"] if "settings" in theme}
        self.assertEqual(held, {"kadence": {"footer_html_content": "{copyright} {year} {site-title}"}})
        kadence = next(theme for theme in CATALOG["themes"] if theme["slug"] == "kadence")
        self.assertGreater(len(kadence["settings_why"]), 40)
        self.assertNotIn("theme-credit", kadence["settings"]["footer_html_content"])

    def test_handed_over_beside_the_command_and_said_with_the_catalogs_reason(self):
        entry = {"settings": {"footer_html_content": "{year}"}, "settings_why": "Because."}
        well, asked, said = self.lay(entry, "laid footer_html_content\n")
        self.assertTrue(well)
        self.assertEqual(json.loads(asked[0][1]["RWH_SETTINGS"]), {"footer_html_content": "{year}"})
        self.assertNotIn("footer_html_content", asked[0][0][1])
        self.assertEqual(said, ['Its "footer_html_content" setting is now the catalog\'s.  Because.'])

    def test_only_plain_names_and_plain_text(self):
        for odd in ({"a b": "x"}, {"a": 7}, {"a": "<a href>"}, {"A": "x"}, {"a": "x" * 401}, "a", None, ["a"]):
            self.assertEqual(tool.setting_pairs({"settings": odd}), {}, odd)
        self.assertEqual(self.lay({"slug": "ollie"}, "")[:2], (True, []))

    def test_one_chosen_by_hand_is_left_and_one_in_place_says_nothing(self):
        entry = {"settings": {"a_b": "x"}}
        self.assertEqual(self.lay(entry, "kept a_b\n")[::2], (True, ['Its "a_b" setting has been chosen by hand, and was left as it is.']))
        self.assertEqual(self.lay(entry, "same a_b\n")[::2], (True, []))

    def test_one_that_did_not_go_is_said(self):
        for answer, code in (("failed a_b\n", 0), ("", 0), ("laid a_b\n", 1), ("laid other\n", 0)):
            well, _, said = self.lay({"settings": {"a_b": "x"}}, answer, code)
            self.assertFalse(well, (answer, code))

    def test_never_over_a_value_somebody_chose(self):
        php = tool.LAY_SETTINGS
        self.assertIn("} elseif ( null !== $now && $now !== $laid ) {\n\t\techo \"kept $name", php)
        self.assertLess(php.index('echo "kept'), php.index("set_theme_mod"))


class TheCommand(unittest.TestCase):
    SOURCE = (PLATFORM / "bin" / "site-theme").read_text(encoding="utf-8")

    def test_the_site_is_asked_as_its_own_account_and_never_as_root(self):
        self.assertIn('["runuser", "-u", user, "--", WP, "--path=%s" % root, *arguments]', self.SOURCE)

    def test_a_name_is_taken_only_in_the_shape_of_one(self):
        for never in ("--all", "a b", "../x", "UPPER", "x;y", ""):
            self.assertIsNone(tool.SLUG.match(never), never)

    def test_a_switch_is_written_down_with_who_made_it(self):
        with tempfile.TemporaryDirectory() as folder:
            log = Path(folder) / "log" / "theme.log"
            tool.record({"site": LAB, "to": "ollie", "from": "twentytwentyfive"}, log)
            line = json.loads(log.read_text(encoding="utf-8"))
            self.assertEqual((line["site"], line["to"], line["from"]), (LAB, "ollie", "twentytwentyfive"))
            self.assertIn("by", line)
            self.assertRegex(line["time"], r"\A\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ\Z")

    def test_the_runbook_says_how(self):
        runbook = (PLATFORM.parent / "playbook" / "runbook.md").read_text(encoding="utf-8")
        self.assertIn("sudo site-theme lab.unit.example.edu twentytwentyfour", runbook)


if __name__ == "__main__":
    unittest.main()
