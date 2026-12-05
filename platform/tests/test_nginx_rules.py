"""The platform's Nginx rules, read as text (platform/nginx/)."""

import re
import unittest
from pathlib import Path

NGINX = Path(__file__).resolve().parents[1] / "nginx"
LIMITS = (NGINX / "limits.conf").read_text(encoding="utf-8")
SITE = (NGINX / "wordpress.conf").read_text(encoding="utf-8")


def admin_paths():
    """The regular expressions of the dashboard map, in the order Nginx tries them."""
    block = re.search(r"map \$uri \$research_web_hosting_admin_path \{(.*?)\n\}", LIMITS, re.S).group(1)
    rules = []
    for line in block.splitlines():
        match = re.match(r"\s*~(\S+)\s+([01]);", line)
        if match:
            rules.append((re.compile(match.group(1).replace("\\\\", "\\")), match.group(2) == "1"))
    return rules


def limited(path):
    """Whether a path counts as the sign-in page or dashboard, as Nginx would decide."""
    for pattern, answer in admin_paths():
        if pattern.search(path):
            return answer
    return False


class WhereTheDashboardIs(unittest.TestCase):
    def test_the_sign_in_page_and_dashboard_are_limited(self):
        for path in ("/wp-login.php", "/wp-admin", "/wp-admin/", "/wp-admin/index.php",
                     "/wp-admin/post.php", "/wp-admin/admin-post.php", "/wp-login.php/extra"):
            self.assertTrue(limited(path), path)

    def test_the_one_file_signed_out_visitors_need_is_not(self):
        self.assertFalse(limited("/wp-admin/admin-ajax.php"))

    def test_that_exemption_is_exact(self):
        for path in ("/wp-admin/admin-ajax.php/x", "/wp-admin/admin-ajax.phpx", "/wp-admin/x/admin-ajax.php"):
            self.assertTrue(limited(path), path)

    def test_what_readers_use_is_left_alone(self):
        for path in ("/", "/research/", "/wp-json/wp/v2/pages", "/wp-content/uploads/a.jpg",
                     "/wp-includes/js/x.js", "/wp-cron.php", "/wp-administrator/", "/my-wp-login.php"):
            self.assertFalse(limited(path), path)

    def test_only_a_limited_path_from_an_unlisted_network_is_refused(self):
        self.assertRegex(LIMITS, r'"1:0"\s+1;')
        self.assertNotRegex(LIMITS, r'"0:0"\s+1;')

    def test_the_list_of_networks_is_the_hosts_own_file(self):
        self.assertIn("include /etc/nginx/research-web-hosting/admin-networks.geo;", LIMITS)

    def test_the_person_refused_is_told_why(self):
        self.assertIn("if ($research_web_hosting_admin_refused)", SITE)
        self.assertIn("Connect to the VPN and try again.", SITE)
        self.assertIn("default_type text/plain;", SITE)


if __name__ == "__main__":
    unittest.main()
