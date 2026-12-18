"""The Zensical skins keep the promises in skins/zensical/SKINS.md that can be read without a browser."""
import sys
import re
import unittest
from pathlib import Path

KIT = Path(__file__).resolve().parents[2] / "skins" / "zensical"
TEMPLATES = ["rg-lab.html", "rg-core.html", "rg-collab.html", "rg-people.html", "rg-publications.html"]
COLOR = re.compile(r"#[0-9a-fA-F]{3,8}\b|\b(?:rgb|rgba|hsl|hsla|oklch|lab|lch)\(")


class EverySkin(unittest.TestCase):
    def skins(self):
        found = sorted(p for p in (KIT / "skins").iterdir() if p.is_dir())
        self.assertTrue(found, "no skins")
        return found

    def test_each_draws_the_five_templates_and_says_what_it_is_for(self):
        for skin in self.skins():
            for name in TEMPLATES + ["main.html", "README.md"]:
                self.assertTrue((skin / name).is_file(), f"{skin.name} has no {name}")

    def test_no_skin_names_a_color_or_ships_a_brand(self):
        for skin in self.skins():
            self.assertFalse((skin / "assets" / "rg" / "tokens.css").exists(), f"{skin.name} ships tokens.css")
            self.assertFalse((skin / "assets" / "rg" / "brand").exists(), f"{skin.name} ships brand files")
            for css in skin.rglob("*.css"):
                text = re.sub(r"/\*.*?\*/", "", css.read_text(encoding="utf-8"), flags=re.S)
                self.assertIsNone(COLOR.search(text), f"{css.relative_to(KIT)} names a color")

    def test_nothing_in_a_skin_reaches_another_site(self):
        for skin in self.skins():
            for f in skin.rglob("*"):
                if f.suffix in (".css", ".html", ".js"):
                    text = f.read_text(encoding="utf-8")
                    self.assertNotRegex(text, r"@import\s+url\(\s*['\"]?https?:|<(?:link|script|img)[^>]+(?:href|src)=\"https?:", f"{f.relative_to(KIT)} fetches from elsewhere")


class TheKit(unittest.TestCase):
    def test_no_deployments_brand_and_no_private_address(self):
        for f in KIT.rglob("*"):
            if f.is_file():
                text = f.read_text(encoding="utf-8", errors="ignore")
                self.assertNotIn("xram", text, f"{f.relative_to(KIT)}")
                self.assertNotIn("northwinds.edu", text, f"{f.relative_to(KIT)}")
                # An example here is a walkthrough with stand-ins.  An invented group, in character,
                # is kept by the deployment that invented it and is never in this kit.
                self.assertNotIn("Northwinds", text, f"{f.relative_to(KIT)} names an invented institution")
        self.assertEqual(sorted(p.name for p in (KIT / "brands").iterdir()), ["default", "fernbank"])


class PhotosComeFromTheHostNotTheKit(unittest.TestCase):
    """bin/add-photos gives people their pictures in a copy, matched by id or name, and nothing else."""

    def test_people_are_matched_by_id_or_name_and_others_are_left_alone(self):
        import subprocess, tempfile, shutil
        import yaml
        kit = Path(__file__).resolve().parents[2] / "skins" / "zensical"
        with tempfile.TemporaryDirectory() as tmp:
            docs, photos = Path(tmp, "docs"), Path(tmp, "photos")
            docs.mkdir(); photos.mkdir()
            (docs / "people.md").write_text(
                "---\ntemplate: rg-people.html\nsections:\n  - title: Group\n    people:\n"
                "      - name: Dr. Ada Lovelace\n      - name: Someone Else\n        id: se\n"
                "      - name: No Picture\n      - name: Kept\n        photo: mine.jpg\n---\nBody stays.\n")
            for name in ("ada-lovelace.jpg", "se.webp", "kept.jpg"):
                (photos / name).write_bytes(b"x")
            (photos / "no-picture.png").symlink_to(photos / "kept.jpg")
            subprocess.run([sys.executable, "-I", str(kit / "bin" / "add-photos"), str(docs), str(photos)], check=True, capture_output=True)
            text = (docs / "people.md").read_text()
            meta = yaml.safe_load(text.split("---\n")[1])
            got = {p["name"]: p.get("photo") for p in meta["sections"][0]["people"]}
            self.assertEqual(got, {"Dr. Ada Lovelace": "people/ada-lovelace.jpg", "Someone Else": "people/se.webp", "No Picture": None, "Kept": "mine.jpg"})
            self.assertTrue(text.endswith("Body stays.\n"))
            self.assertEqual(sorted(x.name for x in (docs / "people").iterdir()), ["ada-lovelace.jpg", "se.webp"])

    def test_the_kit_ships_no_pictures_of_people_only_starter_hero_pictures(self):
        kit = Path(__file__).resolve().parents[2] / "skins" / "zensical"
        hero_dir = kit / "hero-images"
        pictures = [p for p in kit.rglob("*") if p.suffix.lower() in (".jpg", ".jpeg", ".webp", ".png")]
        starters = [p for p in pictures if p.parent == hero_dir]
        starter_bytes = {p.read_bytes() for p in starters}
        # The only pictures outside hero-images/ are an example's demo hero, and each
        # must be a byte-for-byte copy of a credited starter — never a new, uncredited
        # picture, and never a photograph of a person.
        for p in pictures:
            if p.parent == hero_dir:
                continue
            self.assertEqual(
                (p.name, p.parents[0].name, p.parents[1].name, p.parents[3].name),
                ("hero.webp", "assets", "docs", "examples"),
                f"{p} is not an example's demo hero (examples/*/docs/assets/hero.webp)")
            self.assertIn(
                p.read_bytes(), starter_bytes,
                f"{p} is not a copy of a starter in hero-images/, so it has no provenance")
        readme = (hero_dir / "README.md").read_text()
        for p in starters:
            self.assertIn(f"`{p.name}`", readme, f"{p.name} has no line saying where it came from")


class ASitesHeroPictureIsTheSitesAndOnlyAddsContrast(unittest.TestCase):
    """The brand says how a hero picture blends; the site names one, or none; no skin forces one."""

    KIT = Path(__file__).resolve().parents[2] / "skins" / "zensical"

    def build(self, tmp, hero_link):
        import shutil, subprocess
        shutil.copy(self.KIT / "brands" / "default" / "DESIGN.md", tmp / "DESIGN.md")
        roles = (self.KIT / "brands" / "default" / "roles.yml").read_text()
        (tmp / "roles.yml").write_text(re.sub(r"(?m)^  hero-link: .*$", f"  hero-link: {hero_link}", roles))
        return subprocess.run([sys.executable, str(self.KIT / "bin" / "build-theme"), str(tmp / "roles.yml"), "--out", str(tmp / "out")],
                              capture_output=True, text=True)

    def test_light_type_gets_a_darkening_picture(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            run = self.build(Path(d), '"{colors.sky-pale}"')
            self.assertEqual(run.returncode, 0, run.stderr)
            css = (Path(d) / "out" / "tokens.css").read_text()
            self.assertIn("--rg-hero-image-blend: multiply;", css)
            self.assertIn("--rg-hero-image-ok: 1;", css)

    def test_type_on_both_sides_of_the_band_draws_no_picture(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            run = self.build(Path(d), '"{colors.night-950}"')
            self.assertIn("no site's hero picture will be drawn", run.stdout)

    def test_skins_with_a_band_draw_only_the_sites_own_picture_and_none_unless_named(self):
        for skin in ("banner", "atlas"):
            hero = (self.KIT / "skins" / skin / "partials" / "rg" / "hero-open.html").read_text()
            self.assertIn("{%- if g.hero_image and '://' not in g.hero_image and g.hero_image[:2] != '//' %}", hero, skin)
            css = "".join(p.read_text() for p in (self.KIT / "skins" / skin / "assets" / "rg").glob("*.css"))
            self.assertIn("var(--rg-hero-image-ok, 0)", css, skin)

    def test_inner_pages_get_a_strip_of_the_sites_own_picture_and_home_keeps_its_hero(self):
        """xram 2026-12-18: "the heros look great on every page, even with a smaller header"."""
        for skin in ("banner", "atlas", "paper", "bench"):
            root = self.KIT / "skins" / skin
            strip = (root / "partials" / "rg" / "page-hero.html").read_text()
            # The site's own file only, the same rule as the home hero; a page may name another or none.
            self.assertIn("{%- if pic and pic is string and '://' not in pic and pic[:2] != '//' %}", strip, skin)
            self.assertIn("page.meta.hero_image is defined", strip, skin)
            # Decorative: no words on it, hidden from screen readers.
            self.assertIn('class="rg-page-hero" aria-hidden="true"', strip, skin)
            self.assertNotRegex(strip, r"page\.title|<h[1-6]", skin)
            self.assertIn('{% block rg_page_hero %}{% include "partials/rg/page-hero.html" %}{% endblock %}',
                          (root / "main.html").read_text(), skin)
            for home in ("rg-lab.html", "rg-core.html", "rg-collab.html"):
                self.assertIn("{% block rg_page_hero %}{% endblock %}", (root / home).read_text(), f"{skin}/{home}")


class AStarterIsTheExampleAsFilesOfTheGroupsOwn(unittest.TestCase):
    """bin/starter writes what a group clones: the example's pages and the skin in the brand, wired to each other."""

    KIT = Path(__file__).resolve().parents[2] / "skins" / "zensical"

    def run_starter(self, *arguments):
        import subprocess
        return subprocess.run([str(self.KIT / "bin" / "starter"), *arguments], capture_output=True, text=True)

    def test_it_writes_a_site_that_stands_alone(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "zensical-paper"
            run = self.run_starter("paper", str(out))
            self.assertEqual(run.returncode, 0, run.stderr)
            settings = (out / "mkdocs.yml").read_text()
            self.assertIn("  custom_dir: theme\n", settings)
            self.assertNotIn("../", settings)
            self.assertTrue((out / "theme" / "rg-lab.html").is_file())
            self.assertTrue((out / "theme" / "assets" / "rg" / "tokens.css").is_file(), "the brand is built into the theme")
            self.assertTrue((out / "docs" / "index.md").is_file())
            pages = "".join(p.read_text() for p in (out / "docs").glob("*.md")) + settings
            self.assertNotRegex(pages, r"@[ty]-\d", "every relative date is a date")
            self.assertIn("zensical serve", (out / "README.md").read_text())
            self.assertEqual((out / ".gitignore").read_text().splitlines()[0], "site/")

    def test_it_refreshes_its_own_starter_keeping_git_and_refuses_any_other_folder(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            mine, theirs = Path(d) / "mine", Path(d) / "theirs"
            self.assertEqual(self.run_starter("banner", str(mine)).returncode, 0)
            (mine / ".git").mkdir()
            (mine / ".git" / "HEAD").write_text("kept")
            (mine / "docs" / "stray.md").write_text("from an old release")
            self.assertEqual(self.run_starter("banner", str(mine)).returncode, 0)
            self.assertEqual((mine / ".git" / "HEAD").read_text(), "kept")
            self.assertFalse((mine / "docs" / "stray.md").exists(), "a refresh replaces everything but .git")
            theirs.mkdir()
            (theirs / "notes.txt").write_text("someone's work")
            run = self.run_starter("banner", str(theirs))
            self.assertNotEqual(run.returncode, 0)
            self.assertEqual([p.name for p in theirs.iterdir()], ["notes.txt"], "a folder it did not write is left alone")
