"""Two more things the hosting team's list holds: a site to move here, and the answer to someone who asked to help a unit."""
import datetime
import importlib.machinery
import importlib.util
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLATFORM / "bin"))
import site_requests  # noqa: E402
import site_tree  # noqa: E402


def load(name):
    loader = importlib.machinery.SourceFileLoader(name.replace("-", "_") + "_for_move_and_help", str(PLATFORM / "bin" / name))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
    loader.exec_module(module)
    return module


command = load("site-requests")
desk = load("desk-refresh")

SAM, PAT, LEE = "sam@example.edu", "pat@example.edu", "lee@example.edu"
NOW = "2026-12-14T09:00:00Z"
THERE = "https://sediments.example.org/"


def tree():
    kept = site_tree.empty()
    kept["nodes"]["geo"] = {"name": "Geology", "parent": site_tree.TOP}
    return kept


def moving(data=None, **changes):
    data = site_requests.empty() if data is None else data
    fields = dict(by=SAM, kind="move", name="Coastal Sediments Group", unit="geo", owner=PAT, helper=SAM, note="", now=NOW,
                  address="HTTPS://Sediments.Example.org", built="other", move_by="2027-03-01", access=True, redirect=True)
    fields.update(changes)
    return data, site_requests.ask(data, **fields)


class AskingToMoveASiteHere(unittest.TestCase):
    def test_it_is_kept_with_where_it_is_now_and_what_they_say_of_it(self):
        made = moving()[1]
        self.assertEqual((made["kind"], made["address"], made["built"], made["move_by"], made["access"], made["redirect"]),
                         ("move", THERE, "other", "2027-03-01", True, True))
        # It makes a site here, so whoever is to manage it with the owner is kept, unlike a listing.
        self.assertEqual(made["helper"], SAM)

    def test_what_is_refused_and_why(self):
        for changes, why in (({"address": "sediments.example.org"}, "https://"),
                             ({"hosted": {"sediments.example.org"}}, "nothing to move"),
                             ({"built": "joomla"}, "built with"), ({"built": ""}, "built with"),
                             ({"move_by": "2027-02-30"}, "is a day"), ({"move_by": "next spring"}, "is a day")):
            with self.assertRaises(site_requests.Refused) as refusal:
                moving(**changes)
            self.assertIn(why, str(refusal.exception), changes)

    def test_no_day_is_no_day_and_a_box_is_ticked_only_by_true(self):
        made = moving(move_by="", access="1", redirect=1)[1]
        self.assertEqual((made["move_by"], made["access"], made["redirect"]), ("", False, False))

    def test_one_address_is_asked_about_once_at_a_time_whichever_way(self):
        data, _ = moving()
        for kind, more in (("move", {}), ("listed", {"line": "", "built": ""})):
            with self.assertRaises(site_requests.Refused) as again:
                moving(data, kind=kind, **more)
            self.assertIn("already", str(again.exception))
        listed = site_requests.empty()
        site_requests.ask(listed, SAM, "listed", "Coastal Sediments Group", "geo", PAT, "", "", NOW, address=THERE)
        with self.assertRaises(site_requests.Refused):
            moving(listed)

    def test_it_counts_as_a_request_for_a_site(self):
        data = site_requests.empty()
        for number in range(site_requests.OPEN_PER_PERSON):
            moving(data, address="https://s%d.example.org/" % number)
        with self.assertRaises(site_requests.Refused) as full:
            moving(data, address="https://one-more.example.org/")
        self.assertIn("waiting already", str(full.exception))

    def test_the_file_reads_back_and_a_move_with_no_address_is_not_one(self):
        data, made = moving()
        again, dropped = site_requests.tidy(json.loads(json.dumps(data)))
        self.assertEqual((again["requests"][0], dropped), (made, []))
        broken = json.loads(json.dumps(data))
        broken["requests"][0].update(address="", built="joomla")
        self.assertEqual(site_requests.tidy(broken)[0]["requests"], [])
        odd = json.loads(json.dumps(data))
        odd["requests"][0].update(built="joomla", move_by="2027-02-30", access="yes")
        kept = site_requests.tidy(odd)[0]["requests"][0]
        self.assertEqual((kept["built"], kept["move_by"], kept["access"]), ("unsure", "", False))

    def test_it_is_answered_like_a_site_by_naming_the_site_made(self):
        data, _ = moving()
        site_requests.answer(data, "R1", site_requests.APPROVED, "", NOW)
        with self.assertRaises(site_requests.Refused) as listing:
            site_requests.answer(data, "R1", site_requests.MADE, "", NOW, listing="L1")
        self.assertIn("not a listing", str(listing.exception))
        self.assertIn("made, at sediments.example.edu", site_requests.answer(data, "R1", site_requests.MADE, "", NOW, "sediments.example.edu"))

    def test_the_hosting_team_is_shown_what_to_plan_with_and_told_nothing_here_opened_it(self):
        made = moving()[1]
        shown = "\n".join(command.in_full(made))
        for words in ("its address now https://sediments.example.org/  (their words: nothing here has opened it)",
                      "built with    something else", "can sign in   someone in the group can", "old links     they want them to keep working",
                      "has to move by 2027-03-01", "open the address in your own browser", "to manage it  sam@example.edu"):
            self.assertIn(words, shown)
        self.assertIn("to be moved here from elsewhere", command.in_brief(made))
        quiet = "\n".join(command.in_full(moving(move_by="", access=False, redirect=False)[1]))
        self.assertIn("not that they know", quiet)
        self.assertNotIn("has to move by", quiet)

    def test_nothing_in_the_library_or_the_command_opens_an_address_or_moves_a_site(self):
        for name in ("site_requests.py", "site-requests"):
            source = (PLATFORM / "bin" / name).read_text(encoding="utf-8")
            for never in ("urllib", "http.client", "requests.get", "socket", "curl", "wget"):
                self.assertNotIn(never, source, name)


class AMoveFromTheDesk(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = os.path.join(self.folder.name, "requests.json")
        self.now = datetime.datetime(2026, 12, 14, 9, 0, tzinfo=datetime.timezone.utc)

    def take(self, hosted=(), **request):
        sent = dict({"action": "site", "kind": "move", "name": "Coastal Sediments Group", "unit": "geo", "owner": PAT, "address": THERE,
                     "built": "wordpress", "move_by": "2027-03-01", "access": True, "redirect": True, "by": SAM}, **request)
        return desk.take_site_request(sent, tree(), {SAM: {}, PAT: {}}, self.now, self.path, hosted=hosted)

    def test_it_goes_on_the_hosting_teams_list_with_its_fields(self):
        made, refusal = self.take()
        self.assertEqual((refusal, made["kind"], made["address"], made["built"], made["move_by"], made["access"], made["redirect"]),
                         ("", "move", THERE, "wordpress", "2027-03-01", True, True))

    def test_a_box_from_the_desk_counts_only_as_true(self):
        made, _ = self.take(access="1", redirect="on")
        self.assertEqual((made["access"], made["redirect"]), (False, False))

    def test_what_the_host_refuses_comes_back_as_words(self):
        self.assertIn("built with", self.take(built="")[1])
        self.assertIn("nothing to move", self.take(hosted={"sediments.example.org"})[1])
        self.assertFalse(os.path.exists(self.path))

    def test_the_page_is_handed_the_address_as_words_and_the_day_under_its_own_name(self):
        self.take()
        mine, waiting = desk.asks_of(SAM, True, {SAM: {}, PAT: {}}, self.path)
        for entry in (mine[0], waiting[0]):
            self.assertEqual((entry["address"], entry["built"], entry["access"], entry["redirect"], entry["by_date"]),
                             (THERE, "wordpress", True, True, "2027-03-01"))
        # "by" on the hosting team's entry is still who asked.
        self.assertEqual(waiting[0]["by"], SAM)
        self.assertNotIn("by", mine[0])


class TheMoveOnThePage(unittest.TestCase):
    DASH = (PLATFORM / "desk" / "dash.js").read_text(encoding="utf-8")
    FORMS = (PLATFORM / "desk" / "forms.js").read_text(encoding="utf-8")
    PHP = (PLATFORM / "mu-plugin" / "research-web-hosting-desk.php").read_text(encoding="utf-8")

    def test_the_form_script_sends_what_the_form_asks(self):
        self.assertIn("( listed || move ) && ! /^https:", self.FORMS)
        for field in ("built: move ? value( 'built' )", "move_by: move ? value( 'by' )", "access: move ? ticked( 'access' )",
                      "redirect: move ? ticked( 'redirect' )", "address: listed || move ? value( 'address' )"):
            self.assertIn(field, self.FORMS)
        # A box's value is there whether or not it is ticked; it is read by whether it is.
        self.assertIn("box && box.checked ? '1' : ''", self.FORMS)

    def test_the_page_draws_every_field_the_script_reads(self):
        for name in ('name="built"', 'name="by"', 'name="access"', 'name="redirect"', 'name="kind" value="move"'):
            self.assertIn(name, self.DASH)

    def test_the_page_offers_the_words_the_host_keeps_for_what_it_is_built_with(self):
        built = self.DASH[self.DASH.index("const BUILT = {"):self.DASH.index("const KIND = {")]
        for word in site_requests.BUILT:
            self.assertRegex(built, r"[{\s]%s: '" % word)

    def test_the_desk_takes_the_kind_and_hands_the_host_two_real_booleans(self):
        self.assertIn("array( 'static', 'wordpress', 'unsure', 'listed', 'move' )", self.PHP)
        self.assertIn("in_array( $built, array( 'wordpress', 'files', 'other', 'unsure' ), true )", self.PHP)
        self.assertIn("$request['access']   = ! empty( $_POST['access'] );", self.PHP)
        self.assertIn("$request['redirect'] = ! empty( $_POST['redirect'] );", self.PHP)
        self.assertIn("$request['move_by']  = $move_by;", self.PHP)
        # The day is checked to be a day's shape before it leaves the desk; the host checks it is one that exists.
        self.assertIn(r"preg_match( '/\A\d{4}-\d{2}-\d{2}\z/', $move_by )", self.PHP)
        # The form's field is called "by"; it never travels under that name, which is kept for nobody: who asked is not a field.
        self.assertIn("$_POST['move_by']", self.PHP)
        self.assertNotIn("$_POST['by']", self.PHP)


class TheHostingTeamAnswersSomeoneWhoAskedToHelp(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.requests = os.path.join(self.folder.name, "requests.json")
        self.tree = os.path.join(self.folder.name, "tree.json")
        site_tree.save(tree(), self.tree)
        with site_requests.changing(self.requests) as data:
            site_requests.ask_help(data, LEE, "geo", "web", "I run the department's pages.", NOW, tree())
        self.ran = []

    def namer(self, done=True, words=("lee@example.edu is named on geo.",)):
        def name(one):
            self.ran.append(dict(one))
            return done, list(words)
        return name

    def answer(self, answer, label=None, identifier="R1", **more):
        return command.answer_to_help(identifier, answer, label, NOW, self.requests, self.tree, **more)

    def kept(self):
        return site_requests.load(self.requests)[0]["requests"][0]

    def test_a_yes_names_them_at_once_and_the_request_is_done(self):
        said, words = self.answer(site_requests.YES, name=self.namer())
        self.assertEqual(said, "R1 (lee@example.edu, who asked to look after the sites of geo) is now: named there")
        self.assertEqual(words, ["lee@example.edu is named on geo."])
        self.assertEqual((self.kept()["status"], self.kept()["answered_by"], self.kept()["counts"]), ("made", "", ""))
        self.assertEqual((self.ran[0]["by"], self.ran[0]["unit"], self.ran[0]["label"]), (LEE, "geo", "web"))

    def test_a_yes_can_give_another_word_for_what_they_are_there_for(self):
        self.answer(site_requests.YES, label="Comms", name=self.namer())
        self.assertEqual((self.ran[0]["label"], self.kept()["label"]), ("comms", "comms"))

    def test_a_yes_that_could_not_name_them_changes_nothing(self):
        before = Path(self.requests).read_text(encoding="utf-8")
        with self.assertRaises(site_requests.Refused) as nothing:
            self.answer(site_requests.YES, name=self.namer(False, ("There is no unit geo.",)))
        self.assertIn("could not be named on geo (There is no unit geo.).  Nothing was changed.", str(nothing.exception))
        self.assertEqual(Path(self.requests).read_text(encoding="utf-8"), before)
        self.assertEqual(self.kept()["status"], "waiting")

    def test_a_no_and_a_site_instead_name_nobody(self):
        said, words = self.answer(site_requests.NO, name=self.namer())
        self.assertEqual((said.rsplit(": ", 1)[1], words, self.ran, self.kept()["status"], self.kept()["answer"]), ("declined", [], [], "declined", ""))
        with site_requests.changing(self.requests) as data:
            site_requests.ask_help(data, SAM, "geo", "", "", NOW, tree())
        said, _ = self.answer(site_requests.OTHER, identifier="R2", name=self.namer())
        self.assertIn("sent to ask for a site instead", said)
        self.assertEqual(self.ran, [])

    def test_it_is_answered_once_and_only_a_request_to_help_takes_these_answers(self):
        self.answer(site_requests.NO)
        with self.assertRaises(site_requests.Refused):
            self.answer(site_requests.YES, name=self.namer())
        with site_requests.changing(self.requests) as data:
            site_requests.ask(data, SAM, "static", "Coastal Sediments Group", "geo", PAT, "", "", NOW)
        with self.assertRaises(site_requests.Refused) as wrong:
            self.answer(site_requests.YES, identifier="R2", name=self.namer())
        self.assertIn("--question", str(wrong.exception))
        self.assertEqual(self.ran, [])

    def test_the_tree_is_named_through_its_own_command_one_word_an_argument(self):
        calls = []

        class Ran:
            returncode, stdout, stderr = 0, "lee@example.edu is named on geo.\nTold by mail: lee@example.edu.\n", ""

        def run(arguments, **how):
            calls.append((arguments, how))
            return Ran()
        done, words = command.name_on_unit({"by": LEE, "unit": "geo", "label": "web"}, run=run)
        self.assertEqual((done, words), (True, ["lee@example.edu is named on geo.", "Told by mail: lee@example.edu."]))
        self.assertEqual(calls[0][0][1:], ["--staff", LEE, "--on", "geo", "--label=web"])
        self.assertTrue(calls[0][0][0].endswith("/site-tree"))
        self.assertNotIn("shell", calls[0][1])
        command.name_on_unit({"by": LEE, "unit": "top", "label": ""}, run=run)
        self.assertEqual(calls[1][0][1:], ["--staff", LEE, "--on", "top"])

        class Failed:
            returncode, stdout, stderr = 1, "", "The tree could not be read.\n"
        self.assertEqual(command.name_on_unit({"by": LEE, "unit": "geo"}, run=lambda *a, **k: Failed()), (False, ["The tree could not be read."]))

    def test_the_request_shows_what_to_check_and_the_three_answers(self):
        shown = "\n".join(command.in_full(self.kept(), tree()))
        for words in ("who           lee@example.edu", "Geology (geo)", "there for     web", "they wrote    I run the department's pages.",
                      "check that looking after this unit's sites is their work", "invited onto that group's site by its owner",
                      "sudo site-requests R1 --yes", "sudo site-requests R1 --no", "sudo site-requests R1 --other"):
            self.assertIn(words, shown)
        self.assertIn("asks to look after this unit's sites", command.in_brief(self.kept()))

    def test_a_leads_yes_that_waits_shows_when_it_counts_and_how_to_take_it_back(self):
        led = tree()
        site_tree.set_lead(led, PAT, "geo", by="root", day="2026-12-01")
        with site_requests.changing(self.requests) as data:
            site_requests.answer_help(data, "R1", site_requests.YES, NOW, led, by=PAT)
        shown = "\n".join(command.in_full(self.kept(), led))
        self.assertIn("pat@example.edu, a lead, said yes on 2026-12-14.  It counts from 2026-12-15 09:00:00 UTC.", shown)
        self.assertIn("sudo site-tree --cancel lee@example.edu --on geo", shown)
        self.assertNotIn("--yes", shown)
        self.assertIn("a lead said yes, it counts 2026-12-15", command.in_brief(self.kept()))

    def test_the_command_takes_one_answer_and_a_label_only_with_a_yes(self):
        source = (PLATFORM / "bin" / "site-requests").read_text(encoding="utf-8")
        self.assertIn("if len(answers) + len(to_help) > 1:", source)
        self.assertIn("if arguments.label is not None and to_help != [site_requests.YES]:", source)
        # Nothing here writes the tree: naming is the tree's own command's work.
        for never in ("site_tree.save", "add_staff", "set_lead"):
            self.assertNotIn(never, source)


if __name__ == "__main__":
    unittest.main()
