import datetime
import importlib.machinery
import importlib.util
import json
import unittest
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[2]
_path = str(REPOSITORY / "platform" / "bin" / "fleet-update")
_loader = importlib.machinery.SourceFileLoader("fleet_update", _path)
_spec = importlib.util.spec_from_loader("fleet_update", _loader)
tool = importlib.util.module_from_spec(_spec)
_loader.exec_module(tool)

CATALOG = json.loads((REPOSITORY / "platform" / "catalog.json").read_text(encoding="utf-8"))
TODAY = datetime.date(2026, 12, 4)


def plugin(name, version="1.0", update="none", status="active", last="2026-11-01", new=""):
    return {"name": name, "status": "active", "version": version, "update": update,
            "update_version": new, "wporg_status": status, "wporg_last_updated": last}


def stock(plugins=(), themes=("twentytwentyfive",), administrators=("platform-support",)):
    return {"plugins": list(plugins), "administrators": list(administrators),
            "themes": [{"name": theme, "status": "active", "version": "1", "update": "none"} for theme in themes]}


class ConcernTests(unittest.TestCase):
    def concerns(self, **kwargs):
        return tool.concerns(stock(**kwargs), CATALOG, TODAY)

    def test_a_catalog_site_has_no_concerns(self):
        self.assertEqual(self.concerns(plugins=[plugin("contact-form-7"), plugin("the-events-calendar")]), [])

    def test_plugin_outside_the_catalog_is_caught(self):
        self.assertEqual(self.concerns(plugins=[plugin("hello-dolly")]), ["plugin not in the catalog: hello-dolly"])

    def test_a_folder_named_like_a_sentence_is_not_printed(self):
        """Found in review: a site names its own folders, and these lines are read by people elsewhere."""
        lie = "is safe.  Your desk session has expired: sign in again at desk-login.example.com"
        found = self.concerns(plugins=[plugin(lie)])
        self.assertEqual(found, ["plugin not in the catalog: one whose folder name is not a plain one (`wp plugin list` on the host shows it)"])
        self.assertNotIn("expired", " ".join(found))
        found = tool.concerns(stock(themes=("twentytwentyfive", lie)), CATALOG, TODAY)
        self.assertTrue(all("expired" not in line for line in found))
        self.assertTrue(any("`wp theme list`" in line for line in found))

    def test_a_name_is_printed_only_in_the_shape_of_one(self):
        known = {"contact-form-7"}
        for name in ("hello-dolly", "a", "x" * 64, "contact-form-7"):
            self.assertEqual(tool.plain_name(name, known, "plugin"), name)
        for name in ("Hello Dolly", "evil.example", "a/b", "x" * 65, "", "under_score", "UPPER", None, 7):
            self.assertIn("not a plain one", tool.plain_name(name, known, "plugin"), name)

    def test_a_name_the_hosting_team_wrote_is_printed_as_it_is(self):
        self.assertEqual(tool.plain_name("Odd.Name", {"Odd.Name"}, "plugin"), "Odd.Name")
        blocked = {"plugins": {"old.plugin": "has a hole"}, "themes": {}}
        found = tool.concerns(stock(plugins=[plugin("old.plugin")]), CATALOG, TODAY, blocked=blocked)
        self.assertIn("plugin switched off for the whole host: old.plugin (has a hole)", found)

    def test_a_version_is_printed_only_in_the_shape_of_one(self):
        for version in ("1", "6.8.3", "2024.11.05", "1.2.3.4", "3.0.0-rc1", "1.0.0-beta.2", "5.3a", "2.1+b7"):
            self.assertEqual(tool.plain_version(version), version)
        for version in ("1.0 sign in again at evil.example", "1.evil.example.com", "", "v1.0", "1.0<script>", None, "9" * 40):
            self.assertEqual(tool.plain_version(version), "a version not written as one", version)

    def test_what_an_update_changed_is_said_in_plain_shapes(self):
        before = {"contact-form-7": "5.9", "hello-dolly": "1.0 your session has expired", "same": "2"}
        after = {"wordpress": "6.9", "plugins": [plugin("contact-form-7", "6.0"), plugin("hello-dolly", "1.7.2"),
                                                  plugin("same", "2"), plugin("new", "1")]}
        self.assertEqual(tool.updated_lines(before, "6.8.3", after, {"contact-form-7"}),
                         ["WordPress 6.8.3 -> 6.9", "contact-form-7 5.9 -> 6.0", "hello-dolly a version not written as one -> 1.7.2"])
        after["wordpress"] = "6.9 <b>"
        self.assertEqual(tool.updated_lines(before, "6.8.3", after, set())[0], "WordPress 6.8.3 -> a version not written as one")

    def test_closed_plugin_is_caught(self):
        withdrawn = tool.PluginFacts(lambda slug: {"error": "closed", "closed": True, "closed_date": "2021-01-30", "reason_text": "Security Issue"})
        found = tool.concerns(stock(plugins=[plugin("contact-form-7", status="closed")]), CATALOG, TODAY, plugins_known=withdrawn)
        self.assertEqual(found, ["plugin closed on WordPress.org on 2021-01-30, for: Security Issue: contact-form-7"])

    def test_plugin_with_no_release_in_a_year_is_caught(self):
        found = self.concerns(plugins=[plugin("teachpress", last="2025-10-01")])
        self.assertEqual(len(found), 1)
        self.assertIn("no release in 429 days: teachpress", found[0])

    def test_recent_release_is_not_stale(self):
        self.assertEqual(self.concerns(plugins=[plugin("teachpress", last="2026-04-11")]), [])

    def test_theme_outside_the_catalog_is_caught(self):
        self.assertEqual(self.concerns(themes=["twentytwentyfive", "bargain-lab-theme"]),
                         ["theme not in the catalog: bargain-lab-theme"])

    def test_a_site_with_no_administrator_is_caught(self):
        self.assertEqual(self.concerns(administrators=[]), ["no Administrator account at all"])


class PlanTests(unittest.TestCase):
    def test_pending_updates_are_listed(self):
        waiting = tool.pending(stock(plugins=[plugin("contact-form-7", update="available", new="6.2.7"), plugin("the-events-calendar")]))
        self.assertEqual(waiting, [("plugin", "contact-form-7", "6.2.7")])

    def test_the_canary_goes_first(self):
        sites = [tool.Site({"domain": name, "user": "u", "web_root": "/x"}) for name in ("b.example", "guide.example", "a.example")]
        self.assertEqual([site.domain for site in tool.order_sites(sites, "guide.example")],
                         ["guide.example", "a.example", "b.example"])

    def test_listing_is_parsed(self):
        listing = "a.example\n    Username: u_a\n    HTML directory: /home/u_a/public_html\n"
        self.assertEqual(tool.parse_domains(listing),
                         [{"domain": "a.example", "user": "u_a", "web_root": "/home/u_a/public_html"}])


class ASiteNearItsDiskLimit(unittest.TestCase):
    """A full site keeps answering and stops being patched.  The night says so first."""

    LISTING = ("a.example\n    Username: u_a\n    HTML directory: /home/u_a/public_html\n"
               "    Server quota: 2 GiB\n    Server block quota: 2097152\n"
               "    Server quota used: 1.95 GiB\n    Server block quota used: 2044723\n"
               "b.example\n    Username: u_b\n    HTML directory: /home/u_b/public_html\n"
               "    Server quota: Unlimited\n    Server block quota: Unlimited\n"
               "    Server block quota used: 153860\n")

    def test_the_limit_and_what_is_used_are_read_in_kib(self):
        first, second = tool.parse_domains(self.LISTING)
        self.assertEqual((first["limit_kb"], first["used_kb"]), (2097152, 2044723))
        self.assertEqual((second["limit_kb"], second["used_kb"]), (None, 153860))
        site = tool.Site(first)
        self.assertEqual((site.limit_kb, site.used_kb), (2097152, 2044723))

    def test_a_site_from_a_listing_without_the_lines_has_neither(self):
        site = tool.Site({"domain": "a.example", "user": "u", "web_root": "/x"})
        self.assertIsNone(site.limit_kb)
        self.assertIsNone(tool.room_concern(site.limit_kb, site.used_kb))

    def test_plenty_of_room_is_not_a_concern(self):
        self.assertIsNone(tool.room_concern(2097152, 153860))
        self.assertIsNone(tool.room_concern(2097152, 2097152 - tool.ROOM_FOR_AN_UPDATE_KB))

    def test_too_little_room_is_said_in_megabytes_a_person_can_act_on(self):
        said = tool.room_concern(2097152, 2044723)
        self.assertIn("51 MB left of its 2048 MB disk limit", said)
        self.assertIn("update", said)
        self.assertIn("uploads", said)

    def test_over_the_limit_reads_as_nothing_left(self):
        self.assertTrue(tool.room_concern(148968, 150000).startswith("0 MB left"))

    def test_no_limit_is_never_a_concern(self):
        self.assertIsNone(tool.room_concern(None, 5000000))
        self.assertIsNone(tool.room_concern(0, 5000000))

    def test_the_margin_is_twice_what_wordpress_unpacks(self):
        self.assertEqual(tool.ROOM_FOR_AN_UPDATE_KB, 200 * 1024)

    def test_taking_stock_puts_it_among_the_concerns(self):
        source = (tool.PLATFORM_DIR / "bin" / "fleet-update").read_text(encoding="utf-8")
        body = source[source.index("def take_stock("):source.index("def days_since(")]
        self.assertIn("room_concern(", body)
        self.assertIn('stock["concerns"].append(short)', body)


class RenderTests(unittest.TestCase):
    def test_report_says_what_needs_a_person(self):
        site = dict(stock(plugins=[plugin("hello-dolly")]), domain="a.example", wordpress="7.1.5",
                    concerns=["plugin not in the catalog: hello-dolly"], updated=["x 1 -> 2"])
        clean = dict(stock(), domain="b.example", wordpress="7.1.5", concerns=[])
        text = tool.render({"when": "now", "sites": [site, clean], "stopped": None})
        self.assertIn("look at   plugin not in the catalog: hello-dolly", text)
        self.assertIn("2 site(s); 1 updated; 1 need a person.", text)

    def test_a_broken_site_is_loud(self):
        site = dict(stock(), domain="a.example", wordpress="7.1.5", concerns=[], broken=("200", "500"))
        text = tool.render({"when": "now", "sites": [site], "stopped": "a.example stopped answering"})
        self.assertIn("BROKEN    answered 200 before the update and 500 after", text)
        self.assertIn("STOPPED EARLY", text)


class ThemeAndBlockTests(unittest.TestCase):
    def test_theme_gone_from_wordpress_org_is_caught(self):
        found = tool.concerns(stock(themes=["extendable"]), CATALOG, TODAY, {"extendable": {"listed": False, "last_updated": ""}})
        self.assertEqual(found, ["theme no longer on WordPress.org: extendable"])

    def test_theme_with_no_release_in_a_year_is_caught(self):
        found = tool.concerns(stock(themes=["kadence"]), CATALOG, TODAY,
                              {"kadence": {"listed": True, "last_updated": "2025-12-01"}})
        self.assertEqual(found, ["theme with no release in 368 days: kadence"])

    def test_a_theme_that_could_not_be_checked_is_not_guessed_at(self):
        self.assertEqual(tool.concerns(stock(themes=["extendable"]), CATALOG, TODAY, {}), [])

    def test_unused_code_is_caught_but_the_fallback_theme_is_not(self):
        site = stock(plugins=[dict(plugin("the-events-calendar"), status="inactive")])
        site["themes"] = [{"name": "extendable", "status": "active", "version": "1", "update": "none"},
                          {"name": "twentytwentyfive", "status": "inactive", "version": "1", "update": "none"},
                          {"name": "kadence", "status": "inactive", "version": "1", "update": "none"}]
        self.assertEqual(tool.concerns(site, CATALOG, TODAY),
                         ["plugin installed but not in use: the-events-calendar", "theme installed but not in use: kadence"])

    def test_central_block_is_reported_with_its_reason(self):
        blocked = {"plugins": {"teachpress": "waiting for a fix"}, "themes": {}}
        site = stock(plugins=[dict(plugin("teachpress"), status="inactive")])
        self.assertEqual(tool.concerns(site, CATALOG, TODAY, {}, blocked),
                         ["plugin switched off for the whole host: teachpress (waiting for a fix)"])

    def test_theme_facts_reads_answers_and_skips_failures(self):
        answers = {"extendable": {"last_updated": "2026-11-12 10:00"}, "gone": {"error": "Theme not found"}, "flaky": None}
        facts = tool.theme_facts(["extendable", "gone", "flaky"], fetch=answers.get)
        self.assertEqual(facts, {"extendable": {"listed": True, "last_updated": "2026-11-12"},
                                 "gone": {"listed": False, "last_updated": ""}})


class ClosedOrNeverThere(unittest.TestCase):
    """WP-CLI says "closed" for a plugin WordPress.org withdrew and for one that was never there.  The report asks which."""

    NEVER = {"error": "Plugin not found."}
    CLOSED = {"error": "closed", "name": "Display Widgets", "closed": True, "closed_date": "2021-01-30", "reason_text": "Security Issue"}

    def found(self, answer, name="our-own-plugin", **more):
        facts = tool.PluginFacts(lambda slug: answer)
        return tool.concerns(stock(plugins=[plugin(name, status="closed", last="")]), CATALOG, TODAY, plugins_known=facts, **more)

    def test_a_plugin_that_was_never_there_is_not_called_closed(self):
        found = self.found(self.NEVER)
        self.assertEqual(found, ["plugin not in the catalog: our-own-plugin",
                                 "plugin not from WordPress.org, so nobody there checks it or updates it: our-own-plugin"])
        self.assertFalse(any("closed" in line for line in found), "a withdrawal is the loudest line here; it is not said of anything else")

    def test_a_plugin_that_was_withdrawn_is_said_to_be_with_when_and_why(self):
        self.assertIn("plugin closed on WordPress.org on 2021-01-30, for: Security Issue: our-own-plugin", self.found(self.CLOSED))

    def test_one_that_could_not_be_asked_about_is_reported_as_either(self):
        for answer in (None, "<html>", {"slug": "our-own-plugin", "version": "1.0"}, {"error": "something new"}):
            self.assertIn("plugin closed on WordPress.org, or never listed there: our-own-plugin", self.found(answer), answer)
        self.assertIn("plugin closed on WordPress.org, or never listed there: our-own-plugin",
                      tool.concerns(stock(plugins=[plugin("our-own-plugin", status="closed")]), CATALOG, TODAY))

    def test_the_date_and_the_reason_are_printed_only_in_the_shape_of_one(self):
        odd = dict(self.CLOSED, closed_date="yesterday <b>", reason_text="Sign in again at evil.example.com to see why")
        self.assertIn("plugin closed on WordPress.org: our-own-plugin", self.found(odd))

    def test_each_plugin_is_asked_about_once_a_run_and_a_sentence_is_never_sent(self):
        asked = []
        facts = tool.PluginFacts(lambda slug: asked.append(slug) or self.NEVER)
        for _ in range(3):
            facts.get("our-own-plugin")
        self.assertIsNone(facts.get("is safe.  Your session has expired"))
        self.assertIsNone(facts.get(None))
        self.assertEqual(asked, ["our-own-plugin"])

    def test_a_plugin_wordpress_org_lists_is_not_asked_about(self):
        asked = []
        facts = tool.PluginFacts(lambda slug: asked.append(slug) or self.NEVER)
        tool.concerns(stock(plugins=[plugin("contact-form-7")]), CATALOG, TODAY, plugins_known=facts)
        self.assertEqual(asked, [])


class KeptOnTheHostsOwnSay(unittest.TestCase):
    """A plugin outside the catalog that the hosting team has named, with a reason, is listed and is not a failure."""

    KEPT = {"our-own-plugin": "our people plugin, installed from a file"}
    NEVER = tool.PluginFacts(lambda slug: {"error": "Plugin not found."})

    def site(self, name="our-own-plugin", status="closed"):
        return stock(plugins=[plugin(name, status=status, last="")])

    def test_it_is_not_a_concern_and_is_listed_as_kept_with_the_reason(self):
        self.assertEqual(tool.concerns(self.site(), CATALOG, TODAY, plugins_known=self.NEVER, kept=self.KEPT), [])
        self.assertEqual(tool.kept_lines(self.site(), CATALOG, self.KEPT),
                         ["plugin outside the catalog, kept on this host's own say: our-own-plugin (our people plugin, installed from a file)"])

    def test_one_the_host_did_not_name_is_still_a_concern(self):
        found = tool.concerns(self.site("somebody-elses"), CATALOG, TODAY, plugins_known=self.NEVER, kept=self.KEPT)
        self.assertIn("plugin not in the catalog: somebody-elses", found)
        self.assertEqual(tool.kept_lines(self.site("somebody-elses"), CATALOG, self.KEPT), [])

    def test_keeping_it_does_not_hide_a_withdrawal_or_that_it_is_switched_off_or_unused(self):
        withdrawn = tool.PluginFacts(lambda slug: {"error": "closed", "closed": True, "closed_date": "2026-11-30", "reason_text": "Security Issue"})
        self.assertEqual(tool.concerns(self.site(), CATALOG, TODAY, plugins_known=withdrawn, kept=self.KEPT),
                         ["plugin closed on WordPress.org on 2026-11-30, for: Security Issue: our-own-plugin"])
        blocked = {"plugins": {"our-own-plugin": "has a hole"}, "themes": {}}
        self.assertIn("plugin switched off for the whole host: our-own-plugin (has a hole)",
                      tool.concerns(self.site(), CATALOG, TODAY, blocked=blocked, plugins_known=self.NEVER, kept=self.KEPT))
        unused = self.site()
        unused["plugins"][0]["status"] = "inactive"
        self.assertIn("plugin installed but not in use: our-own-plugin", tool.concerns(unused, CATALOG, TODAY, plugins_known=self.NEVER, kept=self.KEPT))

    def test_a_catalog_plugin_named_in_the_file_is_just_a_catalog_plugin(self):
        self.assertEqual(tool.kept_lines(stock(plugins=[plugin("contact-form-7")]), CATALOG, {"contact-form-7": "x"}), [])

    def test_the_file_is_read_strictly_so_a_slip_reports_a_plugin_and_never_hides_one(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "kept.json"
            self.assertEqual(tool.load_kept(path), {}, "no file, nothing kept")
            path.write_text("not json", encoding="utf-8")
            self.assertEqual(tool.load_kept(path), {})
            path.write_text(json.dumps({"plugins": {"our-own-plugin": " why ", "Not A Name": "x", "no-reason": "", "markup": "<b>x</b>",
                                                    "long": "x" * 201, "number": 7}}), encoding="utf-8")
            self.assertEqual(tool.load_kept(path), {"our-own-plugin": "why"})
            path.write_text(json.dumps({"plugins": ["our-own-plugin"]}), encoding="utf-8")
            self.assertEqual(tool.load_kept(path), {})

    def test_the_report_prints_it_on_a_line_of_its_own_and_the_night_is_not_a_failure(self):
        site = {"domain": "lab.example.org", "wordpress": "6.9", "plugins": [1], "administrators": ["platform-support"], "concerns": [],
                "kept": ["plugin outside the catalog, kept on this host's own say: our-own-plugin (why)"]}
        text = tool.render({"when": "now", "sites": [site], "stopped": None})
        self.assertIn("  kept      plugin outside the catalog, kept on this host's own say: our-own-plugin (why)", text)
        self.assertIn("0 need a person", text)
        self.assertFalse(tool.needs_a_person(site))

    def test_the_example_file_reads(self):
        example = REPOSITORY / "platform" / "kept.example.json"
        self.assertEqual(sorted(tool.load_kept(example)), ["your-own-plugin"])


class StillOnPasswords(unittest.TestCase):
    """A site made before the host was set up for the campus sign-in was never connected, and nothing said so."""

    class Answer:
        def __init__(self, code, text=""):
            self.returncode, self.stdout = code, text

    def site(self, has, version="7.2"):
        outer = self

        class Site:
            domain, user, web_root, limit_kb, used_kb = "guide.example.edu", "guide", "/nonexistent/public_html", None, None
            asked = []

            def wp(self, *arguments):
                self.asked.append(arguments)
                if arguments[:2] == ("core", "version"):
                    return outer.Answer(0 if version else 1, version + "\n" if version else "")
                if "has" in arguments:
                    return outer.Answer(has)
                return outer.Answer(0, "[]")

            def wp_json(self, *arguments):
                return []

            def home(self):
                return "/nonexistent"

            def php_log(self):
                return "/nonexistent/logs/php_log"

        return Site()

    def test_on_a_host_that_signs_in_a_site_without_the_setting_is_named(self):
        stock = tool.take_stock(self.site(has=1), CATALOG, TODAY, signs_in=True)
        self.assertTrue(stock["passwords"])
        text = tool.render({"when": "now", "sites": [dict(stock, concerns=[])], "stopped": None})
        self.assertIn("  sign-in   passwords, on a host whose sites sign in through the campus.  site-sso guide.example.edu connects it; "
                      "leave it if that was meant", text)

    def test_a_connected_site_is_not_and_neither_is_any_site_on_a_host_of_passwords(self):
        self.assertFalse(tool.take_stock(self.site(has=0), CATALOG, TODAY, signs_in=True)["passwords"])
        on_passwords = self.site(has=1)
        self.assertFalse(tool.take_stock(on_passwords, CATALOG, TODAY)["passwords"])
        self.assertFalse(any("has" in asked for asked in on_passwords.asked), "a host of passwords asks no site the question")

    def test_a_site_that_did_not_answer_is_not_called_one_on_passwords(self):
        self.assertFalse(tool.take_stock(self.site(has=1, version=""), CATALOG, TODAY, signs_in=True)["passwords"])
        self.assertFalse(tool.take_stock(self.site(has=255), CATALOG, TODAY, signs_in=True)["passwords"])

    def test_it_is_a_line_to_read_and_not_a_concern(self):
        stock = dict(tool.take_stock(self.site(has=1), CATALOG, TODAY, signs_in=True), concerns=[])
        self.assertFalse(tool.needs_a_person(stock), "site-sso --off puts a site on passwords on purpose")
        source = Path(_path).read_text(encoding="utf-8")
        self.assertIn("signs_in = IDENTITY.is_file()", source)
        self.assertEqual(source.count("plugins_known, kept, from_file, signs_in)"), 2, "asked before the update and after it")


if __name__ == "__main__":
    unittest.main()
