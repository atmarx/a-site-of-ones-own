"""The Zensical skins keep the promises in skins/zensical/SKINS.md that can be read without a browser."""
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
