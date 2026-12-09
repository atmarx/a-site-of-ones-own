"""The web server's rules, run: the page for someone outside the named networks, in a throwaway Nginx with no network.

Most of what is tested about these rules is that the words are in the file.
This starts the real files in a real server and asks.  It needs docker and an
Nginx image already on the machine; without either it is skipped, and it
never fetches one.
"""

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
