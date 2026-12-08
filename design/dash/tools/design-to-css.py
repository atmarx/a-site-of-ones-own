#!/usr/bin/env python3
"""A DESIGN.md's tokens as CSS variables, for the mock beside this folder.

    python3 tools/design-to-css.py DESIGN.md > theme-neutral.css

The names are the ones the DESIGN.md command's own CSS export writes
(--color-*, --font-*, --text-*, --leading-*, --tracking-*, --font-weight-*,
--radius-*, --spacing-*), with groups flattened by hyphens, plus --rounded-*
beside --radius-*, which is the name hierloom looks for first.

This is the mock's tool, not the platform's.  It trusts the file it is given
and checks nothing; the page that ships reads its theme through the host.
"""
import sys

import yaml


def front_matter(text):
    lines = text.split("\n")
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        sys.exit("no front matter")
    return yaml.safe_load("\n".join(lines[1:lines.index("---", 1)]))


def flat(prefix, value, out):
    for key, inner in value.items():
        name = "%s-%s" % (prefix, key)
        if isinstance(inner, dict):
            flat(name, inner, out)
        else:
            out.append((name, inner))


def main():
    with open(sys.argv[1], encoding="utf-8") as handle:
        tokens = front_matter(handle.read())
    out = []
    flat("--color", tokens.get("colors") or {}, out)
    for level, face in (tokens.get("typography") or {}).items():
        for key, name in (("fontFamily", "--font"), ("fontSize", "--text"), ("lineHeight", "--leading"),
                          ("letterSpacing", "--tracking"), ("fontWeight", "--font-weight")):
            if key in face:
                out.append(("%s-%s" % (name, level), face[key]))
    for level, size in (tokens.get("rounded") or {}).items():
        out.append(("--radius-%s" % level, size))
        out.append(("--rounded-%s" % level, size))
    flat("--spacing", tokens.get("spacing") or {}, out)
    print("/* %s, from %s.  Written by tools/design-to-css.py; change the DESIGN.md, not this. */"
          % (tokens.get("name", "A theme"), sys.argv[1]))
    print(":root {")
    for name, value in out:
        print("  %s: %s;" % (name, value))
    print("}")


if __name__ == "__main__":
    main()
