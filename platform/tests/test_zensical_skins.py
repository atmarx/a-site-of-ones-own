"""The Zensical skins keep the promises in skins/zensical/SKINS.md that can be read without a browser."""
import sys
import re
import unittest
from pathlib import Path

KIT = Path(__file__).resolve().parents[2] / "skins" / "zensical"
TEMPLATES = ["rg-lab.html", "rg-core.html", "rg-collab.html", "rg-people.html", "rg-publications.html"]
COLOUR = re.compile(r"#[0-9a-fA-F]{3,8}\b|\b(?:rgb|rgba|hsl|hsla|oklch|lab|lch)\(")


class EverySkin(unittest.TestCase):
    def skins(self):
        found = sorted(p for p in (KIT / "skins").iterdir() if p.is_dir())
        self.assertTrue(found, "no skins")
        return found

    def test_each_draws_the_five_templates_and_says_what_it_is_for(self):
        for skin in self.skins():
            for name in TEMPLATES + ["main.html", "README.md"]:
                self.assertTrue((skin / name).is_file(), f"{skin.name} has no {name}")

    def test_no_skin_names_a_colour_or_ships_a_brand(self):
        for skin in self.skins():
            self.assertFalse((skin / "assets" / "rg" / "tokens.css").exists(), f"{skin.name} ships tokens.css")
            self.assertFalse((skin / "assets" / "rg" / "brand").exists(), f"{skin.name} ships brand files")
            for css in skin.rglob("*.css"):
                text = re.sub(r"/\*.*?\*/", "", css.read_text(encoding="utf-8"), flags=re.S)
                self.assertIsNone(COLOUR.search(text), f"{css.relative_to(KIT)} names a colour")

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

    def test_the_kit_ships_no_pictures_of_people(self):
        kit = Path(__file__).resolve().parents[2] / "skins" / "zensical"
        pictures = [p for p in kit.rglob("*") if p.suffix.lower() in (".jpg", ".jpeg", ".webp", ".png")]
        self.assertEqual(pictures, [])


class ABlendedTextureOnlyAddsContrast(unittest.TestCase):
    """A blended hero texture darkens under light type, lightens under dark, and is refused otherwise."""

    def build(self, tmp, hero_link):
        import shutil, subprocess
        kit = Path(__file__).resolve().parents[2] / "skins" / "zensical"
        shutil.copy(kit / "brands" / "default" / "DESIGN.md", tmp / "DESIGN.md")
        roles = (kit / "brands" / "default" / "roles.yml").read_text()
        roles = re.sub(r"(?m)^  hero-link: .*$", f"  hero-link: {hero_link}", roles)
        roles += "\nassets:\n  hero-texture:\n    file: t.png\n    from: test\n    blend: true\n"
        (tmp / "roles.yml").write_text(roles)
        (tmp / "t.png").write_bytes(b"\x89PNG\r\n\x1a\n")
        return subprocess.run([sys.executable, str(kit / "bin" / "build-theme"), str(tmp / "roles.yml"), "--out", str(tmp / "out")],
                              capture_output=True, text=True)

    def test_light_type_gets_a_darkening_texture(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            run = self.build(Path(d), '"{colors.sky-pale}"')
            self.assertEqual(run.returncode, 0, run.stderr)
            css = (Path(d) / "out" / "tokens.css").read_text()
            self.assertIn("mix-blend-mode: multiply;", css)
            self.assertIn("opacity: 0.3;", css)

    def test_type_on_both_sides_of_the_band_is_refused(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            run = self.build(Path(d), '"{colors.night-950}"')
            self.assertNotEqual(run.returncode, 0)
            self.assertIn("blend", run.stderr)
