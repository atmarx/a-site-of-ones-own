"""American spelling, everywhere we write: color, neighbor, license, center, gray, practice.

Asked for on 2026-12-17 and swept by hand; a day later one more was found on a page, and eleven
more in files written since.  A rule kept by remembering is kept until someone forgets, so this
reads every file the repository tracks.  A word here is one that is only ever British: "practise"
is in, "towards" is not.
"""

import re
import subprocess
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
BRITISH = re.compile(
    r"\b\w*(?:practis|colour|favour|honour|behaviour|neighbour|labour(?!ator)|licence)\w*"
    r"|\b\w*(?:organis|recognis|summaris|apologis|categoris|customis|prioritis|standardis|authoris)(?:e|ed|es|ing|ation|ations|er|ers)\b"
    r"|\b(?:grey|greys|spelt|misspelt|learnt|centre|centres|centred|cancelled|cancelling|travelled|travelling|modelled|modelling|"
    r"labelled|labelling|relabelled|judgement|whilst|amongst|programme|programmes|artefact|artefacts)\b",
    re.IGNORECASE)
# Not ours to spell: the licenses' own texts.  Not prose: pictures, archives, fonts.
LEFT_ALONE = ("LICENSES/",)
NOT_TEXT = (".png", ".webp", ".jpg", ".jpeg", ".gif", ".ico", ".zip", ".woff", ".woff2", ".ttf", ".pdf", ".svg")
# A name somebody else chose, kept as they spell it.
THEIR_WORDS = ("q-people-student-display-licence",)


class AmericanSpelling(unittest.TestCase):
    def test_no_tracked_file_holds_a_british_spelling(self):
        listed = subprocess.run(["git", "-C", str(REPO), "ls-files", "-z"], capture_output=True)
        if listed.returncode != 0 or not listed.stdout:
            self.skipTest("not a git checkout: there is no list of tracked files to read")
        found = []
        for name in listed.stdout.decode("utf-8").split("\0"):
            if not name or name.startswith(LEFT_ALONE) or name.lower().endswith(NOT_TEXT) or name == "platform/tests/test_american_spelling.py":
                continue
            try:
                text = (REPO / name).read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            for word in THEIR_WORDS:
                text = text.replace(word, "")
            for at, line in enumerate(text.splitlines(), 1):
                for met in BRITISH.finditer(line):
                    found.append("%s:%d: %s" % (name, at, met.group(0)))
        self.assertEqual(found, [], "\n" + "\n".join(found[:40]))

    def test_the_list_knows_a_british_word_from_an_american_one(self):
        for word in ("practise", "Practised", "colours", "neighbour", "licence", "grey", "organised", "centre", "labelled", "spelt"):
            self.assertRegex(word, BRITISH)
        for word in ("practice", "laboratory", "labor", "organism", "organization", "center", "towards", "greyhound", "aria-labelledby", "prioritize"):
            self.assertIsNone(BRITISH.fullmatch(word) if "-" not in word else BRITISH.search(word), word)


if __name__ == "__main__":
    unittest.main()
