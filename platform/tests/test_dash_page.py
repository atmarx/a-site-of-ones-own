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
        self.assertIn("+ yours() + welcome() + tiles() + map()", SCRIPT)

    def test_a_refusal_is_said_where_it_was_asked_and_only_to_the_sites_faculty_member(self):
        self.assertIn("if ( own && last && 'done' !== last.outcome ) {", SCRIPT)
        self.assertIn("esc( last.detail || 'The host gave no reason.' )", SCRIPT)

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


if __name__ == "__main__":
    unittest.main()
