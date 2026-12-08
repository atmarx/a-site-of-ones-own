import shutil
import os
import importlib.machinery
import importlib.util
import argparse
import contextlib
import io
import tempfile
import unittest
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


if __name__ == "__main__":
    unittest.main()
