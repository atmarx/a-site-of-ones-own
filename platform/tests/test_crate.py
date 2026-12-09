"""ro-crate-metadata.json: what a copy says of itself to a program, and what it must never say."""

import datetime
import inspect
import json
import sys
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLATFORM / "bin"))
import crate  # noqa: E402

BEGUN = datetime.datetime(2026, 12, 5, 9, 30, 0)
DONE = datetime.datetime(2026, 12, 5, 9, 30, 41)
PARTS = [("READ-ME-FIRST.txt", "For a person.", "text/plain", 2100),
         ("pages/", "Every page.", None, None),
         ("content.xml", "WordPress's own export.", "application/xml", 81234),
         ("uploads/", "Every upload.", None, None)]


def describe(**more):
    given = dict(domain="alpha.example.test", kind="wordpress", started=BEGUN, ended=DONE, parts=PARTS, tool="site-export",
                 version="0.2.3", title="The Alpha Group")
    given.update(more)
    return crate.describe(**given)


def things(described):
    return {thing["@id"]: thing for thing in described["@graph"]}


class WhatItIs(unittest.TestCase):
    def test_it_is_an_ro_crate_by_the_specifications_own_rules(self):
        described = describe()
        found = things(described)
        self.assertEqual(described["@context"][0], "https://w3id.org/ro/crate/1.2/context")
        self.assertEqual(found["ro-crate-metadata.json"], {"@id": "ro-crate-metadata.json", "@type": "CreativeWork",
                                                           "about": {"@id": "./"}, "conformsTo": {"@id": "https://w3id.org/ro/crate/1.2"}})
        root = found["./"]
        self.assertEqual((root["@type"], root["datePublished"]), ("Dataset", "2026-12-05"))
        self.assertIn("alpha.example.test", root["name"])
        self.assertTrue(root["description"])

    def test_every_part_is_listed_and_said_to_be_what_it_is(self):
        found = things(describe())
        self.assertEqual(found["./"]["hasPart"], [{"@id": name} for name, _, _, _ in PARTS])
        self.assertEqual(found["content.xml"], {"@id": "content.xml", "@type": "File", "name": "content.xml",
                                                "description": "WordPress's own export.", "encodingFormat": "application/xml",
                                                "contentSize": "81234"})
        self.assertEqual(found["uploads/"], {"@id": "uploads/", "@type": "Dataset", "name": "uploads", "description": "Every upload."})

    def test_it_is_flat_and_every_pointer_points_at_something_in_it(self):
        described = describe(asked_by="pi@example.test", owner="owner@example.test")
        found = things(described)
        self.assertEqual(len(found), len(described["@graph"]))          # no two things share a name
        outside = {"https://w3id.org/ro/crate/1.2"}
        for thing in described["@graph"]:
            self.assertIn("@type", thing)
            for key, value in thing.items():
                for one in value if isinstance(value, list) else [value]:
                    if isinstance(one, dict):
                        self.assertEqual(list(one), ["@id"], (thing["@id"], key))
                        self.assertIn(one["@id"], set(found) | outside, (thing["@id"], key))
                    else:
                        self.assertIsInstance(one, str)
        # And everything in it is reached from the top.
        reached, waiting = set(), ["ro-crate-metadata.json"]
        while waiting:
            name = waiting.pop()
            if name in reached or name not in found:
                continue
            reached.add(name)
            for value in found[name].values():
                waiting += [one["@id"] for one in (value if isinstance(value, list) else [value]) if isinstance(one, dict)]
        self.assertEqual(reached, set(found))

    def test_the_words_borrowed_from_prov_are_declared(self):
        extra = describe()["@context"][1]
        self.assertEqual(extra["wasAttributedTo"], "http://www.w3.org/ns/prov#wasAttributedTo")
        self.assertEqual(extra["actedOnBehalfOf"], "http://www.w3.org/ns/prov#actedOnBehalfOf")

    def test_the_site_is_what_the_copy_is_about_and_its_title_is_only_text(self):
        found = things(describe(title="The\x00 Alpha\n\n  Group " + "x" * 500))
        site = found["https://alpha.example.test/"]
        self.assertEqual(found["./"]["about"], {"@id": site["@id"]})
        self.assertEqual((site["@type"], site["url"]), ("WebSite", "https://alpha.example.test/"))
        self.assertTrue(site["name"].startswith("The Alpha Group x"))
        self.assertEqual(len(site["name"]), 200)
        self.assertEqual(things(describe(title=" \n"))["https://alpha.example.test/"]["name"], "alpha.example.test")
        self.assertIn("files", things(describe(kind="static"))["https://alpha.example.test/"]["description"])


class WhoMadeIt(unittest.TestCase):
    def test_what_made_it_when_and_from_what(self):
        found = things(describe())
        made = found["#copy-made"]
        self.assertEqual((made["@type"], made["startTime"], made["endTime"]),
                         ("CreateAction", "2026-12-05T09:30:00+00:00", "2026-12-05T09:30:41+00:00"))
        self.assertEqual((made["instrument"], made["object"], made["result"]),
                         ({"@id": "#tool"}, {"@id": "https://alpha.example.test/"}, {"@id": "./"}))
        self.assertEqual((found["#tool"]["@type"], found["#tool"]["name"], found["#tool"]["version"]),
                         ("SoftwareApplication", "site-export", "0.2.3"))
        self.assertEqual(found["./"]["mentions"], {"@id": "#copy-made"})
        self.assertNotIn("version", things(describe(version=""))["#tool"])

    def test_the_tool_has_an_address_only_where_the_institution_gave_one(self):
        self.assertNotIn("url", things(describe())["#tool"])
        self.assertEqual(things(describe(tool_at="https://research.example.edu/web-hosting"))["#tool"]["url"],
                         "https://research.example.edu/web-hosting")
        self.assertNotIn("github", Path(crate.__file__).read_text(encoding="utf-8").lower())      # and has none of its own
        for wrong in ("http://research.example.edu/", "https://user:pw@example.edu/", "https://example.edu/a b",
                      "javascript:alert(1)", "https://example.edu/" + "a" * 200, 7):
            with self.assertRaises(ValueError, msg=str(wrong)):
                describe(tool_at=wrong)

    def test_with_nobody_asking_it_is_the_hosting_teams_own_act(self):
        found = things(describe())
        self.assertEqual(found["#copy-made"]["agent"], {"@id": "#hosting-team"})
        self.assertNotIn("participant", found["#copy-made"])
        self.assertEqual([thing for thing in found.values() if thing["@type"] == "Person"], [])

    def test_a_person_who_asked_is_the_one_who_made_it_and_the_hosting_team_carried_it_out(self):
        found = things(describe(asked_by="pi@example.test"))
        self.assertEqual(found["#copy-made"]["agent"], {"@id": "mailto:pi@example.test"})
        self.assertEqual(found["#copy-made"]["participant"], {"@id": "#hosting-team"})
        self.assertEqual(found["#hosting-team"]["actedOnBehalfOf"], {"@id": "mailto:pi@example.test"})
        self.assertNotIn("actedOnBehalfOf", things(describe())["#hosting-team"])
        self.assertEqual(found["mailto:pi@example.test"], {"@id": "mailto:pi@example.test", "@type": "Person", "name": "pi@example.test",
                                                           "email": "pi@example.test"})


class WhoseItIs(unittest.TestCase):
    def test_the_owner_on_record_is_who_the_site_is_attributed_to(self):
        found = things(describe(owner="pi@example.test"))
        self.assertEqual(found["https://alpha.example.test/"]["wasAttributedTo"], {"@id": "mailto:pi@example.test"})
        self.assertEqual(found["#copy-made"]["agent"], {"@id": "#hosting-team"})        # owning it is not having asked

    def test_with_no_owner_on_record_nothing_is_said(self):
        found = things(describe())
        self.assertNotIn("wasAttributedTo", found["https://alpha.example.test/"])

    def test_an_owner_who_also_asked_is_one_person_in_it(self):
        described = describe(owner="pi@example.test", asked_by="pi@example.test")
        self.assertEqual(len([thing for thing in described["@graph"] if thing["@type"] == "Person"]), 1)

    def test_it_never_states_a_licence_or_a_right_and_cannot_be_given_one(self):
        described = describe(owner="pi@example.test", asked_by="other@example.test")
        for thing in described["@graph"]:
            for word in crate.NEVER_WRITTEN:
                self.assertNotIn(word, thing, thing["@id"])
        accepted = set(inspect.signature(crate.describe).parameters)
        self.assertEqual(accepted & set(crate.NEVER_WRITTEN), set())
        self.assertEqual(accepted, {"domain", "kind", "started", "ended", "parts", "tool", "version", "title", "asked_by", "owner",
                                    "tool_at"})
        self.assertIn("No licence is stated", things(described)["./"]["description"])


class WhatItRefuses(unittest.TestCase):
    def test_anything_not_in_the_shape_expected(self):
        for wrong in (dict(domain="Alpha.Example.Test"), dict(domain="a/../b"), dict(kind="other"),
                      dict(owner="not an address"), dict(asked_by="PI@example.test"), dict(asked_by=7),
                      dict(parts=[("../etc/passwd", "x", None, None)]), dict(parts=[("a/b", "x", None, None)]),
                      dict(parts=[("ro-crate-metadata.json", "x", None, None)]), dict(parts=[("", "x", None, None)])):
            with self.assertRaises(ValueError, msg=str(wrong)):
                describe(**wrong)

    def test_a_size_that_is_not_a_count_is_left_out(self):
        found = things(describe(parts=[("a.txt", "x", "text/plain", -1), ("b.txt", "x", "text/plain", True), ("c.txt", "x", None, 0)]))
        self.assertNotIn("contentSize", found["a.txt"])
        self.assertNotIn("contentSize", found["b.txt"])
        self.assertEqual(found["c.txt"]["contentSize"], "0")


class AsAFile(unittest.TestCase):
    def test_it_is_json_any_program_reads_and_the_same_every_time(self):
        text = crate.written(describe(owner="pi@example.test"))
        self.assertEqual(json.loads(text), describe(owner="pi@example.test"))
        self.assertEqual(text, crate.written(describe(owner="pi@example.test")))
        self.assertTrue(text.endswith("}\n"))
        self.assertLess(text.index('"@context"'), text.index('"@graph"'))


if __name__ == "__main__":
    unittest.main()
