"""An institution's DESIGN.md, read for the host: its brand colours and nothing else.

A DESIGN.md is a brand office's file.  Somebody without root writes it, the
hosting team copies it in, and what it says ends up on the desk in front of
everyone.  So the host reads it once, as root, keeps only what passes, and
writes the result where only root writes.  The desk reads that result and
never the file.

What is taken, in this first cut:

  - the design's name;
  - seven brand colours from the front matter's `colors`, and the same seven
    under `colors.dark`.

What is never taken:

  - anything outside the front matter.  The prose under it is for people.
  - the status colours, `error` and `warning`.  An institution chooses its
    brand.  It does not get to make "on hold" or a failed backup the colour
    of the paper.  They stay the host's, and a surface they cannot be read
    on is refused.
  - type, spacing and radii.  A named font is either a file the overlay
    brings or a call to somebody else's server from every visitor's browser,
    and the platform makes no such call anywhere.  Until an overlay can
    bring the files, the desk keeps its own type.
  - anything from `components`.

Each value kept has the shape of its kind: a colour is `#` and six hex
digits, and nothing else is a colour here.  That alone keeps `url(`, a
brace or a semicolon out of the stylesheet this becomes.  A value that does
not pass is dropped and said, and the host's own stands in its place.

A pair that cannot be read is dropped as a pair: words on their ground need
a contrast of 4.5 to 1, which is what the accessibility guidelines ask of
body text.  `primary` is a ground under `on-primary` and it is also words:
the desk draws every link, every fold's "more" and its quiet buttons in it,
on the surface.  So it is measured both ways.  A design that passed only the
first could make every link on the desk the colour of the paper.

Dropping one colour puts the host's own in its place, which changes what its
partner is read against.  So the pairs are measured again until a whole pass
drops nothing.

This is not the mock's converter (design/dash/tools/design-to-css.py), which
trusts its file and checks nothing.
"""

import hashlib
import json
import os
import re
from pathlib import Path

DESIGN_FILE = Path("/etc/research-web-hosting-design.json")
# The desk's own theme, beside the tools.  What a design does not give, or gives wrongly, stays as this has it.
OWN_THEME = Path(__file__).resolve().parent.parent / "desk" / "theme.css"

LARGEST = 256 * 1024
COLOUR = re.compile(r"\A#[0-9a-fA-F]{6}\Z")
NAME = re.compile(r"\A[A-Za-z0-9][A-Za-z0-9 .&'-]{0,59}\Z")
BRAND = ("primary", "on-primary", "secondary", "tertiary", "surface", "on-surface", "outline-variant")
STATUS = ("error", "warning")
# Words, and the ground they are read on.  `primary` is in it twice: as the
# ground of a button, and as the words of a link.
PAIRS = (("on-primary", "primary"), ("on-surface", "surface"), ("primary", "surface"))
READABLE = 4.5


class Unreadable(Exception):
    """The file is not a DESIGN.md this can read at all."""


def front_matter(text):
    """The lines between the first two `---` lines.  Everything after them is prose, and is not looked at."""
    lines = text.replace("\r\n", "\n").split("\n")
    if not lines or lines[0].strip() != "---":
        raise Unreadable("the file does not start with front matter (a line of three hyphens)")
    for number, line in enumerate(lines[1:], 1):
        if line.strip() == "---":
            return lines[1:number]
    raise Unreadable("the front matter has no closing line of three hyphens")


def scalar(text):
    """One value as written: quoted or bare, with a comment after it left off.  None for anything else."""
    text = text.strip()
    quoted = re.match(r"""\A(["'])(.*?)\1\s*(#.*)?\Z""", text)
    if quoted:
        return quoted.group(2)
    text = re.sub(r"\s+#.*\Z", "", text)
    return text if text and text[0] not in "\"'[{|>&*!" else None


def given(lines):
    """What the front matter says of its name and its colours: (name or None, {colour: value}, {dark colour: value}).

    Not a YAML reader.  It follows two levels of indentation under `colors`
    and reads nothing else, so there is nothing in the rest of the file for
    it to misread.
    """
    name, light, dark = None, {}, {}
    section = inner = None
    base = deeper = None
    for raw in lines:
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        key, colon, value = raw.strip().partition(":")
        if not colon:
            continue
        key = key.strip().strip("\"'")
        if indent == 0:
            section, inner, base, deeper = key, None, None, None
            if key == "name":
                name = scalar(value)
            continue
        if section != "colors":
            continue
        base = indent if base is None else base
        if indent == base:
            inner, deeper = (key, None) if not value.strip() else (None, None)
            if value.strip():
                light[key] = scalar(value)
        elif indent > base and inner == "dark":
            deeper = indent if deeper is None else deeper
            if indent == deeper and value.strip():
                dark[key] = scalar(value)
    return name, light, dark


def own_colours(path=None):
    """The desk's own colours, from its own stylesheet: ({name: value}, {dark name: value})."""
    text = Path(path or OWN_THEME).read_text(encoding="utf-8")
    light, dark = {}, {}
    for key, value in re.findall(r"--color-([a-z-]+):\s*(#[0-9a-fA-F]{6})\s*;", text):
        if key.startswith("dark-"):
            dark[key[5:]] = value.lower()
        else:
            light[key] = value.lower()
    return light, dark


def luminance(colour):
    parts = [int(colour[index:index + 2], 16) / 255 for index in (1, 3, 5)]
    red, green, blue = [part / 12.92 if part <= 0.04045 else ((part + 0.055) / 1.055) ** 2.4 for part in parts]
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(one, other):
    lighter, darker = sorted((luminance(one), luminance(other)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


def judged(asked, own, said, which):
    """The colours of one palette that are kept, each in the shape of one and each pair readable."""
    kept = {}
    for key in sorted(asked):
        value = asked[key]
        if key in STATUS:
            said.append("%s%s is the host's to set, and was not taken" % (which, key))
        elif key not in BRAND:
            said.append("%s%s is not a colour this reads, and was not taken" % (which, plain(key)))
        elif not isinstance(value, str) or not COLOUR.match(value):
            said.append("%s%s is not a colour written as # and six digits, and was not taken" % (which, key))
        else:
            kept[key] = value.lower()
    # Each drop puts the host's own colour where the file's was, so what is left is measured again.
    # It ends: every pass that goes round again has dropped something, and there are seven colours.
    dropped = True
    while dropped:
        dropped = False
        # The host's own status colours are read on the surface.  A surface they cannot be read on is not taken.
        # This is asked first: such a surface is at fault by itself, and nothing else should fall for being read on it.
        if "surface" in kept:
            for status in STATUS:
                if status in own and contrast(own[status], kept["surface"]) < READABLE:
                    said.append("%ssurface was not taken, and %son-surface with it: the host's colour for \"%s\" could not be read on it (%.1f to 1)"
                                % (which, which, status, contrast(own[status], kept["surface"])))
                    kept.pop("surface", None)
                    kept.pop("on-surface", None)
                    break
        for words, ground in PAIRS:
            if words not in kept and ground not in kept:
                continue
            pair = (kept.get(words, own.get(words)), kept.get(ground, own.get(ground)))
            if None in pair:
                continue
            measured = contrast(*pair)
            if measured < READABLE:
                said.append("%s%s on %s%s has a contrast of %.1f to 1, and words need %.1f: neither was taken"
                            % (which, words, which, ground, measured, READABLE))
                kept.pop(words, None)
                kept.pop(ground, None)
                dropped = True
    return kept


def plain(key):
    return key if re.match(r"\A[a-z0-9-]{1,40}\Z", key or "") else "one with a name that is not a plain one"


def read(text, own=None):
    """Read a DESIGN.md's text.  Returns ({"name", "colors", "dark"}, [what was dropped and why]).

    Raises Unreadable if it has no front matter at all.
    """
    own_light, own_dark = own if own is not None else own_colours()
    name, light, dark = given(front_matter(text))
    said = []
    if name is not None and not NAME.match(name):
        said.append("the design's name is not a plain one, and was not taken")
        name = None
    design = {"name": name or "", "colors": judged(light, own_light, said, ""), "dark": judged(dark, own_dark, said, "dark ")}
    return design, said


def load(path=None):
    """What the host has kept of a design, or None if it has none.  Believed only in the shape this writes."""
    try:
        with open(str(path or DESIGN_FILE), "rb") as handle:
            if os.fstat(handle.fileno()).st_uid != 0 and os.geteuid() == 0:
                return None
            data = json.loads(handle.read(LARGEST).decode("utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    kept = {"name": data.get("name") if isinstance(data.get("name"), str) and NAME.match(data.get("name")) else "",
            "colors": {}, "dark": {}, "source": {}}
    for which in ("colors", "dark"):
        for key, value in (data.get(which) if isinstance(data.get(which), dict) else {}).items():
            if key in BRAND and isinstance(value, str) and COLOUR.match(value):
                kept[which][key] = value.lower()
    source = data.get("source") if isinstance(data.get("source"), dict) else {}
    if isinstance(source.get("sha256"), str) and re.match(r"\A[0-9a-f]{64}\Z", source["sha256"]):
        kept["source"]["sha256"] = source["sha256"]
    if isinstance(source.get("file"), str) and re.match(r"\A[A-Za-z0-9._-]{1,80}\Z", source["file"]):
        kept["source"]["file"] = source["file"]
    return kept


def css(design):
    """The stylesheet a kept design becomes: the desk's own variables, set again, and nothing else."""
    lines = ["/* %s, as the host kept it.  Written by the host from the institution's DESIGN.md; change that file, not this. */"
             % (design.get("name") or "The institution's design"), ":root {"]
    for prefix, which in (("", "colors"), ("dark-", "dark")):
        for key in BRAND:
            value = design.get(which, {}).get(key)
            if isinstance(value, str) and COLOUR.match(value):
                lines.append("  --color-%s%s: %s;" % (prefix, key, value.lower()))
    lines.append("}")
    return "\n".join(lines) + "\n"


def print_of(raw):
    return hashlib.sha256(raw).hexdigest()
