"""An institution's DESIGN.md is read for the host: its brand colours, checked, and nothing else (design_tokens.py, design-read)."""

import contextlib
import importlib.machinery
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
REPOSITORY = PLATFORM.parent
sys.path.insert(0, str(PLATFORM / "bin"))
import design_tokens  # noqa: E402

_loader = importlib.machinery.SourceFileLoader("design_read", str(PLATFORM / "bin" / "design-read"))
command = importlib.util.module_from_spec(importlib.util.spec_from_loader("design_read", _loader))
_loader.exec_module(command)

NORTHWINDS = (REPOSITORY / "design" / "dash" / "themes" / "northwinds.DESIGN.md").read_text(encoding="utf-8")
NEUTRAL = (REPOSITORY / "design" / "dash" / "DESIGN.md").read_text(encoding="utf-8")


def design(colours="", dark="", name="A School", after=""):
    body = "---\nname: %s\ncolors:\n%s" % (name, colours)
    if dark:
        body += "  dark:\n" + dark
    return body + "---\n" + after


class WhatIsTaken(unittest.TestCase):
    def test_the_worked_example_gives_its_brand_colours_light_and_dark(self):
        kept, said = design_tokens.read(NORTHWINDS)
        self.assertEqual(kept["name"], "Northwinds")
        self.assertEqual(kept["colors"]["primary"], "#0c5a4a")
        self.assertEqual(kept["dark"]["surface"], "#111715")
        self.assertEqual(set(kept["colors"]), set(design_tokens.BRAND))
        self.assertTrue(all("host's to set" in line for line in said), said)

    def test_the_platforms_own_design_read_back_gives_the_platforms_own_colours(self):
        kept, _ = design_tokens.read(NEUTRAL)
        light, dark = design_tokens.own_colours()
        self.assertEqual(kept["colors"], {key: light[key] for key in design_tokens.BRAND})
        self.assertEqual(kept["dark"], {key: dark[key] for key in design_tokens.BRAND if key in dark})

    def test_one_colour_alone_is_enough(self):
        kept, said = design_tokens.read(design('  primary: "#16294a"\n'))
        self.assertEqual((kept["colors"], kept["dark"], said), ({"primary": "#16294a"}, {}, []))

    def test_quoted_either_way_or_not_at_all_and_in_either_case(self):
        kept, _ = design_tokens.read(design("  primary: '#16294A'\n  secondary: \"#9a5b13\"\n  tertiary: '#3d5a80'  # the river\n"))
        self.assertEqual(kept["colors"], {"primary": "#16294a", "secondary": "#9a5b13", "tertiary": "#3d5a80"})


class WhatIsNeverTaken(unittest.TestCase):
    def test_the_status_colours_stay_the_hosts(self):
        kept, said = design_tokens.read(design('  error: "#ffffff"\n  warning: "#ffffff"\n  primary: "#16294a"\n'))
        self.assertEqual(kept["colors"], {"primary": "#16294a"})
        self.assertEqual(len([line for line in said if "is the host's to set" in line]), 2)

    def test_a_colour_is_six_hex_digits_and_nothing_else_is_one(self):
        for never in ("red", "#abc", "#16294a80", "rgb(1,2,3)", "#16294a; } body { background: url(https://x.example/) ", "var(--x)",
                      "#16294g", "", "url(https://x.example/a.png)", "#16294a /* x */", "expression(alert(1))"):
            kept, said = design_tokens.read(design('  primary: "%s"\n' % never))
            self.assertEqual(kept["colors"], {}, never)
            self.assertTrue(any("not a colour written as # and six digits" in line for line in said), never)

    def test_a_name_that_is_not_a_plain_one_is_dropped_and_never_printed(self):
        kept, said = design_tokens.read(design('  primary: "#16294a"\n', name='"Evil</style><script>alert(1)</script>"'))
        self.assertEqual(kept["name"], "")
        self.assertNotIn("script", " ".join(said))
        for odd in ("x */ body{display:none} /*", "a" * 61, "{}", "x;y"):
            self.assertEqual(design_tokens.read(design("", name='"%s"' % odd))[0]["name"], "", odd)

    def test_a_colours_own_name_is_never_printed_unless_plain(self):
        kept, said = design_tokens.read(design('  "x; } @import url(https://e.example/a.css); {": "#000000"\n'))
        self.assertEqual(kept["colors"], {})
        self.assertNotIn("import", " ".join(said))

    def test_nothing_outside_the_front_matter_is_read(self):
        kept, _ = design_tokens.read(design('  primary: "#16294a"\n', after='colors:\n  primary: "#ff0000"\n  secondary: "#00ff00"\n'))
        self.assertEqual(kept["colors"], {"primary": "#16294a"})

    def test_type_spacing_and_components_are_not_read(self):
        text = "---\nname: X\ntypography:\n  body-md:\n    fontFamily: '\"Evil\"; } @import url(https://e.example/f.css); {'\n    primary: \"#ff0000\"\ncomponents:\n  page:\n    backgroundColor: \"url(https://e.example/t.gif)\"\n    surface: \"#ff0000\"\ncolors:\n  primary: \"#16294a\"\n---\n"
        kept, _ = design_tokens.read(text)
        self.assertEqual(kept["colors"], {"primary": "#16294a"})
        self.assertNotIn("Evil", json.dumps(kept))

    def test_something_nested_under_a_colour_other_than_dark_is_not_taken_for_a_colour(self):
        kept, _ = design_tokens.read("---\ncolors:\n  primary: \"#16294a\"\n  brand:\n    surface: \"#000000\"\n  dark:\n    primary: \"#c6d2e0\"\n    deeper:\n      surface: \"#ffffff\"\n---\n")
        self.assertEqual((kept["colors"], kept["dark"]), ({"primary": "#16294a"}, {"primary": "#c6d2e0"}))

    def test_a_file_with_no_front_matter_is_not_a_design(self):
        for never in ("", "# Our brand\n\nprimary: #16294a\n", "---\nname: X\ncolors:\n  primary: \"#16294a\"\n"):
            with self.assertRaises(design_tokens.Unreadable):
                design_tokens.read(never)


class WordsCanBeRead(unittest.TestCase):
    def test_words_on_their_ground_need_four_and_a_half_to_one(self):
        self.assertAlmostEqual(design_tokens.contrast("#000000", "#ffffff"), 21.0, places=1)
        kept, said = design_tokens.read(design('  surface: "#fffffe"\n  on-surface: "#fffff0"\n  primary: "#16294a"\n'))
        self.assertEqual(kept["colors"], {"primary": "#16294a"})
        self.assertTrue(any("on-surface on surface has a contrast of 1.0 to 1" in line and "neither was taken" in line for line in said))

    def test_one_half_of_a_pair_is_measured_against_the_hosts_other_half(self):
        """A pale primary under the host's own white words."""
        kept, said = design_tokens.read(design('  primary: "#f4f4f4"\n'))
        self.assertEqual(kept["colors"], {})
        self.assertTrue(any("on-primary on primary" in line for line in said))

    def test_a_surface_the_hosts_status_colours_cannot_be_read_on_is_not_taken(self):
        """The file cannot set "failed" to the colour of the paper, and cannot set the paper to the colour of "failed" either."""
        light, _ = design_tokens.own_colours()
        kept, said = design_tokens.read(design('  surface: "%s"\n  on-surface: "#ffffff"\n  primary: "#16294a"\n' % light["error"]))
        self.assertEqual(kept["colors"], {"primary": "#16294a"})
        self.assertTrue(any('the host\'s colour for "error" could not be read on it' in line for line in said))

    def test_primary_is_also_the_words_of_a_link_and_is_read_on_the_surface(self):
        """White links on white paper passed when primary was only measured as a button's ground."""
        kept, said = design_tokens.read(design('  primary: "#ffffff"\n  on-primary: "#1c2128"\n  secondary: "#445566"\n'))
        self.assertEqual(kept["colors"], {"secondary": "#445566"})
        self.assertTrue(any("primary on surface has a contrast of" in line and "neither was taken" in line for line in said))
        _, dark = design_tokens.own_colours()
        kept, said = design_tokens.read(design('  secondary: "#445566"\n', dark='    primary: "%s"\n    on-primary: "#ffffff"\n' % dark["surface"]))
        self.assertEqual(kept["dark"], {})
        self.assertTrue(any(line.startswith("dark primary on dark surface has a contrast of 1.0 to 1") for line in said))

    def test_a_primary_that_can_be_read_both_ways_is_kept(self):
        kept, said = design_tokens.read(design('  primary: "#16294a"\n  on-primary: "#ffffff"\n  surface: "#fbfaf7"\n  on-surface: "#1c2128"\n'))
        self.assertEqual(sorted(kept["colors"]), ["on-primary", "on-surface", "primary", "surface"])
        self.assertEqual(said, [])

    def test_what_is_left_is_measured_again_after_a_drop(self):
        """Dropping a surface puts the host's own under the file's words.  Words only readable on the file's surface go too."""
        light, _ = design_tokens.own_colours()
        kept, said = design_tokens.read(design('  surface: "#101418"\n  on-surface: "#f2f2f2"\n  primary: "#101418"\n  on-primary: "#ffffff"\n'))
        for words, ground in design_tokens.PAIRS:
            pair = (kept["colors"].get(words, light[words]), kept["colors"].get(ground, light[ground]))
            self.assertGreaterEqual(design_tokens.contrast(*pair), design_tokens.READABLE, (words, ground))
        self.assertNotIn("on-surface", kept["colors"])

    def test_the_designs_in_the_repository_pass_whole(self):
        for name in ("design/dash/DESIGN.md", "design/dash/themes/northwinds.DESIGN.md"):
            kept, said = design_tokens.read((REPOSITORY / name).read_text(encoding="utf-8"))
            self.assertFalse([line for line in said if "contrast" in line], name)

    def test_dark_is_judged_against_the_hosts_dark(self):
        kept, said = design_tokens.read(design('  primary: "#16294a"\n', dark='    primary: "#101010"\n    on-primary: "#111111"\n    surface: "#111715"\n'))
        self.assertEqual(kept["dark"], {"surface": "#111715"})
        self.assertTrue(any(line.startswith("dark on-primary on dark primary") for line in said))


class WhatTheHostKeeps(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.kept = self.folder / "design.json"

    def run_command(self, *arguments):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            status = command.main(list(arguments), out=self.kept)
        return status, out.getvalue(), err.getvalue()

    def given(self, text, name="DESIGN.md"):
        path = self.folder / name
        path.write_text(text, encoding="utf-8")
        return str(path)

    def test_a_design_is_kept_whole_with_the_print_of_the_file_it_came_from(self):
        status, out, _ = self.run_command(self.given(NORTHWINDS))
        self.assertEqual(status, 0)
        kept = json.loads(self.kept.read_text(encoding="utf-8"))
        self.assertEqual(kept["source"], {"file": "DESIGN.md", "sha256": design_tokens.print_of(NORTHWINDS.encode("utf-8"))})
        self.assertEqual(os.stat(self.kept).st_mode & 0o777, 0o644)
        self.assertIn('This host wears the design "Northwinds": 12 colour(s) of its own, from DESIGN.md (sha256 ', out)
        self.assertIn("Not read at all: type, spacing, corners and components.", out)

    def test_looked_at_only_keeps_nothing(self):
        status, out, _ = self.run_command(self.given(NORTHWINDS), "--check")
        self.assertEqual(status, 0)
        self.assertFalse(self.kept.exists())
        self.assertIn("Looked at only.", out)

    def test_a_file_that_is_not_a_design_changes_nothing(self):
        self.run_command(self.given(NORTHWINDS))
        before = self.kept.read_bytes()
        for never in ("# Brand\n", "---\nname: X\ncolors:\n  primary: \"red\"\n---\n"):
            status, _, err = self.run_command(self.given(never, "other.md"))
            self.assertEqual(status, 1, never)
            self.assertIn("nothing was changed", err)
            self.assertEqual(self.kept.read_bytes(), before)
        self.assertEqual(self.run_command(str(self.folder / "missing.md"))[0], 1)
        self.assertEqual(self.run_command(str(self.folder))[0], 1)

    def test_none_goes_back_to_the_platforms_own(self):
        self.run_command(self.given(NORTHWINDS))
        status, out, _ = self.run_command("none")
        self.assertEqual(status, 0)
        self.assertFalse(self.kept.exists())
        self.assertEqual(self.run_command()[1].strip(), "This host wears the platform's own design.")

    def test_what_was_kept_is_believed_only_in_the_shape_it_is_written_in(self):
        """The desk's stylesheet is made from this file.  If it were ever written by something else, nothing in it becomes CSS but a colour."""
        self.kept.write_text(json.dumps({
            "name": "x */ body{display:none} /*",
            "colors": {"primary": "#16294a; } body { display: none ", "surface": "#fdfcf9", "error": "#ffffff", "x;}": "#000000"},
            "dark": "not a mapping", "source": {"file": "../../etc/passwd", "sha256": "zz"}}), encoding="utf-8")
        kept = design_tokens.load(self.kept)
        self.assertEqual(kept, {"name": "", "colors": {"surface": "#fdfcf9"}, "dark": {}, "source": {}})
        made = design_tokens.css(kept)
        self.assertEqual(made.count("--color-"), 1)
        for never in ("display", "url(", "@import", "error", "*/ body"):
            self.assertNotIn(never, made)

    def test_the_stylesheet_is_the_desks_own_variables_set_again_and_nothing_else(self):
        kept, _ = design_tokens.read(NORTHWINDS)
        made = design_tokens.css(kept)
        own = (PLATFORM / "desk" / "theme.css").read_text(encoding="utf-8")
        for line in made.splitlines()[2:-1]:
            self.assertRegex(line, r"\A  --color-(dark-)?[a-z-]+: #[0-9a-f]{6};\Z")
            self.assertIn(line.split(":")[0].strip() + ":", own, "a variable the desk's own theme has")
        self.assertNotIn("--color-error", made)
        self.assertNotIn("--color-warning", made)
        self.assertNotIn("font", made)


class WhereItIsWorn(unittest.TestCase):
    def test_the_desk_page_reads_it_after_its_own_theme_and_before_its_layout(self):
        page = (PLATFORM / "mu-plugin" / "research-web-hosting-desk.php").read_text(encoding="utf-8")
        self.assertIn("research_web_hosting_desk_asset( 'theme.css' ) . (string) research_web_hosting_desk_asset( 'design.css' ) . research_web_hosting_desk_asset( 'dash.css' )", page)

    def test_root_makes_the_desks_copy_from_what_it_kept_and_takes_it_away_when_there_is_none(self):
        refresh = (PLATFORM / "bin" / "desk-refresh").read_text(encoding="utf-8")
        install = refresh[refresh.index("def install_assets("):refresh.index("def checks(")]
        self.assertIn("design = design_tokens.load(design_file)", install)
        self.assertIn("temporary.write_text(design_tokens.css(design), encoding=\"utf-8\")", install)
        self.assertIn("worn.unlink()", install)

    def test_host_prepare_reads_it_before_anything_else_is_changed(self):
        prepare = (PLATFORM / "bin" / "host-prepare").read_text(encoding="utf-8")
        self.assertIn('--design) design_given=${2:?--design needs the path of a DESIGN.md, or the word none}; shift 2 ;;', prepare)
        self.assertLess(prepare.index('/design-read" "${design_given}" || exit 1'), prepare.index('if [[ "${refusal_page_given}" == none ]]; then'))

    def test_launch_check_says_which_design_the_host_wears(self):
        check = (PLATFORM / "bin" / "launch-check").read_text(encoding="utf-8")
        self.assertIn("worn = wearing()", check)
        self.assertEqual(command.wearing(None), "This host wears the platform's own design.")

    def test_the_reader_is_not_the_mocks_converter(self):
        reader = (PLATFORM / "bin" / "design_tokens.py").read_text(encoding="utf-8")
        self.assertNotIn("import yaml", reader)
        self.assertNotIn("design-to-css", reader.split('"""')[2])


if __name__ == "__main__":
    unittest.main()
