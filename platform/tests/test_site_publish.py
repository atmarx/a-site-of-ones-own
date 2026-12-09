"""Publishing a site of files by fetching its build (platform/bin/site_publish.py and site-publish)."""

import importlib.machinery
import importlib.util
import io
import hashlib
import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLATFORM / "bin"))
import site_publish  # noqa: E402

loader = importlib.machinery.SourceFileLoader("site_publish_command", str(PLATFORM / "bin" / "site-publish"))
spec = importlib.util.spec_from_loader(loader.name, loader)
command = importlib.util.module_from_spec(spec)
loader.exec_module(command)

GOOD = "https://builds.example.edu/handbook/site.zip"


def archive(entries, links=()):
    """A zip in memory: entries is {name: bytes}; links is names to mark as symbolic links."""
    held = io.BytesIO()
    with zipfile.ZipFile(held, "w", zipfile.ZIP_DEFLATED) as made:
        for name, content in entries.items():
            info = zipfile.ZipInfo(name)
            info.external_attr = ((stat.S_IFLNK | 0o777) if name in links else (stat.S_IFREG | 0o644)) << 16
            made.writestr(info, content)
    held.seek(0)
    return held


class TheAddress(unittest.TestCase):
    def test_an_https_address_of_a_named_server(self):
        self.assertEqual(site_publish.address(GOOD), ("builds.example.edu", "/handbook/site.zip"))
        self.assertEqual(site_publish.address("https://Example.EDU:443/a.zip?job=7&ref=main"), ("example.edu", "/a.zip?job=7&ref=main"))

    def test_what_is_not_taken(self):
        for bad in ("http://builds.example.edu/site.zip", "ftp://builds.example.edu/site.zip", "file:///etc/passwd",
                    "https://user:secret@builds.example.edu/site.zip", "https://token@builds.example.edu/site.zip",
                    "https://builds.example.edu:8443/site.zip", "https://192.0.2.7/site.zip", "https://[2001:db8::1]/site.zip",
                    "https://localhost/site.zip", "https://169.254.169.254/latest/meta-data/", "https://2130706433/site.zip",
                    "https://builds.example.edu/site.zip#x", "https://builds.example.edu/a b.zip", "https://builds.example.edu/\nHost: x",
                    " https://builds.example.edu/site.zip", "https://builds.example.edu/" + "a" * 600, "https://exa_mple.edu/a.zip",
                    "https://builds.example.edu/a.zip?x=<script>", "", None, 7, "https://"):
            with self.assertRaises(site_publish.Refused, msg=repr(bad)):
                site_publish.address(bad)


class OnlyPublicAddresses(unittest.TestCase):
    def test_public_ones_pass_with_ipv4_first(self):
        self.assertEqual(site_publish.public(["2606:4700::6810:84e5", "93.184.215.14"]), ["93.184.215.14", "2606:4700::6810:84e5"])

    def test_the_host_itself_the_network_behind_it_and_a_clouds_own_service(self):
        for bad in ("127.0.0.1", "10.0.0.5", "172.16.0.9", "192.168.1.1", "169.254.169.254", "100.64.0.1", "0.0.0.0", "::1",
                    "fe80::1", "fc00::1", "::ffff:10.0.0.1", "224.0.0.1", "192.0.2.1", "not an address"):
            with self.assertRaises(site_publish.Refused, msg=bad):
                site_publish.public([bad])

    def test_forms_that_carry_another_address_inside_them(self):
        """From a review: the library calls these public, and a network that translates them leads inside."""
        for bad in ("64:ff9b::a09:807", "::10.9.8.7", "fec0::1", "2002:0a09:0807::1", "2001:0::1"):
            with self.assertRaises(site_publish.Refused, msg=bad):
                site_publish.public([bad])

    def test_an_inside_address_is_not_in_the_sentence(self):
        """From a review: the card told its reader which inside names exist and where they point."""
        try:
            site_publish.public(["10.9.8.7"])
        except site_publish.Refused as refusal:
            self.assertNotIn("10.9.8.7", str(refusal))
            self.assertIn("10.9.8.7", refusal.detail)

    def test_every_one_must_be_public_not_any_one(self):
        with self.assertRaises(site_publish.Refused):
            site_publish.public(["93.184.215.14", "10.0.0.1"])
        with self.assertRaises(site_publish.Refused):
            site_publish.public([])


class ReadingAnArchive(unittest.TestCase):
    def test_a_built_site(self):
        plan = site_publish.inspect(archive({"index.html": b"<h1>hi</h1>", "about/index.html": b"about", "assets/site.css": b"body{}"}))
        self.assertEqual(sorted(place for _, place, _ in plan["files"]), ["about/index.html", "assets/site.css", "index.html"])
        self.assertEqual((plan["bytes"], plan["left_out"]), (22, 0))

    def test_zipped_as_one_folder_its_contents_are_the_site(self):
        plan = site_publish.inspect(archive({"site/index.html": b"x", "site/a/b.html": b"y", "__MACOSX/site/._index.html": b"z"}))
        self.assertEqual(sorted((name, place) for name, place, _ in plan["files"]), [("site/a/b.html", "a/b.html"), ("site/index.html", "index.html")])

    def test_nothing_whose_name_begins_with_a_dot_is_written(self):
        plan = site_publish.inspect(archive({"index.html": b"x", ".htaccess": b"deny", ".git/config": b"secret", "a/.env": b"KEY=1"}))
        self.assertEqual(([place for _, place, _ in plan["files"]], plan["left_out"]), (["index.html"], 3))

    def test_a_link_refuses_the_whole_archive(self):
        with self.assertRaisesRegex(site_publish.Refused, "contains a link"):
            site_publish.inspect(archive({"index.html": b"x", "secrets": b"/etc/shadow"}, links=("secrets",)))

    def test_names_that_climb_out_or_start_at_the_top(self):
        for bad in ("../outside.html", "a/../../outside.html", "/etc/cron.d/x", "a//b.html", "./index2.html", "C:/x.html", "a\\b.html", "bad\x07name.html"):
            with self.assertRaises(site_publish.Refused, msg=repr(bad)):
                site_publish.inspect(archive({"index.html": b"x", bad: b"y"}))

    def test_no_front_page_is_not_a_built_site(self):
        with self.assertRaisesRegex(site_publish.Refused, "no index.html"):
            site_publish.inspect(archive({"README.md": b"x", "docs/index.md": b"y"}))
        with self.assertRaisesRegex(site_publish.Refused, "no index.html"):
            site_publish.inspect(archive({"repo-main/README.md": b"x", "repo-main/docs/index.html": b"y"}))

    def test_what_is_not_a_zip(self):
        for held in (io.BytesIO(b"<html>Sign in to continue</html>"), io.BytesIO(b"")):
            with self.assertRaisesRegex(site_publish.Refused, "not a zip archive"):
                site_publish.inspect(held)

    def test_more_than_it_may_hold(self):
        with self.assertRaisesRegex(site_publish.Refused, "larger than"):
            site_publish.inspect(archive({"index.html": b"x", "big.bin": b"0" * 4096}), unpacked_limit=1024)
        with self.assertRaisesRegex(site_publish.Refused, "more than 3 entries"):
            site_publish.inspect(archive({"index.html": b"x", "a": b"", "b": b"", "c": b""}), entry_limit=3)

    def test_two_entries_for_one_place_and_a_file_where_a_folder_is(self):
        with self.assertRaisesRegex(site_publish.Refused, "same place"):
            site_publish.inspect(archive({"index.html": b"x", "About.html": b"a", "about.html": b"b"}))
        with self.assertRaisesRegex(site_publish.Refused, "also has a folder"):
            site_publish.inspect(archive({"index.html": b"x", "docs": b"a", "docs/page.html": b"b"}))

    def test_a_name_from_an_archive_is_never_in_the_sentence_and_is_made_plain_beside_it(self):
        """From a review: a link named like a sign-in address was printed inside the host's own sentence."""
        lure = "https://sign-in.example.net/publishing-was-stopped--sign-in-again-here"
        for entries, links in (({"index.html": b"x", lure.replace("/", "-"): b"/etc"}, (lure.replace("/", "-"),)),
                               ({"index.html": b"x", "../\x1b[31mred\u2028curl: (0) expired": b"y"}, ())):
            try:
                site_publish.inspect(archive(entries, links=links))
            except site_publish.Refused as refusal:
                self.assertNotIn("sign-in", str(refusal))
                self.assertNotIn("red", str(refusal))
                self.assertTrue(refusal.detail)
                self.assertTrue(all(32 <= ord(c) < 127 for c in refusal.detail))
            else:
                self.fail("not refused")

    def test_a_php_file_refuses_the_archive(self):
        """From a review: a published wp-config.php made the host's nightly tools run it as the site's settings."""
        for name in ("wp-config.php", "docs/example.PHP", "a/b.phtml", "x.phar", "old.php5"):
            with self.assertRaisesRegex(site_publish.Refused, "PHP file", msg=name):
                site_publish.inspect(archive({"index.html": b"x", name: b"<?php touch('/tmp/ran');"}))
        site_publish.inspect(archive({"index.html": b"x", "php-notes.html": b"about php", "guide.php.txt": b"text"}))

    def test_only_stored_and_deflated_entries(self):
        held = io.BytesIO()
        with zipfile.ZipFile(held, "w") as made:
            made.writestr("index.html", b"x")
            made.writestr(zipfile.ZipInfo("big.html"), b"0" * 5000, compress_type=zipfile.ZIP_BZIP2)
        held.seek(0)
        with self.assertRaisesRegex(site_publish.Refused, "packed in a way"):
            site_publish.inspect(held)

    def test_the_list_of_contents_is_sized_before_it_is_read(self):
        """From a review: a million entries cost half a gigabyte before the limit on entries was applied."""
        held = archive({"index.html": b"x"})
        raw = bytearray(held.getvalue())
        at = raw.rfind(b"PK\x05\x06")
        import struct
        lying = bytearray(raw)
        struct.pack_into("<L", lying, at + 12, 600 * 1024 * 1024)
        with self.assertRaisesRegex(site_publish.Refused, "more than"):
            site_publish.inspect(io.BytesIO(bytes(lying)))
        many = bytearray(raw)
        struct.pack_into("<2H", many, at + 8, 0xFFFF, 0xFFFF)
        with self.assertRaisesRegex(site_publish.Refused, "zip64"):
            site_publish.inspect(io.BytesIO(bytes(many)))
        marked = bytes(raw[:at]) + b"PK\x06\x07" + b"\0" * 16 + bytes(raw[at:])
        with self.assertRaisesRegex(site_publish.Refused, "zip64"):
            site_publish.inspect(io.BytesIO(marked))
        forced = io.BytesIO()
        with zipfile.ZipFile(forced, "w") as made:
            with made.open("index.html", "w", force_zip64=True) as entry:
                entry.write(b"x")
        site_publish.inspect(forced)


class Unpacking(unittest.TestCase):
    """The script that runs as the site's account, run here as whoever runs the tests, in a folder of its own."""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name) / "public_html"
        self.root.mkdir()

    def unpack(self, entries, stamp="20261208T110000Z", plan=None):
        held = archive(entries)
        plan = plan or site_publish.inspect(held)
        with tempfile.TemporaryFile() as file:
            file.write(held.getvalue())
            file.flush()
            descriptor = os.open("/proc/self/fd/%d" % file.fileno(), os.O_RDONLY)
            try:
                return subprocess.run([sys.executable, "-I", "-c", site_publish.UNPACK], capture_output=True, text=True, cwd="/",
                                      input=json.dumps({"files": plan["files"], "descriptor": descriptor, "root": str(self.root), "stamp": stamp}),
                                      pass_fds=[descriptor])
            finally:
                os.close(descriptor)

    def test_the_new_site_replaces_the_old_and_the_old_is_kept_once(self):
        (self.root / "index.html").write_text("placeholder")
        (self.root / "old.html").write_text("old")
        (self.root / ".well-known").mkdir()
        (self.root / ".well-known" / "token").write_text("kept")
        ran = self.unpack({"site/index.html": b"new", "site/docs/a.html": b"a"})
        self.assertEqual((ran.returncode, json.loads(ran.stdout)), (0, {"files": 2, "bytes": 4}))
        self.assertEqual((self.root / "index.html").read_text(), "new")
        self.assertEqual((self.root / "docs" / "a.html").read_text(), "a")
        self.assertFalse((self.root / "old.html").exists())
        self.assertEqual((self.root / ".well-known" / "token").read_text(), "kept", "what the host keeps under a dot name is left alone")
        self.assertEqual((self.root / ".previous-20261208T110000Z" / "old.html").read_text(), "old")
        self.assertEqual(stat.S_IMODE((self.root / ".previous-20261208T110000Z").stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE((self.root / "index.html").stat().st_mode), 0o644)
        ran = self.unpack({"index.html": b"newer"}, stamp="20261208T120000Z")
        self.assertEqual(ran.returncode, 0)
        self.assertEqual(sorted(name for name in os.listdir(self.root) if name.startswith(".p")), [".previous-20261208T120000Z"])
        self.assertEqual((self.root / ".previous-20261208T120000Z" / "index.html").read_text(), "new")

    def test_two_builds_in_one_second_both_publish_and_nothing_is_said_to_be_half_done(self):
        """From a review: the second found the first's folder under its own name and said the site might be part old and part new."""
        (self.root / "index.html").write_text("placeholder")
        self.assertEqual(self.unpack({"index.html": b"first"}).returncode, 0)
        ran = self.unpack({"index.html": b"second", "b.html": b"b"})
        self.assertEqual((ran.returncode, ran.stderr), (0, ""))
        self.assertEqual((self.root / "index.html").read_text(), "second")
        kept = sorted(name for name in os.listdir(self.root) if name.startswith(".p"))
        self.assertEqual(kept, [".previous-20261208T110000Z-2"], "the site before this one is kept once, as ever")
        self.assertEqual((self.root / kept[0] / "index.html").read_text(), "first")

    def test_an_entry_larger_than_it_said_stops_before_anything_is_replaced(self):
        (self.root / "index.html").write_text("placeholder")
        held = archive({"index.html": b"x" * 5000})
        plan = site_publish.inspect(held)
        plan["files"][0][2] = 10
        ran = self.unpack({"index.html": b"x" * 5000}, plan=plan)
        self.assertEqual(ran.returncode, 1)
        self.assertEqual(ran.stderr.strip(), "lied")
        self.assertIn("lied", site_publish.UNPACK_SAID)
        self.assertEqual((self.root / "index.html").read_text(), "placeholder")
        self.assertEqual(os.listdir(self.root), ["index.html"])

    def test_a_damaged_entry_leaves_nothing_behind_and_says_one_word(self):
        """From a review: a bad deflate stream raised something the script did not catch, and left a folder each try."""
        (self.root / "index.html").write_text("placeholder")
        held = archive({"index.html": b"x" * 20000, "a.html": b"y" * 20000})
        raw = bytearray(held.getvalue())
        at = raw.index(b"index.html") + len(b"index.html") + 4
        raw[at:at + 12] = b"\xff" * 12
        plan = {"files": [["index.html", "index.html", 20000], ["a.html", "a.html", 20000]]}
        with tempfile.TemporaryFile() as file:
            file.write(bytes(raw))
            file.flush()
            for stamp in ("20261208T110000Z", "20261208T111500Z"):
                descriptor = os.open("/proc/self/fd/%d" % file.fileno(), os.O_RDONLY)
                try:
                    ran = subprocess.run([sys.executable, "-I", "-c", site_publish.UNPACK], capture_output=True, text=True, cwd="/",
                                         input=json.dumps(dict(plan, descriptor=descriptor, root=str(self.root), stamp=stamp)), pass_fds=[descriptor])
                finally:
                    os.close(descriptor)
                self.assertEqual((ran.returncode, ran.stderr.strip()), (1, "broken"))
        self.assertEqual(os.listdir(self.root), ["index.html"])
        self.assertEqual((self.root / "index.html").read_text(), "placeholder")

    def test_what_an_earlier_try_left_half_done_is_cleared(self):
        (self.root / ".incoming-20261201T000000Z").mkdir()
        (self.root / ".incoming-20261201T000000Z" / "half.html").write_text("half")
        self.assertEqual(self.unpack({"index.html": b"new"}).returncode, 0)
        self.assertEqual(sorted(name for name in os.listdir(self.root) if name.startswith(".incoming")), [])

    def test_every_word_the_script_says_has_one_sentence_and_nothing_else_is_repeated(self):
        import re as expressions
        said = set(expressions.findall(r'fail\("([a-z]+)"\)', site_publish.UNPACK)) | set(expressions.findall(r'print\("([a-z]+)", file=sys.stderr\)', site_publish.UNPACK))
        self.assertEqual(said, set(site_publish.UNPACK_SAID))
        unpack = TheCommand.SOURCE[TheCommand.SOURCE.index("def unpack("):TheCommand.SOURCE.index("def publish(")]
        self.assertIn("site_publish.UNPACK_SAID.get(word, site_publish.UNPACK_FAILED)", unpack)
        self.assertIn("timeout=UNPACK_SECONDS", unpack)

    def test_a_folder_that_cannot_be_entered(self):
        self.root.rmdir()
        ran = self.unpack({"index.html": b"x"})
        self.assertEqual(ran.returncode, 1)

    def test_it_writes_nowhere_but_the_folder_it_was_given(self):
        for forbidden in ("subprocess", "os.system", "urllib", "socket", "extractall"):
            self.assertNotIn(forbidden, site_publish.UNPACK)
        self.assertIn('open(target, "xb")', site_publish.UNPACK)


class TheRecord(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = os.path.join(self.folder.name, "publish.json")

    def test_an_address_is_kept_for_root_alone(self):
        with site_publish.changing(self.path) as data:
            self.assertEqual(site_publish.name_address(data, "handbook.chem.example.edu", GOOD), "handbook.chem.example.edu publishes from %s." % GOOD)
        self.assertEqual(stat.S_IMODE(os.stat(self.path).st_mode), 0o600)
        again, dropped = site_publish.load(self.path)
        self.assertEqual((again["sites"]["handbook.chem.example.edu"]["from"], dropped), (GOOD, []))

    def test_a_new_address_starts_afresh_and_the_same_one_keeps_what_is_known(self):
        data = site_publish.empty()
        site_publish.name_address(data, "a.example.edu", GOOD)
        data["sites"]["a.example.edu"].update(etag='"abc"', sha256="0" * 64)
        site_publish.name_address(data, "a.example.edu", GOOD)
        self.assertEqual(data["sites"]["a.example.edu"]["etag"], '"abc"')
        site_publish.name_address(data, "a.example.edu", GOOD + "?v=2")
        self.assertEqual((data["sites"]["a.example.edu"]["etag"], data["sites"]["a.example.edu"]["sha256"]), ("", ""))

    def test_a_bad_address_or_site_changes_nothing(self):
        data = site_publish.empty()
        for domain, url in (("a.example.edu", "http://x.example.edu/a.zip"), ("not a site", GOOD), ("../etc", GOOD)):
            with self.assertRaises(site_publish.Refused):
                site_publish.name_address(data, domain, url)
        self.assertEqual(data, site_publish.empty())

    def test_a_record_that_cannot_be_read_is_never_written_over(self):
        Path(self.path).write_text("{ not json", encoding="utf-8")
        with self.assertRaises(site_publish.Unreadable):
            with site_publish.changing(self.path) as data:
                site_publish.name_address(data, "a.example.edu", GOOD)
        self.assertEqual(Path(self.path).read_text(encoding="utf-8"), "{ not json")
        Path(self.path).write_text(json.dumps({"sites": {"a.example.edu": {"from": "http://10.0.0.1/x.zip"}}}), encoding="utf-8")
        with self.assertRaises(site_publish.Unreadable):
            with site_publish.changing(self.path):
                pass

    def test_what_a_server_said_is_kept_only_if_it_is_a_tag(self):
        self.assertEqual(site_publish.etag('"5f2c-abc"'), '"5f2c-abc"')
        self.assertEqual(site_publish.etag('W/"5f2c"'), 'W/"5f2c"')
        for bad in ('"a"\r\nX-Injected: 1', "plain", '"' + "a" * 300 + '"', None, '"a" "b"'):
            self.assertEqual(site_publish.etag(bad), "", repr(bad))

    def test_removed_and_renamed(self):
        data = site_publish.empty()
        site_publish.name_address(data, "a.example.edu", GOOD)
        self.assertTrue(site_publish.renamed(data, "a.example.edu", "b.example.edu"))
        self.assertEqual(list(data["sites"]), ["b.example.edu"])
        self.assertTrue(site_publish.forget(data, "b.example.edu"))
        self.assertFalse(site_publish.forget(data, "b.example.edu"))


class TheCommand(unittest.TestCase):
    SOURCE = (PLATFORM / "bin" / "site-publish").read_text(encoding="utf-8")

    def test_the_fetch_and_the_unpacking_run_as_the_sites_account(self):
        self.assertEqual(self.SOURCE.count("user=account.pw_uid, group=account.pw_gid, extra_groups=[]"), 2)

    def test_the_connection_goes_to_the_address_that_was_checked(self):
        ask = self.SOURCE[self.SOURCE.index("def ask("):self.SOURCE.index("def fetch(")]
        self.assertLess(ask.index("addresses = resolve(host)"), ask.index('"--resolve"'))
        for needed in ('"--proto", "=https"', '"--max-redirs", "0"', '"--noproxy", "*"', '"--max-filesize"', '"-q"'):
            self.assertIn(needed, ask)

    def test_every_redirect_is_checked_like_the_first_and_there_are_only_a_few(self):
        fetch = self.SOURCE[self.SOURCE.index("def fetch("):self.SOURCE.index("def unpack(")]
        self.assertIn("for _ in range(site_publish.HOPS):", fetch)
        self.assertIn("ask(url, user, known_etag, out, left)", fetch)
        self.assertIn("until = time.monotonic() + FETCH_SECONDS", fetch)

    def test_what_was_inspected_is_what_is_unpacked_and_it_is_handed_over_for_reading_only(self):
        self.assertIn('os.open("/proc/self/fd/%d" % archive.fileno(), os.O_RDONLY)', self.SOURCE)
        self.assertLess(self.SOURCE.index("plan = site_publish.inspect(archive)"), self.SOURCE.index('unpack({"files": plan["files"]}, archive, user, root)'))

    def test_root_does_not_enter_the_sites_folder(self):
        unpack = self.SOURCE[self.SOURCE.index("def unpack("):self.SOURCE.index("def publish(")]
        self.assertIn('cwd="/"', unpack)
        self.assertIn('os.chdir(plan["root"])', site_publish.UNPACK)

    def test_a_site_with_wordpress_in_it_does_not_publish_this_way(self):
        self.assertEqual(self.SOURCE.count("Only a site of files publishes this way."), 3, "naming an address, fetching, and a file given at the host")

    def test_a_groups_bad_archive_is_not_the_timers_failure(self):
        every = self.SOURCE[self.SOURCE.index("        if arguments.all:"):self.SOURCE.index("        if not domain:")]
        self.assertIn("one(name, quiet=True)\n            return 0", every)
        prepare = (PLATFORM / "bin" / "host-prepare").read_text(encoding="utf-8")
        self.assertIn("ExecStart=${PLATFORM_DIR}/bin/site-publish --all", prepare)
        self.assertIn("systemctl enable --now research-web-hosting-publish.timer", prepare)

    def test_an_address_is_never_repeated_in_what_is_said(self):
        """It can carry a token, and what is said is shown on the desk."""
        publish = self.SOURCE[self.SOURCE.index("def publish("):self.SOURCE.index("def one(")]
        self.assertIn('raise site_publish.Refused("The server answered %d." % status, site_publish.address(entry["from"])[0])', publish)
        listing = self.SOURCE[self.SOURCE.index("            for name, entry in sorted(data[\"sites\"].items()):"):]
        self.assertIn('site_publish.address(entry["from"])[0], entry["published"]', listing)

    def test_removing_and_renaming_a_site_tell_the_record(self):
        self.assertIn('bin/site-publish" "${domain}" --removed', (PLATFORM / "bin" / "remove-site").read_text(encoding="utf-8"))
        self.assertIn('bin/site-publish" --renamed "${old}" "${new}"', (PLATFORM / "bin" / "rename-site").read_text(encoding="utf-8"))

    def test_the_address_is_never_on_a_command_line_the_host_runs(self):
        """From a review: another site's account read the whole address, token and all, from the process list."""
        ask = self.SOURCE[self.SOURCE.index("def ask("):self.SOURCE.index("def fetch(")]
        self.assertIn('"--config", "-"]', ask)
        self.assertIn("running.stdin.write(('url = \"%s\"\\n' % url).encode(\"ascii\"))", ask)
        command = ask[ask.index("command = ["):ask.index("with tempfile.TemporaryFile")]
        self.assertNotIn("url", command.replace("redirect_url", ""))
        self.assertIn('if source == "-":', self.SOURCE)
        self.assertIn("getpass.getpass(", self.SOURCE)
        for unsafe in ('"', "\\", " ", "\n"):
            with self.assertRaises(site_publish.Refused, msg=repr(unsafe)):
                site_publish.address("https://builds.example.edu/a%sb.zip" % unsafe)

    def test_nothing_the_server_sends_can_leave_root_waiting(self):
        """From a review: a very long header filled a pipe, and one server stopped all publishing and removal."""
        ask = self.SOURCE[self.SOURCE.index("def ask("):self.SOURCE.index("def fetch(")]
        self.assertIn("stderr=said_file", ask)
        self.assertNotIn("stderr=subprocess.PIPE", ask)
        self.assertIn("clock = threading.Timer(limit + 15, running.kill)", ask)
        self.assertIn("said_file.read(SAID_LIMIT)", ask)

    def test_the_record_is_not_locked_while_a_server_is_waited_on(self):
        one = self.SOURCE[self.SOURCE.index("def one("):self.SOURCE.index("def main(")]
        self.assertLess(one.index("changed, said = publish(domain, entry)"), one.index("with site_publish.changing() as data:"))
        self.assertEqual(one.count("site_publish.changing()"), 1)
        self.assertIn("fcntl.LOCK_EX | fcntl.LOCK_NB", one)
        self.assertIn('current["from"] == known["from"]', one)

    def test_what_is_kept_and_shown_is_the_fixed_sentence_and_the_rest_goes_to_the_log(self):
        one = self.SOURCE[self.SOURCE.index("def one("):self.SOURCE.index("def main(")]
        self.assertIn('"refused: %s" % refusal, refusal.detail', one)
        self.assertIn('record({"site": domain, "said": said, "detail": detail})', one)
        self.assertIn("said=said)", one)
        self.assertNotIn("detail", one[one.index("current.update("):one.index("finally:")])
        ask = self.SOURCE[self.SOURCE.index("def ask("):self.SOURCE.index("def fetch(")]
        self.assertIn('raise site_publish.Refused(site_publish.NOT_FETCHED, "%s: %s" % (host, why))', ask)

    def test_every_way_an_address_fails_is_one_sentence_and_the_reason_goes_to_the_log(self):
        """From a review: three sentences were three answers about names and machines inside the host's network."""
        said = set()
        for addresses in (["10.0.0.5"], ["not an address"], []):
            with self.assertRaises(site_publish.Refused) as caught:
                site_publish.public(addresses)
            said.add(str(caught.exception))
            self.assertTrue(caught.exception.detail, "which it was is kept for the hosting team")
        self.assertEqual(said, {site_publish.NOT_FETCHED})
        self.assertEqual(self.SOURCE.count("site_publish.NOT_FETCHED"), 3)
        for old in ("did not resolve.\"", "could not be fetched from", "not on the public internet.  The host fetches only"):
            self.assertNotIn(old, self.SOURCE + (PLATFORM / "bin" / "site_publish.py").read_text(encoding="utf-8").replace(site_publish.NOT_FETCHED, ""))

    def test_a_fetched_site_is_a_site_of_files_whatever_is_in_its_folder(self):
        enforce = (PLATFORM / "bin" / "site-enforce").read_text(encoding="utf-8")
        self.assertIn('elif "${PLATFORM_DIR}/bin/site-publish" "${domain}" --fetched >/dev/null 2>&1; then\n    is_files=1', enforce)
        self.assertIn('if (( is_files )) || [[ ! -f "${web_root}/wp-config.php" ]]; then', enforce)
        update = (PLATFORM / "bin" / "fleet-update").read_text(encoding="utf-8")
        self.assertIn("if self.domain in fetched_sites():\n            return False", update)

    def test_it_says_what_is_asking_and_not_whom_for(self):
        self.assertIn('"--user-agent", "research-web-hosting site-publish (Hogarth)"', self.SOURCE)

    def test_the_answer_is_read_from_marked_lines_and_a_status_that_is_not_a_number_is_a_failure(self):
        self.assertIn('len(answers) != 3 or not re.fullmatch(r"[1-5][0-9][0-9]", answers[0])', self.SOURCE)
        ask = self.SOURCE[self.SOURCE.index("def ask("):self.SOURCE.index("def fetch(")]
        self.assertIn('lines = said.split("\\n")', ask, "a line ends at a newline and nowhere else")
        self.assertNotIn("splitlines", ask)


class AnArchiveAPersonSent(unittest.TestCase):
    """The hosting team publishes for a group that has nowhere to leave an archive: site-publish DOMAIN --from-file SITE.zip."""

    SOURCE = (PLATFORM / "bin" / "site-publish").read_text(encoding="utf-8")
    GIVEN = SOURCE[SOURCE.index("def given("):SOURCE.index("def one(")]

    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.folder = Path(holder.name)

    def taken(self, path, limit=None):
        out = io.BytesIO()
        return command.take(str(path), out, limit), out.getvalue()

    def test_an_ordinary_file_is_copied_whole_and_its_digest_said(self):
        zipped = archive({"index.html": b"<h1>Hello</h1>"}).getvalue()
        (self.folder / "site.zip").write_bytes(zipped)
        sha, copied = self.taken(self.folder / "site.zip")
        self.assertEqual(copied, zipped)
        self.assertEqual(sha, hashlib.sha256(zipped).hexdigest())

    def test_a_link_is_not_followed(self):
        """The path is one a person typed, perhaps into a folder somebody else can write."""
        (self.folder / "real.zip").write_bytes(b"x")
        os.symlink(self.folder / "real.zip", self.folder / "link.zip")
        with self.assertRaises(site_publish.Refused):
            self.taken(self.folder / "link.zip")

    def test_a_folder_a_missing_file_and_a_pipe_are_refused_without_waiting(self):
        os.mkfifo(self.folder / "pipe")
        for name in ("pipe", "nothing-here.zip", "."):
            with self.subTest(name), self.assertRaises(site_publish.Refused):
                self.taken(self.folder / name)

    def test_no_more_than_the_largest_archive_is_read(self):
        (self.folder / "big.zip").write_bytes(b"x" * 5000)
        with self.assertRaises(site_publish.Refused) as refused:
            self.taken(self.folder / "big.zip", limit=4096)
        self.assertIn("larger than", str(refused.exception))
        self.assertEqual(self.taken(self.folder / "big.zip", limit=5000)[1], b"x" * 5000)

    def test_it_meets_the_same_refusals_as_a_fetched_one_before_anything_is_unpacked(self):
        self.assertLess(self.GIVEN.index("sha = take(path, archive)"), self.GIVEN.index("plan = site_publish.inspect(archive)"))
        self.assertLess(self.GIVEN.index("plan = site_publish.inspect(archive)"), self.GIVEN.index('unpack({"files": plan["files"]}, archive, user, root)'))
        self.assertIn('with tempfile.TemporaryFile(dir="/var/tmp") as archive:', self.GIVEN, "copied to a place only root holds: what is looked at is what is unpacked")

    def test_a_site_that_is_fetched_is_refused_since_the_next_fetch_would_undo_it(self):
        self.assertIn('if domain in data["sites"]:', self.GIVEN)
        self.assertIn("--stop", self.GIVEN)
        self.assertLess(self.GIVEN.index('if domain in data["sites"]:'), self.GIVEN.index("take(path, archive)"))

    def test_a_site_with_wordpress_in_it_is_refused_first(self):
        self.assertLess(self.GIVEN.index("if has_wordpress:"), self.GIVEN.index('data, _ = site_publish.load()'))

    def test_nothing_is_remembered_and_the_log_has_the_digest_and_not_the_path(self):
        self.assertNotIn("site_publish.changing()", self.GIVEN)
        self.assertNotIn("name_address", self.GIVEN)
        self.assertIn('line = {"site": domain, "said": said, "sha256": sha, "by": os.environ.get("SUDO_USER") or "root"}', self.GIVEN)
        self.assertNotIn("path", self.GIVEN.split("line = {")[1].split("\n")[0])
        self.assertIn('line["for"] = asked_by.lower()', self.GIVEN, "whose archive it was, when it came from the desk: said, and deciding nothing")

    def test_one_at_a_time_for_any_one_site_with_the_lock_a_fetch_holds(self):
        self.assertIn('RUN_DIR / (domain + ".lock")', self.GIVEN)
        self.assertIn("fcntl.LOCK_EX | fcntl.LOCK_NB", self.GIVEN)

    def test_an_address_and_a_file_together_are_refused(self):
        self.assertIn("One or the other: an address to fetch from, or a file given here.", self.SOURCE)


if __name__ == "__main__":
    unittest.main()
