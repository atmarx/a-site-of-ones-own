"""The web server's rules, run: the page for someone outside the named networks, in a throwaway Nginx with no network.

Most of what is tested about these rules is that the words are in the file.
This starts the real files in a real server and asks.  It needs docker and an
Nginx image already on the machine; without either it is skipped, and it
never fetches one.
"""

import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
IMAGE = "nginx:alpine"
SENTENCE = "Signing in and editing here are only possible from the campus network.  Connect to the VPN and try again."

SERVER = """events {}
http {
    include /etc/nginx/mime.types;
    include /limits.conf;
    server {
        listen 8080;
        server_name lab.example.test;
        root /srv;
        include /etc/nginx/research-web-hosting/wordpress.conf;
    }
}
"""

ASKING = r"""
nginx -t >/dev/null 2>&1 || { nginx -t; exit 9; }
nginx 2>/dev/null; sleep 0.5
ask() {
  name=$1; shift
  curl -s -o /tmp/body -D /tmp/head "$@"
  printf '%s|%s|%s|%s|%s\n' "$name" "$(head -1 /tmp/head | cut -d' ' -f2)" \
    "$(grep -i '^content-type:' /tmp/head | cut -d' ' -f2- | tr -d '\r')" \
    "$(grep -i '^content-security-policy:' /tmp/head | cut -d' ' -f2- | tr -d '\r')" \
    "$(head -c 400 /tmp/body | tr '\n' ' ')"
}
U=http://127.0.0.1:8080
ask page-signin $U/wp-login.php
ask page-dashboard $U/wp-admin/
ask page-head -I $U/wp-login.php
ask page-post -X POST -d log=x $U/wp-login.php
ask page-put -X PUT $U/wp-admin/post.php
ask page-front $U/
ask page-ajax $U/wp-admin/admin-ajax.php
rm /etc/nginx/research-web-hosting/pages/off-network.html
ask gone-signin $U/wp-login.php
ask gone-post -X POST -d log=x $U/wp-login.php
printf 'default 1;\n' > /etc/nginx/research-web-hosting/admin-networks.geo
nginx -s reload 2>/dev/null; sleep 0.5
ask inside-signin $U/wp-login.php
"""


class SomeoneOutsideTheNamedNetworks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not shutil.which("docker") or subprocess.run(["docker", "image", "inspect", IMAGE], capture_output=True).returncode != 0:
            raise unittest.SkipTest("docker, or the image %s, is not on this machine" % IMAGE)
        holder = tempfile.mkdtemp(prefix="test-nginx-live-")
        cls.addClassCleanup(shutil.rmtree, holder, True)
        rules = Path(holder, "rules")
        (rules / "pages").mkdir(parents=True)
        Path(holder, "srv").mkdir()
        Path(holder, "srv", "index.html").write_text("front page\n", encoding="utf-8")
        for empty in ("banned.map", "held.map", "blocked.conf", "counting.conf"):
            (rules / empty).write_text("", encoding="utf-8")
        (rules / "admin-networks.geo").write_text("default 0;\n10.99.0.0/24 1;\n", encoding="utf-8")
        (rules / "campus-networks.geo").write_text("default 0;\n10.99.0.0/24 1;\n", encoding="utf-8")
        shutil.copy(PLATFORM / "nginx" / "wordpress.conf", rules / "wordpress.conf")
        shutil.copy(PLATFORM / "nginx" / "off-network.html", rules / "pages" / "off-network.html")
        shutil.copy(PLATFORM / "nginx" / "limits.conf", Path(holder, "limits.conf"))
        Path(holder, "nginx.conf").write_text(SERVER, encoding="utf-8")
        subprocess.run(["chmod", "-R", "a+rwX", holder], check=True)
        ran = subprocess.run(
            ["docker", "run", "--rm", "--network", "none", "-v", "%s:/etc/nginx/research-web-hosting" % rules,
             "-v", "%s/nginx.conf:/etc/nginx/nginx.conf:ro" % holder, "-v", "%s/limits.conf:/limits.conf:ro" % holder,
             "-v", "%s/srv:/srv:ro" % holder, IMAGE, "sh", "-c", ASKING], capture_output=True, text=True, timeout=120)
        if ran.returncode != 0:
            raise AssertionError("the web server would not take the rules:\n%s%s" % (ran.stdout[-1500:], ran.stderr[-1500:]))
        cls.said = {}
        for line in ran.stdout.splitlines():
            parts = line.split("|", 4)
            if len(parts) == 5 and "-" in parts[0] and parts[1].isdigit():
                cls.said[parts[0]] = {"status": int(parts[1]), "type": parts[2], "policy": parts[3], "body": parts[4]}

    def test_a_request_to_read_gets_the_page_and_is_still_refused(self):
        for name in ("page-signin", "page-dashboard"):
            got = self.said[name]
            self.assertEqual(got["status"], 403, name)
            self.assertTrue(got["type"].startswith("text/html"), got["type"])
            self.assertIn("<title>Connect to the campus network first</title>", got["body"])
        self.assertEqual(self.said["page-head"]["status"], 403)

    def test_the_page_can_be_words_and_style_and_nothing_else(self):
        policy = self.said["page-signin"]["policy"]
        for part in ("default-src 'none'", "style-src 'unsafe-inline'", "img-src data:", "form-action 'none'", "base-uri 'none'", "frame-ancestors 'none'"):
            self.assertIn(part, policy)
        for never in ("script-src", "http:", "https:", "*", "'self'"):
            self.assertNotIn(never, policy, never)

    def test_anything_but_a_request_to_read_gets_the_sentence(self):
        """The web server will not hand a file to a POST; without this the person signing in would get a bare 405."""
        for name in ("page-post", "page-put"):
            got = self.said[name]
            self.assertEqual(got["status"], 403, name)
            self.assertTrue(got["type"].startswith("text/plain"), got["type"])
            self.assertEqual(got["body"].strip(), SENTENCE)

    def test_a_missing_page_is_the_sentence_and_never_a_bare_error(self):
        for name in ("gone-signin", "gone-post"):
            got = self.said[name]
            self.assertEqual(got["status"], 403, name)
            self.assertTrue(got["type"].startswith("text/plain"), got["type"])
            self.assertEqual(got["body"].strip(), SENTENCE)

    def test_the_rest_of_the_site_is_not_touched(self):
        self.assertEqual(self.said["page-front"]["status"], 200)
        self.assertEqual(self.said["page-front"]["policy"], "", "the policy is the page's, not the site's")
        self.assertNotEqual(self.said["page-ajax"]["status"], 403, "the one address under the dashboard a site's public pages use")

    def test_someone_inside_is_not_shown_it(self):
        got = self.said["inside-signin"]
        self.assertNotIn("Connect to the campus network first", got["body"])
        self.assertNotIn(SENTENCE, got["body"])


CAMPUS_SENTENCE = "This site can be reached only from the campus network for now.  Connect to the campus network or VPN, or try again later."

# One WordPress site and one of files made campus only, one site on hold, one
# with a number these rules do not know, and one left alone.  Nothing here
# runs PHP.  On a host the panel's own rule takes /index.php; here one line
# stands in for it, and its words mean "this request was sent to WordPress".
CAMPUS_SERVER = """events {}
http {
    include /etc/nginx/mime.types;
    include /limits.conf;
    server { listen 8080; server_name lab.example.test; root /srv; include /etc/nginx/research-web-hosting/wordpress.conf; PHP }
    server { listen 8080; server_name files.example.test; root /srv; include /etc/nginx/research-web-hosting/static.conf; }
    server { listen 8080; server_name held.example.test; root /srv; include /etc/nginx/research-web-hosting/wordpress.conf; PHP }
    server { listen 8080; server_name later.example.test; root /srv; include /etc/nginx/research-web-hosting/wordpress.conf; PHP }
    server { listen 8080; server_name open.example.test; root /srv; include /etc/nginx/research-web-hosting/wordpress.conf; PHP }
}
"""
CAMPUS_SERVER = CAMPUS_SERVER.replace("PHP", 'location = /index.php { default_type text/plain; return 200 "sent to WordPress\\n"; }')
CAMPUS_HELD = "lab.example.test 3;\nfiles.example.test 3;\nheld.example.test 1;\nlater.example.test 4;\n"

CAMPUS_ASKING = r"""
nginx -t >/dev/null 2>&1 || { nginx -t; exit 9; }
nginx 2>/dev/null; sleep 0.5
ask() {
  name=$1; site=$2; shift 2
  curl -s -o /tmp/body -D /tmp/head -H "Host: $site.example.test" "$@"
  printf '%s|%s|%s|%s|%s|%s\n' "$name" "$(head -1 /tmp/head | cut -d' ' -f2)" \
    "$(grep -i '^content-type:' /tmp/head | cut -d' ' -f2- | tr -d '\r')" \
    "$(grep -i '^retry-after:' /tmp/head | cut -d' ' -f2- | tr -d '\r')" \
    "$(grep -i '^content-security-policy:' /tmp/head | cut -d' ' -f2- | tr -d '\r')" \
    "$(head -c 400 /tmp/body | tr '\n' ' ')"
}
U=http://127.0.0.1:8080
ask out-front lab $U/
ask out-page lab "$U/about/?x=1"
ask out-picture lab $U/wp-content/uploads/picture.txt
ask out-theme lab $U/wp-content/themes/t/style.css
ask out-loose lab $U/loose.txt
ask out-signin lab $U/wp-login.php
ask out-ajax lab $U/wp-admin/admin-ajax.php
ask out-rest lab $U/wp-json/wp/v2/posts
ask out-head lab -I $U/
ask out-post lab -X POST -d log=x $U/wp-login.php
ask out-put lab -X PUT $U/wp-json/wp/v2/posts/1
ask out-check lab $U/.well-known/acme-challenge/token
ask files-front files $U/
ask files-page files $U/about
ask files-video files $U/talk.vtt
ask files-post files -X POST -d a=b $U/
ask files-check files $U/.well-known/acme-challenge/token
ask held-picture held $U/wp-content/uploads/picture.txt
ask later-picture later $U/wp-content/uploads/picture.txt
ask open-front open $U/
ask open-picture open $U/wp-content/uploads/picture.txt
rm /etc/nginx/research-web-hosting/pages/campus-only.html
ask gone-front lab $U/
ask gone-post lab -X POST -d log=x $U/wp-login.php
ask gone-files files $U/
printf 'default 0;\n127.0.0.1 1;\n' > /etc/nginx/research-web-hosting/admin-networks.geo
printf 'default 0;\n127.0.0.1 1;\n' > /etc/nginx/research-web-hosting/campus-networks.geo
nginx -s reload 2>/dev/null; sleep 0.5
ask in-front lab $U/
ask in-picture lab $U/wp-content/uploads/picture.txt
ask in-theme lab $U/wp-content/themes/t/style.css
ask in-files files $U/about
ask in-held held $U/wp-content/uploads/picture.txt
printf 'default 1;\n' > /etc/nginx/research-web-hosting/admin-networks.geo
nginx -s reload 2>/dev/null; sleep 0.5
ask edited-front lab $U/
printf 'default 0;\n' > /etc/nginx/research-web-hosting/campus-networks.geo
nginx -s reload 2>/dev/null; sleep 0.5
ask unnamed-front lab $U/
ask unnamed-files files $U/
ask unnamed-signin lab $U/wp-login.php
ask unnamed-check lab $U/.well-known/acme-challenge/token
ask unnamed-open open $U/
ask unnamed-held held $U/wp-content/uploads/picture.txt
: > /etc/nginx/research-web-hosting/campus-networks.geo
nginx -s reload 2>/dev/null; sleep 0.5
ask blank-front lab $U/
ask blank-files files $U/
"""


class ACampusOnlySite(unittest.TestCase):
    """site-hold --campus-only, asked from outside the named networks, from inside them, and on a host that names none."""

    @classmethod
    def setUpClass(cls):
        if not shutil.which("docker") or subprocess.run(["docker", "image", "inspect", IMAGE], capture_output=True).returncode != 0:
            raise unittest.SkipTest("docker, or the image %s, is not on this machine" % IMAGE)
        holder = tempfile.mkdtemp(prefix="test-nginx-live-")
        cls.addClassCleanup(shutil.rmtree, holder, True)
        rules = Path(holder, "rules")
        (rules / "pages").mkdir(parents=True)
        srv = Path(holder, "srv")
        for name, words in (("index.html", "front page"), ("about.html", "about page"),
                            ("loose.txt", "a loose file"), ("talk.vtt", "WEBVTT"), ("wp-content/uploads/picture.txt", "a picture"),
                            ("wp-content/themes/t/style.css", "a stylesheet"), (".well-known/acme-challenge/token", "the token")):
            (srv / name).parent.mkdir(parents=True, exist_ok=True)
            (srv / name).write_text(words + "\n", encoding="utf-8")
        for empty in ("banned.map", "blocked.conf", "counting.conf"):
            (rules / empty).write_text("", encoding="utf-8")
        (rules / "held.map").write_text(CAMPUS_HELD, encoding="utf-8")
        (rules / "admin-networks.geo").write_text("default 0;\n10.99.0.0/24 1;\n", encoding="utf-8")
        (rules / "campus-networks.geo").write_text("default 0;\n10.99.0.0/24 1;\n", encoding="utf-8")
        for name in ("wordpress.conf", "static.conf"):
            shutil.copy(PLATFORM / "nginx" / name, rules / name)
        for name in ("off-network.html", "campus-only.html"):
            shutil.copy(PLATFORM / "nginx" / name, rules / "pages" / name)
        shutil.copy(PLATFORM / "nginx" / "limits.conf", Path(holder, "limits.conf"))
        Path(holder, "nginx.conf").write_text(CAMPUS_SERVER, encoding="utf-8")
        subprocess.run(["chmod", "-R", "a+rwX", holder], check=True)
        ran = subprocess.run(
            ["docker", "run", "--rm", "--network", "none", "-v", "%s:/etc/nginx/research-web-hosting" % rules,
             "-v", "%s/nginx.conf:/etc/nginx/nginx.conf:ro" % holder, "-v", "%s/limits.conf:/limits.conf:ro" % holder,
             "-v", "%s/srv:/srv:ro" % holder, IMAGE, "sh", "-c", CAMPUS_ASKING], capture_output=True, text=True, timeout=120)
        if ran.returncode != 0:
            raise AssertionError("the web server would not take the rules:\n%s%s" % (ran.stdout[-1500:], ran.stderr[-1500:]))
        cls.said = {}
        for line in ran.stdout.splitlines():
            parts = line.split("|", 5)
            if len(parts) == 6 and "-" in parts[0] and parts[1].isdigit():
                cls.said[parts[0]] = {"status": int(parts[1]), "type": parts[2], "retry": parts[3], "policy": parts[4], "body": parts[5]}

    def test_every_address_of_the_site_gets_the_page_and_try_again_later(self):
        for name in ("out-front", "out-page", "out-picture", "out-theme", "out-loose", "out-signin", "out-ajax", "out-rest"):
            got = self.said[name]
            self.assertEqual(got["status"], 503, name)
            self.assertEqual(got["retry"], "3600", name)
            self.assertTrue(got["type"].startswith("text/html"), "%s: %s" % (name, got["type"]))
            self.assertIn("<title>On the campus network only, for now</title>", got["body"], name)
        head = self.said["out-head"]
        self.assertEqual((head["status"], head["retry"]), (503, "3600"))

    def test_nothing_of_the_sites_own_is_handed_out(self):
        for name in ("out-front", "out-page", "out-picture", "out-theme", "out-loose", "out-signin", "out-ajax", "out-rest",
                     "out-post", "out-put", "files-front", "files-page", "files-video", "files-post", "gone-front", "gone-post", "gone-files"):
            for words in ("front page", "about page", "a picture", "a stylesheet", "a loose file", "WEBVTT", "sent to WordPress"):
                self.assertNotIn(words, self.said[name]["body"], name)

    def test_the_page_can_be_words_and_style_and_nothing_else(self):
        policy = self.said["out-front"]["policy"]
        for part in ("default-src 'none'", "style-src 'unsafe-inline'", "form-action 'none'", "base-uri 'none'", "frame-ancestors 'none'"):
            self.assertIn(part, policy)
        for never in ("script-src", "http:", "https:", "*", "'self'"):
            self.assertNotIn(never, policy, never)

    def test_anything_but_a_request_to_read_gets_the_sentence(self):
        for name in ("out-post", "out-put", "files-post"):
            got = self.said[name]
            self.assertEqual((got["status"], got["retry"]), (503, "3600"), name)
            self.assertTrue(got["type"].startswith("text/plain"), got["type"])
            self.assertEqual(got["body"].strip(), CAMPUS_SENTENCE)

    def test_a_missing_page_is_the_sentence_and_never_a_bare_error(self):
        for name in ("gone-front", "gone-post", "gone-files"):
            got = self.said[name]
            self.assertEqual((got["status"], got["retry"]), (503, "3600"), name)
            self.assertTrue(got["type"].startswith("text/plain"), got["type"])
            self.assertEqual(got["body"].strip(), CAMPUS_SENTENCE)

    def test_a_site_of_files_is_kept_to_campus_the_same_way(self):
        for name in ("files-front", "files-page", "files-video"):
            got = self.said[name]
            self.assertEqual((got["status"], got["retry"]), (503, "3600"), name)
            self.assertIn("<title>On the campus network only, for now</title>", got["body"], name)

    def test_the_certificate_authority_is_still_answered(self):
        for name in ("out-check", "files-check"):
            self.assertEqual(self.said[name]["status"], 200, name)
            self.assertEqual(self.said[name]["body"].strip(), "the token", name)

    def test_someone_on_the_named_networks_gets_the_site_as_if_nothing_were_held(self):
        for name, words in (("in-front", "front page"), ("in-picture", "a picture"), ("in-theme", "a stylesheet"), ("in-files", "about page")):
            got = self.said[name]
            self.assertEqual(got["status"], 200, name)
            self.assertEqual(got["body"].strip(), words, "%s: straight from disk, and not by way of WordPress" % name)
            self.assertEqual((got["retry"], got["policy"]), ("", ""), name)

    def test_a_site_on_hold_is_still_sent_to_wordpress_whoever_asks(self):
        for name in ("held-picture", "in-held"):
            self.assertEqual(self.said[name]["body"].strip(), "sent to WordPress", name)

    def test_a_number_the_rules_do_not_know_is_read_as_on_hold(self):
        self.assertEqual(self.said["later-picture"]["body"].strip(), "sent to WordPress")

    def test_other_sites_are_not_touched(self):
        self.assertEqual((self.said["open-front"]["status"], self.said["open-front"]["body"].strip()), (200, "front page"))
        self.assertEqual(self.said["open-picture"]["body"].strip(), "a picture")

    def test_on_a_host_that_stops_naming_its_networks_it_turns_everyone_away(self):
        """The list as host-prepare writes it with no networks: the sign-in page's lets everybody in, the campus one nobody."""
        for name in ("unnamed-front", "unnamed-files", "unnamed-signin"):
            got = self.said[name]
            self.assertEqual((got["status"], got["retry"]), (503, "3600"), name)
            self.assertNotIn("front page", got["body"], name)

    def test_a_campus_list_with_nothing_in_it_at_all_turns_everyone_away_too(self):
        for name in ("blank-front", "blank-files"):
            got = self.said[name]
            self.assertEqual((got["status"], got["retry"]), (503, "3600"), name)
            self.assertNotIn("front page", got["body"], name)

    def test_it_goes_by_its_own_list_and_not_the_sign_in_pages(self):
        """The sign-in page's list opened to everybody by hand, the campus list still naming this visitor's network."""
        self.assertEqual((self.said["edited-front"]["status"], self.said["edited-front"]["body"].strip()), (200, "front page"))

    def test_with_no_networks_the_certificate_check_and_every_other_site_are_as_before(self):
        self.assertEqual((self.said["unnamed-check"]["status"], self.said["unnamed-check"]["body"].strip()), (200, "the token"))
        self.assertEqual((self.said["unnamed-open"]["status"], self.said["unnamed-open"]["body"].strip()), (200, "front page"))
        self.assertEqual(self.said["unnamed-held"]["body"].strip(), "sent to WordPress")


class TheCampusOnlyPage(unittest.TestCase):
    PAGE = (PLATFORM / "nginx" / "campus-only.html").read_text(encoding="utf-8")

    def test_it_stands_alone(self):
        for never in ("<script", "<link", "<img", "<form", "<input", "<iframe", "http://", "https://", "mailto:", "@import", "url(", "@"):
            self.assertNotIn(never, self.PAGE.replace("@media", ""), never)
        self.assertLess(len(self.PAGE.encode("utf-8")), 8192)

    def test_it_says_where_the_site_can_be_reached_from_and_what_to_do(self):
        for words in ("This site exists.", "For now it can be reached only from the campus network.",
                      "If you are at this institution, connect to the campus network or VPN and try again.",
                      "Otherwise, try again later."):
            self.assertIn(words, self.PAGE)
        self.assertIn('<a class="again" href="">Try again</a>', self.PAGE)

    def test_it_does_not_say_why_and_names_nobody(self):
        words = re.sub(r"<style>.*?</style>", "", self.PAGE, flags=re.S).lower()
        for never in ("because", "reason", "hold", "closed", "hosting team", "university", "college", "example"):
            self.assertNotIn(never, words, never)

    def test_it_follows_the_readers_own_light_or_dark_and_is_kept_from_search_engines(self):
        self.assertIn("prefers-color-scheme: dark", self.PAGE)
        self.assertIn('<html lang="en">', self.PAGE)
        self.assertIn('<meta name="robots" content="noindex">', self.PAGE)

    def test_the_sentence_is_the_same_everywhere_it_is_said(self):
        for name in ("wordpress.conf", "static.conf"):
            rules = (PLATFORM / "nginx" / name).read_text(encoding="utf-8")
            self.assertEqual(rules.count('return 503 "%s\\n";' % CAMPUS_SENTENCE), 2, name)

    def test_host_prepare_puts_it_beside_the_other_page(self):
        prepare = (PLATFORM / "bin" / "host-prepare").read_text(encoding="utf-8")
        line = 'install -o root -g root -m 0644 "${PLATFORM_DIR}/nginx/campus-only.html" "${NGINX_RULES_DIR}/pages/campus-only.html"'
        self.assertIn(line, prepare)
        self.assertLess(prepare.index('install -d -o root -g root -m 0755 "${NGINX_RULES_DIR}/pages"'), prepare.index(line))
        self.assertLess(prepare.index(line), prepare.index("if ! nginx -t 2>/dev/null; then"))


class ThePageItself(unittest.TestCase):
    PAGE = (PLATFORM / "nginx" / "off-network.html").read_text(encoding="utf-8")

    def test_it_stands_alone(self):
        """Nothing in it would be let through anyway; this is so the platform's own page is not one that looks broken."""
        for never in ("<script", "<link", "<img", "<form", "<iframe", "http://", "https://", "@import", "url("):
            self.assertNotIn(never, self.PAGE, never)
        self.assertLess(len(self.PAGE.encode("utf-8")), 8192)

    def test_it_says_the_sentence_and_offers_the_same_address_again(self):
        self.assertIn(SENTENCE, self.PAGE)
        self.assertIn('<a class="again" href="">Try again</a>', self.PAGE)
        self.assertNotIn('href="/"', self.PAGE, "on the desk the front page comes straight back here")

    def test_the_why_is_folded_and_the_page_follows_the_readers_own_light_or_dark(self):
        self.assertIn("<details>", self.PAGE)
        self.assertIn("prefers-color-scheme: dark", self.PAGE)
        self.assertIn('<html lang="en">', self.PAGE)

    def test_the_sentence_is_the_same_everywhere_it_is_said(self):
        rules = (PLATFORM / "nginx" / "wordpress.conf").read_text(encoding="utf-8")
        self.assertEqual(rules.count('return 403 "%s\\n";' % SENTENCE), 2)


class AHostsOwnPage(unittest.TestCase):
    PREPARE = (PLATFORM / "bin" / "host-prepare").read_text(encoding="utf-8")

    def test_the_host_keeps_a_copy_only_root_writes_and_that_is_what_is_served(self):
        self.assertIn("readonly REFUSAL_PAGE='/etc/research-web-hosting-refusal-page.html'", self.PREPARE)
        self.assertIn('install -o root -g root -m 0644 "${refusal_page_given}" "${REFUSAL_PAGE}"', self.PREPARE)
        self.assertIn('install -o root -g root -m 0644 "${REFUSAL_PAGE}" "${NGINX_RULES_DIR}/pages/off-network.html"', self.PREPARE)

    def test_without_one_the_platforms_page_is_served_and_none_goes_back_to_it(self):
        self.assertIn('install -o root -g root -m 0644 "${PLATFORM_DIR}/nginx/off-network.html" "${NGINX_RULES_DIR}/pages/off-network.html"', self.PREPARE)
        self.assertIn('if [[ "${refusal_page_given}" == none ]]; then\n  rm -f "${REFUSAL_PAGE}"', self.PREPARE)

    def test_a_link_a_large_file_and_something_that_is_no_page_are_refused(self):
        self.assertIn('|| -L "${refusal_page_given}" ]]', self.PREPARE)
        self.assertIn('> 65536 ))', self.PREPARE)
        self.assertIn("grep -qi '<html' \"${refusal_page_given}\"", self.PREPARE)

    def test_what_will_not_work_is_said_when_the_page_is_brought(self):
        self.assertIn("None of those will work", self.PREPARE)


if __name__ == "__main__":
    unittest.main()
