"""Saving a WordPress site as plain files for the guide's examples (platform/bin/site-save).

A small site is served on this machine's own loopback address, written the way WordPress writes one:
whole addresses everywhere, a script map, a feed, a sign-in link.  The saver reads it and the archive
is opened and read here.
"""

import http.server
import importlib.machinery
import importlib.util
import io
import sys
import tempfile
import threading
import unittest
import urllib.parse
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "platform" / "bin"))
import site_publish  # noqa: E402

PATH = REPO / "platform" / "bin" / "site-save"
SOURCE = PATH.read_text()


def load():
    loader = importlib.machinery.SourceFileLoader("site_save_command", str(PATH))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode, before = True, sys.dont_write_bytecode
    try:
        loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = before
    return module


command = load()

FRONT = """<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8">
<meta name='robots' content='max-image-preview:large' />
<meta name="generator" content="WordPress 7.2" />
<link rel="alternate" type="application/rss+xml" title="Feed" href="{o}/feed/" />
<link rel="https://api.w.org/" href="{o}/wp-json/" />
<link rel="canonical" href="{o}/" />
<link rel='shortlink' href='{o}/' />
<link rel='stylesheet' id='theme-css' href='{o}/wp-content/themes/t/style.css?ver=1.2&#038;x=3' media='all' />
<link rel="modulepreload" href="{o}/wp-includes/js/dist/script-modules/interactivity/index.min.js?ver=abc" />
<script id="wp-importmap" type="importmap">
{{"imports":{{"@wordpress/interactivity":"{o}/wp-includes/js/dist/script-modules/interactivity/index.min.js?ver=abc"}}}}
</script>
<script type="speculationrules">
{{"prerender":[{{"source":"document","where":{{"href_matches":"/*"}}}}]}}
</script>
<style>@font-face{{font-family:T;src:url('{o}/wp-content/themes/t/fonts/a.woff2') format('woff2')}} .hero{{background:url(/wp-content/uploads/hero.png)}}</style>
</head><body>
<nav><a href="{o}/">Home</a> <a href="{o}/people">People</a> <a href="/join-us/">Join</a> <a href="{o}/people/#alumni">Alumni</a></nav>
<img src="{o}/wp-content/uploads/a.png" srcset="{o}/wp-content/uploads/a.png 300w, {o}/wp-content/uploads/a-2x.png 600w" alt="">
<img src="{o}/wp-content/uploads/gone.png" alt="">
<a href="{o}/wp-login.php">Log in</a> <a href="{o}/?s=catalyst">Search</a> <a href="{o}/feed/">Feed</a>
<a href="{o}/members-only/">Members</a> <a href="https://elsewhere.example/page">Elsewhere</a>
<a href="{o}/wp-content/uploads/paper%20one.pdf">A paper</a>
<p>Write to us at {o}/people/.</p>
<script src="https://cdn.elsewhere.example/lib.js"></script>
<script id="wp-emoji-settings" type="application/json">{{"source":{{"concatemoji":"{e}\\/wp-includes\\/js\\/wp-emoji-release.min.js?ver=7.2"}},"api":"{e}\\/wp-json\\/"}}</script>
<script>var cfg = {{"plugin": "{o}/wp-content/plugins/p/"}};</script>
</body></html>
"""

PEOPLE = """<!DOCTYPE html><html><head><title>People</title>
<link rel='stylesheet' href='{o}/wp-content/themes/t/style.css?ver=1.2' />
</head><body><a href="{o}/">Home</a> <a href="{o}/people/">People</a> <a href="../join-us/">Join</a>
<img src="{o}/wp-content/uploads/a.png" alt=""></body></html>
"""

JOIN = """<!DOCTYPE html><html><head><title>Join</title></head><body><a href="{o}/">Home</a>
<form action="{o}/wp-comments-post.php" method="post"></form></body></html>
"""

SHEET = """@import "{o}/wp-content/themes/t/more.css";
body {{ background: url(img/bg.png); }}
h1 {{ background: url('{o}/wp-content/uploads/a.png'); }}
h2 {{ background: url(/wp-content/uploads/hero.png); }}
h3 {{ background: url(data:image/png;base64,AAAA); }}
h4 {{ background: url(https://fonts.elsewhere.example/f.woff2); }}
"""


class Site(http.server.BaseHTTPRequestHandler):
    asked = []
    served = {}

    def do_GET(self):
        type(self).asked.append((self.path, self.headers.get("Cookie"), self.headers.get("User-Agent")))
        path = urllib.parse.unquote(self.path.split("?", 1)[0])
        if path == "/people":
            return self.send("301", {"Location": "/people/"})
        if path == "/members-only/":
            return self.send("302", {"Location": "https://sign-in.elsewhere.example/"})
        if path not in self.served:
            return self.send("404", {}, b"not here")
        kind, body = self.served[path]
        self.send("200", {"Content-Type": kind}, body)

    def send(self, code, headers, body=b""):
        self.send_response(int(code))
        for name, value in headers.items():
            self.send_header(name, value)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class Saved(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Site)
        cls.origin = "http://127.0.0.1:%d" % cls.server.server_address[1]
        marks = {"o": cls.origin, "e": cls.origin.replace("/", "\\/")}
        page = "text/html; charset=UTF-8"
        Site.asked = []
        Site.served = {
            "/": (page, FRONT.format(**marks).encode()),
            "/people/": (page, PEOPLE.format(**marks).encode()),
            "/join-us/": (page, JOIN.format(**marks).encode()),
            "/wp-content/themes/t/style.css": ("text/css", SHEET.format(**marks).encode()),
            "/wp-content/themes/t/more.css": ("text/css", b"p { color: black }"),
            "/wp-content/themes/t/img/bg.png": ("image/png", b"PNG-bg"),
            "/wp-content/themes/t/fonts/a.woff2": ("font/woff2", b"WOFF"),
            "/wp-content/uploads/a.png": ("image/png", b"PNG-a"),
            "/wp-content/uploads/a-2x.png": ("image/png", b"PNG-a2"),
            "/wp-content/uploads/hero.png": ("image/png", b"PNG-hero"),
            "/wp-content/uploads/paper one.pdf": ("application/pdf", b"%PDF"),
            "/wp-includes/js/dist/script-modules/interactivity/index.min.js": ("text/javascript", b"export{}"),
            "/wp-includes/js/wp-emoji-release.min.js": ("text/javascript", b"/* emoji */"),
            "/feed/": ("application/rss+xml", b"<rss/>"),
            "/wp-login.php": (page, b"<html>sign in</html>"),
            "/wp-json/": ("application/json", b"{}"),
        }
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.folder = tempfile.TemporaryDirectory()
        cls.out = str(Path(cls.folder.name) / "saved.zip")
        cls.saver = command.Saver(cls.origin + "/")
        cls.saver.crawl()
        cls.saver.write(cls.out)
        with zipfile.ZipFile(cls.out) as archive:
            cls.names = archive.namelist()
            cls.kept = {name: archive.read(name) for name in cls.names}
        cls.front = cls.kept["index.html"].decode()
        cls.people = cls.kept["people/index.html"].decode()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.folder.cleanup()

    def test_every_page_a_link_leads_to_is_kept_and_what_each_needs(self):
        self.assertEqual(sorted(self.names), sorted([
            "index.html", "people/index.html", "join-us/index.html",
            "wp-content/themes/t/style.css", "wp-content/themes/t/more.css", "wp-content/themes/t/img/bg.png",
            "wp-content/themes/t/fonts/a.woff2", "wp-content/uploads/a.png", "wp-content/uploads/a-2x.png",
            "wp-content/uploads/hero.png", "wp-content/uploads/paper one.pdf",
            "wp-includes/js/dist/script-modules/interactivity/index.min.js", "wp-includes/js/wp-emoji-release.min.js"]))

    def test_no_page_or_stylesheet_still_names_the_site_it_came_from(self):
        for name, body in self.kept.items():
            if name.endswith((".html", ".css")):
                with self.subTest(name=name):
                    self.assertNotIn(b"127.0.0.1", body)
                    self.assertNotIn(b"127.0.0.1".replace(b".", b"\\."), body)

    def test_links_lead_from_one_saved_file_to_another(self):
        self.assertIn('<a href="./">Home</a>', self.front)
        self.assertIn('<a href="./people/">People</a>', self.front, "the address the site sends on from leads where it sent us")
        self.assertIn('<a href="./join-us/">Join</a>', self.front, "an address written from the site's root is rewritten too")
        self.assertIn('<a href="./people/#alumni">Alumni</a>', self.front)
        self.assertIn('<a href="../">Home</a> <a href="./">People</a> <a href="../join-us/">Join</a>', self.people)
        self.assertIn("href='../wp-content/themes/t/style.css'", self.people)
        self.assertIn('src="../wp-content/uploads/a.png"', self.people)
        self.assertIn("Write to us at ./people/.", self.front, "a full stop after an address is not part of it")

    def test_what_a_page_needs_is_asked_for_without_its_version_mark(self):
        self.assertIn("href='./wp-content/themes/t/style.css'", self.front)
        self.assertIn('srcset="./wp-content/uploads/a.png 300w, ./wp-content/uploads/a-2x.png 600w"', self.front)
        self.assertIn("url('./wp-content/themes/t/fonts/a.woff2')", self.front)
        self.assertIn("url(./wp-content/uploads/hero.png)", self.front)
        self.assertIn('href="./wp-content/uploads/paper%20one.pdf"', self.front)

    def test_the_script_map_leads_to_the_saved_script_so_the_menu_on_a_phone_still_opens(self):
        self.assertIn('{"imports":{"@wordpress/interactivity":"./wp-includes/js/dist/script-modules/interactivity/index.min.js"}}', self.front)
        self.assertIn('<link rel="modulepreload" href="./wp-includes/js/dist/script-modules/interactivity/index.min.js" />', self.front)

    def test_an_address_written_with_escaped_slashes_is_found_and_stays_escaped(self):
        self.assertIn('"concatemoji":".\\/wp-includes\\/js\\/wp-emoji-release.min.js"', self.front)
        self.assertIn('"api":"#"', self.front)

    def test_a_folder_a_script_adds_names_to_keeps_its_path(self):
        self.assertIn('"plugin": "./wp-content/plugins/p/"', self.front)

    def test_what_only_wordpress_can_answer_is_never_asked_for_and_links_to_it_go_nowhere(self):
        asked = {path.split("?", 1)[0] for path, _, _ in Site.asked}
        for never in ("/feed/", "/wp-login.php", "/wp-json/", "/wp-comments-post.php"):
            with self.subTest(never=never):
                self.assertNotIn(never, asked)
        self.assertFalse([path for path, _, _ in Site.asked if "?" in path], "nothing with a question mark is asked for")
        self.assertIn('<a href="#">Log in</a> <a href="#">Search</a> <a href="#">Feed</a>', self.front)
        self.assertIn('<form action="#" method="post">', self.kept["join-us/index.html"].decode())
        self.assertEqual(self.saver.doors, {"/wp-login.php", "/", "/feed/"})

    def test_being_sent_to_another_site_is_not_followed_and_is_reported(self):
        self.assertIn('<a href="#">Members</a>', self.front)
        self.assertIn(("/members-only/", "sends the visitor somewhere that is not kept"), self.saver.failed)
        self.assertIn('<a href="https://elsewhere.example/page">Elsewhere</a>', self.front, "a link to another site is left as it is")

    def test_a_picture_that_is_not_there_is_reported(self):
        self.assertIn(("/wp-content/uploads/gone.png", "answered 404"), self.saver.failed)

    def test_other_sites_a_page_asks_are_named_and_a_link_to_one_is_not(self):
        self.assertEqual(self.saver.others, {"cdn.elsewhere.example", "fonts.elsewhere.example"})

    def test_lines_that_point_back_at_the_site_or_at_wordpress_are_gone_and_search_engines_are_told_no(self):
        for gone in ("application/rss+xml", "api.w.org", "canonical", "shortlink", "speculationrules", "generator", "max-image-preview"):
            with self.subTest(gone=gone):
                self.assertNotIn(gone, self.front)
        self.assertEqual(self.front.count('<meta name="robots" content="noindex">'), 1)
        self.assertEqual(self.people.count('<meta name="robots" content="noindex">'), 1)
        self.assertIn("Forms and search do nothing here.", self.front)

    def test_a_stylesheet_is_rewritten_and_what_it_wrote_from_its_own_folder_is_left(self):
        sheet = self.kept["wp-content/themes/t/style.css"].decode()
        self.assertIn('@import "./more.css";', sheet)
        self.assertIn("url(img/bg.png)", sheet)
        self.assertIn("url('../../uploads/a.png')", sheet)
        self.assertIn("url(../../uploads/hero.png)", sheet)
        self.assertIn("url(data:image/png;base64,AAAA)", sheet)
        self.assertIn("url(https://fonts.elsewhere.example/f.woff2)", sheet)

    def test_it_sends_no_cookie_and_says_what_it_is(self):
        self.assertTrue(Site.asked)
        for _, cookie, agent in Site.asked:
            self.assertIsNone(cookie)
            self.assertEqual(agent, command.AGENT)

    def test_the_archive_is_one_the_host_will_place(self):
        with open(self.out, "rb") as handle:
            plan = site_publish.inspect(handle, 50 * 1024 * 1024, 200 * 1024 * 1024, 5000)
        self.assertEqual(len(plan["files"]), len(self.names))
        self.assertEqual(plan["left_out"], 0)

    def test_the_same_site_saves_to_the_same_bytes(self):
        again = str(Path(self.folder.name) / "again.zip")
        saver = command.Saver(self.origin + "/")
        saver.crawl()
        saver.write(again)
        self.assertEqual(Path(again).read_bytes(), Path(self.out).read_bytes())


class Rules(unittest.TestCase):
    def test_only_a_front_page_over_https_is_taken(self):
        for wrong in ("http://example.edu/", "ftp://example.edu/", "example.edu", "https://example.edu/people/",
                      "https://example.edu/?p=1", "https://someone:secret@example.edu/", ""):
            with self.subTest(wrong=wrong):
                with self.assertRaises(command.Refused):
                    command.Saver(wrong)
        command.Saver("https://example.edu")
        command.Saver("https://example.edu/")

    def test_a_host_whose_name_only_starts_the_same_is_another_site(self):
        saver = command.Saver("https://example.edu/")
        self.assertIsNone(saver.plain.search("https://example.edu.elsewhere.example/a.png"))
        self.assertIsNone(saver.plain.search("https://example.edu:8443/a.png"))
        self.assertIsNotNone(saver.plain.search("https://example.edu/a.png"))
        self.assertEqual(saver.split("https://example.edu/", "https://example.edu.elsewhere.example/a.png")[0], "there")

    def test_what_is_left_for_wordpress(self):
        for path in ("/wp-admin/", "/wp-admin/admin-ajax.php", "/wp-json/wp/v2/pages", "/wp-login.php", "/xmlrpc.php", "/index.php",
                     "/feed/", "/news/feed", "/a-post/embed/", "/a-post/trackback/", "/.well-known/x", "/a/.git/config"):
            with self.subTest(path=path):
                self.assertTrue(command.left_out(path))
        for path in ("/", "/people/", "/feeding-studies/", "/embedded-systems/", "/wp-content/uploads/a.png"):
            with self.subTest(path=path):
                self.assertEqual(command.left_out(path), "")

    def test_a_name_that_could_climb_or_hide_is_not_kept(self):
        for key in ("/a/../b.png", "/.env", "/a/.hidden/b.png", "/a\\b.png", "/"):
            with self.subTest(key=key):
                self.assertIsNone(command.name_of(key, False))
        self.assertEqual(command.name_of("/", True), "index.html")
        self.assertEqual(command.name_of("/people/", True), "people/index.html")
        self.assertEqual(command.name_of("/old/page.html", True), "old/page.html")

    def test_the_way_between_two_files(self):
        self.assertEqual(command.relative("", ""), "./")
        self.assertEqual(command.relative("people/", ""), "./people/")
        self.assertEqual(command.relative("", "people"), "../")
        self.assertEqual(command.relative("people/", "people"), "./")
        self.assertEqual(command.relative("wp-content/a b.png", "news/2026"), "../../wp-content/a%20b.png")

    def test_it_is_never_roots_and_follows_nobody_elsewhere(self):
        self.assertIn('if os.geteuid() == 0:\n        print("Run this as yourself, not as root."', SOURCE)
        self.assertIn("class Stay(urllib.request.HTTPRedirectHandler)", SOURCE)
        self.assertIn("self.opener = urllib.request.build_opener(Stay)", SOURCE)
        self.assertNotIn("Cookie", SOURCE.split('"""', 2)[2])
        self.assertNotIn("ssl", SOURCE.split('"""', 2)[2], "the certificate check is the standard one, never switched off")
        for never in ("subprocess", "os.system", "eval(", "exec("):
            self.assertNotIn(never, SOURCE)

    def test_the_help_says_whose_sites_to_save_and_the_archive_is_written_to_a_file_of_its_own(self):
        self.assertIn("Save only a site the hosting team built for the purpose.", command.__doc__)
        self.assertIn("The copy's\nscripts run as the guide's own site", command.__doc__)
        self.assertIn("tempfile.mkstemp(dir=os.path.dirname(os.path.abspath(out))", SOURCE)
        self.assertNotIn('out + ".part"', SOURCE)

    def test_usage_is_refused_before_anything_is_asked(self):
        import subprocess
        for wrong in ([], ["https://example.edu/"], ["https://example.edu/", "out.txt"], ["--all", "x.zip"]):
            with self.subTest(wrong=wrong):
                ran = subprocess.run([sys.executable, "-B", str(PATH)] + wrong, capture_output=True, text=True)
                self.assertEqual(ran.returncode, 2)


if __name__ == "__main__":
    unittest.main()
