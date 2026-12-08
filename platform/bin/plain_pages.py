"""Turn a page as WordPress drew it into files a person can read anywhere.

A take-away copy holds every page twice over: once in WordPress's own export
format, which only another WordPress can read, and once here, as an HTML file
any browser opens and a Markdown file any text editor opens.  This module
makes the second kind.  It reads and writes text and touches no file.

What it is handed was drawn by the site's own code, so it is a stranger's
text.  Nothing is copied across as it came.  The page is read into a small
tree holding only the kinds of thing listed below, and both files are written
out again from that tree and from nothing else:

  - a short list of elements: headings, paragraphs, lists, links, pictures,
    tables, quotations, and the few marks that go inside a line;
  - of everything an element carried, only a link's address, a picture's
    address, description and size, a table cell's span and a list's first
    number;
  - an address only if it is an ordinary web, mail or telephone one.

So a script, a style sheet, a frame, a form, anything that runs when a page
is opened or a pointer moves, and an address that is really a program all
have nowhere to be.  A form or something shown from another site is replaced
by a sentence saying it was there.

Markdown covers less than HTML.  A table with merged cells, or with a list
inside a cell, is written as well as Markdown can and the result says the
HTML file has it whole.

Used by site-export.
"""

import html
import json
import re
from html.parser import HTMLParser
from urllib.parse import urljoin

# What an element may keep of what it carried.  Everything else is dropped.
KEPT = {
    "p": (), "br": (), "hr": (), "div": (), "blockquote": (), "pre": (),
    "h1": ("id",), "h2": ("id",), "h3": ("id",), "h4": ("id",), "h5": ("id",), "h6": ("id",),
    "ul": (), "ol": ("start",), "li": (), "dl": (), "dt": (), "dd": (),
    "table": (), "caption": (), "thead": (), "tbody": (), "tfoot": (), "tr": (),
    "th": ("colspan", "rowspan"), "td": ("colspan", "rowspan"),
    "figure": (), "figcaption": (), "details": (), "summary": (),
    "a": ("href",), "img": ("src", "alt", "width", "height"),
    "strong": (), "b": (), "em": (), "i": (), "u": (), "s": (), "del": (), "ins": (), "mark": (), "small": (),
    "sub": (), "sup": (), "code": (), "kbd": (), "samp": (), "var": (), "cite": (), "q": (), "abbr": (), "time": (),
}
# Sections of a page, which are kept as plain divisions.
AS_DIVISION = ("section", "article", "main", "aside", "header", "footer", "nav", "address", "hgroup", "center")
# Left out with everything inside them.  The words say what is written where one stood, if anything.
LEFT_OUT = {
    "script": None, "style": None, "noscript": None, "template": None, "head": None, "title": None,
    "svg": None, "math": None, "canvas": None, "map": None, "dialog": None, "datalist": None,
    "button": None, "select": None, "textarea": None, "frameset": None,
    "form": "A form was here.  Forms do not work in a copy.",
    "iframe": "Something shown from another place was here.",
    "object": "Something shown from another place was here.",
    "applet": "Something shown from another place was here.",
    "video": "A video was here.",
    "audio": "A sound recording was here.",
}
# Any other element (a span, an input, a link to a style sheet) is dropped and
# what is inside it is kept, which for one that stands alone is nothing.
ALONE = ("br", "hr", "img")
BLOCKS = ("p", "div", "blockquote", "pre", "h1", "h2", "h3", "h4", "h5", "h6", "ul", "ol", "li", "dl", "dt", "dd",
          "table", "caption", "thead", "tbody", "tfoot", "tr", "th", "td", "figure", "figcaption", "details",
          "summary", "hr")
# An element that begins while one of these is open closes it, up to the nearest of the second names.
CLOSES = {
    "li": (("li",), ("ul", "ol")),
    "dt": (("dt", "dd"), ("dl",)),
    "dd": (("dt", "dd"), ("dl",)),
    "tr": (("tr", "td", "th"), ("table", "thead", "tbody", "tfoot")),
    "td": (("td", "th"), ("tr",)),
    "th": (("td", "th"), ("tr",)),
    "thead": (("thead", "tbody", "tfoot", "tr", "td", "th"), ("table",)),
    "tbody": (("thead", "tbody", "tfoot", "tr", "td", "th"), ("table",)),
    "tfoot": (("thead", "tbody", "tfoot", "tr", "td", "th"), ("table",)),
}
# Elements inside one another, deeper than which a page is flattened.  No page
# a person wrote comes near it; it is there so that one written to be deep
# cannot make this run out of room.
DEPTH = 60
SCHEME = re.compile(r"^([A-Za-z][A-Za-z0-9+.-]*):")
LINKS, PICTURES = ("http", "https", "mailto", "tel"), ("http", "https")


class Node:
    __slots__ = ("tag", "attrs", "children")

    def __init__(self, tag, attrs=None, children=None):
        self.tag, self.attrs, self.children = tag, attrs or {}, children if children is not None else []


def address(value, site, allowed=LINKS, local=None):
    """An address that is safe to write down, or None.

    site is the site's own address, which an address with no host is read
    against.  local, if given, is asked whether the copy holds the thing the
    address points at, and answers with where, or None.
    """
    if not isinstance(value, str):
        return None
    # A browser drops line ends and tabs from inside an address before reading it, so they go first.
    value = "".join(letter for letter in value if letter >= " " and letter != "\x7f").strip().replace(" ", "%20")
    if not value or len(value) > 2000:
        return None
    if value.startswith("#"):
        return value if allowed is LINKS else None
    scheme = SCHEME.match(value)
    if scheme and scheme.group(1).lower() not in allowed:
        return None
    try:
        whole = urljoin(site, value)
    except ValueError:
        return None
    scheme = SCHEME.match(whole)
    if not scheme or scheme.group(1).lower() not in allowed:
        return None
    if local is not None:
        here = local(whole)
        if here:
            return here
    return whole


class Reader(HTMLParser):
    """Reads a drawn page into a tree of the kept elements."""

    def __init__(self, site, local=None):
        super().__init__(convert_charrefs=True)
        self.site, self.local = site, local
        self.root = Node("div")
        self.open = [self.root]
        self.leaving, self.leaving_depth = None, 0

    # -- what the page is made of --

    def handle_starttag(self, tag, attrs):
        if self.leaving:
            if tag == self.leaving:
                self.leaving_depth += 1
            return
        given = {}
        for name, value in attrs:
            given.setdefault(name, value if value is not None else "")
        if tag in LEFT_OUT:
            self.say_what_stood_here(LEFT_OUT[tag], given.get("src") or given.get("data"))
            self.leaving, self.leaving_depth = tag, 1
            return
        if tag == "embed":
            self.say_what_stood_here(LEFT_OUT["iframe"], given.get("src"))
        tag = "div" if tag in AS_DIVISION else tag
        if tag not in KEPT:
            return                          # the element goes; what is inside it stays
        if tag in BLOCKS:
            self.close_a_paragraph()
        if tag in CLOSES:
            self.close_up_to(*CLOSES[tag])
        node = Node(tag, self.kept_of(tag, given))
        if tag == "img" and "src" not in node.attrs:
            words = node.attrs.get("alt")
            if words:
                self.open[-1].children.append("[%s]" % words)
            return
        if tag not in ALONE and len(self.open) >= DEPTH:
            return
        self.open[-1].children.append(node)
        if tag not in ALONE:
            self.open.append(node)

    def handle_endtag(self, tag):
        if self.leaving:
            if tag == self.leaving:
                self.leaving_depth -= 1
                if not self.leaving_depth:
                    self.leaving = None
            return
        tag = "div" if tag in AS_DIVISION else tag
        if tag not in KEPT or tag in ALONE:
            return
        for index in range(len(self.open) - 1, 0, -1):
            if self.open[index].tag == tag:
                del self.open[index:]
                return

    def handle_data(self, data):
        if not self.leaving:
            self.open[-1].children.append(data)

    # -- the rules --

    def kept_of(self, tag, given):
        kept = {}
        for name in KEPT[tag]:
            value = given.get(name)
            if value is None:
                continue
            if name == "href":
                value = address(value, self.site, LINKS, self.local)
            elif name == "src":
                value = address(value, self.site, PICTURES, self.local)
            elif name == "alt":
                value = " ".join(value.split())[:500]
            elif name == "id":
                value = value if re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,80}", value) else None
            else:                           # a size, a span or a first number
                value = value if re.fullmatch(r"[0-9]{1,4}", value) else None
            if value is not None:
                kept[name] = value
        return kept

    def say_what_stood_here(self, words, where):
        if not words:
            return
        self.close_a_paragraph()
        said = ["[" + words]
        where = address(where, self.site, PICTURES, self.local) if where else None
        if where:
            said += ["  ", Node("a", {"href": where}, [where])]
        said.append("]")
        self.open[-1].children.append(Node("p", {}, [Node("em", {}, said)]))

    def close_a_paragraph(self):
        for index in range(len(self.open) - 1, 0, -1):
            if self.open[index].tag == "p":
                del self.open[index:]
                return
            if self.open[index].tag in BLOCKS:
                return

    def close_up_to(self, closing, within):
        lowest = None
        for index in range(len(self.open) - 1, 0, -1):
            if self.open[index].tag in within:
                break
            if self.open[index].tag in closing:
                lowest = index
        if lowest is not None:
            del self.open[lowest:]


# -------------------------------------------------------------------- HTML --

def as_html(node):
    """A node and everything in it, written out afresh."""
    if isinstance(node, str):
        return html.escape(node, quote=False)
    inside = "".join(as_html(child) for child in node.children)
    carried = "".join(' %s="%s"' % (name, html.escape(value, quote=True)) for name, value in node.attrs.items())
    if node.tag in ALONE:
        return "<%s%s>" % (node.tag, carried)
    return "<%s%s>%s</%s>" % (node.tag, carried, inside, node.tag)


# ---------------------------------------------------------------- Markdown --

BREAK = "\\\n"
IN_A_LINE = re.compile(r"([\\`*_\[\]<>&~|])")


def plain(text):
    """Words, with every mark Markdown would read as an instruction made into a plain mark."""
    return IN_A_LINE.sub(r"\\\1", re.sub(r"\s+", " ", text))


def words_of(node):
    if isinstance(node, str):
        return node
    if node.tag == "br":
        return "\n"
    return "".join(words_of(child) for child in node.children)


def fenced(text, mark="`", least=1):
    longest = max((len(run) for run in re.findall(re.escape(mark) + "+", text)), default=0)
    return mark * max(least, longest + 1)


def destination(where):
    return "<%s>" % where.replace("<", "%3C").replace(">", "%3E") if re.search(r"[\s()]", where) else where


def at_line_start(line):
    """A line that begins like a heading, a list or a rule, made to begin like a sentence."""
    if re.match(r"(#{1,6}(\s|$)|[-+=](\s|$)|[-=]{2,}\s*$)", line):
        return "\\" + line
    return re.sub(r"^(\d{1,9})([.)])(\s|$)", r"\1\\\2\3", line)


class Markdown:
    """Writes a tree as Markdown.  whole is False afterwards if something did not fit."""

    def __init__(self):
        self.whole = True

    def line(self, nodes):
        """What goes inside one line of writing."""
        out = []
        for node in nodes:
            if isinstance(node, str):
                out.append(plain(node))
                continue
            tag = node.tag
            if tag == "br":
                out.append(BREAK)
            elif tag in ("strong", "b"):
                out.append(self.marked("**", node))
            elif tag in ("em", "i", "cite", "var"):
                out.append(self.marked("*", node))
            elif tag in ("del", "s"):
                out.append(self.marked("~~", node))
            elif tag in ("code", "kbd", "samp"):
                text = " ".join(words_of(node).split())
                if text:
                    fence = fenced(text)
                    pad = " " if text.startswith("`") or text.endswith("`") else ""
                    out.append(fence + pad + text + pad + fence)
            elif tag == "a":
                inner, where = self.line(node.children).strip(), node.attrs.get("href")
                if where and inner:
                    out.append("[%s](%s)" % (inner, destination(where)))
                elif where:
                    out.append("[%s](%s)" % (plain(where), destination(where)))
                else:
                    out.append(inner)
            elif tag == "img":
                out.append("![%s](%s)" % (plain(node.attrs.get("alt", "")), destination(node.attrs["src"])))
            elif tag == "q":
                out.append('"%s"' % self.line(node.children))
            elif tag in BLOCKS:
                if tag in ("ul", "ol", "table", "pre", "blockquote"):
                    self.whole = False      # met where only a line fits
                out.append(" %s " % self.line(node.children))
            else:
                out.append(self.line(node.children))
        return "".join(out)

    def marked(self, mark, node):
        inner = self.line(node.children)
        core = inner.strip()
        if not core or BREAK in core:
            return inner
        return inner[:len(inner) - len(inner.lstrip())] + mark + core + mark + inner[len(inner.rstrip()):]

    def one_line(self, nodes):
        return " ".join(self.line(nodes).replace(BREAK, " ").split())

    def paragraph(self, nodes):
        lines = [" ".join(piece.split()) for piece in self.line(nodes).split(BREAK)]
        while lines and not lines[0]:
            lines.pop(0)
        while lines and not lines[-1]:
            lines.pop()
        return BREAK.join(at_line_start(line) for line in lines)

    def blocks(self, nodes):
        """A run of things one under another, each as its own piece of text."""
        out, run = [], []

        def flush():
            text = self.paragraph(run)
            if text:
                out.append(text)
            del run[:]

        for node in nodes:
            if isinstance(node, str) or node.tag not in BLOCKS:
                run.append(node)
                continue
            flush()
            tag = node.tag
            if tag == "p":
                if any(not isinstance(child, str) and child.tag in BLOCKS for child in node.children):
                    out += self.blocks(node.children)
                else:
                    out += [text for text in [self.paragraph(node.children)] if text]
            elif tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
                text = self.one_line(node.children)
                if text:
                    out.append("%s %s" % ("#" * int(tag[1]), text))
            elif tag in ("ul", "ol"):
                out += [text for text in [self.listed(node)] if text]
            elif tag == "blockquote":
                inside = "\n\n".join(self.blocks(node.children))
                if inside:
                    out.append("\n".join((">" if not line else "> " + line) for line in inside.split("\n")))
            elif tag == "pre":
                text = words_of(node).strip("\n")
                if text.strip():
                    fence = fenced(text, least=3)
                    out.append("%s\n%s\n%s" % (fence, text, fence))
            elif tag == "hr":
                out.append("---")
            elif tag == "table":
                out += self.table(node)
            elif tag in ("figcaption", "caption"):
                text = self.one_line(node.children)
                if text:
                    out.append("*%s*" % text)
            elif tag in ("summary", "dt"):
                text = self.one_line(node.children)
                if text:
                    out.append("**%s**" % text)
            else:
                out += self.blocks(node.children)
        flush()
        return out

    def listed(self, node):
        number = int(node.attrs.get("start", "1")) if node.tag == "ol" else None
        items = []
        for child in node.children:
            if isinstance(child, str):
                if not child.strip():
                    continue
                child = Node("li", {}, [child])
            body = self.blocks(child.children if child.tag == "li" else [child])
            if not body:
                continue
            text = body[0]
            for piece in body[1:]:
                text += ("\n" if re.match(r"(- |\d+\. )", piece) and "\n\n" not in piece else "\n\n") + piece
            marker = "- " if number is None else "%d. " % number
            number = None if number is None else number + 1
            lines = text.split("\n")
            items.append(marker + lines[0] + "".join("\n" + (" " * len(marker) + line if line else "") for line in lines[1:]))
        return ("\n\n" if any("\n\n" in item for item in items) else "\n").join(items)

    def table(self, node):
        out, rows = [], []

        def gather(parent, heading):
            for child in parent.children:
                if isinstance(child, str):
                    continue
                if child.tag == "caption":
                    text = self.one_line(child.children)
                    if text:
                        out.append("*%s*" % text)
                elif child.tag in ("thead", "tbody", "tfoot"):
                    gather(child, child.tag == "thead")
                elif child.tag == "tr":
                    cells = [cell for cell in child.children if not isinstance(cell, str) and cell.tag in ("td", "th")]
                    if cells:
                        rows.append((heading or all(cell.tag == "th" for cell in cells), cells))

        gather(node, False)
        if not rows:
            return out
        written = []
        for heading, cells in rows:
            if any("colspan" in cell.attrs or "rowspan" in cell.attrs for cell in cells):
                self.whole = False
            written.append((heading, [re.sub(r"(?<!\\)\|", r"\\|", self.one_line(cell.children)) for cell in cells]))
        width = max(len(cells) for _, cells in written)
        head = written.pop(0)[1] if written[0][0] else []
        lines = ["| %s |" % " | ".join(head + [""] * (width - len(head))), "| %s |" % " | ".join(["---"] * width)]
        lines += ["| %s |" % " | ".join(cells + [""] * (width - len(cells))) for _, cells in written]
        return out + ["\n".join(lines)]


# ------------------------------------------------------------------ a page --

def read(drawn, site, local=None):
    """(the page as clean HTML, the page as Markdown, whether the Markdown has all of it,
    whether the page stopped inside something that was being left out)."""
    reader = Reader(site, local)
    reader.feed(drawn)
    reader.close()
    writer = Markdown()
    markdown = "\n\n".join(writer.blocks(reader.root.children))
    clean = "".join(as_html(child) for child in reader.root.children).strip()
    return clean, markdown, writer.whole, reader.leaving is not None


STYLE = ("body{max-width:44rem;margin:2rem auto;padding:0 1rem;font-family:system-ui,sans-serif;line-height:1.6}"
         "img{max-width:100%;height:auto}table{border-collapse:collapse}td,th{border:1px solid #888;padding:.3rem .6rem;"
         "vertical-align:top}.about{color:#555;font-size:.9rem}.notice{border:2px solid #000;padding:.5rem .8rem;"
         "font-weight:bold}pre{overflow:auto}blockquote{border-left:4px solid #bbb;margin-left:0;padding-left:1rem}")


def html_page(title, about, notices, body, language="en"):
    """A whole file a browser opens: the page's title, what it is, and the page."""
    language = language if isinstance(language, str) and re.fullmatch(r"[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8}){0,2}", language) else "en"
    lines = ["<!doctype html>", '<html lang="%s">' % language, "<head>", '<meta charset="utf-8">',
             '<meta name="viewport" content="width=device-width, initial-scale=1">',
             "<title>%s</title>" % html.escape(title, quote=False), "<style>%s</style>" % STYLE, "</head>", "<body>"]
    lines += ['<p class="notice">%s</p>' % html.escape(notice, quote=False) for notice in notices]
    lines += ['<p class="about">%s</p>' % html.escape(about, quote=False), "<h1>%s</h1>" % html.escape(title, quote=False),
              body or "<p><em>[This page had nothing on it.]</em></p>", "</body>", "</html>"]
    return "\n".join(lines) + "\n"


def markdown_page(facts, notices, body):
    """A Markdown file: what the page is in a few lines at the head, then the page.

    facts is a list of (name, value) pairs.  Each value is written the way
    JSON writes a string, which the lines at the head of a Markdown file
    also read, so that a title cannot write a line of its own.  Angle
    brackets are written by their numbers, because some programs show these
    lines as part of the page, and there a title could otherwise be markup.
    """
    def written(value):
        return json.dumps(value, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e")

    head = ["---"] + ["%s: %s" % (name, written(value)) for name, value in facts] + ["---"]
    parts = ["\n".join(head)] + ["> " + plain(notice) for notice in notices]
    parts += ["# " + plain(facts[0][1]), body or "*\\[This page had nothing on it.\\]*"]
    return "\n\n".join(parts) + "\n"


def index_page(domain, when, sections, not_drawn=(), language="en"):
    """The file that lists every page in the copy.

    sections is a list of (heading, [(title, file name, a word about it or "")]).
    """
    body = []
    for heading, rows in sections:
        body.append("<h2>%s</h2>\n<ul>" % html.escape(heading, quote=False))
        for title, name, word in rows:
            body.append('<li><a href="%s.html">%s</a> (<a href="%s.md">as Markdown</a>)%s</li>' % (
                html.escape(name, quote=True), html.escape(title, quote=False), html.escape(name, quote=True),
                " <strong>%s</strong>" % html.escape(word, quote=False) if word else ""))
        body.append("</ul>")
    if not_drawn:
        body.append("<h2>Could not be drawn</h2>\n<p>These are not in this folder.  Their words are in content.xml.</p>\n<ul>")
        body += ["<li>%s</li>" % html.escape(title, quote=False) for title in not_drawn]
        body.append("</ul>")
    about = ("Every page and post of %s as a file you can read, copied %s.  Each is here as a web page and as "
             "Markdown, which is plain text.  Pictures come from the uploads folder beside this one." % (domain, when))
    return html_page("The pages of %s" % domain, about, [], "\n".join(body), language)
