"""The fleet moves to a new WordPress release when the catalog says so, and a theme one person maintains is held at a version someone has read (fleet-update, new-site)."""

import copy
import importlib.machinery
import importlib.util
import json
import types
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
_loader = importlib.machinery.SourceFileLoader("fleet_update_for_release", str(PLATFORM / "bin" / "fleet-update"))
tool = importlib.util.module_from_spec(importlib.util.spec_from_loader("fleet_update_for_release", _loader))
_loader.exec_module(tool)

CATALOG = json.loads((PLATFORM / "catalog.json").read_text(encoding="utf-8"))
NEW_SITE = (PLATFORM / "bin" / "new-site").read_text(encoding="utf-8")
PAGE = (PLATFORM.parent / "playbook" / "catalog.md").read_text(encoding="utf-8")


def catalog(release="7.2", pin="1.6.6"):
    made = copy.deepcopy(CATALOG)
    if release is None:
        made["wordpress"].pop("release", None)
    else:
        made["wordpress"]["release"] = release
    for theme in made["themes"]:
        if theme["slug"] == "ollie":
            theme["pin"] = pin
    return made


def stock(wordpress="7.1.5", themes=(("twentytwentyfive", "1.5", "none"),), plugins=()):
    return {"wordpress": wordpress, "plugins": list(plugins),
            "themes": [{"name": name, "status": "active", "version": version, "update": update} for name, version, update in themes]}


class Site:
    def __init__(self, fail=()):
        self.asked, self.fail = [], set(fail)

    def wp(self, *command):
        self.asked.append(command)
        bad = command[:2] in self.fail
        return types.SimpleNamespace(returncode=1 if bad else 0, stdout="", stderr="Error: it did not go.\n" if bad else "")


class TheRelease(unittest.TestCase):
    def test_the_catalog_names_the_release_the_fleet_runs(self):
        self.assertEqual(tool.fleet_release(CATALOG)[0], CATALOG["wordpress"]["release"])
        self.assertRegex(CATALOG["wordpress"]["release"], r"\A\d+\.\d+\Z")

    def test_a_site_behind_it_is_moved_up_and_only_then_given_the_fixes(self):
        site = Site()
        self.assertEqual(tool.update(site, catalog(), stock("7.1.5")), [])
        self.assertEqual(site.asked[1], ("core", "update", "--version=7.2"))
        self.assertEqual(site.asked[2], ("core", "update", "--minor"))
        self.assertEqual(site.asked[3], ("core", "update-db"))

    def test_the_release_is_told_first_not_to_add_its_new_default_theme(self):
        """Seen on the first site tried: 7.2 put its new theme on the site, off the catalog's say and in nobody's use."""
        site = Site()
        tool.update(site, catalog(), stock("7.1.5"))
        self.assertEqual(site.asked[0], ("config", "set", "CORE_UPGRADE_SKIP_NEW_BUNDLED", "true", "--raw"))
        enforce = (PLATFORM / "bin" / "site-enforce").read_text(encoding="utf-8")
        self.assertIn("config get CORE_UPGRADE_SKIP_NEW_BUNDLED", enforce)
        self.assertIn("report 'an upgrade of WordPress could add a theme nobody chose'", enforce)
        self.assertIn("wp config set CORE_UPGRADE_SKIP_NEW_BUNDLED true --raw --quiet", NEW_SITE)

    def test_a_site_on_it_or_past_it_is_left_to_the_nightly_fixes(self):
        for has in ("7.2", "7.2.1", "7.3", "8.0.1"):
            site = Site()
            tool.update(site, catalog(), stock(has))
            self.assertEqual(site.asked[0], ("core", "update", "--minor"), has)
            self.assertNotIn(("core", "update", "--version=7.2"), site.asked, has)

    def test_never_to_a_release_the_catalog_did_not_name(self):
        """WordPress's own tool, asked for fixes only, never takes a new release.  The step that does names one."""
        for release in (None, "", "latest", "7", "7.2 --force", "7.2;x", 7.2, ["7.2"]):
            site = Site()
            tool.update(site, catalog(release), stock("7.1.5"))
            self.assertEqual([c for c in site.asked if c[:2] == ("core", "update")], [("core", "update", "--minor")], release)

    def test_a_version_that_cannot_be_read_moves_nothing(self):
        for has in ("", None, "unknown", "7.x"):
            self.assertIsNone(tool.behind_the_release(stock(has), catalog()), has)

    def test_it_is_listed_as_waiting_first(self):
        self.assertEqual(tool.pending(stock("7.1.5"), catalog())[0], ("WordPress", "7.1.5", "7.2"))
        self.assertEqual(tool.pending(stock("7.2.1"), catalog()), [])
        self.assertEqual(tool.pending(stock("7.1.5")), [], "asked without a catalog, as before")

    def test_a_release_that_did_not_go_is_a_failure_by_name(self):
        failures = tool.update(Site(fail=[("core", "update")]), catalog(), stock("7.1.5"))
        self.assertIn("WordPress 7.2: Error: it did not go.", failures)

    def test_the_canary_goes_first_and_a_site_that_stops_answering_stops_the_rest(self):
        source = (PLATFORM / "bin" / "fleet-update").read_text(encoding="utf-8")
        self.assertIn("failures = update(site, catalog, stock)", source)
        self.assertLess(source.index("for site in order_sites(sites, arguments.canary):"), source.index("failures = update(site, catalog, stock)"))
        self.assertIn('report["stopped"] = "%s stopped answering after its update; the remaining sites were not touched."', source)

    def test_a_new_site_starts_on_the_fleets_release_and_not_on_whatever_is_newest(self):
        self.assertIn("""fleet_release=$(jq -r '.wordpress.release // empty' "${CATALOG}")""", NEW_SITE)
        self.assertIn('wp core download --locale=en_US --version="${fleet_release}" --quiet', NEW_SITE)
        self.assertIn("wp core update --minor --quiet >/dev/null 2>&1 || true", NEW_SITE)


class AThemeHeldAtAVersionSomeoneHasRead(unittest.TestCase):
    OLLIE_AT = staticmethod(lambda version, update="none": stock("7.2", themes=(("ollie", version, update), ("twentytwentyfive", "1.5", "available"))))

    def test_the_catalog_has_one_and_says_which_version(self):
        self.assertEqual(tool.held_themes(CATALOG), {"ollie": next(t["pin"] for t in CATALOG["themes"] if t["slug"] == "ollie")})
        self.assertIn("reviewed", CATALOG["standings"])

    def test_the_nightly_update_of_themes_leaves_it_out(self):
        site = Site()
        tool.update(site, catalog(), self.OLLIE_AT("1.6.6", "available"))
        self.assertIn(("theme", "update", "--all", "--exclude=ollie"), site.asked)
        self.assertEqual([c for c in site.asked if c[:3] == ("theme", "update", "ollie")], [], "a release nobody has read is not taken")

    def test_when_the_version_in_the_catalog_moves_the_fleet_takes_exactly_that_one(self):
        site = Site()
        tool.update(site, catalog(pin="1.6.7"), self.OLLIE_AT("1.6.6", "available"))
        self.assertEqual(site.asked[-1], ("theme", "update", "ollie", "--version=1.6.7"))
        self.assertIn(("theme", "ollie", "1.6.7"), tool.pending(self.OLLIE_AT("1.6.6", "available"), catalog(pin="1.6.7")))

    def test_a_copy_ahead_of_it_is_said_and_not_moved_back(self):
        """An older version may be the one with the hole."""
        site = Site()
        tool.update(site, catalog(), self.OLLIE_AT("1.7.0"))
        self.assertEqual([c for c in site.asked if c[:3] == ("theme", "update", "ollie")], [])
        found = tool.concerns(dict(self.OLLIE_AT("1.7.0"), administrators=["platform-support"]), catalog(), "2026-12-09")
        self.assertIn("theme ahead of the version that has been read (1.6.6): ollie", found)

    def test_a_release_waiting_to_be_read_is_said_calmly_and_is_not_waiting_to_be_installed(self):
        held = self.OLLIE_AT("1.6.6", "available")
        self.assertEqual(tool.held_lines(held, catalog()), ["theme held at 1.6.6, the version that has been read: ollie has a newer release waiting to be read"])
        self.assertEqual([item for item in tool.pending(held, catalog()) if item[1] == "ollie"], [])
        self.assertEqual(tool.held_lines(self.OLLIE_AT("1.6.6"), catalog()), [])
        report = {"when": "x", "sites": [dict(held, domain="lab.example.edu", administrators=["a"], concerns=[], held=tool.held_lines(held, catalog()))]}
        self.assertIn("  held      theme held at 1.6.6", tool.render(report))

    def test_a_pin_that_is_not_a_plain_version_holds_nothing_and_asks_for_nothing(self):
        for odd in (None, "", "latest", "1.6.6 --force", "1.6.6;x", 1.6):
            self.assertEqual(tool.held_themes(catalog(pin=odd)), {}, odd)

    def test_without_one_every_theme_is_updated_as_before(self):
        made = catalog()
        made["themes"] = [theme for theme in made["themes"] if theme["slug"] != "ollie"]
        site = Site()
        tool.update(site, made, stock("7.2"))
        self.assertIn(("theme", "update", "--all"), site.asked)

    def test_a_new_site_given_it_is_installed_at_that_version(self):
        self.assertIn("""select(.slug == $slug and .standing == "reviewed") | .pin // empty""", NEW_SITE)
        self.assertIn('wp theme install "${theme}" --version="${theme_pin}" --activate --quiet', NEW_SITE)

    def test_the_page_says_how_it_works(self):
        for said in ('**A theme with the standing "reviewed"**', "the nightly update leaves it there", "as `held`", "Only then is the version in the catalog moved"):
            self.assertIn(said, PAGE)


class AThemeAheadOfTheDirectory(unittest.TestCase):
    """Seen moving the first host: 7.2 carries Twenty Twenty-Five 1.6, the directory lists 1.5, and "update every theme" failed."""

    AHEAD = staticmethod(lambda name: stock("7.2", themes=((name, "1.6", "version higher than expected"),)))

    def test_it_is_left_out_of_the_asking_so_nothing_fails(self):
        site = Site()
        self.assertEqual(tool.update(site, catalog(), self.AHEAD("twentytwentyfive")), [])
        self.assertIn(("theme", "update", "--all", "--exclude=ollie,twentytwentyfive"), site.asked)

    def test_wordpresss_own_is_said_calmly(self):
        held = self.AHEAD("twentytwentyfive")
        self.assertEqual(tool.held_lines(held, catalog()),
                         ["theme newer than WordPress.org lists yet, and WordPress's own: twentytwentyfive 1.6; there is nothing to update it to"])
        self.assertEqual(tool.concerns(dict(held, administrators=["a"]), catalog(), "2026-12-09"), [])

    def test_anyone_elses_is_a_thing_to_look_at(self):
        found = tool.concerns(dict(self.AHEAD("extendable"), administrators=["a"]), catalog(), "2026-12-09")
        self.assertIn("theme at a version WordPress.org does not list: extendable", found)
        self.assertEqual(tool.held_lines(self.AHEAD("extendable"), catalog()), [])

    def test_a_folder_named_to_leave_other_themes_out_is_not_passed_on(self):
        """A site names its own folders, and this list is handed to a command."""
        for name in ("x,twentytwentyfive", "--all", "a b", "", "UPPER", None):
            made = stock("7.2", themes=(("twentytwentyfive", "1.5", "available"),))
            made["themes"].append({"name": name, "status": "inactive", "version": "9", "update": "version higher than expected"})
            self.assertEqual(tool.ahead_themes(made), [], name)


class TheSettingsFileIsChangedInTheOpen(unittest.TestCase):
    """Seen the same night: the platform set one constant on every site, and every site reported a change nobody had made."""

    def test_the_nightly_update_says_the_change_was_its_own(self):
        source = (PLATFORM / "bin" / "fleet-update").read_text(encoding="utf-8")
        self.assertIn('result = change_settings(site, *command) if command[:2] == ("config", "set") else site.wp(*command)', source)
        change = source[source.index("def change_settings("):source.index("def pending(")]
        self.assertLess(change.index("house.settings_print("), change.index("result = site.wp(*command)"))
        self.assertLess(change.index("result = site.wp(*command)"), change.index("house.accept("))

    def test_so_does_the_rules_check_for_both_constants_it_keeps(self):
        enforce = (PLATFORM / "bin" / "site-enforce").read_text(encoding="utf-8")
        helper = enforce[enforce.index("set_in_settings() {"):enforce.index("enforce_site() {")]
        self.assertLess(helper.index('house-check" --settings "${domain}"'), helper.index('config set "${name}" true --raw --quiet'))
        self.assertIn('house-check" --accept "${domain}" --was "${was}"', helper)
        for name in ("DISALLOW_FILE_MODS", "CORE_UPGRADE_SKIP_NEW_BUNDLED"):
            self.assertIn('set_in_settings "${domain}" "${site_user}" "${web_root}" %s ||' % name, enforce)

    def test_a_change_is_only_accepted_from_what_was_remembered(self):
        """So a tool cannot bless a change somebody else made first."""
        check = (PLATFORM / "bin" / "house-check").read_text(encoding="utf-8")
        self.assertIn('if arguments[0] == "--settings":', check)
        self.assertIn("if before is not None and before != was:\n        return False", check)


class WhatLeftTheList(unittest.TestCase):
    def test_the_two_are_gone_and_the_reason_is_kept(self):
        slugs = {theme["slug"] for theme in CATALOG["themes"]}
        declined = {entry["slug"]: entry for entry in CATALOG["considered_and_declined"]}
        for gone in ("astra", "generatepress"):
            self.assertNotIn(gone, slugs)
            self.assertEqual(declined[gone]["need"], "theme")
            self.assertTrue(declined[gone]["reason"])

    def test_wordpresss_own_themes_are_measured_against_the_release_they_ship_with(self):
        self.assertIn("WordPress's own themes follow WordPress's release cycle", PAGE)


if __name__ == "__main__":
    unittest.main()


class TheTimeASiteKeeps(unittest.TestCase):
    """Asked by a group's own editor: a post written in the evening was dated tomorrow."""

    PREPARE = (PLATFORM / "bin" / "host-prepare").read_text(encoding="utf-8")
    ENFORCE = (PLATFORM / "bin" / "site-enforce").read_text(encoding="utf-8")

    def test_the_host_is_told_once_and_remembers(self):
        self.assertIn("--timezone) site_timezone=${2:?--timezone needs a time zone, as in America/New_York, or the word none}; shift 2 ;;", self.PREPARE)
        self.assertIn("site_timezone=${SITE_TIMEZONE}", self.PREPARE)
        self.assertIn("SITE_TIMEZONE='${site_timezone}'", self.PREPARE)

    def test_only_a_zone_the_host_itself_knows_in_the_shape_of_one(self):
        self.assertIn('[[ ! -f "/usr/share/zoneinfo/${site_timezone}" ]]', self.PREPARE)
        import re
        shape = re.compile(r"^[A-Z][A-Za-z_]+(/[A-Z][A-Za-z0-9_+-]+){1,2}$")
        for zone in ("America/New_York", "Europe/London", "America/Argentina/Buenos_Aires", "Etc/GMT+5"):
            self.assertTrue(shape.match(zone), zone)
        for never in ("UTC", "../../etc/passwd", "America/New_York; rm", "america/new_york", "America/", "/etc/passwd", "America/New York", ""):
            self.assertIsNone(shape.match(never), never)

    def test_a_new_site_is_given_it(self):
        self.assertIn('wp option update timezone_string "${site_timezone}" --quiet', NEW_SITE)

    def test_a_site_never_given_one_gets_it_and_a_site_somebody_set_is_left_alone(self):
        block = self.ENFORCE[self.ENFORCE.index("# --- a site that has never been given a time zone"):self.ENFORCE.index("# --- a new release of WordPress adds no theme")]
        self.assertIn('if [[ -z "${zone}" && ( -z "${offset}" || "${offset}" == 0 ) ]]; then', block)
        self.assertIn("report \"the site had no time zone, so its dates were in UTC\"", block)
        self.assertLess(block.index("if (( ! check_only )); then"), block.index('option update timezone_string "${SITE_TIMEZONE}"'))
