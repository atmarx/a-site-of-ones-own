"""The guide for the people watching the signals, and the starter queries, say what the code says."""
import importlib.machinery
import importlib.util
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / "platform" / "bin"
GUIDE = (ROOT / "playbook" / "signals.md").read_text(encoding="utf-8")
QUERIES = ROOT / "templates" / "azure" / "queries"


def load(name):
    loader = importlib.machinery.SourceFileLoader(name.replace("-", "_"), str(BIN / name))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name.replace("-", "_"), loader))
    loader.exec_module(module)
    return module


FROM_SITES = set(load("event-collect").EVENTS)
FROM_THE_CHECK = set(re.findall(r'"event": "([a-z_]+)"', (BIN / "house-check").read_text(encoding="utf-8")))
FROM_THE_LIMIT = {load("shut-out-signal").EVENT}
EVERY_EVENT = FROM_SITES | FROM_THE_CHECK | FROM_THE_LIMIT
ORIGINS = {"host", "web", "check", "limit"}
NUMBERS = {16: "sixteen", 17: "seventeen", 18: "eighteen", 19: "nineteen"}


class TheGuide(unittest.TestCase):
    def test_every_event_the_code_can_write_has_a_section(self):
        headed = set(re.findall(r"`([a-z_]+)`", "\n".join(line for line in GUIDE.splitlines() if line.startswith("### "))))
        self.assertEqual(headed, EVERY_EVENT)

    def test_it_says_how_many_there_are(self):
        self.assertIn("one of the %s below" % NUMBERS[len(EVERY_EVENT)], GUIDE)

    def test_the_origins_are_the_ones_the_code_writes(self):
        table = GUIDE[GUIDE.index("| `origin` | Who |"):GUIDE.index("- **`id`** is how you ask for more.")]
        self.assertEqual(set(re.findall(r"^\| `([a-z]+)` \|", table, re.MULTILINE)) - {"origin"}, ORIGINS)
        self.assertIn("( 'cli' === PHP_SAPI ) ? 'host' : 'web'", (ROOT / "platform" / "mu-plugin" / "research-web-hosting.php").read_text(encoding="utf-8"))
        self.assertIn('"origin": "check"', (BIN / "house-check").read_text(encoding="utf-8"))
        self.assertEqual(load("shut-out-signal").ORIGIN, "limit")

    def test_the_day_one_rule_names_only_what_owners_cannot_do(self):
        rule = GUIDE[GUIDE.index("## The one rule worth an alert on day one"):GUIDE.index("## The first move, when it is one")]
        named = set(re.findall(r"`([a-z_]+)`", rule)) - {"origin"}
        self.assertEqual(named, {"role_set", "role_added", "role_removed", "account_deleted", "plugin_on", "plugin_off", "theme_switched", "code_changed"})
        # Installing from a dashboard is off for everyone, which is why code_changed is on that list.
        self.assertIn("config set DISALLOW_FILE_MODS true", (BIN / "new-site").read_text(encoding="utf-8"))

    def test_the_first_move_is_a_command_that_exists(self):
        self.assertIn('sudo site-hold DOMAIN --closed --reason "', GUIDE)
        hold = (BIN / "site-hold").read_text(encoding="utf-8")
        for option in ("--closed", "--reason", "--release"):
            self.assertIn(option, hold)

    def test_where_the_rest_is_kept_is_where_the_code_keeps_it(self):
        self.assertIn("/var/log/research-web-hosting/audit.log", GUIDE)
        self.assertIn('AUDIT = LOG_DIR / "audit.log"', (BIN / "event-collect").read_text(encoding="utf-8"))
        self.assertIn("syslog.LOG_LOCAL5", (BIN / "event-collect").read_text(encoding="utf-8"))
        self.assertIn("`local5` facility, at Notice", GUIDE)

    def test_it_says_what_a_line_cannot_tell_you(self):
        limits = GUIDE[GUIDE.index("## What a line cannot tell you"):GUIDE.index("## Starter queries")]
        for said in ("can stop sending", "can lie about itself", "Silence is not a line", "Nothing about what people do"):
            self.assertIn(said, limits)

    def test_it_does_not_claim_the_queries_were_run(self):
        self.assertIn("have not been run against a workspace", GUIDE)


class TheQueries(unittest.TestCase):
    FILES = {path.name: path.read_text(encoding="utf-8") for path in sorted(QUERIES.glob("*.kql"))}
    README = (QUERIES / "README.md").read_text(encoding="utf-8")
    HEAD = ('Syslog\n| where Facility == "local5" and ProcessName == "research-web-hosting"\n'
            '| where SyslogMessage startswith "signal "\n| extend s = parse_json(substring(SyslogMessage, 7))\n')

    def test_the_page_lists_every_query_and_no_other(self):
        self.assertEqual(set(re.findall(r"^\| `([a-z-]+\.kql)` \|", self.README, re.MULTILINE)), set(self.FILES))

    def test_every_platform_query_picks_out_the_platforms_lines_the_same_way(self):
        for name, text in self.FILES.items():
            if name == "host-access.kql":
                continue
            self.assertIn(self.HEAD, text, name)

    def test_the_word_before_the_record_is_as_long_as_the_query_thinks(self):
        self.assertEqual(len("signal "), 7)
        self.assertIn('syslog.syslog(syslog.LOG_NOTICE, "signal " + json.dumps(record, sort_keys=True))', (BIN / "event-collect").read_text(encoding="utf-8"))

    def test_no_query_names_an_event_or_origin_the_code_cannot_write(self):
        for name, text in self.FILES.items():
            body = "\n".join(line for line in text.splitlines() if not line.startswith("//"))
            for clause in re.findall(r"Event (?:in \(([^)]*)\)|== (\"[a-z_]+\"))", body):
                for event in re.findall(r'"([a-z_]+)"', " ".join(clause)):
                    self.assertIn(event, EVERY_EVENT, "%s: %s" % (name, event))
            for origin in re.findall(r'Origin == "([a-z]+)"', body):
                self.assertIn(origin, ORIGINS, "%s: %s" % (name, origin))

    def test_between_them_they_cover_every_event(self):
        named = set(re.findall(r'"([a-z_]+)"', "\n".join(self.FILES.values()))) & EVERY_EVENT
        self.assertEqual(named, EVERY_EVENT)

    def test_the_one_that_does_not_depend_on_the_site_asks_for_the_checks_lines(self):
        found = self.FILES["found-in-a-sites-files.kql"]
        self.assertIn('| where Origin == "check"', found)
        self.assertEqual(set(re.findall(r'"([a-z_]+)"', found)) & EVERY_EVENT, FROM_THE_CHECK)

    def test_they_only_read_what_the_rule_sends(self):
        rule = (ROOT / "templates" / "azure" / "main.bicep").read_text(encoding="utf-8")
        for name, text in self.FILES.items():
            for facility in re.findall(r'Facility (?:== "([a-z0-9]+)"|in \(([^)]*)\))', text):
                for one in re.findall(r"[a-z0-9]+", " ".join(facility)):
                    self.assertIn("'%s'" % one, rule, "%s reads %s" % (name, one))

    def test_nobody_is_told_these_were_run(self):
        self.assertIn("None of these has been run against a workspace.", self.README)


if __name__ == "__main__":
    unittest.main()
