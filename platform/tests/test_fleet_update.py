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
        self.assertEqual(self.concerns(plugins=[plugin("contact-form-7"), plugin("team-members")]), [])

    def test_plugin_outside_the_catalog_is_caught(self):
        self.assertEqual(self.concerns(plugins=[plugin("hello-dolly")]), ["plugin not in the catalog: hello-dolly"])

    def test_closed_plugin_is_caught(self):
        self.assertIn("plugin closed on WordPress.org: contact-form-7",
                      self.concerns(plugins=[plugin("contact-form-7", status="closed")]))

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
        waiting = tool.pending(stock(plugins=[plugin("contact-form-7", update="available", new="6.2.7"), plugin("team-members")]))
        self.assertEqual(waiting, [("plugin", "contact-form-7", "6.2.7")])

    def test_the_canary_goes_first(self):
        sites = [tool.Site({"domain": name, "user": "u", "web_root": "/x"}) for name in ("b.example", "guide.example", "a.example")]
        self.assertEqual([site.domain for site in tool.order_sites(sites, "guide.example")],
                         ["guide.example", "a.example", "b.example"])

    def test_listing_is_parsed(self):
        listing = "a.example\n    Username: u_a\n    HTML directory: /home/u_a/public_html\n"
        self.assertEqual(tool.parse_domains(listing),
                         [{"domain": "a.example", "user": "u_a", "web_root": "/home/u_a/public_html"}])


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


if __name__ == "__main__":
    unittest.main()
