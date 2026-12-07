"""Registering sites with the host's page-view counting service."""
import importlib.machinery
import importlib.util
import io
import json
import stat
import tempfile
import unittest
import urllib.error
from pathlib import Path

BIN = Path(__file__).resolve().parents[1] / "bin"
_loader = importlib.machinery.SourceFileLoader("counting_sites", str(BIN / "counting-sites"))
tool = importlib.util.module_from_spec(importlib.util.spec_from_loader("counting_sites", _loader))
_loader.exec_module(tool)
SOURCE = (BIN / "counting-sites").read_text(encoding="utf-8")

ONE = "11111111-1111-4111-8111-111111111111"
TWO = "22222222-2222-4222-8222-222222222222"


class FakeService:
    """Stands where urlopen would: answers the three calls this makes, and remembers them."""

    def __init__(self, websites=(), token="a-token", fail=None):
        self.websites, self.token, self.fail, self.seen = list(websites), token, fail or {}, []
        self.script = b"!function(){/* a tracker */}();"

    def __call__(self, request, timeout=None):
        body = json.loads(request.data.decode("utf-8")) if request.data else None
        path = request.full_url.split("://", 1)[1].split("/", 1)[1]
        self.seen.append((request.get_method(), "/" + path, body, request.get_header("Authorization")))
        key = (request.get_method(), "/" + path.split("?")[0])
        if key in self.fail:
            code = self.fail[key]
            if code == "down":
                raise urllib.error.URLError("refused")
            if code == "junk":
                return io.BytesIO(b"<html>not what it documents</html>")
            raise urllib.error.HTTPError(request.full_url, code, "no", {}, io.BytesIO(b""))
        if key == ("GET", "/script.js"):
            return io.BytesIO(self.script)
        if key == ("POST", "/api/auth/login"):
            return io.BytesIO(json.dumps({"token": self.token} if self.token else {"requiresTwoFactor": True, "partialToken": "p"}).encode())
        if key == ("GET", "/api/websites"):
            return io.BytesIO(json.dumps({"data": self.websites, "count": len(self.websites)}).encode())
        if key == ("POST", "/api/websites"):
            made = {"id": TWO, "name": body["name"], "domain": body["domain"]}
            self.websites.append(made)
            return io.BytesIO(json.dumps(made).encode())
        raise AssertionError("an address this should never ask for: %s %s" % key)


class WhichSites(unittest.TestCase):
    def test_only_sites_with_no_entry(self):
        self.assertEqual(tool.to_register(["a.example.test", "b.example.test"], {"a.example.test": ONE}), ["b.example.test"])

    def test_the_hosting_teams_desk_is_left_out(self):
        self.assertEqual(tool.to_register(["desk.example.test", "b.example.test"], {}, leave_out=("desk.example.test",)), ["b.example.test"])

    def test_an_entry_already_written_is_never_changed(self):
        # rename-site carries an identifier to a site's new address; registering again would cut its history.
        data = tool.merged({"script": "/_count/script.js", "sites": {"a.example.test": ONE}}, {"a.example.test": TWO, "b.example.test": TWO})
        self.assertEqual(data["sites"], {"a.example.test": ONE, "b.example.test": TWO})

    def test_a_first_file_names_the_script_through_the_site(self):
        self.assertEqual(tool.merged({}, {"a.example.test": ONE}), {"sites": {"a.example.test": ONE}, "script": "/_count/script.js"})

    def test_a_script_someone_chose_is_kept(self):
        self.assertEqual(tool.merged({"script": "https://stats.example.test/script.js", "sites": {}}, {})["script"],
                         "https://stats.example.test/script.js")


class WhatTheServiceSays(unittest.TestCase):
    def test_a_site_it_already_knows_is_found_by_its_address(self):
        known = tool.known_by_domain([{"domain": "A.Example.Test", "id": ONE.upper()}, {"domain": "b.example.test", "id": TWO}])
        self.assertEqual(known, {"a.example.test": ONE, "b.example.test": TWO})

    def test_nothing_of_the_wrong_shape_reaches_the_file(self):
        # Every site prints its identifier into every page.
        bad = [{"domain": "a.example.test", "id": "not-an-identifier"}, {"domain": "a.example.test\"><script>", "id": ONE},
               {"domain": "gone.example.test", "id": ONE, "deletedAt": "2026-01-01T00:00:00Z"}, {"id": ONE}, {}]
        self.assertEqual(tool.known_by_domain(bad), {})

    def test_signing_in_and_registering(self):
        fake = FakeService()
        service = tool.Service("http://192.0.2.5:8313", opener=fake)
        service.sign_in("platform", "the-password")
        self.assertEqual(service.create("lab.unit.example.test"), TWO)
        self.assertEqual(fake.seen[0][:3], ("POST", "/api/auth/login", {"username": "platform", "password": "the-password"}))
        self.assertIsNone(fake.seen[0][3])
        self.assertEqual(fake.seen[1][:3], ("POST", "/api/websites", {"name": "lab.unit.example.test", "domain": "lab.unit.example.test"}))
        self.assertEqual(fake.seen[1][3], "Bearer a-token")

    def test_an_account_with_a_second_sign_in_step_is_refused_in_words(self):
        with self.assertRaises(tool.Trouble) as caught:
            tool.Service("http://192.0.2.5:8313", opener=FakeService(token=None)).sign_in("platform", "x")
        self.assertIn("second sign-in step", str(caught.exception))

    def test_each_way_the_service_can_fail_is_said_plainly(self):
        for failure, words in (({("POST", "/api/auth/login"): 401}, "refused this host's account"),
                               ({("POST", "/api/auth/login"): "down"}, "could not be reached"),
                               ({("POST", "/api/auth/login"): "junk"}, "not what it documents"),
                               ({("POST", "/api/auth/login"): 500}, "answered 500")):
            with self.assertRaises(tool.Trouble) as caught:
                tool.Service("http://192.0.2.5:8313", opener=FakeService(fail=failure)).sign_in("platform", "x")
            self.assertIn(words, str(caught.exception))

    def test_an_identifier_that_is_not_one_is_not_accepted(self):
        class Odd(FakeService):
            def __call__(self, request, timeout=None):
                if request.get_method() == "POST" and request.full_url.endswith("/api/websites"):
                    return io.BytesIO(b'{"id": "<script>"}')
                return super().__call__(request, timeout)
        service = tool.Service("http://192.0.2.5:8313", opener=Odd())
        service.sign_in("platform", "x")
        with self.assertRaises(tool.Trouble):
            service.create("lab.unit.example.test")

    def test_the_list_is_read_a_page_at_a_time_and_stops(self):
        fake = FakeService(websites=[{"domain": "s%d.example.test" % n, "id": ONE} for n in range(5)])
        service = tool.Service("http://192.0.2.5:8313", opener=fake)
        self.assertEqual(len(service.websites()), 5)
        self.assertEqual(len([call for call in fake.seen if call[0] == "GET"]), 1)


class TheAccountAndTheFile(unittest.TestCase):
    def test_a_password_file_anyone_else_can_read_is_refused(self):
        self.assertTrue(tool.account_safe(stat.S_IFREG | 0o600, 0))
        self.assertTrue(tool.account_safe(stat.S_IFREG | 0o400, 0))
        for mode, owner in ((stat.S_IFREG | 0o640, 0), (stat.S_IFREG | 0o604, 0), (stat.S_IFREG | 0o600, 1000), (stat.S_IFLNK | 0o600, 0)):
            self.assertFalse(tool.account_safe(mode, owner), oct(mode))

    def test_the_file_every_site_reads_is_replaced_whole(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "research-web-hosting-analytics.json"
            path.write_text('{"script": "/_count/script.js", "sites": {}}\n', encoding="utf-8")
            tool.write_file(tool.merged({}, {"a.example.test": ONE}), path)
            self.assertEqual(json.loads(path.read_text(encoding="utf-8"))["sites"], {"a.example.test": ONE})
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o644)
            self.assertEqual([p.name for p in Path(folder).iterdir()], [path.name])

    def test_a_file_that_cannot_be_understood_is_left_alone(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "research-web-hosting-analytics.json"
            for wrong in ("not json", "[]", '{"sites": []}'):
                path.write_text(wrong, encoding="utf-8")
                with self.assertRaises(tool.Trouble):
                    tool.read_file(path)
                self.assertEqual(path.read_text(encoding="utf-8"), wrong)
            self.assertEqual(tool.read_file(Path(folder) / "absent.json"), {})

    def test_settings_are_read_as_host_prepare_writes_them(self):
        settings = tool.read_settings("COUNTING=http://192.0.2.5:8313\nDESK_SITE=desk.example.test\nMAIL_DOMAINS='a.test b.test'\n")
        self.assertEqual(settings["COUNTING"], "http://192.0.2.5:8313")
        self.assertTrue(tool.SERVICE.fullmatch(settings["COUNTING"]))
        self.assertFalse(tool.SERVICE.fullmatch("http://stats.example.test:8313"))


class WhatItNeverDoes(unittest.TestCase):
    def test_nothing_is_ever_removed_from_the_service(self):
        self.assertNotIn('"DELETE"', SOURCE)
        self.assertEqual(sorted(set(__import__("re").findall(r'self\.call\("([A-Z]+)", "(/api/[a-z/]+)', SOURCE))),
                         [("GET", "/api/websites"), ("POST", "/api/auth/login"), ("POST", "/api/websites")])

    def test_the_password_and_the_token_are_never_printed(self):
        for line in SOURCE.splitlines():
            if "print(" in line:
                self.assertNotIn("PASSWORD", line)
                self.assertNotIn("token", line.split("print(", 1)[1].split('"')[0])
        self.assertNotIn("argv", SOURCE.split("def main(argv=None):")[1].replace("parse_args(argv)", ""))

    def test_only_root(self):
        self.assertIn("if os.geteuid() != 0:", SOURCE)



class TheTrackerIsTheHostsOwn(unittest.TestCase):
    """Whoever writes the script every counted page runs writes into every page.  So it is a file on the host."""

    PREPARE = (BIN / "host-prepare").read_text(encoding="utf-8")

    def test_an_error_page_is_not_taken_for_a_script(self):
        self.assertIsNone(tool.not_a_tracker(b"!function(){}();"))
        for bad in (b"", b"<!doctype html><title>502</title>", b"  <html>", b"\xff\xfe\x00\x01", b"a\x00b", b"x" * (tool.TRACKER_MOST + 1)):
            self.assertIsNotNone(tool.not_a_tracker(bad), bad[:20])

    def test_what_comparing_can_say(self):
        self.assertEqual(tool.tracker_state(None, "a"), "none")
        self.assertEqual(tool.tracker_state("a", None), "unknown")
        self.assertEqual(tool.tracker_state("a", "a"), "same")
        self.assertEqual(tool.tracker_state("a", "b"), "changed")

    def test_it_is_asked_for_as_a_visitor_would(self):
        fake = FakeService()
        service = tool.Service("http://192.0.2.1:3000", opener=fake)
        service.sign_in("platform", "a-password")
        self.assertEqual(service.tracker(), fake.script)
        self.assertEqual(fake.seen[-1], ("GET", "/script.js", None, None))

    def test_a_page_where_the_script_should_be_is_refused(self):
        fake = FakeService()
        fake.script = b"<html>sign in</html>"
        with self.assertRaises(tool.Trouble) as refused:
            tool.Service("http://192.0.2.1:3000", opener=fake).tracker()
        self.assertIn("Nothing was taken", str(refused.exception))

    def test_a_service_that_is_down_is_said_plainly(self):
        with self.assertRaises(tool.Trouble):
            tool.Service("http://192.0.2.1:3000", opener=FakeService(fail={("GET", "/script.js"): "down"})).tracker()

    def test_the_service_cannot_send_this_somewhere_else(self):
        self.assertIsNone(tool.NoRedirect().redirect_request("request", "fp", 302, "Found", {}, "http://elsewhere.example/"))
        self.assertIn("self.opener = opener or urllib.request.build_opener(NoRedirect).open", SOURCE)

    def test_the_copy_and_its_checksum_are_written_whole_and_world_readable(self):
        with tempfile.TemporaryDirectory() as folder:
            path, note = Path(folder) / "lib" / "counting-script.js", Path(folder) / "lib" / "counting-script.json"
            about = tool.keep_tracker(b"!function(){}();", "http://192.0.2.1:3000", path=path, note=note)
            self.assertEqual(path.read_bytes(), b"!function(){}();")
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o644)
            self.assertEqual(json.loads(note.read_text())["sha256"], tool.checksum(b"!function(){}();"))
            self.assertEqual(about["bytes"], 16)
            self.assertEqual(tool.our_tracker(path), about["sha256"])
            self.assertEqual(sorted(item.name for item in path.parent.iterdir()), ["counting-script.js", "counting-script.json"])

    def test_the_checksum_is_read_from_the_file_served_not_from_the_note(self):
        with tempfile.TemporaryDirectory() as folder:
            path, note = Path(folder) / "counting-script.js", Path(folder) / "counting-script.json"
            tool.keep_tracker(b"one", "http://192.0.2.1:3000", path=path, note=note)
            path.write_bytes(b"two")
            self.assertEqual(tool.our_tracker(path), tool.checksum(b"two"))
            line = tool.tracker_line(path, note)
            self.assertIn(tool.checksum(b"two"), line)
            self.assertNotIn("taken", line)

    def test_no_copy_is_said_as_what_it_means(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertIn("no page is counted", tool.tracker_line(Path(folder) / "none.js", Path(folder) / "none.json"))

    def test_a_changed_tracker_is_reported_and_never_taken_without_being_asked(self):
        changed = SOURCE[SOURCE.index('elif state == "changed":'):SOURCE.index("missing = to_register(host_sites()")]
        self.assertNotIn("keep_tracker", changed)
        self.assertIn("counting-sites --take-tracker", changed)
        # The first copy is the only one taken unasked, and never by --check.
        self.assertIn('if state == "none" and theirs and not arguments.check:', SOURCE)
        self.assertEqual(SOURCE.count("keep_tracker("), 3)

    def test_the_web_server_serves_the_file_and_passes_only_reports_on(self):
        block = self.PREPARE[self.PREPARE.index("cat <<COUNTING"):self.PREPARE.index("\nCOUNTING\n")]
        script = block[block.index("location = /_count/script.js"):block.index("location = /_count/api/send")]
        self.assertIn("alias ${TRACKER};", script)
        self.assertNotIn("proxy_pass", script)
        self.assertEqual(block.count("proxy_pass "), 1)
        self.assertIn("proxy_pass ${counting}/api/send;", block)
        self.assertIn("readonly TRACKER='%s'" % tool.TRACKER, self.PREPARE)

    def test_the_file_is_a_script_whatever_it_is_called(self):
        block = self.PREPARE[self.PREPARE.index("cat <<COUNTING"):self.PREPARE.index("\nCOUNTING\n")]
        script = block[block.index("location = /_count/script.js"):block.index("location = /_count/api/send")]
        self.assertIn("types { application/javascript js; }\n    default_type application/javascript;\n    charset utf-8;", script)
        # The control panel reads this file too, a line at a time, and calls a
        # block with nothing in it an invalid line on every command it runs.
        self.assertNotRegex(self.PREPARE[self.PREPARE.index("cat <<COUNTING"):self.PREPARE.index("\nCOUNTING\n")], r"\{\s*\}")
        self.assertIn('add_header X-Content-Type-Options "nosniff" always;', script)

    def test_host_prepare_takes_the_first_copy_and_no_other(self):
        end = self.PREPARE[self.PREPARE.index("# The first copy of the tracker is taken here."):]
        self.assertIn('if [[ ! -f "${TRACKER}" ]]; then\n    "${PLATFORM_DIR}/bin/counting-sites" --take-tracker', end)

    def test_other_tools_can_ask_for_one_word_and_nothing_is_changed_by_asking(self):
        asked = SOURCE[SOURCE.index("if arguments.tracker_state:"):SOURCE.index("# The first copy is taken without being asked.")]
        self.assertIn("print(tracker_state(ours, theirs))", asked)
        self.assertNotIn("keep_tracker", asked)
        self.assertNotIn("sign_in", asked)

    def test_the_password_s_standing_is_said(self):
        self.assertIn("over plain HTTP, with\nno encryption", SOURCE)


if __name__ == "__main__":
    unittest.main()
