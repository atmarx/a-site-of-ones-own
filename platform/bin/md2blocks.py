#!/usr/bin/env python3
"""Turn a directory of markdown pages into WordPress block markup.

    md2blocks.py <source directory> <output directory> [--words FILE]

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

A few constructs give a page some shape, each still made of core blocks a
person could have made by hand, coloured from the theme's own palette:

- "---" on its own line is a separator.
- A link alone on a line whose text ends in "→" is a button.
- A block quote whose first line is a marker becomes a panel.  The marker
  may be followed by a title of its own:
      > [!LEAD]                      the page's opening line, set large; keep it
                                     to one sentence, or it fills a phone
      > [!TIP] / > [!NOTE]          a quiet panel with a bar down its side
      > [!IMPORTANT] / > [!WARNING]  a panel in the theme's bright accent
      > [!CARDS]                     each "- " line a card, in a grid
      > [!STEPS]                     the same, each card numbered
      > [!STEPS 3] Write it          numbered from 3, under its own title
      > [!TOPICS]                    cards showing only their titles; each
                                     card's words open when it is pointed
                                     at, tapped or reached by keyboard
      > [!FOLD] Laying it out        a Details block, closed: the title shows,
                                     the rest opens when asked.  No colour of
                                     its own, so it wears any theme
  A card's line is "**[Title](link)**  what it is", or "**Title**  what it is".
  A topic's title takes no link: it is the button that opens the words.
  A button's arrow is not part of its text: a screen reader would read it.
  The markers are GitHub's alert syntax, so the source still reads well there.

Two lines stand for blocks a plugin draws, so the page holds the block and
the plugin fills it:
    {{ roster }}     the Labmates People block
    {{ papers }}     the Labmates Papers block
    {{ news }}       WordPress's Latest Posts block: the newest three, dated,
                     each with the start of its text
Either may be followed by the block's settings as one JSON object, such as
{{ roster {"layout": "feature"} }}.  Any other "{{" line stops the build.

Pages are ordered front page first, then as the front page links to them.
An optional order.txt in the source directory, one page per line, takes
precedence; menus follow this order.

--words FILE fills in what only an institution can say.  The pages name each
such fact as a bracketed phrase, like [how to reach support], and the file
says what goes there:

    {"words": {"how to reach support": "write to webhelp@example.edu"}}

A value is one line of markdown, so it may be a link.  The name is the
phrase between the brackets, exactly.  A fact the file does not name stays
in its brackets on the page, as it does with no file at all; a name no page
uses is said, since a renamed fact is otherwise lost without a word.  A
phrase quoted as code is never filled in.  This is how an institution says
its own facts without editing the pages, so that a later release's pages
load over its copy with nothing to bring together by hand.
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
            # Square brackets in code are written as entities, so a shortcode
            # quoted in the text, such as [tplist], is shown and never run.
            code = html.escape(match.group("code")[1:-1], quote=False)
            out.append("<code>%s</code>" % code.replace("[", "&#91;").replace("]", "&#93;"))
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


_PANEL_DEFAULT_TITLE = {
    "TIP": "Tip",
    "NOTE": "Good to know",
    "IMPORTANT": "Important",
    "WARNING": "Before you go on",
}


def group(inner, attributes, classes="", style=""):
    attribute_text = " class=\"wp-block-group%s\"" % ((" " + classes) if classes else "")
    if style:
        attribute_text += " style=\"%s\"" % style
    return block("group", "<div%s>%s</div>" % (attribute_text, inner), attributes)


_PADDING = {"padding": {"top": "var:preset|spacing|30", "bottom": "var:preset|spacing|30",
                       "left": "var:preset|spacing|40", "right": "var:preset|spacing|40"}}
_PADDING_CSS = ("padding-top:var(--wp--preset--spacing--30);padding-right:var(--wp--preset--spacing--40);"
                "padding-bottom:var(--wp--preset--spacing--30);padding-left:var(--wp--preset--spacing--40)")


def panel(kind, title, lines, resolve):
    """A tip, note or warning: a group coloured from the theme's palette."""
    label = title or _PANEL_DEFAULT_TITLE[kind]
    # A heading, not a bold paragraph: it is one, and the accessibility
    # checker rightly flags a bold paragraph standing in for a heading.
    inner = block("heading", '<h3 class="wp-block-heading" style="font-size:1.25rem">%s</h3>' % inline(label, resolve),
                  {"level": 3, "style": {"typography": {"fontSize": "1.25rem"}}})
    items = []
    for line in lines + [None]:
        bullet = _BULLET.match(line) if line is not None else None
        if bullet:
            items.append(bullet.group(1))
            continue
        if items:
            inner += list_block(items, False, resolve)
            items = []
        if line is not None:
            inner += paragraph(line, resolve)
    if kind in ("TIP", "NOTE"):
        # A tint and a hairline all round.  Never a coloured bar down one
        # side: it reads as a machine's idea of emphasis.
        return group(
            inner,
            {"style": {"border": {"color": "var:preset|color|accent-3", "width": "1px"},
                       "spacing": _PADDING},
             "backgroundColor": "accent-5", "layout": {"type": "constrained"}},
            "has-border-color has-accent-5-background-color has-background",
            "border-color:var(--wp--preset--color--accent-3);border-width:1px;" + _PADDING_CSS,
        )
    return group(
        inner,
        {"style": {"spacing": _PADDING},
         "backgroundColor": "accent-1", "textColor": "contrast", "layout": {"type": "constrained"}},
        "has-contrast-color has-accent-1-background-color has-text-color has-background",
        _PADDING_CSS,
    )


def fold(title, lines, resolve):
    """A core Details block, closed: the title is its summary."""
    inner = ""
    items = []
    for line in lines + [None]:
        bullet = _BULLET.match(line) if line is not None else None
        if bullet:
            items.append(bullet.group(1))
            continue
        if items:
            inner += list_block(items, False, resolve)
            items = []
        if line is not None:
            inner += paragraph(line, resolve)
    return block("details", '<details class="wp-block-details"><summary>%s</summary>%s</details>'
                 % (inline(title, resolve), inner))


_PLUGIN_BLOCKS = {"roster": "labmates/roster", "papers": "labmates/papers", "news": "latest-posts"}
# What a block is saved with when the line gives no settings of its own.
_PLUGIN_DEFAULTS = {"news": {"postsToShow": 3, "displayPostDate": True, "displayPostContent": True,
                             "displayPostContentRadio": "excerpt", "excerptLength": 30}}
_PLUGIN_LINE = re.compile(r"^\{\{\s*(?P<name>[a-z]+)(?:\s+(?P<settings>\{.*\}))?\s*\}\}$")


def plugin_block(name, settings, fail):
    """A block a plugin draws.  Saved empty: the plugin writes what it shows."""
    if name not in _PLUGIN_BLOCKS:
        fail("'{{ %s }}' is not a block this converter knows: %s" % (name, ", ".join(sorted(_PLUGIN_BLOCKS))))
    attributes = _PLUGIN_DEFAULTS.get(name)
    if settings:
        try:
            attributes = json.loads(settings)
        except ValueError:
            fail("the settings after '{{ %s' are not one JSON object" % name)
        if not isinstance(attributes, dict):
            fail("the settings after '{{ %s' are not one JSON object" % name)
    text = json.dumps(attributes, separators=(",", ":")) + " " if attributes else ""
    return "<!-- wp:%s %s/-->" % (_PLUGIN_BLOCKS[name], text)


_CARD = re.compile(r"^\*\*(?P<head>.+?)\*\*\s*(?P<body>.*)$")
_CARD_LINK = re.compile(r"^\[(?P<text>[^\]]+)\]\((?P<href>[^)\s]+)\)$")


def card(text, number, resolve, fail, folded=False):
    match = _CARD.match(text)
    if not match:
        fail("a card's line starts with **Title** or **[Title](link)**")
    head = match.group("head")
    link = _CARD_LINK.match(head)
    if folded:
        if link:
            fail("a topic's title takes no link: it is what opens the topic")
        if not match.group("body").strip():
            fail("a topic needs words after its title: they are what opens")
    if link:
        head_html = '<a href="%s">%s</a>' % (html.escape(resolve(link.group("href")), quote=True),
                                            inline(link.group("text"), resolve))
    else:
        head_html = inline(head, resolve)
    inner = ""
    if number is not None:
        inner += block("paragraph", '<p class="has-accent-4-color has-text-color has-small-font-size">Step %d</p>' % number,
                       {"textColor": "accent-4", "fontSize": "small"})
    if folded:
        # A core Details block: the title is its summary, the words open
        # under it.  The guide's design opens it on pointing too.
        inner += block("details",
                       '<details class="wp-block-details" style="font-size:1.25rem"><summary>%s</summary>%s</details>'
                       % (head_html, block("paragraph", '<p class="has-medium-font-size">%s</p>'
                                           % inline(match.group("body").strip(), resolve), {"fontSize": "medium"})),
                       {"style": {"typography": {"fontSize": "1.25rem"}}})
    else:
        inner += block("heading", '<h3 class="wp-block-heading" style="font-size:1.25rem">%s</h3>' % head_html,
                       {"level": 3, "style": {"typography": {"fontSize": "1.25rem"}}})
    if match.group("body").strip() and not folded:
        inner += block("paragraph", '<p class="has-medium-font-size">%s</p>' % inline(match.group("body").strip(), resolve),
                       {"fontSize": "medium"})
    # The card as the guide's design draws it (examples/twentytwentyfive-guide):
    # the theme's section Style 1, a 3-pixel violet rule above, a 1.25 rem heading.
    return group(
        inner,
        {"className": "is-style-section-1",
         "style": {"border": {"top": {"color": "var:preset|color|accent-3", "width": "3px"}},
                   "spacing": {"padding": {"top": "var:preset|spacing|30", "bottom": "var:preset|spacing|30",
                                           "left": "var:preset|spacing|30", "right": "var:preset|spacing|30"}}},
         "layout": {"type": "flex", "orientation": "vertical"}},
        "is-style-section-1",
        "border-top-color:var(--wp--preset--color--accent-3);border-top-width:3px;"
        "padding-top:var(--wp--preset--spacing--30);padding-right:var(--wp--preset--spacing--30);"
        "padding-bottom:var(--wp--preset--spacing--30);padding-left:var(--wp--preset--spacing--30)",
    )


def card_grid(items, numbered, resolve, fail, first_number=1, title=None, folded=False):
    cards = "".join(card(item, (first_number + i) if numbered else None, resolve, fail, folded)
                    for i, item in enumerate(items))
    if folded:
        # "is-topics" is an Additional CSS class, as a person would type it
        # in the editor; the guide's design keys its pointing on it.
        grid = group(cards, {"className": "is-topics", "layout": {"type": "grid", "minimumColumnWidth": "14rem"}},
                     "is-topics")
    else:
        grid = group(cards, {"layout": {"type": "grid", "minimumColumnWidth": "16rem"}})
    if title:
        grid = block("heading", '<h3 class="wp-block-heading has-x-large-font-size">%s</h3>' % inline(title, resolve),
                     {"level": 3, "fontSize": "x-large"}) + grid
    return group(grid, {"align": "wide", "layout": {"type": "default"}}, "alignwide")


def separator():
    return block("separator", '<hr class="wp-block-separator has-alpha-channel-opacity"/>')


def button(text, href, resolve):
    # The arrow marks the line as a button in the source.  It is left out of
    # the button itself: a screen reader would read it aloud.
    text = text[:-1].rstrip()
    link = '<a class="wp-block-button__link wp-element-button" href="%s">%s</a>' % (
        html.escape(resolve(href), quote=True), inline(text, resolve))
    return block("buttons", '<div class="wp-block-buttons">%s</div>' % block(
        "button", '<div class="wp-block-button">%s</div>' % link))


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
_CARRIED = re.compile(r"^pictures/([a-z0-9][a-z0-9-]{0,80}\.(?:png|webp))$")
_HEADING = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")
_BULLET = re.compile(r"^[-*]\s+(.*)$")
_TASK = re.compile(r"^\[[ xX]\]\s+(.*)$")
_NUMBERED = re.compile(r"^\d+\.\s+(.*)$")
_PANEL_MARKER = re.compile(r"^\[!(?P<kind>LEAD|TIP|NOTE|IMPORTANT|WARNING|CARDS|STEPS|TOPICS|FOLD)(?:\s+(?P<first>\d+))?\]"
                           r"(?:\s+(?P<title>.*\S))?\s*$")
_BUTTON_LINE = re.compile(r"^\[(?P<text>[^\]]*→)\]\((?P<href>[^)\s]+)\)$")
_TABLE_RULE = re.compile(r"^\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?$")


def split_row(line):
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]
    return [cell.strip() for cell in line.split("|")]


_CODE_SPAN = re.compile(r"(`[^`\n]*`)")
UNFILLED = "REPLACE_WITH_"


def read_words(path):
    """An institution's own facts for the pages, as {name: what the page says}.

    One JSON object with a "words" object in it.  Every name is the phrase a
    page has in brackets; every value is one line.  A value still waiting to
    be filled in stops the build: a page would otherwise say it to everyone.
    """
    try:
        given = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ConversionError("%s could not be read as JSON: %s" % (path, error)) from None
    words = given.get("words") if isinstance(given, dict) else None
    if not isinstance(words, dict):
        raise ConversionError('%s: expected one object with a "words" object in it' % path)
    for name, value in words.items():
        if not 2 <= len(name) <= 90 or name != name.strip() or re.search(r"[\[\]`\n]", name) or name[0] in "!x ":
            raise ConversionError("%s: %r is not a name a page can have in brackets" % (path, name))
        if not isinstance(value, str) or not value.strip() or "\n" in value or len(value) > 400:
            raise ConversionError("%s: what goes in place of [%s] has to be one line of words, at most 400 characters" % (path, name))
        if UNFILLED in value:
            raise ConversionError("%s: [%s] still has %s in it.  Say what goes there, or take the name out and the page keeps its brackets" % (path, name, UNFILLED))
    return {name: value.strip() for name, value in words.items()}


def fill(markdown, words, used=None):
    """The page's markdown with each bracketed fact the institution named said in its words.

    Only a name from the file is filled in, written exactly, and never one
    that is a link's text or quoted as code.  What goes in is markdown like
    the rest of the line, and is filled in once: a value is not searched for
    names of its own.
    """
    if not words:
        return markdown
    names = re.compile(r"\[(%s)\](?![(\[:])" % "|".join(re.escape(name) for name in sorted(words, key=len, reverse=True)))

    def said(match):
        if used is not None:
            used.add(match.group(1))
        return words[match.group(1)]

    return "".join(part if number % 2 else names.sub(said, part) for number, part in enumerate(_CODE_SPAN.split(markdown)))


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
            marker = _PANEL_MARKER.match(quoted[0]) if quoted else None
            if marker and marker.group("kind") in ("CARDS", "STEPS", "TOPICS"):
                items = []
                for text in quoted[1:]:
                    item = _BULLET.match(text)
                    if not item:
                        fail("every line of a %s panel is a '- ' item" % marker.group("kind").lower())
                    items.append(item.group(1))
                if not items:
                    fail("a %s panel needs at least one '- ' item" % marker.group("kind").lower())
                first = 1
                if marker.group("first"):
                    if marker.group("kind") != "STEPS":
                        fail("only [!STEPS N] takes a starting number")
                    first = int(marker.group("first"))
                blocks.append(card_grid(items, marker.group("kind") == "STEPS", resolve, fail, first,
                                        marker.group("title"), marker.group("kind") == "TOPICS"))
            elif marker and marker.group("first"):
                fail("only [!STEPS N] takes a starting number")
            elif marker and marker.group("kind") == "FOLD":
                if not marker.group("title"):
                    fail("[!FOLD] needs a title: it is all a visitor sees until they open it")
                if len(quoted) < 2:
                    fail("[!FOLD] needs something inside it")
                blocks.append(fold(marker.group("title"), quoted[1:], resolve))
            elif marker and marker.group("kind") == "LEAD":
                if marker.group("title"):
                    fail("[!LEAD] takes no title")
                blocks.extend(block("paragraph", '<p class="has-x-large-font-size">%s</p>' % inline(text, resolve),
                                    {"fontSize": "x-large"}) for text in quoted[1:])
            elif marker:
                blocks.append(panel(marker.group("kind"), marker.group("title"), quoted[1:], resolve))
            else:
                blocks.append(quote(quoted, resolve))
            continue

        if stripped == "---":
            blocks.append(separator())
            index += 1
            continue

        match = _BUTTON_LINE.match(stripped)
        if match:
            blocks.append(button(match.group("text"), match.group("href"), resolve))
            index += 1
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

        if stripped.startswith("{{"):
            match = _PLUGIN_LINE.match(stripped)
            if not match:
                fail("a '{{' line is '{{ name }}' or '{{ name {settings} }}', alone on its line")
            blocks.append(plugin_block(match.group("name"), match.group("settings"), fail))
            index += 1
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


def build(source, output, words=None, unused=None):
    """Write the build; `words` are an institution's facts (see fill), and `unused` is given the names no page had."""
    source = Path(source)
    output = Path(output)
    used = set()
    pages = sorted(path.relative_to(source).as_posix() for path in source.rglob("*.md"))
    if not pages:
        raise ConversionError("no markdown pages under %s" % source)
    known = set(pages)
    entries = {}
    problems = []

    for relative in pages:
        resolve = make_resolver(Path(relative), known)
        try:
            title, markup, slots = convert(fill((source / relative).read_text(encoding="utf-8"), words, used), resolve)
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

    manifest, written = [], set()

    def write(entry):
        # A page never comes before the page it sits under, however the two
        # were ranked: the importer makes each page under its parent, so the
        # parent has to exist first.  A section the front page does not link
        # to is ranked by name, and "index" falls among its own pages.
        if entry["path"] in written:
            return
        if entry["parent"] is not None:
            write(entries[entry["parent"]])
        written.add(entry["path"])
        destination = output / entry["markup"]
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(entry.pop("_markup"), encoding="utf-8")
        entry["order"] = len(manifest)
        manifest.append(entry)

    for entry in sorted(entries.values(), key=lambda e: (rank.get(e["path"], len(rank)), e["path"])):
        write(entry)

    (output / "manifest.json").write_text(json.dumps({"pages": manifest}, indent=2) + "\n", encoding="utf-8")

    # A picture a page names is carried with the build, so the importer has the file as well as its
    # place.  Only from the source's own pictures/ folder, only a plain name, never a link: what the
    # file is and whether the site should take it is the importer's to decide, from the file.
    for entry in manifest:
        for slot in entry["images"]:
            named = _CARRIED.match(slot["source"])
            held = source / "pictures" / named.group(1) if named else None
            if held is not None and held.is_file() and not held.is_symlink():
                (output / "pictures").mkdir(exist_ok=True)
                (output / "pictures" / held.name).write_bytes(held.read_bytes())
    if unused is not None and words:
        unused.extend(sorted(set(words) - used))
    return manifest


def main(arguments):
    arguments, words_file = list(arguments), None
    if "--words" in arguments:
        at = arguments.index("--words")
        if at + 1 >= len(arguments):
            print("--words takes a file", file=sys.stderr)
            return 2
        words_file = arguments[at + 1]
        del arguments[at:at + 2]
    if len(arguments) != 3:
        print(__doc__.strip().split("\n\n")[1].strip(), file=sys.stderr)
        return 2
    unused = []
    try:
        words = read_words(words_file) if words_file else None
        manifest = build(arguments[1], arguments[2], words, unused)
    except ConversionError as error:
        print(error, file=sys.stderr)
        return 1
    print("%d pages written to %s" % (len(manifest), arguments[2]))
    for name in unused:
        print("note: %s says what goes in place of [%s], and no page has that in brackets.  A page may have renamed it." % (words_file, name), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
