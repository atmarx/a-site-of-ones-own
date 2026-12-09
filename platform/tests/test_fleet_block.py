import importlib.machinery
import importlib.util
import unittest
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[2]
_path = str(REPOSITORY / "platform" / "bin" / "fleet-block")
_loader = importlib.machinery.SourceFileLoader("fleet_block", _path)
_spec = importlib.util.spec_from_loader("fleet_block", _loader)
tool = importlib.util.module_from_spec(_spec)
_loader.exec_module(tool)

EMPTY = {"plugins": {}, "themes": {}}


class ChangeTests(unittest.TestCase):
    def test_blocking_records_the_reason(self):
        updated, outcome = tool.change(EMPTY, "plugin", "teachpress", " waiting for a fix ", False)
        self.assertEqual(updated["plugins"], {"teachpress": "waiting for a fix"})
        self.assertIn("switched off on every site", outcome)
        self.assertEqual(EMPTY, {"plugins": {}, "themes": {}}, "the original list is not modified")

    def test_a_block_needs_a_reason(self):
        with self.assertRaises(ValueError):
            tool.change(EMPTY, "plugin", "teachpress", "", False)

    def test_lifting_removes_only_that_entry(self):
        blocked = {"plugins": {"a": "x", "b": "y"}, "themes": {"t": "z"}}
        updated, _ = tool.change(blocked, "plugin", "a", None, True)
        self.assertEqual(updated, {"plugins": {"b": "y"}, "themes": {"t": "z"}})

    def test_lifting_something_not_blocked_changes_nothing(self):
        updated, outcome = tool.change(EMPTY, "theme", "extendable", None, True)
        self.assertEqual(updated, EMPTY)
        self.assertIn("was not switched off", outcome)

    def test_a_slug_cannot_smuggle_a_path_or_nginx_syntax(self):
        for bad in ("../etc", "a/b", "a b", "a;b", "a{", ""):
            with self.assertRaises(ValueError):
                tool.change(EMPTY, "plugin", bad, "reason", False)


class RuleTests(unittest.TestCase):
    def test_each_entry_becomes_one_refusal(self):
        rules = tool.nginx_rules({"plugins": {"teachpress": "x"}, "themes": {"extendable": "y"}})
        self.assertIn("location ^~ /wp-content/plugins/teachpress/ { return 403; }", rules)
        self.assertIn("location ^~ /wp-content/themes/extendable/ { return 403; }", rules)

    def test_an_empty_list_is_a_valid_empty_file(self):
        self.assertNotIn("location", tool.nginx_rules(EMPTY))


class SyncTests(unittest.TestCase):
    def test_there_is_a_way_to_rebuild_the_web_servers_copy_from_the_list(self):
        source = Path(_path).read_text(encoding="utf-8")
        self.assertIn('parser.add_argument("--sync"', source)
        prepare = (REPOSITORY / "platform" / "bin" / "host-prepare").read_text(encoding="utf-8")
        self.assertIn('bin/fleet-block" --sync', prepare)
        self.assertIn('bin/site-hold" --sync', prepare)


if __name__ == "__main__":
    unittest.main()
