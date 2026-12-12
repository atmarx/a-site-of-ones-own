"""Sites the directory lists that are hosted somewhere else (platform/bin/site_listings.py, site-listings, build-directory)."""

import importlib.machinery
import importlib.util
import json
import os
import stat
import sys
import tempfile
import types
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLATFORM / "bin"))
import site_listings  # noqa: E402
import site_tree  # noqa: E402


def load(name):
    loader = importlib.machinery.SourceFileLoader(name.replace("-", "_") + "_for_listings", str(PLATFORM / "bin" / name))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
    loader.exec_module(module)
    return module


command = load("site-listings")
directory = load("build-directory")

PAT, SAM, TEAM = "pat@example.edu", "sam@example.edu", "webteam@example.edu"
WHEN = "2026-12-12T09:00:00Z"
THERE = "https://sediments.example.org/"


def tree():
    made = site_tree.empty()
    site_tree.set_node(made, "sci", name="College of Science")
    site_tree.set_node(made, "geo", name="Geology", under="sci")
    return made


def listed(record=None, where=THERE, name="Coastal Sediments Group", line="How estuaries move sand.", unit="geo", owner=PAT, hosted=()):
    record = site_listings.empty() if record is None else record
    return record, site_listings.add(record, where, name, line, unit, owner, TEAM, WHEN, tree(), hosted=hosted)


class TheAddress(unittest.TestCase):
    """The one thing a person types that the institution's directory prints as a link."""

    def test_a_plain_https_address_is_kept_tidied(self):
        for given, kept in (("https://sediments.example.org", THERE), (" HTTPS://Sediments.Example.ORG/ ", THERE),
                            ("https://example.org/labs/sediments", "https://example.org/labs/sediments/"),
                            ("https://example.org/~pat/lab_2/", "https://example.org/~pat/lab_2/")):
            self.assertEqual(site_listings.address(given)[0], kept, given)
        self.assertEqual(site_listings.address(THERE)[1], "sediments.example.org")

    def test_anything_that_is_not_https_is_refused(self):
        for given in ("http://sediments.example.org/", "ftp://example.org/", "javascript:alert(1)", "//example.org/", "example.org",
                      "data:text/html,x", "https://", "", None, 7):
            with self.assertRaises(site_listings.Refused, msg=repr(given)):
                site_listings.address(given)

    def test_what_a_browser_would_read_differently_from_a_person_is_refused(self):
        for given in ("https://example.org:8443/", "https://pat:secret@example.org/", "https://example.org@evil.example.net/",
                      "https://example.org/?next=https://evil.example.net", "https://example.org/#top", "https://example.org/a b",
                      "https://example.org/%2e%2e/", "https://example.org\\@evil.example.net/", "https://example.org/a//b",
                      "https://exa mple.org/", "https://example.org/\"><script>", "https://éxample.org/", "https://example.org/a\nb"):
            with self.assertRaises(site_listings.Refused, msg=given):
                site_listings.address(given)

    def test_an_address_in_numbers_or_at_a_name_that_is_nobodys_is_refused(self):
        for given in ("https://192.0.2.7/", "https://10.0.0.1/admin", "https://2130706433/", "https://[2001:db8::1]/", "https://localhost/",
                      "https://intranet/", "https://printer.local/", "https://wiki.internal/", "https://lab.example.test/", "https://x.onion/"):
            with self.assertRaises(site_listings.Refused, msg=given):
                site_listings.address(given)

    def test_a_dot_step_in_the_path_is_refused(self):
        for given in ("https://example.org/../", "https://example.org/a/./b", "https://example.org/a/.."):
            with self.assertRaises(site_listings.Refused, msg=given):
                site_listings.address(given)

    def test_an_address_too_long_to_read_is_refused(self):
        with self.assertRaises(site_listings.Refused):
            site_listings.address("https://example.org/" + "a" * 300)


class AListing(unittest.TestCase):
    def test_it_is_kept_with_whose_it_is_and_who_listed_it(self):
        record, made = listed()
        self.assertEqual(made, {"id": "L1", "address": THERE, "name": "Coastal Sediments Group", "line": "How estuaries move sand.",
                                "unit": "geo", "owner": PAT, "at": WHEN, "by": TEAM, "ref": ""})
        self.assertEqual(record["next"], 2)
        self.assertEqual(site_listings.of(record, " Pat@Example.edu"), [made])

    def test_a_site_on_this_host_is_never_one(self):
        """Those list themselves, from their own settings, and nobody types them in."""
        with self.assertRaises(site_listings.Refused) as refused:
            listed(hosted={"sediments.example.org", "other.example.edu"})
        self.assertIn("is a site on this host", str(refused.exception))

    def test_it_needs_a_name_a_unit_that_exists_and_a_person(self):
        for change in ({"name": ""}, {"name": "  "}, {"unit": "physics"}, {"unit": "top"}, {"unit": ""}, {"owner": "pat"}, {"owner": ""}):
            with self.assertRaises(site_listings.Refused, msg=change):
                listed(**change)

    def test_words_too_long_are_refused_not_cut(self):
        for change in ({"name": "n" * 121}, {"line": "l" * 161}):
            with self.assertRaises(site_listings.Refused, msg=list(change)):
                listed(**change)

    def test_the_words_are_kept_plain(self):
        _, made = listed(name="Coastal\x00 Sediments\n\tGroup", line="  How   estuaries\rmove sand. ")
        self.assertEqual((made["name"], made["line"]), ("Coastal Sediments Group", "How estuaries move sand."))

    def test_the_same_address_is_not_listed_twice(self):
        record, _ = listed()
        with self.assertRaises(site_listings.Refused):
            listed(record, where="https://SEDIMENTS.example.org", owner=SAM)

    def test_one_person_has_five_and_no_more(self):
        record = site_listings.empty()
        for number in range(site_listings.PER_OWNER):
            listed(record, where="https://lab%d.example.org/" % number)
        with self.assertRaises(site_listings.Refused):
            listed(record, where="https://onemore.example.org/")
        listed(record, where="https://onemore.example.org/", owner=SAM)

    def test_a_refusal_changes_nothing(self):
        record, _ = listed()
        before = json.dumps(record, sort_keys=True)
        for change in ({"where": "http://x.example.org/"}, {"where": "https://y.example.org/", "unit": "nowhere"}, {"where": "https://z.example.org/", "owner": "x"}):
            with self.assertRaises(site_listings.Refused):
                listed(record, **change)
        self.assertEqual(json.dumps(record, sort_keys=True), before)


class ChangingOne(unittest.TestCase):
    def test_what_is_given_changes_and_the_rest_stays(self):
        record, made = listed()
        said = site_listings.change(record, "L1", tree(), name="Sediments Lab", unit="sci")
        self.assertEqual(said, ["it is now called Sediments Lab", "it now sits under sci"])
        self.assertEqual((made["name"], made["unit"], made["line"], made["address"]), ("Sediments Lab", "sci", "How estuaries move sand.", THERE))

    def test_the_line_can_be_taken_away_and_the_name_cannot(self):
        record, made = listed()
        self.assertEqual(site_listings.change(record, "L1", tree(), line=""), ["its line now reads: (nothing)"])
        with self.assertRaises(site_listings.Refused):
            site_listings.change(record, "L1", tree(), name="")
        self.assertEqual(made["name"], "Coastal Sediments Group")

    def test_a_new_address_is_asked_the_same_questions(self):
        record, made = listed()
        listed(record, where="https://other.example.org/", owner=SAM)
        for where, hosted in (("http://moved.example.org/", ()), ("https://moved.example.org/", {"moved.example.org"}), ("https://other.example.org/", ())):
            with self.assertRaises(site_listings.Refused, msg=where):
                site_listings.change(record, "L1", tree(), hosted=hosted, where=where)
        self.assertEqual(made["address"], THERE)
        self.assertEqual(site_listings.change(record, "L1", tree(), where="https://moved.example.org"), ["its address is now https://moved.example.org/"])

    def test_several_changes_are_all_made_or_none(self):
        record, made = listed()
        with self.assertRaises(site_listings.Refused):
            site_listings.change(record, "L1", tree(), name="Sediments Lab", unit="nowhere")
        self.assertEqual(made["name"], "Coastal Sediments Group")

    def test_saying_what_it_already_is_changes_nothing(self):
        record, _ = listed()
        self.assertEqual(site_listings.change(record, "L1", tree(), name="Coastal Sediments Group", owner=PAT), [])

    def test_taking_one_out(self):
        record, made = listed()
        self.assertEqual(site_listings.remove(record, "L1"), made)
        self.assertEqual(record["listings"], [])
        with self.assertRaises(site_listings.Refused):
            site_listings.remove(record, "L1")
        _, again = listed(record)
        self.assertEqual(again["id"], "L2", "a number is not used twice")


class TheFile(unittest.TestCase):
    def test_no_file_is_no_listings_and_a_broken_one_is_not(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "listings.json")
            self.assertEqual(site_listings.load(path), (site_listings.empty(), []))
            Path(path).write_text("{ not json", encoding="utf-8")
            with self.assertRaises(site_listings.Unreadable):
                site_listings.load(path)

    def test_it_is_saved_for_root_alone_and_reads_back_the_same(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "listings.json")
            with site_listings.changing(path) as record:
                listed(record)
            self.assertEqual(stat.S_IMODE(os.stat(path).st_mode), 0o600)
            record, dropped = site_listings.load(path)
            self.assertEqual((len(record["listings"]), dropped, record["next"]), (1, [], 2))

    def test_an_entry_edited_into_something_else_is_left_out_and_said(self):
        record, _ = listed()
        for spoil in ({"address": "http://sediments.example.org/"}, {"address": "https://sediments.example.org/?x=1"}, {"owner": "nobody"},
                      {"unit": "Not A Code"}, {"name": "<b>bold</b>\x00"}, {"id": "7"}, {"at": "yesterday"}):
            raw = json.loads(json.dumps(record))
            raw["listings"][0].update(spoil)
            kept, dropped = site_listings.tidy(raw)
            self.assertEqual((kept["listings"], len(dropped)), ([], 1), spoil)

    def test_a_file_that_was_only_partly_read_is_never_written_over(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "listings.json")
            record, _ = listed()
            raw = json.loads(json.dumps(record))
            raw["listings"].append(dict(raw["listings"][0], id="L2", address="http://bad.example.org/"))
            Path(path).write_text(json.dumps(raw), encoding="utf-8")
            before = Path(path).read_text(encoding="utf-8")
            with self.assertRaises(site_listings.Unreadable):
                with site_listings.changing(path) as kept:
                    site_listings.remove(kept, "L1")
            self.assertEqual(Path(path).read_text(encoding="utf-8"), before)


class InTheDirectory(unittest.TestCase):
    def site(self, user, name):
        return {"domain": "%s.example.edu" % user.replace("_", "-"), "user": user, "web_root": "/home/%s/public_html" % user,
                "name": name, "description": "", "address": "https://%s.example.edu/" % user.replace("_", "-"), "listed": True}

    def pages(self, sites, record, kept=None, **changes):
        kept = kept or tree()
        settings = dict(directory.DEFAULT_SETTINGS, **changes)
        elsewhere, adrift = site_listings.for_the_directory(record, kept)
        units, _ = directory.arrange(sites, settings, False, tree=kept, elsewhere=elsewhere)
        return directory.render(units, settings), adrift

    def test_it_sits_under_its_unit_among_the_sites_hosted_here_by_name(self):
        record, _ = listed()
        pages, _ = self.pages([self.site("geo_a", "Alluvial Fans"), self.site("geo_z", "Zircon Dating")], record)
        index = pages["index.html"]
        order = [index.index(name) for name in ("Alluvial Fans", "Coastal Sediments Group", "Zircon Dating")]
        self.assertEqual(order, sorted(order))
        self.assertIn('<li><a href="https://sediments.example.org/">Coastal Sediments Group</a><small>hosted elsewhere</small>'
                      "<span>How estuaries move sand.</span></li>", index)
        self.assertIn("3 sites in 1 unit.", index)

    def test_only_a_site_hosted_elsewhere_is_marked(self):
        record, _ = listed()
        pages, _ = self.pages([self.site("geo_a", "Alluvial Fans")], record)
        self.assertEqual(pages["index.html"].count("<small>hosted elsewhere</small>"), 1)
        self.assertIn('<li><a href="https://geo-a.example.edu/">Alluvial Fans</a></li>', pages["index.html"])

    def test_a_unit_with_nothing_hosted_here_still_gets_its_heading_and_page(self):
        record, _ = listed()
        pages, _ = self.pages([], record)
        self.assertIn("geo/index.html", pages)
        self.assertIn("Coastal Sediments Group", pages["geo/index.html"])

    def test_the_link_goes_straight_there_with_no_page_in_between(self):
        record, _ = listed()
        pages, _ = self.pages([], record)
        self.assertEqual(pages["index.html"].count('href="https://sediments.example.org/"'), 1)
        for page in pages.values():
            self.assertNotIn("?to=", page)
            self.assertNotIn("redirect", page)

    def test_its_words_cannot_be_markup(self):
        record = site_listings.empty()
        listed(record, name='<script>x</script>', line='"><img src=x onerror=y>')
        index = self.pages([], record)[0]["index.html"]
        self.assertNotIn("<script>x", index)
        self.assertNotIn("<img", index)

    def test_one_whose_unit_has_gone_is_left_out_and_reported(self):
        record, made = listed()
        gone = site_tree.empty()
        site_tree.set_node(gone, "sci", name="College of Science")
        pages, adrift = self.pages([], record, kept=gone)
        self.assertNotIn("Coastal Sediments Group", pages["index.html"])
        self.assertEqual(adrift, [made])

    def test_the_directory_can_leave_one_out_by_its_address(self):
        record, _ = listed()
        pages, _ = self.pages([], record, exclude=[THERE])
        self.assertNotIn("Coastal Sediments Group", pages["index.html"])

    def test_listings_that_cannot_be_read_do_not_stop_the_directory(self):
        source = (PLATFORM / "bin" / "build-directory").read_text(encoding="utf-8")
        self.assertIn("except site_listings.Unreadable as problem:", source)
        self.assertNotIn("urlopen", source)
        self.assertNotIn("requests.get", source)


class TheTool(unittest.TestCase):
    def test_every_name_the_host_answers_to_counts_as_its_own(self):
        """Other names for a site too: an alias is still a site on this host."""
        asked = []

        def run(arguments, **_):
            asked.append(arguments)
            return types.SimpleNamespace(returncode=0, stdout="Lab.example.edu\nold-name.example.edu\n\n", stderr="")

        self.assertEqual(command.hosted(run), {"lab.example.edu", "old-name.example.edu"})
        self.assertEqual(asked, [["virtualmin", "list-domains", "--name-only"]])

    def test_a_host_that_cannot_say_is_not_taken_for_one_with_no_sites(self):
        self.assertIsNone(command.hosted(lambda *_, **__: types.SimpleNamespace(returncode=1, stdout="", stderr="no")))
        source = (PLATFORM / "bin" / "site-listings").read_text(encoding="utf-8")
        self.assertIn("if here is None and (arguments.add or arguments.address):", source)

    def test_one_is_shown_with_whose_it_is_and_where_it_sits(self):
        _, made = listed()
        said = command.shown(dict(made, ref="HELP-20417"), tree())
        for words in ("L1    Coastal Sediments Group", THERE, "How estuaries move sand.", "under Geology; %s's; listed 2026-12-12 by %s (HELP-20417)" % (PAT, TEAM)):
            self.assertIn(words, said)

    def test_a_change_is_logged_for_root_alone(self):
        with tempfile.TemporaryDirectory() as folder:
            log = os.path.join(folder, "log", "listings.log")
            command.record("L1 is listed", "kim", log)
            self.assertEqual(stat.S_IMODE(os.stat(log).st_mode), 0o600)
            line = json.loads(Path(log).read_text(encoding="utf-8"))
            self.assertEqual((line["by"], line["change"]), ("kim", "L1 is listed"))

    def test_the_directory_is_rebuilt_and_a_failure_is_a_sentence_not_an_error(self):
        self.assertEqual(command.rebuild(lambda *_, **__: types.SimpleNamespace(returncode=0, stdout="", stderr="")), "")
        self.assertIn("rebuilt every hour", command.rebuild(lambda *_, **__: types.SimpleNamespace(returncode=1, stdout="", stderr="x")))

    def test_what_it_says_never_rewrites_an_address(self):
        """Seen on the first real one: a line that began with the address was given a capital H."""
        source = (PLATFORM / "bin" / "site-listings").read_text(encoding="utf-8")
        self.assertNotIn(".upper() + line", source)
        self.assertIn('said = ["Listed as %s: %s, at %s, under %s, %s\'s"', source)

    def test_nothing_here_fetches_an_address(self):
        for name in ("site-listings", "site_listings.py"):
            source = (PLATFORM / "bin" / name).read_text(encoding="utf-8")
            for word in ("urllib", "urlopen", "socket", "curl", "http.client", "requests"):
                self.assertNotIn(word, source.replace("requests for", "").replace("the request this came from", ""), "%s: %s" % (name, word))


if __name__ == "__main__":
    unittest.main()
