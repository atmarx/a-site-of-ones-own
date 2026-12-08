import shutil
import os
import importlib.machinery
import importlib.util
import argparse
import contextlib
import io
import json
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[2]
_path = str(REPOSITORY / "platform" / "bin" / "import-posts")
_loader = importlib.machinery.SourceFileLoader("import_posts", _path)
_spec = importlib.util.spec_from_loader("import_posts", _loader)
tool = importlib.util.module_from_spec(_spec)
_loader.exec_module(tool)

ENTRY = "---\ndate: 2026-12-04 20:46\ncommit: abc1234\n---\n# A title\n\nSome text, and [another](2026-08-09-first.md).\n"
FIRST = "---\ndate: 2026-08-09\n---\n# First\n\nHello.  See [about](../about.md).\n"


class HeaderTests(unittest.TestCase):
    def test_header_and_body_are_separated(self):
        header, body = tool.split_header(ENTRY)
        self.assertEqual(header, {"date": "2026-12-04 20:46", "commit": "abc1234"})
        self.assertTrue(body.startswith("# A title"))

    def test_missing_or_unclosed_header_is_refused(self):
        for text in ("# No header\n", "---\ndate: 2026-01-01\n# never closed\n", "---\nnonsense\n---\n# T\n"):
            with self.assertRaises(tool.EntryError):
                tool.split_header(text)

    def test_dates(self):
        self.assertEqual(tool.parse_date("2026-12-04 20:46").hour, 20)
        self.assertEqual(tool.parse_date("2026-12-04").hour, 0)
        with self.assertRaises(tool.EntryError):
            tool.parse_date("last Tuesday")


class EntryTests(unittest.TestCase):
    def directory(self, files):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        for name, text in files.items():
            path = Path(holder.name) / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        return holder.name

    def test_entries_come_back_oldest_first_with_links_resolved(self):
        entries, _ = tool.read_entries(self.directory({
            "entries/2026-12-04-a-title.md": ENTRY, "entries/2026-08-09-first.md": FIRST}))
        self.assertEqual([entry["slug"] for entry in entries], ["first", "a-title"])
        self.assertIn('href="/first/"', entries[1]["markup"])
        self.assertIn('href="/about/"', entries[0]["markup"])
        self.assertNotIn("A title", entries[1]["markup"], "the title is the post's title, not part of its body")

    def test_date_must_match_the_file_name(self):
        with self.assertRaises(tool.EntryError) as caught:
            tool.read_entries(self.directory({"entries/2026-12-05-a-title.md": ENTRY}))
        self.assertIn("does not match the file name", str(caught.exception))

    def test_badly_named_file_is_refused(self):
        with self.assertRaises(tool.EntryError):
            tool.read_entries(self.directory({"entries/notes.md": ENTRY}))

    def test_link_to_a_missing_entry_is_refused(self):
        with self.assertRaises(tool.EntryError):
            tool.read_entries(self.directory({"entries/2026-12-04-a-title.md": ENTRY}))

    def test_the_projects_own_entries_build(self):
        entries, _ = tool.read_entries(REPOSITORY / "blog")
        self.assertGreaterEqual(len(entries), 7)
        for entry in entries:
            self.assertIn("<!-- wp:paragraph -->", entry["markup"])



class Site:
    """A WordPress site holding one post, as the importer's own Site answers."""

    def __init__(self, title, markup):
        self.title, self.markup, self.calls = title, markup, []
        self.fields = {tool.pages.PATH_KEY: "2026-12-04-an-entry", tool.pages.HASH_KEY: tool.pages.digest(markup)}

    def run(self, *arguments):
        self.calls.append(arguments)
        if arguments[:2] == ("post", "list"):
            return "7"
        if arguments[:2] == ("post", "get"):
            return self.title + "\n"
        if arguments[:2] == ("post", "update"):
            for argument in arguments:
                if argument.startswith("--post_title="):
                    self.title = argument.split("=", 1)[1]
        return ""

    def content(self, identifier):
        return self.markup

    def meta(self, identifier, key):
        return self.fields.get(key, "")

    def set_meta(self, identifier, key, value):
        self.fields[key] = value


class RetitlingTests(unittest.TestCase):
    """The same words under a new title still reach the site."""

    def put(self, site, title, dry_run=False):
        counts = {"created": 0, "updated": 0, "unchanged": 0, "kept": 0}
        arguments = argparse.Namespace(dry_run=dry_run, overwrite=False)
        fields = ["--post_title=%s" % title, "--post_name=an-entry", "--post_date=2026-12-04 20:46:00"]
        with contextlib.redirect_stdout(io.StringIO()) as said:
            tool.put(site, "post", "2026-12-04-an-entry", fields, site.markup, arguments, counts, "2026-12-04  %s" % title, "publish")
        return counts, said.getvalue()

    def updates(self, site):
        return [call for call in site.calls if call[:2] == ("post", "update")]

    def test_an_entry_whose_words_and_title_are_as_they_were_is_left_alone(self):
        site = Site("A plain title", "<p>Words.</p>")
        counts, said = self.put(site, "A plain title")
        self.assertEqual((counts["unchanged"], counts["updated"], self.updates(site)), (1, 0, []))

    def test_a_new_title_over_the_same_words_is_carried_and_the_date_is_kept(self):
        site = Site("A clever title", "<p>Words.</p>")
        counts, said = self.put(site, "A plain title")
        self.assertEqual((counts["unchanged"], counts["updated"]), (0, 1))
        self.assertIn("retitled", said)
        update = self.updates(site)[0]
        self.assertIn("--post_title=A plain title", update)
        self.assertIn("--post_date=2026-12-04 20:46:00", update)
        self.assertIn("--edit_date=1", update)
        self.assertEqual(self.put(site, "A plain title")[0]["unchanged"], 1, "and the next import finds nothing to do")

    def test_a_title_the_site_stores_with_its_marks_encoded_is_the_same_title(self):
        site = Site("Bread &amp; butter: a site&#039;s own", "<p>Words.</p>")
        counts, said = self.put(site, "Bread & butter: a site's own")
        self.assertEqual((counts["unchanged"], self.updates(site)), (1, []))

    def test_a_dry_run_says_so_and_changes_nothing(self):
        site = Site("A clever title", "<p>Words.</p>")
        counts, said = self.put(site, "A plain title", dry_run=True)
        self.assertIn("would be retitled", said)
        self.assertEqual(self.updates(site), [])


class ManyWriters(unittest.TestCase):
    """A log with more than one writer gives each entry its own name."""

    def folder(self, **files):
        root = tempfile.mkdtemp()
        os.mkdir(os.path.join(root, "entries"))
        for name, text in files.items():
            with open(os.path.join(root, "entries", name.replace("_", "-") + ".md"), "w", encoding="utf-8") as handle:
                handle.write(text)
        self.addCleanup(shutil.rmtree, root)
        return root

    def test_an_entry_says_who_wrote_it_and_one_that_does_not_says_nothing(self):
        entries, _ = tool.read_entries(self.folder(
            **{"2026_12_04_one": "---\ndate: 2026-12-04\nauthor: pat\n---\n# One\n\nWords.\n",
               "2026_12_05_two": "---\ndate: 2026-12-05\n---\n# Two\n\nWords.\n"}))
        self.assertEqual([entry["author"] for entry in entries], ["pat", ""])

    def test_a_name_that_could_not_be_a_sign_in_name_is_refused(self):
        for bad in ("Pat Example", "pat@example.test", "-pat", "PAT"):
            with self.assertRaises(tool.EntryError) as refused:
                tool.read_entries(self.folder(**{"2026_12_04_one": "---\ndate: 2026-12-04\nauthor: %s\n---\n# One\n\nWords.\n" % bad}))
            self.assertIn("sign-in name", str(refused.exception))

    class Accounts:
        def __init__(self, known):
            self.known, self.calls = known, []

        def run(self, *arguments):
            self.calls.append(arguments)
            if arguments[:2] == ("user", "get"):
                if arguments[2] not in self.known:
                    raise tool.pages.ImportFailure("Invalid user ID, email or login")
                return "%d\n" % self.known[arguments[2]]
            raise AssertionError("only accounts are looked up here: %r" % (arguments,))

    def test_every_writer_is_looked_up_once_before_anything_is_written(self):
        site = self.Accounts({"pat": 4, "sam": 9, "lee": 2})
        entries = [{"author": "pat"}, {"author": "sam"}, {"author": ""}, {"author": "pat"}]
        self.assertEqual(tool.writers(site, entries, "lee"), {"pat": "4", "sam": "9", "lee": "2"})
        self.assertEqual(len(site.calls), 3)

    def test_a_writer_with_no_account_stops_the_import_and_is_named(self):
        with self.assertRaises(tool.pages.ImportFailure) as refused:
            tool.writers(self.Accounts({"pat": 4}), [{"author": "pat"}, {"author": "sam"}, {"author": "kim"}])
        self.assertIn("kim, sam", str(refused.exception))
        self.assertIn("nothing was changed", str(refused.exception))

    def test_entries_with_no_writer_and_no_default_are_credited_to_nobody_in_particular(self):
        self.assertEqual(tool.writers(self.Accounts({}), [{"author": ""}]), {})

    def test_the_writers_are_asked_for_before_the_first_entry_is_put(self):
        source = (REPOSITORY / "platform" / "bin" / "import-posts").read_text(encoding="utf-8")
        run = source[source.index("def main():"):]
        self.assertLess(run.index("accounts = writers("), run.index("put(site,"))

    def test_the_same_words_under_a_new_name_still_reach_the_site(self):
        class Credited(Site):
            writer = "2"

            def run(self, *arguments):
                if arguments[:2] == ("post", "get") and "--field=post_author" in arguments:
                    self.calls.append(arguments)
                    return self.writer + "\n"
                if arguments[:2] == ("post", "update"):
                    for argument in arguments:
                        if argument.startswith("--post_author="):
                            self.writer = argument.split("=", 1)[1]
                return super().run(*arguments)

        site = Credited("An entry", "<!-- wp:paragraph --><p>Words.</p><!-- /wp:paragraph -->")
        counts = {"created": 0, "updated": 0, "unchanged": 0, "kept": 0}
        arguments = argparse.Namespace(dry_run=False, overwrite=False)

        def put(writer):
            fields = ["--post_title=An entry", "--post_name=an-entry", "--post_date=2026-12-04 20:46:00", "--post_author=%s" % writer]
            with contextlib.redirect_stdout(io.StringIO()) as said:
                tool.put(site, "post", "2026-12-04-an-entry", fields, site.markup, arguments, counts, "2026-12-04  An entry", "publish")
            return said.getvalue()

        self.assertEqual(put("2"), "")
        self.assertEqual(counts["unchanged"], 1)
        self.assertIn("credited", put("7"))
        self.assertEqual((site.writer, counts["updated"]), ("7", 1))
        self.assertEqual(put("7"), "")



TOPICS = '{"topics": {"Security": "What was wrong.", "Backups": "Copies and restores."}, "writers": {"pat": "Security"}}'


class Topics(unittest.TestCase):
    """Entries are filed under categories: the ones an entry names, or its writer's own."""

    def directory(self, files):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        for name, text in files.items():
            path = Path(holder.name) / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        return holder.name

    def entry(self, *lines):
        return "---\ndate: 2026-08-09\n%s---\n# First\n\nHello.\n" % "".join("%s\n" % line for line in lines)

    def test_an_entry_may_name_one_topic_or_two_however_it_spells_them(self):
        entries, _ = tool.read_entries(self.directory({"topics.json": TOPICS,
                                                       "entries/2026-08-09-first.md": self.entry("topics: backups,  Security, BACKUPS")}))
        self.assertEqual(entries[0]["topics"], ["Backups", "Security"])

    def test_an_entry_that_names_none_has_none_of_its_own(self):
        entries, _ = tool.read_entries(self.directory({"topics.json": TOPICS, "entries/2026-08-09-first.md": self.entry("author: pat")}))
        self.assertEqual(entries[0]["topics"], [])

    def test_a_topic_the_file_does_not_have_stops_the_import_and_is_named(self):
        with self.assertRaises(tool.EntryError) as caught:
            tool.read_entries(self.directory({"topics.json": TOPICS, "entries/2026-08-09-first.md": self.entry("topics: Security, Gossip")}))
        self.assertIn("'Gossip' is not one of the topics (Security, Backups)", str(caught.exception))

    def test_a_topic_named_in_a_log_with_no_topics_file_is_refused(self):
        with self.assertRaises(tool.EntryError):
            tool.read_entries(self.directory({"entries/2026-08-09-first.md": self.entry("topics: Security")}))

    def test_a_log_with_no_topics_file_reads_as_it_always_did(self):
        folder = self.directory({"entries/2026-08-09-first.md": self.entry()})
        self.assertEqual(tool.read_topics(folder), ({}, {}))
        self.assertEqual(tool.read_entries(folder)[0][0]["topics"], [])

    def test_a_topics_file_that_is_wrong_says_how(self):
        for text, why in (("not json", "not JSON"), ('{"topics": {}}', 'needs "topics"'), ('{"topics": {"<b>": "x"}}', "not a name for a topic"),
                          ('{"topics": {"A": "x", "a": "y"}}', "only in their capitals"), ('{"topics": {"A": "<script>"}}', "plain words"),
                          ('{"topics": {"A": "x"}, "writers": {"pat": "B"}}', "not one of the topics")):
            with self.assertRaises(tool.EntryError, msg=text) as caught:
                tool.read_topics(self.directory({"topics.json": text}))
            self.assertIn(why, str(caught.exception))

    def test_the_projects_own_topics_read_and_every_writer_named_has_one(self):
        topics, own = tool.read_topics(REPOSITORY / "blog")
        entries, _ = tool.read_entries(REPOSITORY / "blog")
        self.assertGreaterEqual(len(topics), 5)
        for entry in entries:
            if entry["author"]:
                self.assertIn(entry["author"], own, "%s writes for the log and has no topic of their own" % entry["author"])

    class Categories:
        """A site with one category made, holding post 7."""

        def __init__(self):
            self.calls = []

        def run(self, *arguments):
            self.calls.append(arguments)
            if arguments[:2] == ("term", "list"):
                return '[{"term_id": 4, "name": "Security", "description": "An old line."}, {"term_id": 1, "name": "Build log", "description": ""}]'
            if arguments[:2] == ("term", "create"):
                return "9\n"
            if arguments[:2] == ("post", "list"):
                return "7" if "--cat=4" in arguments else ""
            return ""

    def filed(self, filed, dry_run=False):
        site = self.Categories()
        with contextlib.redirect_stdout(io.StringIO()) as said:
            moved = tool.file_under(site, {"Security": "What was wrong.", "Backups": "Copies and restores."}, filed, dry_run)
        return site, moved, said.getvalue()

    def test_a_missing_category_is_made_and_a_changed_line_is_carried(self):
        site, _, said = self.filed({7: ["Security"]})
        self.assertIn(("term", "create", "category", "Backups", "--description=Copies and restores.", "--porcelain"), site.calls)
        self.assertIn(("term", "update", "category", "4", "--description=What was wrong."), site.calls)
        self.assertIn("made     the category Backups", said)

    def test_only_an_entry_that_sits_somewhere_else_is_touched(self):
        site, moved, said = self.filed({7: ["Security"], 8: ["Security", "Backups"], 9: []})
        sets = [call for call in site.calls if call[:3] == ("post", "term", "set")]
        self.assertEqual(sets, [("post", "term", "set", "8", "category", "4", "9", "--by=id")])
        self.assertEqual(moved, 1)
        self.assertIn("filed    1 entry under its topics", said)

    def test_an_entry_in_one_of_two_is_put_under_both(self):
        site, moved, _ = self.filed({7: ["Security", "Backups"]})
        self.assertEqual(moved, 1)
        self.assertIn(("post", "term", "set", "7", "category", "4", "9", "--by=id"), site.calls)

    def test_a_dry_run_makes_and_moves_nothing_and_says_what_it_would(self):
        site, moved, said = self.filed({8: ["Security"]}, dry_run=True)
        self.assertEqual([call for call in site.calls if call[1] in ("create", "update") or call[:3] == ("post", "term", "set")], [])
        self.assertIn("would be made     the category Backups", said)
        self.assertIn("would be filed    1 entry", said)

    def test_with_no_topics_the_site_is_not_asked_anything(self):
        site = self.Categories()
        self.assertEqual(tool.file_under(site, {}, {7: ["Security"]}), 0)
        self.assertEqual(site.calls, [])



class TheMenu(unittest.TestCase):
    """The site's menu is written from the topics: the ones with entries, in the file's order, then the About page."""

    TOPICS = {"Platform": "x", "Security": "y", "Guide": "z"}

    class Menus:
        def __init__(self, menus="4", held="", about=True):
            self.menus, self.held, self.about, self.calls, self.wrote = menus, held, about, [], None

        def run(self, *arguments):
            self.calls.append(arguments)
            if arguments[:2] == ("term", "list"):
                return ('[{"term_id": 6, "name": "Security", "count": 3, "url": "https://log.example.org/category/security/"},'
                        ' {"term_id": 5, "name": "Platform", "count": 26, "url": "https://log.example.org/category/platform/"},'
                        ' {"term_id": 9, "name": "Guide", "count": 0, "url": "https://log.example.org/category/guide/"},'
                        ' {"term_id": 1, "name": "Build log", "count": 1, "url": "https://log.example.org/category/build-log/"}]')
            if arguments[:2] == ("post", "list") and "--post_type=page" in arguments and "--name=the-team" in arguments:
                return '[{"ID": 31, "post_title": "The Team", "url": "https://log.example.org/the-team/"}]' if getattr(self, "team", False) else "[]"
            if arguments[:2] == ("post", "list") and "--post_type=page" in arguments and "--name=about" not in arguments:
                return "[]"
            if arguments[:2] == ("post", "list") and "--post_type=page" in arguments:
                return '[{"ID": 12, "post_title": "About this log", "url": "https://log.example.org/about/"}]' if self.about else "[]"
            if arguments[:2] == ("post", "list"):
                return self.menus
            if arguments[:2] in (("post", "update"), ("post", "create")):
                self.wrote = Path([one for one in arguments if one.endswith(".html")][0]).read_text(encoding="utf-8")
            return ""

        def content(self, identifier):
            return self.held

    def write(self, site, dry_run=False):
        with contextlib.redirect_stdout(io.StringIO()) as said:
            changed = tool.write_menu(site, self.TOPICS, dry_run)
        return changed, said.getvalue()

    def test_topics_with_entries_in_the_files_order_then_about(self):
        site = self.Menus()
        changed, said = self.write(site)
        lines = site.wrote.splitlines()
        self.assertEqual([tool.json.loads(line[len("<!-- wp:navigation-link "):-len(" /-->")])["label"] for line in lines],
                         ["Platform", "Security", "About this log"])
        self.assertEqual(tool.json.loads(lines[0][len("<!-- wp:navigation-link "):-len(" /-->")]),
                         {"label": "Platform", "type": "category", "id": 5, "url": "https://log.example.org/category/platform/", "kind": "taxonomy"})
        self.assertIn('"kind":"post-type"', lines[2])
        self.assertNotIn("Guide", site.wrote, "a topic nothing is filed under is left out until something is")
        self.assertNotIn("Build log", site.wrote, "a category the topics file does not have is not a menu item")
        self.assertTrue(changed)
        self.assertIn("2 topic(s), then the About page", said)

    def test_the_sites_menu_is_replaced_and_never_added_to(self):
        site = self.Menus(menus="4 31")
        self.write(site)
        self.assertEqual([call[:3] for call in site.calls if call[1] in ("update", "create")], [("post", "update", "4")])

    def test_a_site_with_no_menu_is_given_one(self):
        site = self.Menus(menus="")
        self.write(site)
        self.assertEqual([call[1] for call in site.calls if call[1] in ("update", "create")], ["create"])
        self.assertIn("--post_type=wp_navigation", [call for call in site.calls if call[1] == "create"][0])

    def test_a_menu_that_is_already_right_is_left_alone(self):
        first = self.Menus()
        self.write(first)
        again = self.Menus(held=first.wrote + "\n")
        changed, said = self.write(again)
        self.assertEqual((changed, again.wrote, said), (False, None, ""))

    def test_a_dry_run_writes_nothing(self):
        site = self.Menus()
        changed, said = self.write(site, dry_run=True)
        self.assertEqual((changed, site.wrote), (True, None))
        self.assertIn("would be written", said)

    def test_a_label_cannot_end_its_comment(self):
        made = tool.link("A --> <b>&", "taxonomy", "category", 5, "https://log.example.org/c/")
        self.assertEqual(made.count("-->"), 1)
        self.assertNotIn("<b>", made)
        self.assertEqual(tool.json.loads(made[len("<!-- wp:navigation-link "):-len(" /-->")])["label"], "A --> <b>&")


class PagesInTheMenu(unittest.TestCase):
    """A page a person made on the site can sit in the menu, between the topics and About, under a short label."""

    def directory(self, text):
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: [one.unlink() for one in folder.iterdir()] and folder.rmdir())
        (folder / "topics.json").write_text(text, encoding="utf-8")
        return folder

    def menu(self, team, also=(("the-team", "Team"),)):
        site = TheMenu.Menus()
        site.team = team
        with contextlib.redirect_stdout(io.StringIO()) as said:
            tool.write_menu(site, TheMenu.TOPICS, False, also)
        return site.wrote, said.getvalue()

    def test_the_projects_own_log_names_one_page(self):
        self.assertEqual(tool.read_menu_pages(REPOSITORY / "blog"), [("the-team", "Team")])

    def test_a_log_that_names_none_has_none(self):
        self.assertEqual(tool.read_menu_pages(self.directory('{"topics": {"Platform": "x"}}')), [])
        self.assertEqual(tool.read_menu_pages(Path(tempfile.gettempdir()) / "no-such-folder-for-a-log"), [])

    def test_a_published_page_is_linked_after_the_topics_and_before_about_under_its_label(self):
        wrote, said = self.menu(team=True)
        lines = wrote.splitlines()
        self.assertIn('"label":"Team"', lines[-2])
        self.assertIn('"id":31', lines[-2])
        self.assertIn('"type":"page"', lines[-2])
        self.assertIn('"label":"About this log"', lines[-1])
        self.assertIn("2 topic(s), 1 page(s), then the About page", said)

    def test_a_page_nobody_has_published_yet_is_left_out_and_is_not_an_error(self):
        wrote, said = self.menu(team=False)
        self.assertNotIn("Team", wrote)
        self.assertIn("2 topic(s), then the About page", said)

    def test_what_is_not_a_page_for_the_menu(self):
        for menu in ('"menu": "the-team"', '"menu": [{"page": "The Team", "label": "Team"}]', '"menu": [{"page": "the-team"}]',
                     '"menu": [{"page": "the-team", "label": "<b>Team</b>"}]', '"menu": [{"page": "about", "label": "About"}]',
                     '"menu": [{"page": "a", "label": "A"}, {"page": "a", "label": "B"}]',
                     '"menu": [' + ",".join('{"page": "p%d", "label": "P"}' % n for n in range(7)) + "]"):
            with self.assertRaises(tool.EntryError, msg=menu):
                tool.read_menu_pages(self.directory('{"topics": {"Platform": "x"}, %s}' % menu))


PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
WEBP = b"RIFF" + b"\x40\x00\x00\x00" + b"WEBP" + b"\x00" * 64
SHOWS = "The desk as a site's owner sees it, with one site opened"


class PicturesInAnEntry(unittest.TestCase):
    """An entry can show a screenshot: a small file beside the entries, checked for what it is, added to the site once."""

    def log(self, body="![%s](pictures/the-desk.png)" % SHOWS, files=(("the-desk.png", PNG),)):
        folder = Path(tempfile.mkdtemp())
        (folder / "entries" / "pictures").mkdir(parents=True)
        self.addCleanup(shutil.rmtree, folder)
        (folder / "entries" / "2026-12-08-a-picture.md").write_text(
            "---\ndate: 2026-12-08 10:00\ncommit: abc1234\n---\n# An entry with a picture\n\nBefore it.\n\n%s\n\nAfter it.\n" % body, encoding="utf-8")
        for name, data in files:
            (folder / "entries" / "pictures" / name).write_bytes(data)
        return folder

    def refused(self, **kwargs):
        with self.assertRaises(tool.EntryError) as caught:
            tool.read_entries(self.log(**kwargs))
        return str(caught.exception)

    def test_an_entry_that_names_a_picture_reads_and_knows_the_file(self):
        entries, _ = tool.read_entries(self.log())
        (picture,) = entries[0]["pictures"]
        self.assertEqual((picture["alt"], picture["name"]), (SHOWS, "the-desk.png"))
        self.assertEqual(len(picture["digest"]), 64)
        self.assertIn(tool.SLOT % 0, entries[0]["markup"])

    def test_webp_is_a_picture_too(self):
        entries, _ = tool.read_entries(self.log("![%s](pictures/the-desk.webp)" % SHOWS, (("the-desk.webp", WEBP),)))
        self.assertEqual(entries[0]["pictures"][0]["name"], "the-desk.webp")

    def test_what_is_not_a_picture(self):
        for source in ("the-desk.png", "pictures/../about.png", "/etc/passwd", "https://elsewhere.example/a.png",
                       "pictures/The-Desk.png", "pictures/the-desk.jpg", "pictures/the-desk.svg", "pictures/sub/the-desk.png"):
            self.assertIn("a .png or .webp file in entries/pictures/", self.refused(body="![%s](%s)" % (SHOWS, source)), source)

    def test_one_written_almost_right_is_refused_and_not_printed_as_punctuation(self):
        for body in ("![%s](pictures/The Desk.png)" % SHOWS, "![%s](pictures/the-desk.png) and more words" % SHOWS, "![%s]" % SHOWS):
            self.assertIn("line of its own", self.refused(body=body), body)

    def test_a_picture_says_what_it_shows(self):
        self.assertIn("needs words that say what it shows", self.refused(body="![desk](pictures/the-desk.png)"))
        self.assertIn("needs words that say what it shows", self.refused(body="![%s](pictures/the-desk.png)" % ("x" * 301)))

    def test_the_file_is_what_its_name_says_and_is_there_and_is_small(self):
        self.assertIn("not a file in entries/pictures/", self.refused(files=()))
        self.assertIn("not the kind of file its name says", self.refused(files=(("the-desk.png", b"<svg onload=x>"),)))
        self.assertIn("not the kind of file its name says", self.refused(files=(("the-desk.png", WEBP),)))
        self.assertIn("larger than a megabyte", self.refused(files=(("the-desk.png", PNG + b"\x00" * (1024 * 1024)),)))

    def test_a_link_in_place_of_the_file_is_not_followed(self):
        folder = self.log(files=())
        secret = folder / "not-for-publishing.png"
        secret.write_bytes(PNG)
        os.symlink(secret, folder / "entries" / "pictures" / "the-desk.png")
        with self.assertRaises(tool.EntryError) as caught:
            tool.read_entries(folder)
        self.assertIn("not a file in entries/pictures/", str(caught.exception))

    def test_a_cameras_record_of_where_it_was_taken_is_refused(self):
        self.assertIn("where and when it was taken", self.refused(files=(("the-desk.png", PNG + b"eXIf" + b"\x00" * 20),)))
        self.assertIn("where and when it was taken", self.refused(
            body="![%s](pictures/the-desk.webp)" % SHOWS, files=(("the-desk.webp", WEBP + b"EXIF" + b"\x00" * 20),)))

    def test_no_more_than_a_few_to_an_entry(self):
        body = "\n\n".join("![%s](pictures/the-desk.png)" % SHOWS for _ in range(9))
        self.assertIn("more than 8 pictures", self.refused(body=body))

    class Media:
        def __init__(self, held=""):
            self.held, self.calls = held, []

        def run(self, *arguments):
            self.calls.append(arguments)
            if arguments[:2] == ("post", "list"):
                return self.held
            if arguments[:2] == ("media", "import"):
                return "41\n"
            if arguments[0] == "eval":
                return "https://log.example.org/wp-content/uploads/2026/12/the-desk-1024x640.png"
            return ""

    def placed(self, site, dry_run=False):
        entries, _ = tool.read_entries(self.log())
        with contextlib.redirect_stdout(io.StringIO()) as said:
            markup = tool.place_pictures(site, entries[0], dry_run)
        return markup, said.getvalue(), entries[0]["pictures"][0]

    def test_a_new_picture_is_added_to_the_sites_media_and_marked_so_it_is_found_again(self):
        site = self.Media()
        markup, said, picture = self.placed(site)
        added = [call for call in site.calls if call[:2] == ("media", "import")]
        self.assertEqual(len(added), 1)
        self.assertIn("--alt=%s" % SHOWS, added[0])
        self.assertIn(("post", "meta", "add", "41", tool.PICTURE_KEY, picture["digest"]), site.calls)
        self.assertIn("added    picture the-desk.png", said)
        self.assertNotIn("sooo:image", markup)

    def test_it_is_placed_as_the_editor_saves_an_image_that_opens_larger_when_clicked(self):
        markup, _, _ = self.placed(self.Media())
        self.assertIn('<!-- wp:image {"lightbox":{"enabled":true},"id":41,"sizeSlug":"large","linkDestination":"none"} -->', markup)
        self.assertIn('<figure class="wp-block-image size-large"><img src="https://log.example.org/wp-content/uploads/2026/12/the-desk-1024x640.png" '
                      'alt="%s" class="wp-image-41"/></figure>' % SHOWS.replace("'", "&#x27;"), markup)
        self.assertLess(markup.index("Before it."), markup.index("wp:image"))
        self.assertLess(markup.index("/wp:image"), markup.index("After it."))

    def test_one_already_on_the_site_is_not_added_again(self):
        site = self.Media(held="41")
        markup, said, _ = self.placed(site)
        self.assertEqual([call for call in site.calls if call[:2] == ("media", "import")], [])
        self.assertEqual(said, "")
        self.assertIn('"id":41', markup)

    def test_a_dry_run_adds_nothing(self):
        site = self.Media()
        _, said, _ = self.placed(site, dry_run=True)
        self.assertEqual([call for call in site.calls if call[0] in ("media", "eval") or call[:3] == ("post", "meta", "add")], [])
        self.assertIn("would add picture the-desk.png", said)

    def test_an_address_that_is_not_one_stops_the_load(self):
        site = self.Media()
        site.run = lambda *arguments: {"post": "", "media": "41\n", "eval": 'x" onerror="y'}[arguments[0]]
        entries, _ = tool.read_entries(self.log())
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(tool.pages.ImportFailure):
            tool.place_pictures(site, entries[0])

    def test_an_entry_with_no_picture_is_as_it_was(self):
        entries, _ = tool.read_entries(REPOSITORY / "blog")
        self.assertTrue(all(entry["pictures"] == [] for entry in entries) or any(entry["pictures"] for entry in entries))
        plain = next(entry for entry in entries if not entry["pictures"])
        self.assertEqual(tool.place_pictures(self.Media(), plain), plain["markup"])


class AnEntryDatedAheadOfTheSite(unittest.TestCase):
    """WordPress holds a post dated in the future.  An entry dated by the wrong clock would quietly not appear, so it is said."""

    class Clock:
        def __init__(self, says):
            self.says = says

        def run(self, *arguments):
            if self.says is None:
                raise tool.pages.ImportFailure("no")
            return self.says

    ENTRIES = [{"title": "Earlier", "date": tool.datetime.datetime(2026, 12, 8, 16, 45)},
               {"title": "Later", "date": tool.datetime.datetime(2026, 12, 8, 17, 5)}]

    def test_the_one_dated_later_than_the_sites_clock_is_named_with_both_times(self):
        lines = tool.ahead_of_the_site(self.Clock("2026-12-08 16:54:57\n"), self.ENTRIES)
        self.assertEqual(len(lines), 1)
        self.assertIn("Later: dated 17:05, and the site's clock says 16:54", lines[0])
        self.assertTrue(lines[0].startswith("waits "))

    def test_nothing_is_said_when_nothing_is_ahead(self):
        self.assertEqual(tool.ahead_of_the_site(self.Clock("2026-12-08 18:00:00"), self.ENTRIES), [])

    def test_a_site_that_will_not_tell_the_time_is_not_an_error(self):
        for says in (None, "", "half past four"):
            self.assertEqual(tool.ahead_of_the_site(self.Clock(says), self.ENTRIES), [])


class ACorrectedDate(unittest.TestCase):
    def test_the_sites_second_copy_of_the_date_is_worked_out_again_every_time(self):
        """Found on a site: an entry dated ten minutes ahead was corrected, and stayed held, because only one of the two dates moved."""
        source = (REPOSITORY / "platform" / "bin" / "import-posts").read_text(encoding="utf-8")
        fields = source[source.index('fields = ["--post_title=%s" % entry["title"]'):]
        fields = fields[:fields.index("identifier = put(")]
        self.assertIn('"--post_date_gmt=0000-00-00 00:00:00",', fields)
        self.assertLess(fields.index('"--post_date=%s"'), fields.index('"--post_date_gmt='))

    class Held:
        """A site holding one entry, the same words and title and writer, under whatever date it is given."""

        def __init__(self):
            self.calls = []

        def run(self, *arguments, check=True):
            self.calls.append(arguments)
            if arguments[:2] == ("post", "list"):
                return "7"
            if arguments[:2] == ("post", "get") and "--field=post_title" in arguments:
                return "An entry\n"
            if arguments[:2] == ("post", "get") and "--field=post_author" in arguments:
                return "3\n"
            return ""

        def content(self, identifier):
            return "<p>words</p>"

        def meta(self, identifier, key):
            return tool.pages.digest("<p>words</p>")

    def put(self, held):
        site = self.Held()
        arguments = argparse.Namespace(dry_run=False, overwrite=False, dates={7: held} if held else {})
        counts = {"created": 0, "updated": 0, "unchanged": 0, "kept": 0}
        fields = ["--post_title=An entry", "--post_name=an-entry", "--post_date=2026-12-08 16:45:00", "--post_date_gmt=0000-00-00 00:00:00", "--post_author=3"]
        with contextlib.redirect_stdout(io.StringIO()) as said:
            tool.put(site, "post", "2026-12-08-an-entry", fields, "<p>words</p>", arguments, counts, "2026-12-08  An entry", "publish")
        return counts, said.getvalue(), [call for call in site.calls if call[:2] == ("post", "update")]

    def test_the_same_entry_under_the_same_date_is_unchanged(self):
        counts, said, updates = self.put(("2026-12-08 16:45:00", "publish"))
        self.assertEqual((counts["unchanged"], updates, said), (1, [], ""))
        counts, _, updates = self.put(("2026-12-08 16:45:00", "draft"))
        self.assertEqual((counts["unchanged"], updates), (1, []), "a draft the hosting team is keeping back is left a draft")

    def test_one_the_site_holds_under_another_date_is_redated(self):
        counts, said, updates = self.put(("2026-12-08 17:05:00", "publish"))
        self.assertEqual(counts["updated"], 1)
        self.assertIn("redated", said)
        self.assertIn("--post_date=2026-12-08 16:45:00", updates[0])
        self.assertIn("--edit_date=1", updates[0])

    def test_one_the_site_is_still_holding_for_later_is_put_right_even_when_the_date_now_matches(self):
        counts, _, updates = self.put(("2026-12-08 16:45:00", "future"))
        self.assertEqual((counts["updated"], len(updates)), (1, 1))

    def test_a_site_that_gave_no_dates_changes_nothing(self):
        counts, _, updates = self.put(None)
        self.assertEqual((counts["unchanged"], updates), (1, []))


class TheMenuAlone(unittest.TestCase):
    """The menu follows the site as well as the log, so it can be written on its own, cheaply, every time a timer comes round."""

    def run_it(self, team):
        site = TheMenu.Menus()
        site.team = team
        wrote = []
        real_site, real_put, real_argv = tool.pages.Site, tool.put, sys.argv
        tool.pages.Site = lambda path, wp: site
        tool.put = lambda *a, **k: wrote.append(a) or 1
        sys.argv = ["import-posts", str(REPOSITORY / "blog"), "--path", "/nowhere", "--menu-only"]
        try:
            with contextlib.redirect_stdout(io.StringIO()) as said, unittest.mock.patch("os.geteuid", return_value=1000):
                code = tool.main()
        finally:
            tool.pages.Site, tool.put, sys.argv = real_site, real_put, real_argv
        return code, said.getvalue(), site, wrote

    def test_it_writes_the_menu_and_touches_no_entry(self):
        code, said, site, wrote = self.run_it(team=True)
        self.assertEqual((code, wrote), (0, []))
        self.assertIn('"label":"Team"', site.wrote)
        self.assertIn("wrote    the menu", said)
        self.assertFalse(any(call[:2] == ("user", "get") or call[0] in ("media", "term") and call[1] != "list" for call in site.calls),
                         "no writer is looked up and no category is made")

    def test_a_menu_already_right_is_left_and_said_to_be(self):
        first = self.run_it(team=True)[2].wrote
        site = TheMenu.Menus(held=first)
        site.team = True
        real_site, real_argv = tool.pages.Site, sys.argv
        tool.pages.Site = lambda path, wp: site
        sys.argv = ["import-posts", str(REPOSITORY / "blog"), "--path", "/nowhere", "--menu-only"]
        try:
            with contextlib.redirect_stdout(io.StringIO()) as said, unittest.mock.patch("os.geteuid", return_value=1000):
                code = tool.main()
        finally:
            tool.pages.Site, sys.argv = real_site, real_argv
        self.assertEqual((code, site.wrote), (0, None))
        self.assertIn("the menu is as it should be", said.getvalue())


class AskedOnce(unittest.TestCase):
    """A load asks the site once what it holds.  Sixty unchanged entries had cost three hundred questions and four minutes."""

    KEY = "2026-12-04-an-entry"

    def held(self, site, **changes):
        record = {"ID": 7, "type": "post", "key": self.KEY, "hash": tool.pages.digest(site.markup), "content": site.markup, "title": site.title, "author": "3"}
        record.update(changes)
        return record

    def known(self, site, *records):
        class Answering:
            def run(_, *arguments):
                assert arguments[0] == "eval"
                return json.dumps(list(records))
        return tool.remembered(Answering())

    def put(self, site, known, title="A title", markup=None, key=None, overwrite=False):
        counts = {"created": 0, "updated": 0, "unchanged": 0, "kept": 0}
        arguments = argparse.Namespace(dry_run=False, overwrite=overwrite)
        fields = ["--post_title=%s" % title, "--post_name=an-entry", "--post_date=2026-12-04 20:46:00", "--post_author=3"]
        with contextlib.redirect_stdout(io.StringIO()):
            tool.put(site, "post", key or self.KEY, fields, markup or site.markup, arguments, counts, "x", "publish", known)
        return counts

    def test_an_entry_the_site_holds_unchanged_costs_no_question(self):
        site = Site("A title", "<p>words</p>")
        counts = self.put(site, self.known(site, self.held(site)))
        self.assertEqual(counts["unchanged"], 1)
        self.assertEqual(site.calls, [])

    def test_a_title_the_site_stores_with_marks_escaped_is_still_the_same_title(self):
        site = Site("Q &amp; A", "<p>words</p>")
        self.assertEqual(self.put(site, self.known(site, self.held(site)), title="Q & A")["unchanged"], 1)

    def test_a_new_entry_is_created_without_asking_whether_it_is_there(self):
        site = Site("A title", "<p>words</p>")
        site.run = lambda *arguments: site.calls.append(arguments) or ("12\n" if arguments[:2] == ("post", "create") else "")
        counts = self.put(site, self.known(site, self.held(site)), key="2026-12-09-another")
        self.assertEqual(counts["created"], 1)
        self.assertEqual([call[:2] for call in site.calls if call[:2] == ("post", "list")], [])

    def test_changed_words_are_written_and_read_back_one_command_at_a_time(self):
        site = Site("A title", "<p>words</p>")
        counts = self.put(site, self.known(site, self.held(site)), markup="<p>other words</p>")
        self.assertEqual(counts["updated"], 1)
        self.assertEqual(len([call for call in site.calls if call[:2] == ("post", "update")]), 1)

    def test_a_new_title_or_a_new_writer_is_seen_from_the_one_answer(self):
        site = Site("A title", "<p>words</p>")
        self.assertEqual(self.put(site, self.known(site, self.held(site)), title="Another title")["updated"], 1)
        site = Site("A title", "<p>words</p>")
        self.assertEqual(self.put(site, self.known(site, self.held(site, author="9")))["updated"], 1)

    def test_an_entry_edited_on_the_site_is_still_kept(self):
        site = Site("A title", "<p>words</p>")
        known = self.known(site, self.held(site, content="<p>an owner's words</p>"))
        self.assertEqual(self.put(site, known, markup="<p>the log's new words</p>")["kept"], 1)
        self.assertEqual(self.put(site, known, markup="<p>the log's new words</p>", overwrite=True)["updated"], 1)

    def test_a_key_two_posts_claim_is_asked_about_by_itself_so_it_is_refused(self):
        site = Site("A title", "<p>words</p>")
        known = self.known(site, self.held(site), self.held(site, ID=8))
        self.assertIsNone(known[("post", self.KEY)])
        site.run = lambda *arguments: "7 8" if arguments[:2] == ("post", "list") else ""
        with self.assertRaises(tool.pages.ImportFailure) as refused:
            self.put(site, known)
        self.assertIn("more than one", str(refused.exception))

    def test_a_page_and_a_post_of_the_same_key_are_two_things(self):
        site = Site("A title", "<p>words</p>")
        known = self.known(site, self.held(site), self.held(site, ID=9, type="page", key="about"), self.held(site, ID=10, type="page"))
        self.assertEqual(sorted((kind, key, record["ID"]) for (kind, key), record in known.items()),
                         [("page", self.KEY, 10), ("page", "about", 9), ("post", self.KEY, 7)])

    def test_a_site_that_cannot_answer_that_way_is_asked_the_old_way(self):
        for answer in ("", "\n", "not json", "0", '{"a": 1}', '[{"ID": "x"}]', '[{"ID": 7}]', "2026-12-08 10:00:00"):
            class Answering:
                def run(_, *arguments):
                    return answer
            self.assertIsNone(tool.remembered(Answering()), "%r must never read as a site that holds nothing" % answer)
            self.assertIsNone(tool.pictures_held(Answering()), answer)

        class Empty:
            def run(_, *arguments):
                return "[]\n"
        self.assertEqual(tool.remembered(Empty()), {}, "a site that says it holds nothing does hold nothing")

        class Failing:
            def run(_, *arguments):
                raise tool.pages.ImportFailure("no")
        self.assertIsNone(tool.remembered(Failing()))
        self.assertIsNone(tool.pictures_held(Failing()))
        site = Site("A title", "<p>words</p>")
        counts = self.put(site, None)
        self.assertEqual(counts["created"], 0)
        self.assertIn(("post", "list"), [call[:2] for call in site.calls], "asked, as before")

    def test_what_is_asked_reads_and_changes_nothing(self):
        for asked in (tool.ASK_ENTRIES, tool.ASK_PICTURES):
            for never in ("update", "insert", "delete", "wp_set", "add_", "$wpdb", "file_put", "unlink"):
                self.assertNotIn(never, asked)
            self.assertIn("echo wp_json_encode(", asked)
        self.assertIn("'post_status' => 'any'", tool.ASK_ENTRIES, "the same posts the one-at-a-time question finds")

    def test_a_picture_the_site_holds_costs_no_question_and_a_doubtful_answer_is_asked_again(self):
        entry = {"markup": tool.SLOT % 0, "pictures": [{"alt": "What it shows, in words", "file": "x.png", "name": "x.png", "digest": "d" * 64}]}
        site = Site("A title", "")
        shown = tool.place_pictures(site, entry, held={"d" * 64: ("41", "https://lab.example.edu/wp-content/uploads/x.png")})
        self.assertEqual(site.calls, [])
        self.assertIn('src="https://lab.example.edu/wp-content/uploads/x.png"', shown)
        self.assertIn("wp-image-41", shown)
        site.run = lambda *arguments: site.calls.append(arguments) or {"post": "41", "eval": "https://lab.example.edu/y.png"}[arguments[0]]
        shown = tool.place_pictures(site, entry, held={"d" * 64: ("41", 'x" onerror="y')})
        self.assertIn('src="https://lab.example.edu/y.png"', shown)
        self.assertEqual(len(site.calls), 2)

    def test_the_pictures_answer_is_read_and_an_empty_one_is_empty(self):
        class Answering:
            def __init__(self, answer):
                self.answer = answer

            def run(self, *arguments):
                return self.answer
        self.assertEqual(tool.pictures_held(Answering('{"%s": [41, "https://lab.example.edu/x.png"]}' % ("d" * 64))), {"d" * 64: ("41", "https://lab.example.edu/x.png")})
        self.assertEqual(tool.pictures_held(Answering("{}")), {})
        for answer in ("[]", "nonsense", '{"d": "x"}', '{"d": ["x", "y"]}'):
            self.assertIsNone(tool.pictures_held(Answering(answer)), answer)

    def test_a_load_asks_both_once_before_the_first_entry(self):
        source = Path(_path).read_text(encoding="utf-8")
        self.assertLess(source.index("known, held = remembered(site), pictures_held(site)"), source.index("for entry in entries:\n            by = entry"))
        self.assertIn("place_pictures(site, entry, arguments.dry_run, held), arguments, counts,", source)
        self.assertEqual(source.count("status, known)"), 2, "the entries and the About page")


if __name__ == "__main__":
    unittest.main()
