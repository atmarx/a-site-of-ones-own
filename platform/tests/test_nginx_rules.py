"""The platform's Nginx rules, read as text (platform/nginx/)."""

import re
import unittest
from pathlib import Path

NGINX = Path(__file__).resolve().parents[1] / "nginx"
BIN = Path(__file__).resolve().parents[1] / "bin"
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

    def test_what_they_are_told_is_true_on_the_desk_too(self):
        """Someone refused at the desk's sign-in was told "editing this site"; nobody edits a site there."""
        self.assertIn("Signing in and editing here are only possible from the campus network.", SITE)
        self.assertNotIn("Editing this site", SITE)


class SitesOnHold(unittest.TestCase):
    def test_the_site_is_looked_up_by_its_own_name_not_the_one_asked_for(self):
        self.assertIn("map $server_name $research_web_hosting_held_state {", LIMITS)
        self.assertIn("include /etc/nginx/research-web-hosting/held.map;", LIMITS)

    def test_on_hold_is_every_number_but_none_and_campus_only(self):
        block = re.search(r"map \$research_web_hosting_held_state \$research_web_hosting_held \{(.*?)\n\}", LIMITS, re.S).group(1)
        self.assertEqual([line.split() for line in block.strip().splitlines()],
                         [["default", "1;"], ["0", "0;"], ["2", "2;"], ["3", "0;"]])

    def test_a_closed_site_answers_nothing_but_the_certificate_check(self):
        self.assertIn('"2:0"   1;', LIMITS)
        pattern = re.search(r"map \$uri \$research_web_hosting_certificate_check \{.*?~(\S+)\s+1;", LIMITS, re.S).group(1)
        check = re.compile(pattern)
        self.assertTrue(check.search("/.well-known/acme-challenge/abc123"))
        for path in ("/", "/wp-login.php", "/.well-known/other", "/x/.well-known/acme-challenge/abc"):
            self.assertFalse(check.search(path), path)
        self.assertIn("if ($research_web_hosting_closed) {\n    return 598;", SITE)
        self.assertIn('return 503 "This site is temporarily unavailable.\\n";', SITE)

    def test_closed_is_decided_before_anything_else_is_handed_out(self):
        self.assertLess(SITE.index("if ($research_web_hosting_closed)"), SITE.index("if ($research_web_hosting_admin_refused)"))
        self.assertLess(SITE.index("if ($research_web_hosting_closed)"), SITE.index("location / {"))

    def test_on_hold_every_page_and_loose_file_goes_to_wordpress(self):
        block = re.search(r"\nlocation / \{(.*?)\n\}", SITE, re.S).group(1)
        self.assertIn("if ($research_web_hosting_held) {\n        rewrite ^ /index.php last;", block)
        self.assertLess(block.index("rewrite"), block.index("try_files"))

    def test_on_hold_uploads_themes_and_plugins_all_go_to_wordpress(self):
        for prefix in ("^~ /wp-content/uploads/", "/wp-content/themes/", "/wp-content/plugins/"):
            block = SITE[SITE.index("location %s {" % prefix):]
            block = block[:block.index("\n}")]
            self.assertIn("if ($research_web_hosting_held) {\n        rewrite ^ /index.php last;", block, prefix)

    def test_on_hold_no_folder_of_the_sites_own_is_served_straight_from_disk(self):
        # Everything Nginx would serve itself on a held site is either WordPress's
        # own, the same on every site, or reached only by a hand-off.
        for found in re.finditer(r"\nlocation ([^{]+) \{(.*?)\n\}", SITE, re.S):
            name, block = found.group(1).strip(), found.group(2)
            if name.startswith("@") and "root /etc/nginx/research-web-hosting/pages;" in block:
                continue  # the host's own page, from the host's own folder, reached only by a hand-off
            if "try_files" in block and "research_web_hosting_held" not in block:
                self.assertIn(name, ("/wp-admin/", "/wp-includes/"), name)

    def test_the_sign_in_page_keeps_wordpresss_own_stylesheets_on_hold(self):
        for prefix in ("/wp-admin/", "/wp-includes/"):
            block = re.search(r"\nlocation %s \{(.*?)\n\}" % re.escape(prefix), SITE, re.S).group(1)
            self.assertNotIn("research_web_hosting_held", block)
            self.assertIn("try_files $uri $uri/ /index.php?$args;", block)

    def test_the_hand_off_address_cannot_be_asked_for_and_never_gives_a_script(self):
        block = re.search(r"\nlocation \^~ /research-web-hosting-held/ \{(.*?)\n\}", SITE, re.S).group(1)
        self.assertLess(block.index("internal;"), block.index("rewrite"))
        self.assertLess(block.index("return 404;"), block.index("rewrite"), "the refusal has to come before the hand-over")
        pattern = re.compile(re.search(r'if \(\$uri ~\* "(.+)"\) \{', block).group(1), re.I)
        for path in ("/research-web-hosting-held/wp-config.php", "/research-web-hosting-held/x/.env",
                     "/research-web-hosting-held/dump.SQL", "/research-web-hosting-held/wp-content/uploads/a.phtml",
                     "/research-web-hosting-held/.git/config"):
            self.assertTrue(pattern.search(path), path)
        for path in ("/research-web-hosting-held/wp-content/uploads/2026/12/photo.jpg",
                     "/research-web-hosting-held/wp-content/themes/t/style.css"):
            self.assertFalse(pattern.search(path), path)

    def test_none_of_these_prefixes_can_take_php_away_from_the_php_rule(self):
        # A "^~" or regex location here would serve PHP source as a file.
        for prefix in ("/wp-admin/", "/wp-includes/", "/wp-content/themes/", "/wp-content/plugins/"):
            self.assertIn("\nlocation %s {" % prefix, SITE)
            self.assertNotIn("location ^~ %s {" % prefix, SITE)


class SitesMadeCampusOnly(unittest.TestCase):
    """The words in the files.  test_nginx_live asks a running server, where one can be started."""

    STATIC = (NGINX / "static.conf").read_text(encoding="utf-8")
    BLOCK = SITE[SITE.index("if ($research_web_hosting_campus_only) {"):SITE.index("# The sign-in page and the dashboard, asked for from outside")]

    def test_it_is_the_sites_number_the_visitors_network_and_the_certificate_check(self):
        self.assertIn('map "$research_web_hosting_held_state:$research_web_hosting_campus_network:$research_web_hosting_certificate_check" '
                      "$research_web_hosting_campus_only {\n    default     0;\n    \"3:1:0\"     0;\n    ~^3:.*:0$   1;\n}", LIMITS)

    def test_who_is_on_campus_is_its_own_list_where_no_networks_is_nobody(self):
        self.assertIn("geo $research_web_hosting_campus_network {\n    include /etc/nginx/research-web-hosting/campus-networks.geo;\n}", LIMITS)
        self.assertNotIn("$research_web_hosting_admin_network:$research_web_hosting_certificate_check", LIMITS,
                         "the sign-in page's list lets everybody in when it is empty; campus only must not go by it")
        prepare = (NGINX.parent / "bin" / "host-prepare").read_text(encoding="utf-8")
        written = prepare[prepare.index("# Who is on campus, for a campus-only site"):prepare.index('mv -- "${CAMPUS_NETWORKS_FILE}.candidate"')]
        self.assertIn("  echo 'default 0;'\n  if [[ -n \"${admin_networks}\" ]]; then", written, "nobody first, whatever is named")
        self.assertNotIn("default 1", written)
        self.assertLess(prepare.index('mv -- "${CAMPUS_NETWORKS_FILE}.candidate"'), prepare.index("/etc/nginx/conf.d/research-web-hosting-limits.conf"),
                        "the file is there before the rules that include it")

    def test_host_prepare_will_not_take_the_last_network_away_while_a_site_is_campus_only(self):
        prepare = (NGINX.parent / "bin" / "host-prepare").read_text(encoding="utf-8")
        refusal = prepare[prepare.index('if [[ -z "${admin_networks}" && -x "${PLATFORM_DIR}/bin/site-hold" ]]; then'):]
        refusal = refusal[:refusal.index("\nfi\n")]
        self.assertIn('"${PLATFORM_DIR}/bin/site-hold" --campus-sites', refusal)
        self.assertIn("Nothing has been changed.", refusal)
        self.assertIn("exit 2", refusal)
        self.assertLess(prepare.index("--campus-sites"), prepare.index("install -d -m 0755 \"${NGINX_RULES_DIR}\""),
                        "refused before anything on the host is written")

    def test_it_is_decided_where_closed_is_and_before_anything_is_handed_out(self):
        for rules in (SITE, self.STATIC):
            self.assertIn("if ($research_web_hosting_campus_only) {\n    return 597;\n}\nerror_page 597 =503 @research_web_hosting_campus_only;", rules)
            self.assertLess(rules.index("if ($research_web_hosting_banned)"), rules.index("if ($research_web_hosting_campus_only)"))
            self.assertLess(rules.index("if ($research_web_hosting_closed)"), rules.index("if ($research_web_hosting_campus_only)"))
            self.assertLess(rules.index("if ($research_web_hosting_campus_only)"), rules.index("location / {"))
            self.assertLess(rules.index("if ($research_web_hosting_campus_only)"), rules.index("counting.conf;"))
        self.assertLess(SITE.index("if ($research_web_hosting_campus_only)"), SITE.index("if ($research_web_hosting_admin_refused)"),
                        "someone off campus asking for the sign-in page is told about the site, not about signing in")

    def test_the_answer_is_try_again_later_with_one_page_from_the_hosts_own_folder(self):
        self.assertIn("add_header Retry-After 3600 always;", self.BLOCK)
        self.assertEqual(self.BLOCK.count("add_header Retry-After 3600 always;"), 2, "the page, and the sentence when there is no page")
        self.assertIn("root /etc/nginx/research-web-hosting/pages;", self.BLOCK)
        self.assertIn("try_files /campus-only.html @research_web_hosting_campus_only_said;", self.BLOCK)
        self.assertIn("if ($request_method !~ ^(GET|HEAD)$) {\n        return 503 ", self.BLOCK)
        self.assertIn('add_header X-Robots-Tag "noindex" always;', self.BLOCK)

    def test_nothing_in_the_answer_goes_to_php_or_to_the_sites_own_files(self):
        for never in ("index.php", "fastcgi", "proxy_pass", "$uri", "$document_root", "alias"):
            self.assertNotIn(never, self.BLOCK, never)

    def test_the_two_kinds_of_site_get_the_same_rule_word_for_word(self):
        rule = self.BLOCK[:self.BLOCK.rindex("}") + 1]
        self.assertTrue(rule.startswith("if ($research_web_hosting_campus_only) {"))
        self.assertIn(rule, self.STATIC)

    def test_the_page_view_rules_need_no_word_about_it(self):
        """They refuse a site on hold.  A campus-only site is not on hold, and whoever is turned away never reaches them."""
        prepare = (BIN / "host-prepare").read_text(encoding="utf-8")
        self.assertEqual(prepare.count("if (\\$research_web_hosting_held) { return 404; }"), 2)


class SitesOfPlainFiles(unittest.TestCase):
    STATIC = (NGINX / "static.conf").read_text(encoding="utf-8")

    def test_a_script_left_in_the_folder_is_neither_run_nor_shown(self):
        pattern = re.search(r"location ~\* (\S+) \{\s+return 404;", self.STATIC).group(1)
        script = re.compile(pattern, re.I)
        for path in ("/index.php", "/old/Contact.PHP", "/x.phtml", "/tool.phar"):
            self.assertTrue(script.search(path), path)
        for path in ("/index.html", "/data/results.zip", "/code/analysis.py", "/php-tutorial/"):
            self.assertFalse(script.search(path), path)

    def test_it_never_hands_anything_to_php(self):
        for word in ("fastcgi", "index.php", "proxy_pass"):
            self.assertNotIn(word, self.STATIC)

    def test_it_can_be_closed_and_shut_out_like_any_other_site(self):
        self.assertIn("if ($research_web_hosting_closed) {\n    return 598;", self.STATIC)
        self.assertIn("if ($research_web_hosting_banned)", self.STATIC)

    def test_both_ways_generators_write_addresses_work_and_nothing_is_listed(self):
        self.assertIn("try_files $uri $uri/ $uri.html =404;", self.STATIC)
        self.assertNotIn("autoindex", self.STATIC)

    def test_dotfiles_are_refused_except_the_certificate_folder(self):
        self.assertIn("location ~ /\\.(?!well-known/) {", self.STATIC)

    def test_a_static_site_is_made_with_no_database_and_php_off_and_gets_these_rules(self):
        new_site = (BIN / "new-site").read_text(encoding="utf-8")
        branch = new_site[new_site.index('if [[ "${kind}" == static ]]; then\n  step='):new_site.index("step='trimming the web server defaults'")]
        self.assertIn("--mode none", branch)
        self.assertIn("--include /etc/nginx/research-web-hosting/static.conf", branch)
        self.assertIn("exit 0", branch)
        self.assertNotIn("wp ", branch)
        self.assertIn('[[ "${kind}" == static ]] && database=()', new_site)

    def test_the_nightly_check_reattaches_them_and_host_prepare_installs_them(self):
        enforce = (BIN / "site-enforce").read_text(encoding="utf-8")
        self.assertIn("include /etc/nginx/research-web-hosting/static.conf;", enforce)
        self.assertIn('nginx/static.conf" "${NGINX_RULES_DIR}/static.conf"', (BIN / "host-prepare").read_text(encoding="utf-8"))


class VirtualminCanReadThem(unittest.TestCase):
    """Virtualmin parses every file a site's server block includes, one line at a time.

    Its parser (Webmin's nginx-lib.pl) knows three shapes of line: one that
    opens a block and ends with "{", one that starts with "}", and a
    directive ending in ";".  Anything else it reports as invalid on every
    command that lists sites, and a line it cannot parse is a line it could
    lose if it ever rewrote the file.  "types { }" on one line was such a line.
    """

    OPENS = re.compile(r"^\s*\S+.*\{\s*$")
    CLOSES = re.compile(r"^\s*\}")
    DIRECTIVE = re.compile(r"""^\s*(\S+)((\s+("([^"]*)"|'([^']*)'|[^ ;]+))*)\s*;""")

    def test_every_line_is_a_shape_its_parser_knows(self):
        for path in sorted(NGINX.glob("*.conf")):
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if not line.strip() or line.lstrip().startswith("#"):
                    continue
                known = self.OPENS.match(line) or self.CLOSES.match(line) or self.DIRECTIVE.match(line)
                self.assertTrue(known, "%s line %d: %s" % (path.name, number, line))

    def test_so_is_every_line_host_prepare_writes_for_page_views(self):
        # Every site includes this file too.  The empty block came back here
        # once, in a file this test did not read, and the panel said so nine
        # times per command until another agent's backups showed it.
        prepare = (BIN / "host-prepare").read_text(encoding="utf-8")
        block = prepare[prepare.index("cat <<COUNTING\n") + len("cat <<COUNTING\n"):prepare.index("\nCOUNTING\n")]
        for number, line in enumerate(block.replace("\\$", "$").splitlines(), 1):
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            known = self.OPENS.match(line) or self.CLOSES.match(line) or self.DIRECTIVE.match(line)
            self.assertTrue(known, "counting.conf line %d: %s" % (number, line))


class ContactFormSends(unittest.TestCase):
    """A site keeps what its form is sent, so sends are counted per visitor."""

    def key(self, method, request_uri):
        """What Nginx's map would give: the visitor's address, or nothing."""
        block = LIMITS[LIMITS.index("$research_web_hosting_form_key {"):]
        block = block[:block.index("}")]
        for pattern in re.findall(r'"~\*(\^POST:[^"]+)"\s+\$binary_remote_addr;', block):
            if re.search(pattern, "%s:%s" % (method, request_uri), re.IGNORECASE):
                return "counted"
        return ""

    def test_the_form_s_own_address_is_counted(self):
        self.assertEqual(self.key("POST", "/wp-json/contact-form-7/v1/contact-forms/4/feedback"), "counted")

    def test_so_are_the_other_two_spellings_wordpress_answers_to(self):
        self.assertEqual(self.key("POST", "/index.php/wp-json/contact-form-7/v1/contact-forms/4/feedback"), "counted")
        self.assertEqual(self.key("POST", "/?rest_route=/contact-form-7/v1/contact-forms/4/feedback"), "counted")
        self.assertEqual(self.key("POST", "/?a=1&rest_route=%2Fcontact-form-7%2Fv1%2Fcontact-forms%2F4%2Ffeedback"), "counted")

    def test_nothing_else_is(self):
        self.assertEqual(self.key("GET", "/wp-json/contact-form-7/v1/contact-forms/4/feedback"), "")
        self.assertEqual(self.key("POST", "/wp-json/wp/v2/pages/12"), "")
        self.assertEqual(self.key("POST", "/wp-login.php"), "")
        self.assertEqual(self.key("POST", "/contact/"), "")

    def test_every_site_applies_it(self):
        self.assertIn("limit_req_zone $research_web_hosting_form_key zone=rwh_form:10m rate=6r/m;", LIMITS)
        self.assertIn("limit_req zone=rwh_form burst=5 nodelay;", SITE)


class PageViewsThroughTheSite(unittest.TestCase):
    """A visitor's browser talks to the site it is reading and to nobody else.  Proven in a browser against a stand-in service."""

    PREPARE = (BIN / "host-prepare").read_text(encoding="utf-8")
    RULES = (BIN.parent / "mu-plugin" / "research-web-hosting.php").read_text(encoding="utf-8")
    BLOCK = PREPARE[PREPARE.index("cat <<COUNTING"):PREPARE.index("\nCOUNTING\n")]

    def test_a_site_answers_two_addresses_and_no_others(self):
        self.assertEqual(re.findall(r"^location (.*) \{$", self.BLOCK, re.MULTILINE), ["= /_count/script.js", "= /_count/api/send"])

    def test_only_a_post_reaches_the_collect_address(self):
        send = self.BLOCK[self.BLOCK.index("= /_count/api/send"):]
        self.assertIn("limit_except POST { deny all; }", send)
        self.assertIn("client_max_body_size 16k;", send)

    def test_no_session_leaves_the_site_and_none_comes_back(self):
        # Only reports are passed on; the tracker is a file on the host.
        location = self.BLOCK[self.BLOCK.index("= /_count/api/send"):]
        self.assertIn('proxy_set_header Cookie "";', location)
        self.assertIn('proxy_set_header Authorization "";', location)
        self.assertIn("proxy_hide_header Set-Cookie;", location)
        self.assertEqual(self.BLOCK.count("proxy_pass "), 1)

    def test_the_service_is_told_the_address_nginx_itself_settled_on(self):
        # Set, never added to: whatever a visitor claims in a header of their own is replaced.
        self.assertIn("proxy_set_header X-Forwarded-For \\$remote_addr;", self.BLOCK)
        self.assertNotIn("proxy_add_x_forwarded_for", self.BLOCK)

    def test_the_address_is_checked_before_it_is_written_into_the_web_server(self):
        check = re.search(r'! "\$\{counting\}" =~ (\S+) \]\]', self.PREPARE).group(1)
        check = check.replace("\\.", r"\.")
        for good in ("http://10.0.0.5:8313", "https://192.0.2.7", "http://127.0.0.1:3000"):
            self.assertRegex(good, check)
        for bad in ("http://10.0.0.5:8313/", "http://10.0.0.5:8313/x;return 200", "10.0.0.5:8313", "http://a b", "http://x/$uri", "ftp://x",
                    # A name is looked up once, when Nginx starts.  No name service at boot would mean no web server.
                    "https://stats.internal.example.edu", "http://localhost:3000"):
            self.assertNotRegex(bad, check)

    def test_the_service_does_not_say_what_kind_of_thing_its_answer_is(self):
        # Its answers are served under the site's own name to browsers that may be signed in.
        script, send = self.BLOCK.split("location = ")[1:]
        self.assertIn("proxy_hide_header Content-Type;", send)
        self.assertIn('add_header Content-Type "application/json; charset=utf-8" always;', send)
        self.assertIn("types { application/javascript js; }", script)
        self.assertIn("default_type application/javascript;", script)
        for location in (script, send):
            self.assertIn('add_header X-Content-Type-Options "nosniff" always;', location)
            self.assertIn("""add_header Content-Security-Policy "sandbox; default-src 'none'" always;""", location)

    def test_reports_are_slowed_per_address(self):
        send = self.BLOCK[self.BLOCK.index("= /_count/api/send"):]
        self.assertIn("limit_req zone=rwh_count burst=30 nodelay;", send)
        self.assertIn("limit_req_zone $binary_remote_addr zone=rwh_count:10m rate=5r/s;", (NGINX / "limits.conf").read_text(encoding="utf-8"))

    def test_a_site_on_hold_answers_neither(self):
        for location in self.BLOCK.split("location = ")[1:]:
            self.assertIn("if (\\$research_web_hosting_held) { return 404; }", location)

    def test_no_header_a_visitor_sends_can_name_their_address(self):
        send = self.BLOCK[self.BLOCK.index("= /_count/api/send"):]
        for header in ("True-Client-IP", "CF-Connecting-IP", "Fastly-Client-IP", "X-NF-Client-Connection-IP", "DO-Connecting-IP"):
            self.assertIn('proxy_set_header %s "";' % header, send)

    def test_a_file_nginx_refuses_is_not_left_in_place(self):
        refused = self.PREPARE[self.PREPARE.index("if ! nginx -t 2>/dev/null; then"):self.PREPARE.index("systemctl reload nginx")]
        self.assertIn('mv -f -- "${NGINX_RULES_DIR}/counting.conf.before" "${NGINX_RULES_DIR}/counting.conf"', refused)
        self.assertLess(refused.index("counting.conf.before"), refused.index("exit 1"))

    def test_with_no_service_the_file_is_there_and_says_nothing(self):
        self.assertIn('if [[ -n "${counting}" ]]; then\n    cat <<COUNTING', self.PREPARE)
        self.assertIn('mv -- "${NGINX_RULES_DIR}/counting.conf.candidate" "${NGINX_RULES_DIR}/counting.conf"', self.PREPARE)

    def test_both_kinds_of_site_include_it(self):
        line = "include /etc/nginx/research-web-hosting/counting.conf;"
        self.assertIn(line, SITE)
        self.assertIn(line, (NGINX / "static.conf").read_text(encoding="utf-8"))

    def test_the_tag_names_only_the_site(self):
        tag = self.RULES[self.RULES.index(" * Page-view counting, if the host has it."):self.RULES.index(" * The central off-switch.")]
        self.assertIn("$through = '/_count/script.js' === $data['script'];", tag)
        self.assertIn("home_url( '/_count/script.js' )", tag)
        self.assertIn("data-host-url=\"' . esc_url( home_url( '/_count' ) )", tag)
        self.assertIn("if ( ! $through && 0 !== strpos( (string) $data['script'], 'https://' ) ) {", tag)
        self.assertIn("if ( is_user_logged_in() || is_preview() ) {", tag)

    def test_the_example_shows_the_through_the_site_form(self):
        import json
        example = json.loads((BIN.parent / "analytics.example.json").read_text(encoding="utf-8"))
        self.assertEqual(example["script"], "/_count/script.js")


if __name__ == "__main__":
    unittest.main()
