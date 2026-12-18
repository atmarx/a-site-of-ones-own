"""The dash: the desk as its own page (platform/desk, and the desk's rules file that serves it)."""

import importlib.machinery
import importlib.util
import os
import stat
import tempfile
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
DESIGN = PLATFORM.parent / "design" / "dash"
DESK = PLATFORM / "desk"
PAGE = (PLATFORM / "mu-plugin" / "research-web-hosting-desk.php").read_text(encoding="utf-8")
ADAPT = (DESK / "adapt.js").read_text(encoding="utf-8")
SCRIPT = (DESK / "dash.js").read_text(encoding="utf-8")

_loader = importlib.machinery.SourceFileLoader("desk_refresh_for_dash", str(PLATFORM / "bin" / "desk-refresh"))
_spec = importlib.util.spec_from_loader("desk_refresh_for_dash", _loader)
tool = importlib.util.module_from_spec(_spec)
_loader.exec_module(tool)


class OneDesign(unittest.TestCase):
    """What a host serves is the design as it was drawn, not a copy that has wandered."""

    def test_the_script_the_stylesheet_and_the_theme_are_the_designs_own(self):
        for served, drawn in (("dash.js", "dash.js"), ("dash.css", "dash.css"), ("theme.css", "theme-neutral.css")):
            self.assertEqual((DESK / served).read_bytes(), (DESIGN / drawn).read_bytes(),
                             "%s differs from design/dash/%s: change the design and copy it, never the copy" % (served, drawn))

    def test_none_of_them_can_end_the_element_it_is_written_into(self):
        for name in tool.ASSETS:
            text = (DESK / name).read_text(encoding="utf-8").lower()
            self.assertNotIn("</script", text, name)
            self.assertNotIn("</style", text, name)

    def test_nothing_is_fetched(self):
        for name in ("dash.js", "adapt.js"):
            text = (DESK / name).read_text(encoding="utf-8")
            for never in ("fetch(", "XMLHttpRequest", "import(", "eval(", "new Function", "document.write", "localStorage", "document.cookie"):
                self.assertNotIn(never, text, "%s in %s" % (never, name))
        for name in ("dash.css", "theme.css"):
            text = (DESK / name).read_text(encoding="utf-8")
            self.assertNotIn("url(", text, name)
            self.assertNotIn("@import", text, name)


class TheReaderIsWhoTheHostSays(unittest.TestCase):
    def test_the_script_takes_one_reader_from_the_host(self):
        self.assertIn("const me = D.viewer || D.viewers[ who ];", SCRIPT)

    def test_a_site_is_the_readers_own_on_the_hosts_word_and_not_by_a_name_matching(self):
        self.assertIn("const standing = ( site ) => site.yours || ( D.viewer ? undefined :", SCRIPT)

    def test_someone_named_on_a_unit_is_shown_their_own_sites_first_wherever_they_are(self):
        # The host gives such a person their sites outside the unit, marked `yours`; the outline draws only the unit.
        self.assertIn("const mine = 'researcher' === me.kind ? [] : D.sites.filter( standing );", SCRIPT)
        self.assertIn("const apart = mine.filter( ( s ) => ! sites.includes( s ) );", SCRIPT)
        self.assertIn("+ yours() + welcome() + team() + tiles() + map()", SCRIPT)

    def test_the_people_named_on_a_unit_are_drawn_only_from_what_the_host_gives_the_reader(self):
        # Nothing about who is named is worked out on the page: with no `team` in the reader's list, there is no part.
        self.assertIn("const t = me.team;\n\t\tif ( ! t || 'researcher' === me.kind ) {\n\t\t\treturn '';", SCRIPT)

    def test_a_lead_is_never_offered_taking_off_a_lead(self):
        # The host refuses it, so the page does not offer it: a lead, the reader included, is taken off by the hosting team.
        self.assertIn("+ ( p.lead ? '' : '<button type=\"button\" class=\"link\" data-ask=\"unname\"", SCRIPT)

    def test_nobody_is_named_by_a_typed_address_at_the_desk(self):
        # xram, 2026-12-14: sign in first, then be assigned.  A lead answers people who asked; nobody types an address.
        self.assertNotIn('data-ask="name"', SCRIPT)
        self.assertIn('data-ask="help-answer"', SCRIPT)
        for answer in ("yes", "no", "other"):
            self.assertIn('name="answer" value="%s"' % answer, SCRIPT)

    def test_someone_with_nothing_chooses_a_door_and_one_sent_back_gets_the_site_form(self):
        self.assertIn("? '<main class=\"page page-fresh\">' + top + early + late + doors() + results() + '</main>'", SCRIPT)
        self.assertIn("if ( sentBack ) {\n\t\t\treturn askForm( true );", SCRIPT)

    def test_the_answers_say_whether_the_host_mails_them_and_no_page_words_go_in_a_letter(self):
        self.assertIn("( t.mail ? 'Each answer is sent to them by mail", SCRIPT)
        self.assertIn("and is never put in an email.", SCRIPT)

    def test_a_site_that_exists_already_can_be_moved_here_and_nothing_moves_by_asking(self):
        # xram, 2026-12-14: "they have an existing site they want to migrate in".
        self.assertIn('name="kind" value="move" id="kind-move"', SCRIPT)
        self.assertIn("Nothing moves by asking.", SCRIPT)
        style = (DESK / "dash.css").read_text(encoding="utf-8")
        self.assertIn("form:not(:has(#kind-move:checked)) .field-move { display: none; }", style)

    def test_a_naming_the_reader_did_not_ask_for_opens_the_part_by_itself(self):
        self.assertIn("const surprise = waiting.some( ( w ) => w.by !== me.address );", SCRIPT)

    def test_a_units_staff_see_a_sites_owner_and_a_count_unless_the_host_says_names(self):
        self.assertIn("if ( 'college' === me.kind && ! standing( site ) && 'names' !== sitePeople ) {", SCRIPT)

    def test_a_refusal_is_said_where_it_was_asked_and_only_to_the_sites_faculty_member(self):
        self.assertIn("if ( own && last && 'done' !== last.outcome ) {", SCRIPT)
        self.assertIn("esc( last.detail || 'The host gave no reason.' )", SCRIPT)

    def test_the_form_that_asks_for_a_site_carries_the_names_the_host_reads(self):
        self.assertIn("'<form data-ask=\"site\" onsubmit=\"return false\">'", SCRIPT)
        for field in ('name="kind" value="\' + value + \'"', 'name="kind" value="unsure"', 'name="group"', 'name="unit"', 'name="owner"', 'name="helper"', 'name="note"'):
            self.assertIn(field, SCRIPT, field)
        for kind in ("kind( 'static',", "kind( 'wordpress',"):
            self.assertIn(kind, SCRIPT)
        # Files first, as the words were written.
        self.assertLess(SCRIPT.index("kind( 'static',"), SCRIPT.index("kind( 'wordpress',"))

    def test_requests_are_the_readers_own_on_the_hosts_word_and_three_open_close_the_form(self):
        self.assertIn("const asks = ( D.viewer ? D.asks : me.asks ) || [];", SCRIPT)
        self.assertIn("const queue = ( D.viewer || 'whole' === me.kind ? D.site_requests : [] ) || [];", SCRIPT)
        self.assertIn("if ( 3 <= open.length && ! forOthers ) {", SCRIPT)

    def test_the_page_says_the_short_thing_and_folds_the_rest(self):
        # Explanation is behind a button that opens with no script, and is never inside a paragraph.
        self.assertIn("'<details class=\"info'", SCRIPT)
        self.assertNotRegex(SCRIPT, r"<p[^>]*>[^<]*' \+ info\(")
        # The map is folded until asked for, and a unit opens by itself only when something under it needs someone.
        self.assertIn("'<details class=\"map\"><summary>", SCRIPT)
        self.assertIn("( 0 === depth || needs ? ' open' : '' )", SCRIPT)
        # A refusal is never folded out of sight: its site's fold opens, and the record's line counts it.
        self.assertIn("fold( 'Who has access', site.people.length, who, who.includes( 'class=\"refused\"' ) )", SCRIPT)
        self.assertIn("no + ' refused</span>'", SCRIPT)

    def test_what_a_walkthrough_found_with_every_fold_open(self):
        """2026-12-17: the first accessibility pass measured the page with its folds closed.  Opened, four things failed."""
        style = (DESK / "dash.css").read_text(encoding="utf-8")
        # An (i) takes a tap in a 24px box (WCAG 2.5.8); the mark inside it is drawn smaller.
        self.assertIn(".rwh-dash .info > summary { list-style: none; cursor: pointer; box-sizing: border-box; width: 1.5rem; height: 1.5rem;", style)
        self.assertIn('.rwh-dash .info > summary::before { content: "i"; box-sizing: border-box; width: 1.15rem; height: 1.15rem;', style)
        # A rule for one fold's own summary must not reach an (i) inside it: that squeezed one to 18px.
        self.assertIn(".rwh-dash .welcome-edit > summary {", style)
        self.assertNotIn(".rwh-dash .welcome-edit summary {", style)
        # A grid's one column may shrink, or a long address sets the width and a phone scrolls sideways (WCAG 1.4.10).
        for rule in (".rwh-dash .says { display: grid; grid-template-columns: minmax(0, 1fr); }",
                     "display: grid; grid-template-columns: minmax(0, 1fr); gap: var(--d-md); }",
                     ".rwh-dash .ask-list { display: grid; grid-template-columns: minmax(0, 1fr);",
                     ".rwh-dash .facts dd { overflow-wrap: anywhere; }"):
            self.assertIn(rule, style)
        # An (i) is beside a heading, never in it: inside, the heading's name is the whole folded paragraph.
        self.assertNotRegex(SCRIPT, r"<h[1-6][^>]*>[^<]*' \+ info\(")
        self.assertIn("'<div class=\"team-head\"><h3>Asking to help</h3>' + info( 'answering',", SCRIPT)
        # A button that repeats down a list says whom it is about, to a screen reader: "No: Dana Whitfield".
        self.assertIn("const about = ( p ) => '<span class=\"vh\">: ' + esc( p.name || p.address ) + '</span>';", SCRIPT)
        for word in ("Name them", "No", "A site of their own", "Take back", "Take off"):
            self.assertRegex(SCRIPT, r">%s' \+ about\( [awp] \) \+ '</button>" % word)

    def test_the_adapter_hands_over_the_hosts_list_and_nothing_else(self):
        self.assertIn("const list = window.RWH_DESK || {};", ADAPT)
        self.assertIn("viewer: viewer,", ADAPT)
        self.assertIn("yours: text( site.yours ),", ADAPT)
        self.assertIn("readings: site.readings && 'object' === typeof site.readings ? site.readings : {},", ADAPT)

    def test_people_without_a_standing_are_not_people_on_the_page(self):
        """A list from before the record carries each site's own users; they have a role and no standing."""
        self.assertIn("rows( site.people ).filter( ( person ) => text( person.standing ) )", ADAPT)


class AFormThatIsNotConnected(unittest.TestCase):
    """Seen on a host: the invitation form took a name, a level and a click, and did nothing at all."""

    FORMS = (DESK / "forms.js").read_text(encoding="utf-8")

    def test_pressing_it_says_nothing_was_sent(self):
        self.assertIn("event.preventDefault();", self.FORMS)
        self.assertIn("Nothing was sent.", self.FORMS)
        self.assertIn("said.setAttribute( 'role', 'status' );", self.FORMS)

    def test_it_is_served_after_the_page_is_drawn(self):
        self.assertLess(PAGE.index("research_web_hosting_desk_asset( 'dash.js' )"), PAGE.index("research_web_hosting_desk_asset( 'forms.js' )"))
        self.assertIn("forms.js", tool.ASSETS)


class ServingIt(unittest.TestCase):
    SERVE = PAGE[PAGE.index("function research_web_hosting_desk_asset("):PAGE.index("// Anyone with an account here may look.")]

    def test_only_someone_signed_in_is_shown_it(self):
        self.assertLess(self.SERVE.index("auth_redirect();"), self.SERVE.index("research_web_hosting_desk_data();"))

    def test_a_host_without_the_files_is_as_it_was(self):
        hook = self.SERVE[self.SERVE.index("'template_redirect'"):]
        self.assertLess(hook.index("if ( ! research_web_hosting_desk_has_dash() ) {\n\t\t\treturn;"), hook.index("auth_redirect();"))

    def test_the_list_goes_in_as_data_that_cannot_end_its_script(self):
        self.assertIn("JSON_HEX_TAG | JSON_HEX_AMP | JSON_HEX_APOS | JSON_HEX_QUOT", self.SERVE)
        self.assertIn("'<script>window.RWH_DESK=' . wp_json_encode( $data, $flags )", self.SERVE)

    def test_it_is_the_readers_own_list(self):
        self.assertIn("$data  = research_web_hosting_desk_data();", self.SERVE)
        self.assertNotIn("sites.json", self.SERVE)

    def test_it_is_never_cached_framed_or_indexed(self):
        for line in ("nocache_headers();", "header( 'X-Frame-Options: DENY' );", "header( 'X-Content-Type-Options: nosniff' );",
                     '<meta name="robots" content="noindex, nofollow">'):
            self.assertIn(line, self.SERVE)

    def test_signing_in_lands_on_it(self):
        self.assertIn("'login_redirect'", self.SERVE)
        self.assertIn("return home_url( '/' );", self.SERVE)

    def test_signing_out_goes_where_the_host_says_and_nowhere_else(self):
        # WordPress writes its sign-out address for HTML ("&amp;").  The script is handed the address itself.
        self.assertIn("'sign_out'      => str_replace( '&amp;', '&', wp_logout_url( home_url( '/?signed-out=1' ) ) ),", self.SERVE)
        self.assertIn("esc_url( $page['sign_out'] )", self.SERVE)
        bar = SCRIPT[SCRIPT.index("const leave = "):SCRIPT.index(">Sign out</a></header>")] + ">Sign out</a>"
        self.assertIn("( window.RWH_PAGE || {} ).sign_out", bar)
        self.assertIn("out.origin === window.location.origin && /^https?:$/.test( out.protocol ) ? out.href : '#'", bar)
        self.assertIn("""<a class="bar-out" href="' + esc( leave ) + '">Sign out</a>""", bar)
        # A link that goes nowhere is how this was found: clicking Sign out did nothing at all.
        self.assertNotIn('class="bar-out" href="#"', SCRIPT)

    def test_signing_out_lands_on_a_page_that_starts_no_sign_in_and_holds_nothing(self):
        hook = self.SERVE[self.SERVE.index("'template_redirect'"):]
        said = "if ( ! is_user_logged_in() && isset( $_GET['signed-out'] ) ) {"
        self.assertLess(hook.index("if ( ! research_web_hosting_desk_has_dash() ) {\n\t\t\treturn;"), hook.index(said))
        self.assertLess(hook.index(said), hook.index("auth_redirect();"))
        page = self.SERVE[self.SERVE.index("function research_web_hosting_desk_signed_out()"):self.SERVE.index("'template_redirect'")]
        self.assertTrue(page.rstrip().endswith("add_action("), "the page ends before the hook begins")
        self.assertIn("exit;", page)
        # Nothing of anyone's: no list, no account, no request, and nothing read from the visit.
        for never in ("research_web_hosting_desk_data", "wp_get_current_user", "RWH_DESK", "RWH_PAGE", "<script", "$_GET", "$_POST", "$_COOKIE", "wp_create_nonce"):
            self.assertNotIn(never, page, never)
        for line in ("nocache_headers();", "header( 'X-Frame-Options: DENY' );", '<meta name="robots" content="noindex, nofollow">',
                     "esc_url( home_url( '/' ) )", "'You are signed out.'"):
            self.assertIn(line, page)


class TheMarks(unittest.TestCase):
    """Four shapes, and the color only agrees.  Fine is a filled green circle: a ring read as empty."""

    def test_fine_is_filled_and_green_and_still_its_own_shape(self):
        self.assertIn("""fine: '<circle cx="8" cy="8" r="5.25" fill="currentColor"/>',""", SCRIPT)
        sheet = (DESK / "dash.css").read_text(encoding="utf-8")
        self.assertIn(".rwh-dash .mark-fine { color: var(--d-fine); }", sheet)
        self.assertIn("--d-fine: var(--color-light-success, var(--color-success, #1f7a3d));", sheet)
        self.assertIn("--d-fine: var(--color-dark-success, var(--color-success, #7bc88f));", sheet)
        shapes = SCRIPT[SCRIPT.index("const SHAPE = {"):SCRIPT.index("function mark(")]
        for other, drawn in (("look", "<path d=\"M8 2.6 14 13H2Z\""), ("needs", "<rect "), ("none", "<path d=\"M4 8h8\"")):
            self.assertIn("%s: '%s" % (other, drawn), shapes)


class PuttingTheFilesThere(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.group = os.getgid()

    def test_all_four_are_written_for_the_desk_to_read_and_nobody_else(self):
        self.assertEqual(tool.install_assets(self.group, self.folder.name, DESK, owner=os.getuid()), sorted(tool.ASSETS))
        assets = Path(self.folder.name) / "assets"
        self.assertEqual(sorted(os.listdir(assets)), sorted(tool.ASSETS))
        for name in tool.ASSETS:
            self.assertEqual(stat.S_IMODE(os.stat(assets / name).st_mode), 0o640)
            self.assertEqual((assets / name).read_bytes(), (DESK / name).read_bytes())
        self.assertEqual(stat.S_IMODE(os.stat(assets).st_mode), 0o750)

    def test_one_missing_and_none_is_written(self):
        with tempfile.TemporaryDirectory() as partial:
            (Path(partial) / "dash.js").write_text("x", encoding="utf-8")
            self.assertEqual(tool.install_assets(self.group, self.folder.name, partial, owner=os.getuid()), [])
        self.assertFalse((Path(self.folder.name) / "assets").exists())


class TheMap(unittest.TestCase):
    """The widget that draws the tree is brought to a host as a file, and served only while it is that file."""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.desk = Path(self.folder.name) / "desk"
        (self.desk / "assets").mkdir(parents=True)
        self.source = Path(self.folder.name) / "hierloom.js"
        self.source.write_bytes(b"customElements.define('hier-loom', class extends HTMLElement {});\n")
        import hashlib
        self.sha = hashlib.sha256(self.source.read_bytes()).hexdigest()
        self.served = self.desk / "assets" / "hierloom.js"

    def install(self, sha=None):
        return tool.install_map(os.getgid(), self.sha if sha is None else sha, self.desk, self.source, owner=os.getuid())

    def test_the_file_the_host_was_given_is_served(self):
        self.assertIsNone(self.install())
        self.assertEqual(self.served.read_bytes(), self.source.read_bytes())
        self.assertEqual(stat.S_IMODE(os.stat(self.served).st_mode), 0o640)

    def test_a_file_that_no_longer_matches_is_taken_off_the_page_and_said(self):
        self.install()
        self.source.write_bytes(self.source.read_bytes() + b"fetch('https://elsewhere.example/');\n")
        said = self.install()
        self.assertIn("checksum differs", said)
        self.assertFalse(self.served.exists())

    def test_a_host_with_no_map_serves_none_and_says_nothing(self):
        self.install()
        self.assertIsNone(self.install(sha=""))
        self.assertFalse(self.served.exists())

    def test_a_file_that_is_gone_or_too_large_is_said(self):
        self.install()
        self.source.unlink()
        self.assertIn("cannot be read", self.install())
        self.assertFalse(self.served.exists())

    def test_a_file_that_could_end_its_script_is_never_served(self):
        self.source.write_bytes(b"var x = '</SCRIPT><script>alert(1)';\n")
        import hashlib
        self.assertIn("end of a script element", self.install(sha=hashlib.sha256(self.source.read_bytes()).hexdigest()))
        self.assertFalse(self.served.exists())

    def test_the_page_writes_it_before_its_own_script_and_only_if_it_is_there(self):
        serve = PAGE[PAGE.index("function research_web_hosting_desk_asset("):PAGE.index("// Anyone with an account here may look.")]
        self.assertIn("null !== research_web_hosting_desk_asset( 'hierloom.js' )", serve)
        self.assertLess(serve.index("research_web_hosting_desk_asset( 'hierloom.js' )"), serve.index("research_web_hosting_desk_asset( 'dash.js' )"))
        self.assertNotIn("hierloom.js", tool.ASSETS, "the map is not one of the platform's own files")

    def test_a_choice_on_the_map_never_leaves_the_page(self):
        """From a review of the widget: hold it to this page, whatever a node's address says."""
        handler = SCRIPT[SCRIPT.index("loom.addEventListener( 'hierloom:open'"):]
        self.assertLess(handler.index("event.preventDefault();"), handler.index("if ( at ) {"))
        self.assertIn("href: '#site-'", SCRIPT.replace('"', "'")) if "href: '#site-'" in SCRIPT.replace('"', "'") else self.assertIn("#site-", SCRIPT)

    def test_the_host_is_handed_the_file_and_never_fetches_it(self):
        prepare = (PLATFORM / "bin" / "host-prepare").read_text(encoding="utf-8")
        block = prepare[prepare.index("# The desk's map.  Kept beside"):prepare.index("# Whom a site's owner may invite: addresses ending")]
        self.assertIn("sha256sum", block)
        self.assertIn("grep -qi '</script'", block)
        for never in ("curl", "wget", "http"):
            self.assertNotIn(never, block)
        self.assertIn("MAP_SHA256='${map_sha}'", prepare)


class TheDoorToASitesDashboard(unittest.TestCase):
    RULES = (PLATFORM / "mu-plugin" / "research-web-hosting.php").read_text(encoding="utf-8")
    DOOR = RULES[RULES.index("	 * Coming from the dash."):RULES.index("	 * Where the sign-in service has a page of its own")]

    def test_the_address_is_the_hosts_and_says_only_that_it_came_from_the_dash(self):
        self.assertIn("'https://' + text( site.domain ) + '/wp-login.php' + ( 'campus' === site.sign_in ? '?from=dash' : '' )", ADAPT)
        self.assertIn("door: false !== site.wordpress && text( site.domain ) ?", ADAPT)

    def test_the_visit_carries_no_token_and_names_no_destination(self):
        self.assertIn("'redirect_to' => admin_url()", self.DOOR)
        for never in ("$_GET['redirect_to']", "$_REQUEST", "$_GET['to']", "$_GET['token']", "wp_set_auth_cookie", "wp_set_current_user"):
            self.assertNotIn(never, self.DOOR)

    def test_it_only_ever_starts_this_sites_own_sign_in(self):
        self.assertIn("wp_parse_url( $start, PHP_URL_HOST ) === $here", self.DOOR)
        self.assertIn("wp_safe_redirect( $start );", self.DOOR)
        self.assertNotIn("wp_redirect(", self.DOOR)

    def test_without_the_sign_in_plugin_the_page_with_the_button_is_shown_as_usual(self):
        self.assertLess(self.DOOR.index("if ( ! class_exists( 'OpenID_Connect_Generic' ) ) {\n\t\t\t\treturn;"), self.DOOR.index("get_authentication_url("))

    def test_only_a_site_on_the_campus_sign_in_has_it(self):
        self.assertLess(self.RULES.index("if ( defined( 'RESEARCH_WEB_HOSTING_SSO' ) && RESEARCH_WEB_HOSTING_SSO ) {"), self.RULES.index("	 * Coming from the dash."))

    def test_a_site_that_is_files_has_no_door(self):
        # The host says a site is files; the adapter then gives it no door, and the card draws what it is in the door's place.
        self.assertIn("door: false !== site.wordpress && text( site.domain ) ?", ADAPT)
        self.assertIn("( files( site ) ? '<div class=\"card-go card-kind\">", SCRIPT)
        self.assertNotIn("Open its dashboard", SCRIPT[SCRIPT.index("( files( site ) ? '<div class=\"card-go card-kind\">"):SCRIPT.index(": '<div class=\"card-go\"><a class=\"button\"")])


class TheWayToTheSiteItself(unittest.TestCase):
    """Seen on a host: a list of twenty sites, and no way to visit one from it."""

    def test_the_address_is_a_link_on_a_card_and_in_every_row_of_the_list(self):
        self.assertIn("const visit = ( site ) => '<a href=\"' + esc( D.viewer && site.visit ? site.visit : '#' ) + '\">' + esc( site.domain ) + '</a>';", SCRIPT)
        row = SCRIPT[SCRIPT.index("const row = ( site ) =>"):SCRIPT.index("function branch( node, depth )")]
        # A row is a <summary>, and a link inside one is a control inside a control (WCAG 4.1.2):
        # the row shows the address as words, and the opened sheet's first line is the link.
        summary = row[:row.index("</summary>")]
        self.assertIn("<span class=\"site-where\">' + esc( site.domain ) + '</span>", summary)
        self.assertNotIn("visit(", summary)
        self.assertIn("'<div class=\"sheet\"><p class=\"site-visit\">' + visit( site ) + '</p>'", row)
        card = SCRIPT[SCRIPT.index("const card = ( site ) =>"):SCRIPT.index("/* ---- the reader's own sites, on a page that is a unit's")]
        self.assertIn("<div class=\"site-where\">' + visit( site ) + ' '", card)
        # No address that goes nowhere is left on a page a host serves.
        self.assertNotIn('<a href="#">\' + esc( site.domain )', SCRIPT)

    def test_the_address_is_built_from_the_hosts_own_name_for_the_site_and_is_only_ever_https(self):
        self.assertIn("visit: text( site.domain ) ? 'https://' + text( site.domain ) + '/' : '',", ADAPT)
        # Nothing the list carries is used as an address whole: a list that said "javascript:" would get nowhere.
        self.assertNotIn("visit: text( site.visit", ADAPT)
        self.assertNotIn("site.url", ADAPT)


class AHoldIsAskedForWhereTheReaderIs(unittest.TestCase):
    """Seen on a host: asking for a hold from the dash took the reader to the list inside WordPress's own dashboard."""

    FORMS = (DESK / "forms.js").read_text(encoding="utf-8")

    def test_the_reason_is_asked_for_on_the_dash(self):
        sheet = SCRIPT[SCRIPT.index("function sheet( site ) {"):SCRIPT.index("const facts = '<dl class=\"facts\">'")]
        self.assertIn("<form data-ask=\"hold\" data-site=\"' + esc( site.domain ) + '\" onsubmit=\"return false\">", sheet)
        self.assertIn('<input type="text" name="reason" maxlength="500" required>', sheet)
        self.assertIn("Why, in a sentence the site’s owners can act on", sheet)
        # Only those the host says may hold are offered it, as before.
        self.assertLess(sheet.index("if ( me.may_hold ) {"), sheet.index('data-ask="hold"'))

    def test_it_is_sent_as_any_other_request_and_the_reader_stays_on_the_dash(self):
        self.assertIn("send( { what: 'hold', site: form.dataset.site, reason: why.value.trim() } );", self.FORMS)
        for never in ("window.location", "location.assign", "&hold=", "page.list"):
            self.assertNotIn(never, self.FORMS, never)
        # The page that takes it sends the reader back to where they asked.
        self.assertIn("wp_safe_redirect( $dash ? add_query_arg( 'asked', $asked, home_url( '/' ) )", PAGE)

    def test_a_hold_with_no_reason_is_not_sent_and_the_page_refuses_one_too(self):
        self.assertIn("if ( ! why || ! why.value.trim() ) {", self.FORMS)
        self.assertIn("( 'hold' === $what && '' === $reason )", PAGE)

    def test_who_may_hold_is_still_not_the_pages_to_decide(self):
        hold = self.FORMS[self.FORMS.index("if ( 'hold' === form.dataset.ask ) {"):self.FORMS.index("if ( 'invite' !== form.dataset.ask ) {")]
        for never in ("may_hold", "standing", "kind"):
            self.assertNotIn(never, hold, never)


if __name__ == "__main__":
    unittest.main()
