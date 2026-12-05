#!/usr/bin/env python3
"""Turn a directory of markdown pages into WordPress block markup.

    md2blocks.py <source directory> <output directory>

Markdown stays the source of truth; the site is a rendering of it.  Every
construct becomes the block a person would have made by hand in the editor,
so a faculty member who opens a generated page sees ordinary paragraphs,
headings, lists, quotes and tables, and can edit any of them.

The output directory receives one .html file of block markup per page and a
manifest.json describing the page tree, for the importer to walk.

Standard library only, on purpose: this runs on the web host, and the web
host should not need a package manager to publish a page.

Supported, because it is what the pages use: one "# Title" per file, "##"
to "####" headings, paragraphs, flat bulleted and numbered lists, task
lists, block quotes, pipe tables, images on their own line, and inline bold,
italic, code and links.  Anything else stops the build with the file and
line, rather than guessing.

Pages are ordered front page first, then as the front page links to them.
An optional order.txt in the source directory, one page per line, takes
precedence; menus follow this order.
"""

import html
import json
import posixpath
import re
import sys
from pathlib import Path


class ConversionError(Exception):
    pass


# ---------------------------------------------------------------- inline --

_INLINE = re.compile(
    r"(?P<code>`[^`]+`)"
    r"|(?P<image>!\[[^\]]*\]\([^)\s]+\))"
    r"|(?P<link>\[(?P<link_text>[^\]]+)\]\((?P<link_href>[^)\s]+)\))"
    r"|(?P<bold>\*\*(?P<bold_text>.+?)\*\*)"
    r"|(?P<italic>(?<![\w*])\*(?P<italic_text>[^*\s](?:[^*]*[^*\s])?)\*(?![\w*]))"
)


def inline(text, resolve):
    """Convert inline markdown to HTML.  `resolve` rewrites link targets."""
    out = []
    position = 0
    for match in _INLINE.finditer(text):
        out.append(html.escape(text[position:match.start()], quote=False))
        if match.group("code"):
            out.append("<code>%s</code>" % html.escape(match.group("code")[1:-1], quote=False))
        elif match.group("image"):
            raise ConversionError("an image must sit on a line of its own")
        elif match.group("link"):
            out.append('<a href="%s">%s</a>' % (
                html.escape(resolve(match.group("link_href")), quote=True),
                inline(match.group("link_text"), resolve),
            ))
        elif match.group("bold"):
            out.append("<strong>%s</strong>" % inline(match.group("bold_text"), resolve))
        elif match.group("italic"):
            out.append("<em>%s</em>" % inline(match.group("italic_text"), resolve))
        position = match.end()
    out.append(html.escape(text[position:], quote=False))
    return "".join(out)


# ---------------------------------------------------------------- blocks --

def block(name, inner, attributes=None):
    opening = "<!-- wp:%s -->" % name
    if attributes:
        opening = "<!-- wp:%s %s -->" % (name, json.dumps(attributes, separators=(",", ":")))
    return "%s\n%s\n<!-- /wp:%s -->" % (opening, inner, name)


def paragraph(text, resolve):
    return block("paragraph", "<p>%s</p>" % inline(text, resolve))


def heading(level, text, resolve):
    inner = '<h%d class="wp-block-heading">%s</h%d>' % (level, inline(text, resolve), level)
    return block("heading", inner, None if level == 2 else {"level": level})


def list_block(items, ordered, resolve):
    tag = "ol" if ordered else "ul"
    rendered = "".join(
        "<!-- wp:list-item -->\n<li>%s</li>\n<!-- /wp:list-item -->" % inline(item, resolve)
        for item in items
    )
    inner = '<%s class="wp-block-list">%s</%s>' % (tag, rendered, tag)
    return block("list", inner, {"ordered": True} if ordered else None)


def quote(lines, resolve):
    paragraphs = "".join(paragraph(line, resolve) for line in lines)
    return block("quote", '<blockquote class="wp-block-quote">%s</blockquote>' % paragraphs)


def table(header, rows, resolve):
    head = "".join("<th>%s</th>" % inline(cell, resolve) for cell in header)
    body = "".join(
        "<tr>%s</tr>" % "".join("<td>%s</td>" % inline(cell, resolve) for cell in row)
        for row in rows
    )
    inner = (
        '<figure class="wp-block-table"><table class="has-fixed-layout">'
        "<thead><tr>%s</tr></thead><tbody>%s</tbody></table></figure>" % (head, body)
    )
    return block("table", inner)


def image_slot(alt, source):
    """An image is not converted here: the importer has to upload the file and
    learn its attachment number first.  The slot records what goes where."""
    return {"alt": alt, "source": source}


_IMAGE_LINE = re.compile(r"^!\[(?P<alt>[^\]]*)\]\((?P<source>[^)\s]+)\)$")
_HEADING = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")
_BULLET = re.compile(r"^[-*]\s+(.*)$")
_TASK = re.compile(r"^\[[ xX]\]\s+(.*)$")
_NUMBERED = re.compile(r"^\d+\.\s+(.*)$")
_TABLE_RULE = re.compile(r"^\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?$")


def split_row(line):
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]
    return [cell.strip() for cell in line.split("|")]


def convert(markdown, resolve):
    """Return (title, block markup, image slots) for one page."""
    lines = markdown.splitlines()
    blocks = []
    slots = []
    title = None
    index = 0

    def fail(message):
        raise ConversionError("line %d: %s" % (index + 1, message))

    while index < len(lines):
        line = lines[index]
        stripped = line.strip()

        if not stripped:
            index += 1
            continue

        if line.startswith((" ", "\t")):
            fail("indented text is not supported (nested lists and code blocks are not used here)")
        if stripped.startswith("```") or stripped.startswith("<"):
            fail("code fences and raw HTML are not supported")

        match = _HEADING.match(stripped)
        if match:
            level = len(match.group(1))
            if level == 1:
                if title is not None:
                    fail("a page has exactly one '# Title'")
                title = match.group(2)
            elif level > 4:
                fail("headings deeper than #### are not supported")
            else:
                blocks.append(heading(level, match.group(2), resolve))
            index += 1
            continue

        match = _IMAGE_LINE.match(stripped)
        if match:
            if not match.group("alt").strip():
                fail("every image needs alt text")
            slots.append(image_slot(match.group("alt"), match.group("source")))
            blocks.append("<!-- sooo:image %d -->" % (len(slots) - 1))
            index += 1
            continue

        if stripped.startswith(">"):
            quoted = []
            while index < len(lines) and lines[index].strip().startswith(">"):
                text = lines[index].strip()[1:].strip()
                if text:
                    quoted.append(text)
                index += 1
            blocks.append(quote(quoted, resolve))
            continue

        if stripped.startswith("|"):
            if index + 1 >= len(lines) or not _TABLE_RULE.match(lines[index + 1].strip()):
                fail("a table needs a header row followed by a |---| rule")
            header = split_row(stripped)
            index += 2
            rows = []
            while index < len(lines) and lines[index].strip().startswith("|"):
                row = split_row(lines[index])
                if len(row) != len(header):
                    fail("table row has %d cells, header has %d" % (len(row), len(header)))
                rows.append(row)
                index += 1
            blocks.append(table(header, rows, resolve))
            continue

        bullet = _BULLET.match(stripped)
        numbered = _NUMBERED.match(stripped)
        if bullet or numbered:
            pattern = _BULLET if bullet else _NUMBERED
            items = []
            while index < len(lines):
                item = pattern.match(lines[index].strip())
                if not item or lines[index].startswith((" ", "\t")):
                    break
                text = item.group(1)
                task = _TASK.match(text)
                items.append(task.group(1) if task else text)
                index += 1
            blocks.append(list_block(items, bool(numbered), resolve))
            continue

        # One paragraph per line is the house convention, so a line is a paragraph.
        blocks.append(paragraph(stripped, resolve))
        index += 1

    if title is None:
        raise ConversionError("the page has no '# Title'")
    return title, "\n\n".join(blocks) + "\n", slots


# ------------------------------------------------------------------ tree --

def url_path(relative):
    """guide/how-it-works/themes.md -> how-it-works/themes ; index.md -> ''"""
    parts = list(Path(relative).with_suffix("").parts)
    if parts[-1] == "index":
        parts.pop()
    return "/".join(parts)


def make_resolver(page_relative, known_pages):
    here = posixpath.dirname(page_relative.as_posix())

    def resolve(target):
        if re.match(r"^[a-z][a-z0-9+.-]*:", target) or target.startswith(("#", "/")):
            return target
        path, _, fragment = target.partition("#")
        if not path.endswith(".md"):
            raise ConversionError("relative link is not to a page: %s" % target)
        joined = posixpath.normpath(posixpath.join(here, path))
        if joined not in known_pages:
            raise ConversionError("link to a page that does not exist: %s" % target)
        destination = "/" + url_path(joined)
        if not destination.endswith("/"):
            destination += "/"
        return destination + ("#" + fragment if fragment else "")

    return resolve


def reading_order(source, pages):
    """Order pages: the front page first, then as order.txt lists them if it
    exists, then the way the front page introduces them, then by name."""
    order = {"index.md": 0}
    listing = source / "order.txt"
    if listing.exists():
        for line in listing.read_text(encoding="utf-8").splitlines():
            name = line.strip()
            if not name or name.startswith("#"):
                continue
            if name not in pages:
                raise ConversionError("order.txt names a page that does not exist: %s" % name)
            order.setdefault(name, len(order))
    front = source / "index.md"
    if front.exists():
        for target in re.findall(r"\]\(([^)\s#]+\.md)", front.read_text(encoding="utf-8")):
            order.setdefault(posixpath.normpath(target), len(order))
    return sorted(pages, key=lambda page: (order.get(page, len(order)), page))


def build(source, output):
    source = Path(source)
    output = Path(output)
    pages = sorted(path.relative_to(source).as_posix() for path in source.rglob("*.md"))
    if not pages:
        raise ConversionError("no markdown pages under %s" % source)
    known = set(pages)
    entries = {}
    problems = []

    for relative in pages:
        resolve = make_resolver(Path(relative), known)
        try:
            title, markup, slots = convert((source / relative).read_text(encoding="utf-8"), resolve)
        except ConversionError as error:
            problems.append("%s: %s" % (relative, error))
            continue
        path = url_path(relative)
        entries[path] = {
            "path": path,
            "slug": path.rsplit("/", 1)[-1] if path else "",
            "parent": path.rsplit("/", 1)[0] if "/" in path else None,
            "title": title,
            "source": relative,
            "markup": (path or "index") + ".html",
            "front_page": path == "",
            "images": slots,
            "generated": False,
            "_markup": markup,
        }

    if problems:
        raise ConversionError("\n".join(problems))

    # A folder with no index.md still needs a page for its children to hang
    # from.  Give it one that lists them; an index.md written later replaces it.
    for path in sorted(entries):
        parent = entries[path]["parent"]
        while parent and parent not in entries:
            entries[parent] = {
                "path": parent,
                "slug": parent.rsplit("/", 1)[-1],
                "parent": parent.rsplit("/", 1)[0] if "/" in parent else None,
                "title": parent.rsplit("/", 1)[-1].replace("-", " ").capitalize(),
                "source": None,
                "markup": parent + ".html",
                "front_page": False,
                "images": [],
                "generated": True,
                "_markup": None,
            }
            parent = entries[parent]["parent"]

    ordered_sources = reading_order(source, pages)
    rank = {url_path(relative): position for position, relative in enumerate(ordered_sources)}
    for entry in entries.values():
        if entry["generated"]:
            children = [e for e in entries.values() if e["parent"] == entry["path"]]
            children.sort(key=lambda e: rank.get(e["path"], len(rank)))
            links = ["[%s](/%s/)" % (child["title"], child["path"]) for child in children]
            entry["_markup"] = list_block(links, False, lambda target: target) + "\n"
            rank[entry["path"]] = min(rank.get(child["path"], len(rank)) for child in children)

    manifest = []
    for entry in sorted(entries.values(), key=lambda e: (rank.get(e["path"], len(rank)), e["path"])):
        destination = output / entry["markup"]
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(entry.pop("_markup"), encoding="utf-8")
        entry["order"] = len(manifest)
        manifest.append(entry)

    (output / "manifest.json").write_text(json.dumps({"pages": manifest}, indent=2) + "\n", encoding="utf-8")
    return manifest


def main(arguments):
    if len(arguments) != 3:
        print(__doc__.strip().split("\n\n")[1].strip(), file=sys.stderr)
        return 2
    try:
        manifest = build(arguments[1], arguments[2])
    except ConversionError as error:
        print(error, file=sys.stderr)
        return 1
    print("%d pages written to %s" % (len(manifest), arguments[2]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
