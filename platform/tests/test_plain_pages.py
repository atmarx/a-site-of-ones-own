"""Turning a page the site drew into files a person can read (platform/bin/plain_pages.py)."""

import json
import sys
import unittest
from html.parser import HTMLParser
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLATFORM / "bin"))
import plain_pages as pages  # noqa: E402

SITE = "https://lab.example.test/"


def read(drawn, local=None):
    return pages.read(drawn, SITE, local)


class Inspector(HTMLParser):
    """Reads what was written the way a browser would begin to, and lists what is in it."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.elements, self.carried, self.addresses = set(), set(), []
        self.deep, self.deepest = 0, 0

    def handle_endtag(self, tag):
        self.deep -= 1

    def handle_starttag(self, tag, attrs):
        if tag not in ("br", "hr", "img", "meta"):
            self.deep += 1
            self.deepest = max(self.deepest, self.deep)
        self.elements.add(tag)
        for name, value in attrs:
            self.carried.add((tag, name))
            if name in ("href", "src"):
                self.addresses.append(value)


def inspected(text):
    inspector = Inspector()
    inspector.feed(text)
    inspector.close()
    return inspector


HOSTILE = [
    '<script>alert(1)</script><p>words</p>',
    '<p onclick="alert(1)" style="background:url(javascript:alert(1))">words</p>',
    '<img src=x onerror=alert(1)>',
    '<img src="javascript:alert(1)" alt="a picture">',
    '<img src="data:image/svg+xml;base64,PHN2Zz4=" alt="a picture">',
    '<a href="javascript:alert(1)">words</a>',
    '<a href=" JaVaScRiPt:alert(1)">words</a>',
    '<a href="jav&#x09;ascript:alert(1)">words</a>',
    '<a href="jav\nascript:alert(1)">words</a>',
    '<a href="&#106;avascript:alert(1)">words</a>',
    '<a href="vbscript:msgbox(1)">words</a>',
    '<a href="data:text/html,<script>alert(1)</script>">words</a>',
    '<a href="file:///etc/passwd">words</a>',
    '<svg onload="alert(1)"><script>alert(1)</script><a href="javascript:alert(1)">x</a></svg>',
    '<math><mi xlink:href="javascript:alert(1)">x</mi></math>',
    '<iframe src="javascript:alert(1)"></iframe>',
    '<iframe srcdoc="<script>alert(1)</script>"></iframe>',
    '<object data="javascript:alert(1)"></object><embed src="javascript:alert(1)">',
    '<form action="javascript:alert(1)"><input type="submit" formaction="javascript:alert(1)"><button>go</button></form>',
    '<base href="https://elsewhere.example.test/"><link rel="stylesheet" href="https://elsewhere.example.test/x.css">',
    '<meta http-equiv="refresh" content="0;url=https://elsewhere.example.test/">',
    '<style>@import "https://elsewhere.example.test/x.css";</style>',
    '<details open ontoggle="alert(1)"><summary>more</summary>words</details>',
    '<video src="https://lab.example.test/a.mp4" onerror="alert(1)"><source src="x" onerror="alert(1)"></video>',
    '<table background="javascript:alert(1)"><tr><td onmouseover="alert(1)">cell</td></tr></table>',
    '<textarea></textarea><script>alert(1)</script>',
    '<title></title><img src=x onerror=alert(1)>',
    '<noscript><p title="</noscript><img src=x onerror=alert(1)>"></noscript>',
    '<!--><script>alert(1)</script>-->',
    '<p>unclosed <script>alert(1)',
    '<h2 id="x\' onmouseover=\'alert(1)">heading</h2>',
    '<img src="https://lab.example.test/a.jpg" alt="\'&quot;><script>alert(1)</script>" width="1&quot; onload=&quot;alert(1)">',
    '<a href="https://lab.example.test/&quot; onmouseover=&quot;alert(1)">words</a>',
    '<ScRiPt>alert(1)</sCrIpT><IMG SRC=x ONERROR=alert(1)>',
    '<div><div><span><font color="red"><marquee>words</marquee></font></span></div></div>',
]


class NothingThatRuns(unittest.TestCase):
    def test_only_the_listed_elements_and_what_each_may_carry_are_ever_written(self):
        for drawn in HOSTILE:
            clean, _, _, _ = read(drawn)
            seen = inspected(clean)
            self.assertLessEqual(seen.elements, set(pages.KEPT), drawn)
            for tag, name in seen.carried:
                self.assertIn(name, pages.KEPT[tag], drawn)
            for where in seen.addresses:
                self.assertRegex(where, r"^(https?://|mailto:|tel:|#|\.\./uploads/|[A-Za-z0-9-]+\.html)", drawn)
            # Words that could only be there if something had been copied across as it came.
            for word in ("<script", "javascript:", "vbscript:", "<style", "<base", "<meta", "<link", "<iframe", "<form"):
                self.assertNotIn(word, clean.lower().replace("&lt;script", ""), drawn)

    def test_what_a_browser_would_do_with_the_whole_file_is_the_same(self):
        for drawn in HOSTILE:
            clean, _, _, _ = read(drawn)
            whole = pages.html_page("A <script>alert(1)</script> title", "About </p><script>alert(1)</script>",
                                    ["Notice <img src=x onerror=alert(1)>"], clean, 'en"><script>alert(1)</script>')
            seen = inspected(whole)
            self.assertLessEqual(seen.elements, set(pages.KEPT) | {"html", "head", "meta", "title", "style", "body"}, drawn)
            self.assertNotIn("<script", whole.lower().replace("&lt;script", ""))
            self.assertIn('<html lang="en">', whole)

    def test_an_address_is_kept_only_if_it_is_an_ordinary_one(self):
        for value, kept in (("https://elsewhere.example.test/a?b=c#d", "https://elsewhere.example.test/a?b=c#d"),
                            ("http://elsewhere.example.test/", "http://elsewhere.example.test/"),
                            ("mailto:pat@example.test", "mailto:pat@example.test"), ("tel:+15550100", "tel:+15550100"),
                            ("/about/", "https://lab.example.test/about/"), ("people", "https://lab.example.test/people"),
                            ("//cdn.example.test/a.js", "https://cdn.example.test/a.js"), ("#top", "#top"),
                            ("a file.pdf", "https://lab.example.test/a%20file.pdf"),
                            ("javascript:alert(1)", None), ("JAVASCRIPT:alert(1)", None), (" javascript:alert(1)", None),
                            ("java\tscript:alert(1)", None), ("java\r\nscript:alert(1)", None), ("\x01javascript:alert(1)", None),
                            ("data:text/html,x", None), ("file:///etc/passwd", None), ("ftp://example.test/", None),
                            ("blob:https://lab.example.test/x", None), ("", None), ("   ", None), (None, None),
                            ("https://[half", None), ("x" * 3000, None)):
            self.assertEqual(pages.address(value, SITE), kept, repr(value))

    def test_a_picture_may_only_come_from_the_web(self):
        for value in ("mailto:pat@example.test", "tel:1", "#top", "data:image/png;base64,AAAA"):
            self.assertIsNone(pages.address(value, SITE, pages.PICTURES), value)
        clean, markdown, _, _ = read('<img src="data:image/png;base64,AAAA" alt="The group in 2026">')
        self.assertEqual(clean, "[The group in 2026]")
        self.assertEqual(markdown, r"\[The group in 2026\]")

    def test_a_page_written_to_be_deep_does_not_stop_it(self):
        for element in ("blockquote", "div", "ul><li", "table><tr><td", "b"):
            clean, markdown, _, _ = read("<%s>" % element * 30000 + "the words")
            self.assertIn("the words", clean)
            self.assertIn("the words", markdown)
            self.assertLessEqual(inspected(clean).deepest, pages.DEPTH)

    def test_a_page_that_ends_inside_something_left_out_says_so(self):
        self.assertTrue(read("<p>words</p><script>never closed")[3])
        self.assertTrue(read("<p>words</p><form><p>inside")[3])
        self.assertFalse(read("<p>words</p><script>closed</script>")[3])

    def test_what_was_inside_something_left_out_is_gone_and_what_followed_is_not(self):
        clean, markdown, _, _ = read("<p>before</p><form><p>inside the form</p><input></form><p>after</p>")
        self.assertNotIn("inside the form", clean + markdown)
        self.assertIn("A form was here.", clean)
        self.assertIn("<p>after</p>", clean)
        self.assertIn("after", markdown)

    def test_something_shown_from_elsewhere_leaves_its_address_as_a_link(self):
        clean, markdown, _, _ = read('<iframe src="https://maps.example.test/embed?q=1"></iframe>')
        self.assertIn('<a href="https://maps.example.test/embed?q=1">https://maps.example.test/embed?q=1</a>', clean)
        self.assertIn("(https://maps.example.test/embed?q=1)", markdown)


class ThePageItself(unittest.TestCase):
    def test_the_ordinary_things_a_page_is_made_of_come_through(self):
        clean, _, whole, cut = read(
            '<h2 class="wp-block-heading" id="who">Who we <em>are</em></h2>\n'
            '<p class="has-text-align-center">We study <strong>catalysis</strong> &amp; more.</p>\n'
            '<figure class="wp-block-image"><img decoding="async" src="/wp-content/uploads/2026/12/us.jpg" alt="Us" '
            'width="300" height="200" srcset="x 2x"><figcaption>The group</figcaption></figure>\n'
            '<ul class="wp-block-list"><li>One</li><li>Two</li></ul>')
        self.assertEqual(clean, '<h2 id="who">Who we <em>are</em></h2>\n<p>We study <strong>catalysis</strong> &amp; more.</p>\n'
                                '<figure><img src="https://lab.example.test/wp-content/uploads/2026/12/us.jpg" alt="Us" '
                                'width="300" height="200"><figcaption>The group</figcaption></figure>\n'
                                '<ul><li>One</li><li>Two</li></ul>')
        self.assertEqual((whole, cut), (True, False))

    def test_a_picture_and_a_page_the_copy_holds_are_pointed_at_in_the_copy(self):
        def local(whole):
            return {"https://lab.example.test/wp-content/uploads/us.jpg": "../uploads/us.jpg",
                    "https://lab.example.test/people/": "page-people.html"}.get(whole)
        clean, markdown, _, _ = read('<p><a href="/people/"><img src="/wp-content/uploads/us.jpg" alt="Us"></a> '
                                     '<a href="/elsewhere/">not in the copy</a></p>', local)
        self.assertIn('<a href="page-people.html"><img src="../uploads/us.jpg" alt="Us"></a>', clean)
        self.assertIn('<a href="https://lab.example.test/elsewhere/">', clean)
        self.assertIn("[![Us](../uploads/us.jpg)](page-people.html)", markdown)

    def test_list_items_and_table_cells_close_themselves_as_a_browser_closes_them(self):
        clean, _, _, _ = read("<ul><li>one<li>two<ul><li>inner<li>more</ul><li>three</ul>"
                              "<table><tr><td>a<td>b<tr><td>c<td>d</table><p>one<p>two")
        self.assertEqual(clean, "<ul><li>one</li><li>two<ul><li>inner</li><li>more</li></ul></li><li>three</li></ul>"
                                "<table><tr><td>a</td><td>b</td></tr><tr><td>c</td><td>d</td></tr></table><p>one</p><p>two</p>")

    def test_words_are_written_as_words_whatever_they_spell(self):
        clean, _, _, _ = read("<p>&lt;script&gt;alert(1)&lt;/script&gt; &amp;amp; 1 &lt; 2</p>")
        self.assertEqual(clean, "<p>&lt;script&gt;alert(1)&lt;/script&gt; &amp;amp; 1 &lt; 2</p>")

    def test_a_whole_file_has_the_title_what_it_is_and_any_notice_first(self):
        whole = pages.html_page("People & papers", "A page from https://lab.example.test/people/.",
                                ["This page was never published."], "<p>words</p>", "en-GB")
        self.assertIn('<html lang="en-GB">', whole)
        self.assertIn("<title>People &amp; papers</title>", whole)
        self.assertLess(whole.index("never published"), whole.index("<h1>People &amp; papers</h1>"))
        self.assertLess(whole.index("<h1>"), whole.index("<p>words</p>"))
        self.assertIn("nothing on it", pages.html_page("Empty", "About.", [], ""))

    def test_the_list_of_pages_links_both_files_and_names_what_is_missing(self):
        index = pages.index_page("lab.example.test", "2026-12-08",
                                 [("Pages", [("People & papers", "page-people", "")]),
                                  ("Private, and never published", [("<b>Plans</b>", "NOT-PUBLISHED-page-plans", "never published")])],
                                 ["A page that <broke>"])
        self.assertIn('<a href="page-people.html">People &amp; papers</a> (<a href="page-people.md">as Markdown</a>)', index)
        self.assertIn("&lt;b&gt;Plans&lt;/b&gt;</a>", index)
        self.assertIn("<strong>never published</strong>", index)
        self.assertIn("<li>A page that &lt;broke&gt;</li>", index)
        self.assertLessEqual(inspected(index).elements - {"html", "head", "meta", "title", "style", "body"}, set(pages.KEPT))


class AsMarkdown(unittest.TestCase):
    def markdown(self, drawn):
        return read(drawn)[1]

    def test_headings_paragraphs_and_marks_inside_a_line(self):
        self.assertEqual(self.markdown("<h2>Who we <em>are</em></h2><p>We study <strong>catalysis</strong>, <code>H2O</code> "
                                       "and <del>alchemy</del>.<br>Second line.</p><hr><blockquote><p>Quoted</p><p>Twice</p></blockquote>"),
                         "## Who we *are*\n\nWe study **catalysis**, `H2O` and ~~alchemy~~.\\\nSecond line.\n\n---\n\n> Quoted\n>\n> Twice")

    def test_words_that_look_like_markdown_stay_words(self):
        text = self.markdown("<p>2 * 3 * 4, snake_case, [not a link](x), &lt;b&gt;, `tick`, a | b, &amp;copy; ~~no~~ \\ end</p>")
        self.assertEqual(text, r"2 \* 3 \* 4, snake\_case, \[not a link\](x), \<b\>, \`tick\`, a \| b, \&copy; \~\~no\~\~ \\ end")
        for start, written in (("# not a heading", r"\# not a heading"), ("- not a list", r"\- not a list"),
                               ("+ nor this", r"\+ nor this"), ("1. nor this", r"1\. nor this"), ("12) nor this", r"12\) nor this"),
                               ("---", r"\---"), ("===", r"\==="), ("> not a quotation", r"\> not a quotation"),
                               ("2026 was a year", "2026 was a year")):
            self.assertEqual(self.markdown("<p>%s</p>" % start.replace(">", "&gt;")), written)
            self.assertEqual(self.markdown("<p>first<br>%s</p>" % start.replace(">", "&gt;")), "first\\\n" + written)

    def test_lists_nest_and_keep_their_numbers(self):
        self.assertEqual(self.markdown("<ul><li>One<ul><li>Inner</li><li>More</li></ul></li><li>Two</li></ul>"),
                         "- One\n  - Inner\n  - More\n- Two")
        self.assertEqual(self.markdown('<ol start="3"><li>three</li><li>four</li></ol>'), "3. three\n4. four")
        self.assertEqual(self.markdown("<ul><li><p>One</p><p>More of one</p></li><li>Two</li></ul>"),
                         "- One\n\n  More of one\n\n- Two")

    def test_code_keeps_its_own_marks(self):
        self.assertEqual(self.markdown("<pre><code>if a * b:\n    `x`\n</code></pre>"), "```\nif a * b:\n    `x`\n```")
        self.assertEqual(self.markdown("<pre>a\n```\nb</pre>"), "````\na\n```\nb\n````")
        self.assertEqual(self.markdown("<p><code>a `b` c</code> and <code>`tick`</code></p>"), "``a `b` c`` and `` `tick` ``")

    def test_a_plain_table_is_a_table(self):
        self.assertEqual(self.markdown("<table><caption>Staff</caption><thead><tr><th>Name</th><th>Role</th></tr></thead>"
                                       "<tbody><tr><td>Pat | Lee</td><td><strong>PI</strong></td></tr><tr><td>Sam</td></tr></tbody></table>"),
                         "*Staff*\n\n| Name | Role |\n| --- | --- |\n| Pat \\| Lee | **PI** |\n| Sam |  |")
        self.assertEqual(self.markdown("<table><tr><td>a</td><td>b</td></tr></table>"), "|  |  |\n| --- | --- |\n| a | b |")

    def test_a_table_that_does_not_fit_says_so(self):
        self.assertTrue(read("<table><tr><td>a</td></tr></table>")[2])
        self.assertFalse(read('<table><tr><td colspan="2">a</td></tr></table>')[2])
        self.assertFalse(read("<table><tr><td><ul><li>a</li></ul></td></tr></table>")[2])

    def test_links_and_pictures(self):
        self.assertEqual(self.markdown('<p><a href="https://example.test/a_(b)">A (b)</a> <a href="https://example.test/"></a></p>'),
                         r"[A (b)](<https://example.test/a_(b)>) [https://example.test/](https://example.test/)")
        self.assertEqual(self.markdown('<figure><img src="/a.jpg" alt="A [bracket]"><figcaption>Caption</figcaption></figure>'),
                         "![A \\[bracket\\]](https://lab.example.test/a.jpg)\n\n*Caption*")

    def test_a_title_cannot_write_a_line_of_its_own_at_the_head_of_the_file(self):
        text = pages.markdown_page([("title", 'A "title"\nstate: published\n---\n# Injected'), ("state", "draft")],
                                   ["This page was never published."], "words")
        head = text.split("\n---\n")[0].splitlines()
        self.assertEqual(head[0], "---")
        self.assertEqual(len(head), 3)
        self.assertEqual(head[2], 'state: "draft"')
        self.assertIn("\n> This page was never published.\n", text)
        self.assertTrue(text.endswith("\n\nwords\n"))

    def test_a_title_with_markup_in_it_is_not_markup_anywhere_in_the_file(self):
        text = pages.markdown_page([("title", "People <script>alert(1)</script>")], [], "words")
        # In the page itself each bracket has a backslash before it, which is how Markdown writes a plain one.
        self.assertIn("# People \\<script\\>alert(1)\\</script\\>", text)
        self.assertNotIn("<", text.replace("\\<", ""))
        self.assertNotIn(">", text.replace("\\>", ""))
        self.assertEqual(json.loads(text.splitlines()[1].split(": ", 1)[1]), "People <script>alert(1)</script>")


if __name__ == "__main__":
    unittest.main()
