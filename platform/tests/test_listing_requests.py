"""Asking for a site hosted somewhere else to be listed: written down from the desk, opened and listed by a person."""

import importlib.machinery
import importlib.util
import os
import sys
import tempfile
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLATFORM / "bin"))
import site_listings  # noqa: E402
import site_requests  # noqa: E402
import site_tree  # noqa: E402


def load(name):
    loader = importlib.machinery.SourceFileLoader(name.replace("-", "_") + "_for_listing_requests", str(PLATFORM / "bin" / name))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
    loader.exec_module(module)
    return module


command = load("site-requests")
desk = load("desk-refresh")

SAM, PAT, LEE = "sam@example.edu", "pat@example.edu", "lee@example.edu"
NOW = "2026-12-12T09:00:00Z"
THERE = "https://sediments.example.org/"


def tree():
    kept = site_tree.empty()
    kept["nodes"]["geo"] = {"name": "Geology", "parent": site_tree.TOP}
    return kept


def asked(data=None, **changes):
    data = site_requests.empty() if data is None else data
    fields = dict(by=SAM, kind="listed", name="Coastal Sediments Group", unit="geo", owner=PAT, helper="", note="", now=NOW,
                  address="HTTPS://Sediments.Example.org", line="How estuaries move sand.")
    fields.update(changes)
    return data, site_requests.ask(data, **fields)


class Asking(unittest.TestCase):
    def test_it_is_written_down_with_its_address_as_a_listing_would_keep_it(self):
        data, made = asked()
        self.assertEqual((made["id"], made["kind"], made["status"], made["owner"]), ("R1", "listed", "waiting", PAT))
        self.assertEqual((made["address"], made["line"], made["listing"], made["site"]), (THERE, "How estuaries move sand.", "", ""))

    def test_an_address_a_listing_would_not_take_is_refused_in_the_listings_own_words(self):
        for bad in ("", "http://sediments.example.org/", "https://sediments.example.org:8443/", "https://user@sediments.example.org/",
                    "https://sediments.example.org/?page=2", "https://10.0.0.7/", "https://printer.local/", None, ["https://a.example.org/"]):
            with self.subTest(bad=bad):
                data = site_requests.empty()
                with self.assertRaises(site_requests.Refused):
                    asked(data, address=bad)
                self.assertEqual(data["requests"], [])

    def test_a_site_on_this_host_lists_itself(self):
        with self.assertRaises(site_requests.Refused) as refusal:
            asked(hosted=["Sediments.example.org", "other.example.edu"])
        self.assertIn("lists itself", str(refusal.exception))

    def test_the_same_address_is_not_asked_for_twice_while_one_is_open(self):
        data, first = asked()
        with self.assertRaises(site_requests.Refused):
            asked(data, by=LEE, address="https://sediments.example.org/")
        site_requests.answer(data, first["id"], site_requests.DECLINED, "It is a shop.", NOW)
        self.assertEqual(asked(data, by=LEE)[1]["id"], "R2", "once the first is answered it can be asked for again")

    def test_one_line_is_one_line_and_nobody_manages_a_listing(self):
        with self.assertRaises(site_requests.Refused):
            asked(line="x" * (site_listings.LINE_LIMIT + 1))
        made = asked(line="  How\testuaries\nmove sand. ", helper=LEE)[1]
        self.assertEqual((made["line"], made["helper"]), ("How estuaries move sand.", ""))

    def test_the_counts_that_hold_for_a_site_hold_for_a_listing(self):
        data = site_requests.empty()
        for number in range(site_requests.OPEN_PER_PERSON):
            asked(data, address="https://group%d.example.org/" % number)
        with self.assertRaises(site_requests.Refused):
            asked(data, address="https://one-more.example.org/")

    def test_a_request_for_a_site_carries_none_of_it(self):
        made = asked(kind="static", address=THERE, line="A line.")[1]
        for key in ("address", "line", "listing"):
            self.assertNotIn(key, made)

    def test_nothing_here_opens_the_address(self):
        for name in ("site_requests.py", "site-requests"):
            source = (PLATFORM / "bin" / name).read_text(encoding="utf-8")
            for never in ("urllib", "urlopen", "socket", "curl", "http.client"):
                self.assertNotIn(never, source, "%s must not be able to fetch (%s)" % (name, never))


class TheFile(unittest.TestCase):
    def test_it_reads_back_as_it_was_written(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "requests.json")
            with site_requests.changing(path) as data:
                made = asked(data)[1]
            self.assertEqual(site_requests.load(path), ({"next": 2, "requests": [made]}, []))

    def test_one_whose_address_was_spoiled_is_not_a_request(self):
        data, made = asked()
        spoiled = dict(made, address="https://sediments.example.org/?next=https://elsewhere.example/")
        kept, dropped = site_requests.tidy({"next": 2, "requests": [spoiled]})
        self.assertEqual((kept["requests"], len(dropped)), ([], 1))

    def test_a_spoiled_listing_id_is_read_as_none(self):
        data, made = asked()
        kept, _ = site_requests.tidy({"next": 2, "requests": [dict(made, listing="L0; rm")]})
        self.assertEqual(kept["requests"][0]["listing"], "")


class Answering(unittest.TestCase):
    def test_it_is_ended_by_naming_the_listing_and_not_a_site(self):
        data, made = asked()
        with self.assertRaises(site_requests.Refused):
            site_requests.answer(data, "R1", site_requests.MADE, "", NOW, "sediments.example.org")
        with self.assertRaises(site_requests.Refused):
            site_requests.answer(data, "R1", site_requests.MADE, "", NOW, listing="3")
        self.assertEqual(made["status"], "waiting")
        said = site_requests.answer(data, "R1", site_requests.MADE, "", NOW, listing="L3")
        self.assertEqual((made["status"], made["listing"], made["site"]), ("made", "L3", ""))
        self.assertIn("listed, as L3", said)

    def test_a_request_for_a_site_is_not_ended_with_a_listing(self):
        data, made = asked(kind="static")
        with self.assertRaises(site_requests.Refused):
            site_requests.answer(data, "R1", site_requests.MADE, "", NOW, listing="L3")
        self.assertEqual(made["status"], "waiting")

    def test_a_question_and_a_no_work_as_for_any_request(self):
        data, made = asked()
        site_requests.answer(data, "R1", site_requests.QUESTION, "Is this the group's own site?", NOW)
        site_requests.reply(data, "R1", PAT, "Yes, we moved it there in 2019.", NOW)
        self.assertEqual(made["status"], "waiting")
        site_requests.answer(data, "R1", site_requests.DECLINED, "It is a shop.", NOW)
        self.assertEqual(made["status"], "declined")


class TheHostingTeamsCommand(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.listings = os.path.join(self.folder.name, "listings.json")

    def list_it(self, where=THERE, owner=PAT):
        with site_listings.changing(self.listings) as record:
            return site_listings.add(record, where, "Coastal Sediments Group", "", "geo", owner, "", NOW, tree(), expires="2027-08-30")

    def test_the_request_shows_what_to_check_and_the_line_that_lists_it(self):
        shown = "\n".join(command.in_full(asked(name="Pat's Sediments; Group", ref="HELP-204")[1]))
        self.assertIn("open the address in your own browser", shown)
        self.assertIn("registration runs out", shown)
        self.assertIn("nothing here has opened it", shown)
        self.assertIn("sudo site-listings --add https://sediments.example.org/ --name 'Pat'\"'\"'s Sediments; Group' "
                      "--line 'How estuaries move sand.' --unit CODE --owner pat@example.edu --expires YYYY-MM-DD --ref R1", shown)
        self.assertIn("sudo site-requests R1 --listed", shown)
        self.assertNotIn("--with-helper", shown)

    def test_every_part_of_the_line_root_pastes_is_quoted_whatever_the_rules_let_through(self):
        # The address and the owner cannot carry anything a shell reads today.  The line must not rest on that.
        one = dict(asked()[1], address="https://x.example.org/$(id)", owner="pat@example.edu; id", id="R1`id`")
        line = [text for text in command.in_full(one) if "site-listings --add" in text][0]
        self.assertIn("--add 'https://x.example.org/$(id)' ", line)
        self.assertIn("--owner 'pat@example.edu; id' ", line)
        self.assertIn("--ref 'R1`id`'", line)

    def test_once_listed_it_says_listed_and_which(self):
        data, made = asked()
        site_requests.answer(data, "R1", site_requests.MADE, "", NOW, listing="L1")
        shown = "\n".join(command.in_full(made))
        self.assertIn("R1  Listed", shown)
        self.assertIn("the listing   L1", shown)
        self.assertNotIn("before it is listed", shown)

    def test_in_the_short_list_it_is_marked(self):
        self.assertIn("to be listed: hosted elsewhere", command.in_brief(asked()[1]))
        self.assertNotIn("to be listed", command.in_brief(asked(kind="static")[1]))

    def test_the_listing_named_must_be_that_requests_own(self):
        made = asked()[1]
        with self.assertRaises(site_requests.Refused) as nothing:
            command.listing_for(made, "L1", self.listings)
        self.assertIn("List the site first", str(nothing.exception))
        self.list_it(where="https://another.example.org/")
        with self.assertRaises(site_requests.Refused) as another:
            command.listing_for(made, "L1", self.listings)
        self.assertIn("asks for https://sediments.example.org/", str(another.exception))
        self.list_it(owner=LEE)
        with self.assertRaises(site_requests.Refused) as whose:
            command.listing_for(made, "L2", self.listings)
        self.assertIn("someone other than the person R1 names", str(whose.exception))

    def test_the_right_one_is_taken(self):
        made = asked()[1]
        self.assertEqual(command.listing_for(made, self.list_it()["id"], self.listings)["address"], THERE)


class FromTheDesk(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = os.path.join(self.folder.name, "requests.json")
        import datetime
        self.now = datetime.datetime(2026, 12, 12, 9, 0, tzinfo=datetime.timezone.utc)

    def take(self, hosted=(), **request):
        sent = dict({"action": "site", "kind": "listed", "name": "Coastal Sediments Group", "unit": "geo", "owner": PAT,
                     "address": THERE, "line": "How estuaries move sand.", "by": SAM}, **request)
        return desk.take_site_request(sent, tree(), {SAM: {}, PAT: {}}, self.now, self.path, hosted=hosted)

    def test_it_goes_on_the_hosting_teams_list_and_nothing_is_listed(self):
        made, refusal = self.take()
        self.assertEqual((refusal, made["kind"], made["address"], made["unit"]), ("", "listed", THERE, "Geology (geo)"))
        source = (PLATFORM / "bin" / "desk-refresh").read_text(encoding="utf-8")
        take = source[source.index("def take_site_request("):source.index("def take_site_reply(")]
        for never in ("site-listings", "site_listings", "subprocess", "urllib"):
            self.assertNotIn(never, take)

    def test_a_bad_address_or_one_hosted_here_is_refused_with_why(self):
        self.assertIn("https://", self.take(address="sediments.example.org")[1])
        self.assertIn("lists itself", self.take(hosted={"sediments.example.org"})[1])
        self.assertEqual(self.take(address={"href": THERE})[0], None)
        self.assertFalse(os.path.exists(self.path))

    def test_the_askers_page_shows_the_address_as_words(self):
        self.take()
        mine, waiting = desk.asks_of(SAM, True, {SAM: {}, PAT: {}}, self.path)
        self.assertEqual((mine[0]["address"], mine[0]["line"], mine[0]["listing"]), (THERE, "How estuaries move sand.", ""))
        self.assertEqual(waiting[0]["address"], THERE)


class ThePage(unittest.TestCase):
    DASH = (PLATFORM / "desk" / "dash.js").read_text(encoding="utf-8")
    FORMS = (PLATFORM / "desk" / "forms.js").read_text(encoding="utf-8")
    STYLE = (PLATFORM / "desk" / "dash.css").read_text(encoding="utf-8")
    PHP = (PLATFORM / "mu-plugin" / "research-web-hosting-desk.php").read_text(encoding="utf-8")

    def test_the_form_offers_it_as_a_third_choice_with_its_own_two_fields(self):
        self.assertIn('name="kind" value="listed" id="kind-listed"', self.DASH)
        self.assertIn('name="address" id="ask-address"', self.DASH)
        self.assertIn('name="line" id="ask-line" maxlength="%d"' % site_listings.LINE_LIMIT, self.DASH)
        self.assertIn("form:not(:has(#kind-listed:checked)) .field-listed { display: none; }", self.STYLE)
        self.assertIn("form:has(#kind-listed:checked) .field-site { display: none; }", self.STYLE)

    def test_the_page_has_a_word_for_every_kind_the_host_keeps(self):
        kinds = self.DASH[self.DASH.index("const KIND = {"):self.DASH.index("const STATUS = {")]
        for kind in site_requests.KINDS:
            self.assertRegex(kinds, r"['\s]%s'?: '" % kind)

    def test_the_address_is_printed_and_never_made_a_link(self):
        request = self.DASH[self.DASH.index("function request( a, team )"):self.DASH.index("function yourAsks()")]
        self.assertIn("esc( a.address", request)
        self.assertNotIn("href", request)

    def test_a_listed_request_says_listed_and_not_made(self):
        self.assertIn("( listed && 'made' === a.status ? 'Listed' : 'help' === a.kind && 'made' === a.status ? 'Named' : STATUS[ a.status ] )", self.DASH)

    def test_the_script_sends_the_address_only_for_that_kind_and_asks_for_https_first(self):
        self.assertIn("address: listed || move ? value( 'address' ) : ''", self.FORMS)
        self.assertIn("line: listed ? value( 'line' ) : ''", self.FORMS)
        self.assertLess(self.FORMS.index("Give the site’s address, starting with https://"), self.FORMS.index("send( { what: 'site'"))

    def test_the_desk_hands_it_to_the_host_as_words(self):
        self.assertIn("array( 'static', 'wordpress', 'unsure', 'listed', 'move' )", self.PHP)
        self.assertIn("$request['address'] = $address;", self.PHP)
        self.assertIn("if ( $wanted && in_array( $kind, array( 'listed', 'move' ), true ) && '' === $address ) {", self.PHP)
        # The desk opens nothing: no request of its own goes anywhere from this file.
        for never in ("wp_remote_", "wp_safe_remote_", "curl_", "fsockopen", "file_get_contents( $address"):
            self.assertNotIn(never, self.PHP)


if __name__ == "__main__":
    unittest.main()
