import importlib.machinery
import importlib.util
import unittest
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[2]
_path = str(REPOSITORY / "platform" / "bin" / "nginx-site-include")
_loader = importlib.machinery.SourceFileLoader("nginx_site_include", _path)
_spec = importlib.util.spec_from_loader("nginx_site_include", _loader)
tool = importlib.util.module_from_spec(_spec)
_loader.exec_module(tool)

INCLUDE = "/etc/nginx/research-web-hosting/wordpress.conf"

CONFIG = """http {
    server {
        listen 80;
        server_name _;
        root /usr/share/nginx/html;
    }
    server {
        server_name alpha.example.org www.alpha.example.org;
        root /home/alpha/public_html;
        location ~ "\\.php(/|$)" {
            fastcgi_pass unix:/run/php-fpm/1.sock;  # a brace } in a comment
        }
        if ($host = "x{y}") { return 404; }
    }
    server {
        server_name beta.example.org;
        root /home/beta/public_html;
    }
}
"""


class AddIncludeTests(unittest.TestCase):
    def test_line_lands_after_the_right_root(self):
        updated, changed = tool.add_include(CONFIG, "beta.example.org", INCLUDE)
        self.assertTrue(changed)
        self.assertIn("root /home/beta/public_html;\n        include %s;\n" % INCLUDE, updated)
        self.assertNotIn("root /home/alpha/public_html;\n        include", updated)
        self.assertNotIn("root /usr/share/nginx/html;\n        include", updated)

    def test_braces_in_comments_and_strings_do_not_confuse_it(self):
        updated, changed = tool.add_include(CONFIG, "alpha.example.org", INCLUDE)
        self.assertTrue(changed)
        self.assertEqual(updated.count("include %s;" % INCLUDE), 1)
        self.assertIn("root /home/alpha/public_html;\n        include", updated)

    def test_second_run_changes_nothing(self):
        once, _ = tool.add_include(CONFIG, "beta.example.org", INCLUDE)
        twice, changed = tool.add_include(once, "beta.example.org", INCLUDE)
        self.assertFalse(changed)
        self.assertEqual(once, twice)

    def test_an_alias_name_is_not_a_match(self):
        with self.assertRaises(ValueError):
            tool.add_include(CONFIG, "www.alpha.example.org", INCLUDE)

    def test_unknown_site_is_an_error(self):
        with self.assertRaises(ValueError):
            tool.add_include(CONFIG, "gamma.example.org", INCLUDE)


if __name__ == "__main__":
    unittest.main()
