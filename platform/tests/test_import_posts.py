import importlib.machinery
import importlib.util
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


if __name__ == "__main__":
    unittest.main()
