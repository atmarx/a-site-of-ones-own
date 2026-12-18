"""A theme's drawn design, made ready to lay on the example site.

A drawing is a folder, design/examples/THEME/, holding what a WordPress
site held when the design was finished: Home as the editor saved it, the
site's styles, and the templates and parts that differ from the theme's
own.  Addresses were replaced by two marks when it was exported:

    {{ site }}                 the site's address, with no / after it
    {{ picture: NAME.webp }}   a picture's address, once the site holds it

and every picture's number was set to 0, since a number belongs to the
site that gave it.

This module does the part that needs no WordPress, so it can be tested
without one:

    what the drawing holds     which file goes where, by its name
    which pictures it names    so a host that lacks one is told before
                               anything is made
    whose words are shown      the layout is the drawing's; the folded
                               teaching is poured in from the pages as
                               they were assembled, so the words have one
                               home and cannot drift
    the marks, resolved        with each picture's own number put back,
                               in the block's comment and in its markup,
                               or the editor calls the block invalid

What it writes is a folder lay-design.php reads on the site.

Standard library only.
"""

import html
import json
import re
from pathlib import Path

SITE = "{{ site }}"
PICTURE = re.compile(r"\{\{ picture: ([a-z0-9][a-z0-9-]{0,80}\.(?:png|webp)) \}\}")
MARK = re.compile(r"\{\{.*?\}\}")

# A file's name says where it goes.  A file this does not know stops the build: a drawing's part left
# out without a word is a site that looks nearly right.
PARTS = {"header.html": ("header", "header", "Header"), "footer.html": ("footer", "footer", "Footer"),
         "search-bar.html": ("search-bar", "uncategorized", "Search Bar")}
TEMPLATES = {"page.html": ("page", "Pages"), "news.html": ("home", "Blog Home"), "front-page.html": ("front-page", "Front Page")}
PAGES = {"home.html": "/", "join-us.html": "join-us", "contact.html": "contact"}
CONVERTED = {"/": "index.html", "join-us": "join-us.html", "contact": "contact.html"}
STYLES, SETTINGS = "global-styles.json", "theme-mods.json"
# Not laid: the notes, the tools a drawing was made with, and the stylesheet the Slow drift plugin now carries.
BESIDE = {"README.md", "drift.css", "tools"}
# The header's menu, the same five on every theme.  The rest of the pages are in the foot, which each drawing holds.
MENU = [["Research", "research"], ["People", "people"], ["Publications", "publications"], ["Join us", "join-us"], ["Contact", "contact"]]

_FOLD = re.compile(r"(<!-- wp:details(?: \{.*?\})? -->\s*<details[^>]*>\s*<summary>)(.*?)(</summary>)(.*?)(</details>\s*<!-- /wp:details -->)", re.S)
_PICTURED = re.compile(r"(<!-- wp:(?:cover|image|media-text) )(\{.*?\})( -->)(.*?)(?=<!-- )", re.S)


class Unfit(Exception):
    """The drawing and the build do not fit; said in one sentence."""


def drawn(folder):
    """Whether a theme has a drawing to lay: a folder with a Home in it."""
    return folder is not None and (Path(folder) / "home.html").is_file()


def holds(folder):
    """What a drawing holds, by kind.  A file whose place is not known is named and nothing is laid."""
    folder = Path(folder)
    found = {"parts": [], "templates": [], "pages": [], "styles": False, "settings": False}
    for one in sorted(folder.iterdir()):
        name = one.name
        if name in BESIDE or name.startswith("."):
            continue
        if name in PARTS:
            slug, area, title = PARTS[name]
            found["parts"].append({"slug": slug, "area": area, "title": title, "file": name})
        elif name in TEMPLATES:
            slug, title = TEMPLATES[name]
            found["templates"].append({"slug": slug, "title": title, "file": name})
        elif name in PAGES:
            found["pages"].append({"path": PAGES[name], "file": name})
        elif name == STYLES:
            found["styles"] = True
        elif name == SETTINGS:
            found["settings"] = True
        else:
            raise Unfit("The drawing in %s holds %s, and the build does not know where that goes.  Nothing was laid." % (folder.name, name))
    return found


def pictures_named(folder):
    """Every picture the drawing names, by file name."""
    named = set()
    for one in sorted(Path(folder).iterdir()):
        if one.is_file() and one.suffix in (".html", ".json") and one.name not in BESIDE:
            named.update(PICTURE.findall(one.read_text(encoding="utf-8")))
    return sorted(named)


def folds(markup):
    """The folded parts of a page, in order: [(title as read, the whole block, what is inside it)]."""
    return [(html.unescape(found.group(2)).strip(), found.group(0), found.group(4)) for found in _FOLD.finditer(markup)]


def pour(drawing, converted, name="the page"):
    """The drawing, with the page's folded teaching as the assembled pages have it.

    A fold the drawing has under the same title takes the page's words and keeps the drawing's own
    opening, which may carry the theme's look.  A fold the page has and the drawing does not is put
    after the last one that matched, as the converter wrote it: a drawing may show less, and it may not
    lose a paragraph somebody wrote.  A page with teaching and a drawing with nowhere for any of it
    is not laid.
    """
    wanted = folds(converted)
    if not wanted:
        return drawing
    words = {title: inside for title, _, inside in wanted}
    met = []

    def filled(found):
        title = html.unescape(found.group(2)).strip()
        if title not in words:
            return found.group(0)
        met.append(title)
        return found.group(1) + found.group(2) + found.group(3) + words[title] + found.group(5)

    poured = _FOLD.sub(filled, drawing)
    if not met:
        raise Unfit("The drawing of %s has no fold called %s, so the page's teaching has nowhere to go.  Nothing was laid."
                    % (name, " or ".join('"%s"' % title for title, _, _ in wanted)))
    extra = "".join("\n\n" + whole for title, whole, _ in wanted if title not in met)
    if extra:
        last = [found for found in _FOLD.finditer(poured) if html.unescape(found.group(2)).strip() in met][-1]
        poured = poured[:last.end()] + extra + poured[last.end():]
    return poured


def resolve(text, site, pictures, name="a file"):
    """The marks replaced: the site's address, each picture's address, and each picture's number put back.

    pictures is {file name: (number on the site, address)}.  A block for a picture carries the number
    twice, in its comment and as a class on the picture, and the editor compares them.
    """
    def numbered(found):
        opening, attributes, closing, markup = found.groups()
        named = PICTURE.search(attributes) or PICTURE.search(markup)
        if not named or named.group(1) not in pictures:
            return found.group(0)
        number = str(int(pictures[named.group(1)][0]))
        attributes = re.sub(r'"(id|mediaId)":0(?=[,}])', lambda key: '"%s":%s' % (key.group(1), number), attributes, count=1)
        return opening + attributes + closing + markup.replace("wp-image-0", "wp-image-" + number)

    missing = sorted(set(PICTURE.findall(text)) - set(pictures))
    if missing:
        raise Unfit("%s names %s, which the site was not given." % (name, ", ".join(missing)))
    text = _PICTURED.sub(numbered, text)
    text = PICTURE.sub(lambda found: pictures[found.group(1)][1], text)
    text = text.replace(SITE, site.rstrip("/"))
    left = MARK.search(text)
    if left:
        raise Unfit("%s has a mark the build does not know: %s" % (name, left.group(0)[:60]))
    return text


def lay_out(folder, theme, converted, site, pictures, out):
    """Write the drawing, resolved, into out/ for lay-design.php, with design.json saying what each file is."""
    folder, converted, out = Path(folder), Path(converted), Path(out)
    plan = holds(folder)
    out.mkdir(parents=True)
    for kind in ("parts", "templates"):
        for one in plan[kind]:
            (out / one["file"]).write_text(resolve((folder / one["file"]).read_text(encoding="utf-8"), site, pictures, one["file"]), encoding="utf-8")
    for one in plan["pages"]:
        drawing = (folder / one["file"]).read_text(encoding="utf-8")
        page = converted / CONVERTED[one["path"]]
        if not page.is_file():
            raise Unfit("The drawing has %s, and the example has no such page." % one["file"])
        poured = pour(drawing, page.read_text(encoding="utf-8"), one["file"])
        (out / one["file"]).write_text(resolve(poured, site, pictures, one["file"]), encoding="utf-8")
    said = {"theme": theme, "menu": MENU, "parts": plan["parts"], "templates": plan["templates"], "pages": plan["pages"]}
    if plan["styles"]:
        styles = resolve((folder / STYLES).read_text(encoding="utf-8"), site, pictures, STYLES)
        json.loads(styles)
        (out / STYLES).write_text(styles, encoding="utf-8")
        said["styles"] = STYLES
    if plan["settings"]:
        settings = resolve((folder / SETTINGS).read_text(encoding="utf-8"), site, pictures, SETTINGS)
        json.loads(settings)
        (out / SETTINGS).write_text(settings, encoding="utf-8")
        said["settings"] = SETTINGS
    (out / "design.json").write_text(json.dumps(said, indent=1) + "\n", encoding="utf-8")
    return said
