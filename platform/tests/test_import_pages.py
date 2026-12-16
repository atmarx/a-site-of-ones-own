"""import-pages against a site that has been edited: what is the site's, what is the build's, and what is both."""

import contextlib
import importlib.machinery
import importlib.util
import io
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

PLATFORM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLATFORM / "bin"))
import md2blocks  # noqa: E402

_loader = importlib.machinery.SourceFileLoader("import_pages_for_merging", str(PLATFORM / "bin" / "import-pages"))
_spec = importlib.util.spec_from_loader(_loader.name, _loader)
tool = importlib.util.module_from_spec(_spec)
_loader.exec_module(tool)

HOME = "# Welcome\n\nThe first paragraph.\n\nAsk the team: [how to reach support].\n\n[Start](start.md)\n"
START = "# Start here\n\nStep one.\n\nStep two.\n"


class Site(tool.Site):
    """A site that keeps its pages in a dictionary.  Only `run` is the test's; the rest is the importer's own."""

    def __init__(self):
        self.pages, self.options, self.calls = {}, {}, []

    def run(self, *arguments, check=True, given=None, environment=None):
        self.calls.append(arguments)
        if arguments[0] == "eval" and arguments[1] == tool.LOAD_MERGED:
            # WordPress's filter, as far as this test needs it: a script is taken out, and so is a click handler.
            text = Path(environment["RWH_FILE"]).read_text(encoding="utf-8")
            clean = re.sub(r' on\w+="[^"]*"', "", re.sub(r"<script.*?</script>", "", text, flags=re.S))
            self.pages[int(environment["RWH_PAGE"])]["content"] = clean
            return "%d %d" % (len(text), len(clean))
        if arguments[:2] == ("post", "list"):
            wanted = next(a.split("=", 1)[1] for a in arguments if a.startswith("--meta_value="))
            return " ".join(str(i) for i, page in self.pages.items() if page["meta"].get(tool.PATH_KEY) == wanted)
        if arguments[:2] == ("post", "create"):
            number = len(self.pages) + 10
            self.pages[number] = {"content": Path(arguments[2]).read_text(encoding="utf-8"), "meta": {},
                                  "status": next(a.split("=", 1)[1] for a in arguments if a.startswith("--post_status="))}
            return "%d\n" % number
        if arguments[:2] == ("post", "update"):
            if len(arguments) > 3 and not arguments[3].startswith("--"):
                self.pages[int(arguments[2])]["content"] = Path(arguments[3]).read_text(encoding="utf-8")
            return ""
        if arguments[:2] == ("post", "get"):
            return self.pages[int(arguments[2])]["content"]
        if arguments[:3] == ("post", "meta", "get"):
            return self.pages[int(arguments[3])]["meta"].get(arguments[4], "")
        if arguments[:3] == ("post", "meta", "update"):
            self.pages[int(arguments[3])]["meta"][arguments[4]] = arguments[5] if len(arguments) > 5 else given
            return ""
        if arguments[0] == "option":
            self.options[arguments[2]] = arguments[3]
            return ""
        raise AssertionError("the importer asked the site something this test does not know: %r" % (arguments,))

    def at(self, path):
        return next(page for page in self.pages.values() if page["meta"][tool.PATH_KEY] == (path or "/"))

    def edit(self, path, old, new):
        page = self.at(path)
        self.assertion = page["content"].count(old)
        page["content"] = page["content"].replace(old, new)
        return self.assertion


class Loading(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.source, self.site, self.builds = Path(self.folder.name) / "source", Site(), 0
        self.source.mkdir()
        self.write(home=HOME, start=START)

    def write(self, home=None, start=None):
        if home is not None:
            (self.source / "index.md").write_text(home, encoding="utf-8")
        if start is not None:
            (self.source / "start.md").write_text(start, encoding="utf-8")

    def load(self, *options, words=None, status=0):
        self.builds += 1
        out = Path(self.folder.name) / ("build-%d" % self.builds)
        md2blocks.build(self.source, out, words)
        said = io.StringIO()
        with mock.patch.object(tool, "Site", lambda path, wp: self.site), mock.patch.object(tool.os, "geteuid", lambda: 1000), \
                mock.patch.object(sys, "argv", ["import-pages", str(out), "--path", "/nowhere"] + list(options)), \
                contextlib.redirect_stdout(said), contextlib.redirect_stderr(said):
            self.assertEqual(tool.main(), status, said.getvalue())
        return said.getvalue()


class WhoseThePageIs(Loading):
    def test_a_first_load_keeps_what_it_loaded_with_each_page(self):
        said = self.load()
        self.assertIn("2 created, 0 updated, 0 unchanged, 0 kept as edited, 0 changed on both sides", said)
        for path in ("", "start"):
            page = self.site.at(path)
            self.assertEqual(tool.digest(page["meta"][tool.LOADED_KEY]), tool.digest(page["content"]))
            self.assertEqual(page["meta"][tool.HASH_KEY], tool.digest(page["content"]))

    def test_what_it_loaded_is_given_on_the_commands_input_and_never_as_an_argument(self):
        self.load()
        for call in self.site.calls:
            if call[:3] == ("post", "meta", "update") and call[4] == tool.LOADED_KEY:
                self.assertEqual(len(call), 5, "the page's markup was handed over as an argument")

    def test_a_page_nobody_edited_takes_the_builds_new_words(self):
        self.load()
        self.write(start=START.replace("Step two.", "Step two, rewritten."))
        said = self.load()
        self.assertIn("updated  /start", said)
        self.assertIn("Step two, rewritten.", self.site.at("start")["content"])
        self.assertEqual(tool.digest(self.site.at("start")["meta"][tool.LOADED_KEY]), tool.digest(self.site.at("start")["content"]))

    def test_an_edited_page_the_build_has_nothing_new_for_is_the_sites_and_said_quietly(self):
        self.load()
        self.assertEqual(self.site.edit("start", "Step one.", "Step one, our way."), 1)
        self.write(home=HOME.replace("The first paragraph.", "A better first paragraph."))
        said = self.load()
        self.assertIn("yours    /start  (edited on the site; the build has nothing new for it)", said)
        self.assertNotIn("both     /", said)
        self.assertIn("1 updated, 0 unchanged, 1 kept as edited, 0 changed on both sides", said)
        self.assertIn("Step one, our way.", self.site.at("start")["content"])
        self.assertNotIn("for a person to settle", said)

    def test_a_page_changed_on_both_sides_is_kept_and_named_for_a_person(self):
        self.load()
        self.site.edit("start", "Step one.", "Step one, our way.")
        self.write(start=START.replace("Step two.", "Step two, rewritten."))
        said = self.load()
        self.assertIn("both     /start  (edited on the site, and changed in the build; the site's is kept)", said)
        self.assertIn("0 kept as edited, 1 changed on both sides", said)
        self.assertIn("--diff shows what changed in each; then --take PAGE", said)
        self.assertNotIn("    - ", said)
        page = self.site.at("start")["content"]
        self.assertIn("Step one, our way.", page)
        self.assertNotIn("rewritten", page)
        # And it goes on being said, load after load, until someone settles it.
        self.assertIn("both     /start", self.load())


class WhatChanged(Loading):
    def both(self):
        self.load()
        self.site.edit("start", "Step one.", "Step one, our way.")

    def test_diff_shows_only_what_the_build_changed_in_words(self):
        self.both()
        self.write(start=START.replace("Step two.", "Step two, rewritten."))
        said = self.load("--diff")
        self.assertIn("what changed in the build's page since this site last took it or counted it as seen", said)
        self.assertIn("    - Step two.\n    + Step two, rewritten.\n", said)
        # The site's own edit is no part of what the build changed, and no markup is shown.
        self.assertNotIn("our way", said)
        self.assertNotIn("wp:paragraph", said)
        self.assertNotIn("not on the site's page", said)

    def test_a_line_edited_on_both_sides_is_marked(self):
        self.both()
        self.write(start=START.replace("Step one.", "Step one, said better."))
        said = self.load("--diff")
        self.assertIn("    - Step one.    [not on the site's page]\n    + Step one, said better.\n", said)

    def test_a_link_that_goes_somewhere_else_is_a_change_a_reader_meets(self):
        before = tool.words('<p>See <a href="/start/">the start</a>.</p>')
        after = tool.words('<p>See <a class="x" href="/begin/">the start</a>.</p>')
        self.assertEqual(before, ["See the start (/start/)."])
        self.assertEqual(tool.changes(before, after), ["    - See the start (/start/).", "    + See the start (/begin/)."])

    def test_markup_the_editor_rewrote_is_no_change_of_words(self):
        loaded = "<!-- wp:heading --><h2>Aims</h2><!-- /wp:heading -->\n<!-- wp:list --><ul><li>One</li><li>Two &amp; three</li></ul><!-- /wp:list -->"
        edited = '<!-- wp:heading -->\n<h2 class="wp-block-heading">Aims</h2>\n<!-- /wp:heading -->\n\n<!-- wp:list -->\n<ul class="wp-block-list"><!-- wp:list-item -->\n<li>One</li>\n<!-- /wp:list-item -->\n\n<!-- wp:list-item -->\n<li>Two &amp; three</li>\n<!-- /wp:list-item --></ul>\n<!-- /wp:list -->'
        self.assertEqual(tool.words(loaded), ["Aims", "One", "Two & three"])
        self.assertEqual(tool.words(loaded), tool.words(edited))
        self.assertEqual(tool.difference(loaded, edited, loaded.replace("<h2>", '<h2 class="a">'))[1:], ["    only its markup changed, not its words"])

    def test_a_page_an_earlier_release_loaded_is_set_against_the_site_and_says_so(self):
        self.both()
        del self.site.at("start")["meta"][tool.LOADED_KEY]
        self.write(start=START.replace("Step two.", "Step two, rewritten."))
        said = self.load("--diff")
        self.assertIn("both     /start", said)
        self.assertIn("Nothing was kept of what this site last took", said)
        self.assertIn("    - Step one, our way.\n", said)
        self.assertIn("    + Step two, rewritten.\n", said)

    def test_an_unchanged_page_from_an_earlier_release_has_what_it_took_kept_from_now_on(self):
        self.load()
        del self.site.at("start")["meta"][tool.LOADED_KEY]
        self.load()
        self.assertEqual(tool.digest(self.site.at("start")["meta"][tool.LOADED_KEY]), tool.digest(self.site.at("start")["content"]))
        # So a later edit there, with nothing new in the build, is the site's and not "both".
        self.site.edit("start", "Step one.", "Step one, our way.")
        self.assertIn("yours    /start", self.load())


class SettlingIt(Loading):
    def both(self):
        self.load()
        self.site.edit("start", "Step one.", "Step one, our way.")
        self.write(start=START.replace("Step two.", "Step two, rewritten."))

    def test_take_replaces_that_page_and_no_other(self):
        self.both()
        self.site.edit("", "The first paragraph.", "Our own first paragraph.")
        self.write(home=HOME.replace("The first paragraph.", "A better first paragraph."))
        said = self.load("--take", "/start")
        self.assertIn("updated  /start  (site edits replaced)", said)
        self.assertIn("both     /  (edited on the site", said)
        self.assertIn("Step two, rewritten.", self.site.at("start")["content"])
        self.assertNotIn("our way", self.site.at("start")["content"])
        self.assertIn("Our own first paragraph.", self.site.at("")["content"])
        self.assertIn("unchanged", self.load("--keep", "/"))

    def test_keep_leaves_the_page_and_is_quiet_until_the_build_changes_it_again(self):
        self.both()
        said = self.load("--keep", "start")
        self.assertIn("kept     /start  (the site's; the build's page is counted as seen)", said)
        self.assertIn("Step one, our way.", self.site.at("start")["content"])
        self.assertNotIn("rewritten", self.site.at("start")["content"])
        again = self.load()
        self.assertIn("yours    /start", again)
        self.assertNotIn("both     /", again)
        self.write(start=START.replace("Step two.", "Step two, rewritten twice."))
        later = self.load("--diff")
        self.assertIn("both     /start", later)
        # Set against what was last counted as seen, so only the newest change is shown.  The site kept its own
        # "Step two." then, so the line the build has moved on from was never on its page, and that is said.
        self.assertIn("    - Step two, rewritten.    [not on the site's page]\n    + Step two, rewritten twice.\n", later)

    def test_a_dry_run_settles_nothing(self):
        self.both()
        before = json.dumps(self.site.pages, sort_keys=True)
        for options in (("--take", "start"), ("--keep", "start"), ("--overwrite",), ("--diff",)):
            said = self.load("--dry-run", *options)
            self.assertIn("(dry run: nothing was changed)", said)
            self.assertEqual(json.dumps(self.site.pages, sort_keys=True), before, options)
        self.assertIn("would be kept     /start", self.load("--dry-run", "--keep", "start"))

    def test_overwrite_still_takes_the_builds_page_everywhere(self):
        self.both()
        self.assertIn("updated  /start  (site edits replaced)", self.load("--overwrite"))
        self.assertIn("2 unchanged", self.load())

    def test_a_page_that_is_not_in_the_build_stops_it_before_anything_changes(self):
        self.both()
        before = json.dumps(self.site.pages, sort_keys=True)
        said = self.load("--take", "strat", status=1)
        self.assertIn("FAILED: --take strat: the build has no page at /strat", said)
        self.assertIn("FAILED: /start is named by more than one of --take, --keep and --merged", self.load("--take", "start", "--keep", "/start/", status=1))
        self.assertEqual(json.dumps(self.site.pages, sort_keys=True), before)

    def test_keep_on_a_page_nobody_edited_says_so_and_loads_it(self):
        self.load()
        self.write(start=START.replace("Step two.", "Step two, rewritten."))
        said = self.load("--keep", "start")
        self.assertIn("note     /start is as it was last loaded, so there is nothing of the site's to keep", said)
        self.assertIn("updated  /start", said)

    def test_a_page_the_importer_did_not_make_is_never_touched(self):
        self.load()
        self.site.pages[99] = {"content": "<p>Our office hours.</p>", "meta": {}, "status": "publish"}
        self.write(home=HOME.replace("The first paragraph.", "A better first paragraph."))
        self.load("--overwrite")
        self.assertEqual(self.site.pages[99], {"content": "<p>Our office hours.</p>", "meta": {}, "status": "publish"})


class OnePageFromBoth(Loading):
    """The three versions go out as files, and the page somebody wrote from them comes back."""

    def both(self):
        self.load()
        self.site.edit("start", "Step one.", "Step one, our way.")
        self.write(start=START.replace("Step two.", "Step two, rewritten."))
        self.work = Path(self.folder.name) / "work"

    def test_versions_writes_three_files_and_changes_nothing(self):
        self.both()
        before = json.dumps(self.site.pages, sort_keys=True)
        del self.site.calls[:]
        said = self.load("--versions", "/start", "--into", str(self.work))
        self.assertIn("/start  in %s: taken.html, site.html, build.html" % (self.work / "start"), said)
        self.assertIn("Nothing on the site was changed.", said)
        self.assertEqual(json.dumps(self.site.pages, sort_keys=True), before)
        taken, site, build = ((self.work / "start" / name).read_text(encoding="utf-8") for name in ("taken.html", "site.html", "build.html"))
        self.assertIn("Step one.", taken)
        self.assertIn("Step two.", taken)
        self.assertIn("Step one, our way.", site)
        self.assertNotIn("rewritten", site)
        self.assertIn("Step two, rewritten.", build)
        self.assertNotIn("our way", build)
        for call in self.site.calls:
            self.assertNotIn(call[:2], (("post", "update"), ("post", "create")))
            self.assertNotEqual(call[:3], ("post", "meta", "update"))

    def test_the_front_page_has_a_folder_with_a_name_and_an_older_load_has_no_taken_file(self):
        self.both()
        del self.site.at("")["meta"][tool.LOADED_KEY]
        (self.work / "front-page").mkdir(parents=True)
        (self.work / "front-page" / "taken.html").write_text("left from another day", encoding="utf-8")
        said = self.load("--versions", "/", "--into", str(self.work))
        self.assertIn("(nothing kept of what it took) site.html, build.html", said)
        self.assertEqual(sorted(p.name for p in (self.work / "front-page").iterdir()), ["build.html", "site.html"])

    def test_versions_goes_alone_and_needs_somewhere_to_write(self):
        self.both()
        self.assertIn("--versions PAGE and --into FOLDER go together", self.load("--versions", "start", status=1))
        self.assertIn("--versions only writes files", self.load("--versions", "start", "--into", str(self.work), "--take", "start", status=1))
        self.assertIn("the build has no page at /strat", self.load("--versions", "strat", "--into", str(self.work), status=1))
        self.assertFalse(self.work.exists())

    def test_the_merged_page_is_loaded_and_is_the_sites_from_then_on(self):
        self.both()
        self.load("--versions", "start", "--into", str(self.work))
        site = (self.work / "start" / "site.html").read_text(encoding="utf-8")
        page = self.work / "start" / "merged.html"
        page.write_text(site.replace("Step two.", "Step two, rewritten."), encoding="utf-8")
        said = self.load("--merged", "/start=%s" % page)
        self.assertIn("merged   /start  (the page from merged.html is loaded; the build's is counted as seen)", said)
        self.assertIn("1 merged by hand", said)
        self.assertNotIn("WordPress took out", said)
        now = self.site.at("start")["content"]
        self.assertIn("Step one, our way.", now)
        self.assertIn("Step two, rewritten.", now)
        # It has both, so it is neither the build's page nor what was last loaded: it stays the site's.
        again = self.load()
        self.assertIn("yours    /start", again)
        self.assertNotIn("merged by hand", again)
        self.write(start=START.replace("Step two.", "Step two, rewritten twice."))
        later = self.load("--diff")
        self.assertIn("both     /start", later)
        self.assertIn("    - Step two, rewritten.\n    + Step two, rewritten twice.\n", later)

    def test_what_an_editor_may_not_save_is_taken_out_and_said(self):
        self.both()
        page = Path(self.folder.name) / "merged.html"
        page.write_text('<!-- wp:paragraph -->\n<p onclick="x()">Both.</p>\n<!-- /wp:paragraph --><script>x()</script>', encoding="utf-8")
        said = self.load("--merged", "start=%s" % page)
        self.assertIn("note     /start: WordPress took out what an editor may not save", said)
        self.assertEqual(self.site.at("start")["content"], "<!-- wp:paragraph -->\n<p>Both.</p>\n<!-- /wp:paragraph -->")
        self.assertIn("wp_kses_post( $text )", tool.LOAD_MERGED)
        self.assertNotIn("post_content' => $text", tool.LOAD_MERGED)

    def test_a_dry_run_loads_nothing(self):
        self.both()
        page = Path(self.folder.name) / "merged.html"
        page.write_text("<p>Both.</p>", encoding="utf-8")
        before = json.dumps(self.site.pages, sort_keys=True)
        said = self.load("--dry-run", "--merged", "start=%s" % page)
        self.assertIn("would be merged   /start", said)
        self.assertEqual(json.dumps(self.site.pages, sort_keys=True), before)

    def test_a_file_that_is_not_there_an_empty_one_and_a_page_named_twice_stop_it_first(self):
        self.both()
        before = json.dumps(self.site.pages, sort_keys=True)
        empty, page = Path(self.folder.name) / "empty.html", Path(self.folder.name) / "merged.html"
        empty.write_text("", encoding="utf-8")
        page.write_text("<p>Both.</p>", encoding="utf-8")
        for options, why in ((("--merged", "start=/nowhere/merged.html"), "there is no file at /nowhere/merged.html"),
                             (("--merged", "start"), "It is written PAGE=FILE"),
                             (("--merged", "start=%s" % empty), "is empty, or larger than a page is"),
                             (("--merged", "strat=%s" % page), "the build has no page at /strat"),
                             (("--merged", "start=%s" % page, "--merged", "/start/=%s" % page), "--merged names /start twice"),
                             (("--merged", "start=%s" % page, "--keep", "start"), "named by more than one of --take, --keep and --merged")):
            self.assertIn(why, self.load(*options, status=1), options)
        self.assertEqual(json.dumps(self.site.pages, sort_keys=True), before)

    def test_a_page_this_site_never_loaded_cannot_be_merged_into(self):
        self.both()
        (self.source / "new.md").write_text("# New\n\nWords.\n", encoding="utf-8")
        page = Path(self.folder.name) / "merged.html"
        page.write_text("<p>Both.</p>", encoding="utf-8")
        before = json.dumps(self.site.pages, sort_keys=True)
        self.assertIn("--merged /new: this site has no page loaded from that path yet", self.load("--merged", "new=%s" % page, status=1))
        self.assertEqual(json.dumps(self.site.pages, sort_keys=True), before)


class AnInstitutionsOwnFacts(Loading):
    """Said in a words file and filled in as the pages are built, so nobody edits a page to say them."""

    WORDS = {"how to reach support": "write to [the web team](mailto:webhelp@example.edu)"}

    def test_a_fact_is_filled_in_and_the_page_is_still_the_builds_to_update(self):
        self.load(words=self.WORDS)
        home = self.site.at("")["content"]
        self.assertIn('Ask the team: write to <a href="mailto:webhelp@example.edu">the web team</a>.', home)
        self.assertNotIn("[how to reach support]", home)
        # A later release changes that page.  Nobody edited it on the site, so it simply loads.
        self.write(home=HOME.replace("The first paragraph.", "A better first paragraph."))
        said = self.load(words=self.WORDS)
        self.assertIn("updated  /\n", said)
        self.assertNotIn("both     /", said)
        self.assertIn("A better first paragraph.", self.site.at("")["content"])
        self.assertIn("the web team</a>", self.site.at("")["content"])

    def test_changing_the_fact_changes_the_page_at_the_next_load(self):
        self.load(words=self.WORDS)
        self.load(words={"how to reach support": "call 5-0100"})
        self.assertIn("Ask the team: call 5-0100.", self.site.at("")["content"])

    def test_with_no_file_the_brackets_stay(self):
        self.load()
        self.assertIn("Ask the team: [how to reach support].", self.site.at("")["content"])


class FillingIn(unittest.TestCase):
    def test_only_a_named_phrase_written_exactly_and_never_a_links_text_or_code(self):
        words = {"the desk": "the hosting desk", "two working days": "a week"}
        text = "Sign in to [the desk].  Within [two working days].  [the desk](desk.md) and `[the desk]` and [The desk] and [like this]."
        used = set()
        self.assertEqual(md2blocks.fill(text, words, used),
                         "Sign in to the hosting desk.  Within a week.  [the desk](desk.md) and `[the desk]` and [The desk] and [like this].")
        self.assertEqual(used, {"the desk", "two working days"})
        self.assertEqual(md2blocks.fill(text, None), text)
        self.assertEqual(md2blocks.fill(text, {}), text)

    def test_a_value_is_not_searched_for_names_of_its_own(self):
        self.assertEqual(md2blocks.fill("[a b] [c d]", {"a b": "[c d]", "c d": "x"}), "[c d] x")

    def test_the_file_is_one_object_of_one_line_values_with_nothing_left_to_fill_in(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "words.json"
            for bad, why in (('[]', '"words" object'), ('{"words": []}', '"words" object'), ('{"words": {"a b": 3}}', "one line of words"),
                             ('{"words": {"a b": "one\\ntwo"}}', "one line of words"), ('{"words": {"a b": " "}}', "one line of words"),
                             ('{"words": {"a]b": "x"}}', "not a name a page can have in brackets"), ('{"words": {"!TIP": "x"}}', "not a name"),
                             ('{"words": {" ": "x"}}', "not a name"), ('{"words": {"a b": "REPLACE_WITH_SOMETHING"}}', "still has REPLACE_WITH_ in it"),
                             ('{"words"', "could not be read as JSON")):
                path.write_text(bad, encoding="utf-8")
                with self.assertRaises(md2blocks.ConversionError) as stopped:
                    md2blocks.read_words(path)
                self.assertIn(why, str(stopped.exception), bad)
            path.write_text('{"_about": "x", "words": {"a b": " said "}}', encoding="utf-8")
            self.assertEqual(md2blocks.read_words(path), {"a b": "said"})

    def test_a_name_no_page_has_is_said_and_the_build_still_stands(self):
        with tempfile.TemporaryDirectory() as folder:
            source, out, words = Path(folder) / "s", Path(folder) / "o", Path(folder) / "w.json"
            source.mkdir()
            (source / "index.md").write_text("# Home\n\nWithin [two working days].\n", encoding="utf-8")
            words.write_text(json.dumps({"words": {"two working days": "a week", "the old name": "x"}}), encoding="utf-8")
            said = io.StringIO()
            with contextlib.redirect_stdout(said), contextlib.redirect_stderr(said):
                self.assertEqual(md2blocks.main(["md2blocks.py", str(source), str(out), "--words", str(words)]), 0)
            self.assertIn("no page has that in brackets", said.getvalue())
            self.assertIn("[the old name]", said.getvalue())
            self.assertNotIn("[two working days]", said.getvalue())
            self.assertIn("Within a week.", (out / "index.html").read_text(encoding="utf-8"))
            words.write_text(json.dumps({"words": {"two working days": "REPLACE_WITH_HOW_LONG"}}), encoding="utf-8")
            with contextlib.redirect_stdout(said), contextlib.redirect_stderr(said):
                self.assertEqual(md2blocks.main(["md2blocks.py", str(source), str(out), "--words", str(words)]), 1)
                self.assertEqual(md2blocks.main(["md2blocks.py", str(source), str(out), "--words"]), 2)


class TheGuidesOwnFacts(unittest.TestCase):
    """The overlay's example names every fact the guide leaves to an institution, and nothing the guide does not have."""

    GUIDE = PLATFORM.parent / "guide"
    EXAMPLE = PLATFORM.parent / "templates" / "overlay" / "guide" / "words.json"
    # Bracketed in the guide and not an institution's to say: they show a reader what brackets look like.
    SHOWN = {"like this", "agency", "number", "month, year"}

    def bracketed(self):
        found = set()
        for page in self.GUIDE.rglob("*.md"):
            plain = "".join(part for number, part in enumerate(md2blocks._CODE_SPAN.split(page.read_text(encoding="utf-8"))) if not number % 2)
            found.update(re.findall(r"(?<![!\\])\[(?![!x \]])([^\]\[\n]{2,90})\](?![(:\[])", plain))
        return found

    def test_every_fact_the_guide_leaves_open_has_a_name_in_the_example_and_no_name_is_spare(self):
        names = set(json.loads(self.EXAMPLE.read_text(encoding="utf-8"))["words"])
        self.assertEqual(self.bracketed() - self.SHOWN, names,
                         "a bracketed fact in guide/ and the names in templates/overlay/guide/words.json have to agree")

    def test_the_example_is_not_yet_anyones_and_says_so_to_the_build(self):
        with self.assertRaises(md2blocks.ConversionError) as stopped:
            md2blocks.read_words(self.EXAMPLE)
        self.assertIn("still has REPLACE_WITH_ in it", str(stopped.exception))

    def test_filled_in_the_guide_builds_with_no_brackets_left_but_the_ones_it_shows(self):
        names = json.loads(self.EXAMPLE.read_text(encoding="utf-8"))["words"]
        with tempfile.TemporaryDirectory() as folder:
            unused = []
            md2blocks.build(self.GUIDE, Path(folder) / "out", {name: "[said](https://example.edu/)" for name in names}, unused)
            self.assertEqual(unused, [])
            built = "\n".join(page.read_text(encoding="utf-8") for page in (Path(folder) / "out").rglob("*.html"))
            for name in names:
                self.assertNotIn("[%s]" % name, built)


if __name__ == "__main__":
    unittest.main()
