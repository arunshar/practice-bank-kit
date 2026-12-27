import random
import unittest

from solution import (
    Element,
    find_elements,
    max_depth,
    parse_html,
    parse_html_repaired,
    text_pieces,
    to_html,
)


def el(tag, *children, **attributes):
    return Element(tag, attributes, list(children))


# Slow reference parser. It works on a token list over the tags a, b and br, and it tries
# every possible end tag for each start tag. It returns None when no reading is valid.
def brute_parse(tokens):
    if not tokens:
        return []
    first, rest = tokens[0], tokens[1:]
    if first in ("x", "<br>"):
        tail = brute_parse(rest)
        if tail is None:
            return None
        if first == "<br>":
            return [el("br")] + tail
        if tail and isinstance(tail[0], str):
            return ["x" + tail[0]] + tail[1:]
        return ["x"] + tail
    if first.startswith("</"):
        return None
    name = first[1:-1]
    for i, token in enumerate(rest):
        if token == f"</{name}>":
            inside, after = brute_parse(rest[:i]), brute_parse(rest[i + 1:])
            if inside is not None and after is not None:
                return [el(name, *inside)] + after
    return None


def brute_repair(tokens):
    """Rewrite a token list so that its nesting is correct."""
    out, opened = [], []
    for token in tokens:
        if token.startswith("</"):
            name = token[2:-1]
            if name in opened:
                while True:
                    last = opened.pop()
                    out.append(f"</{last}>")
                    if last == name:
                        break
        else:
            out.append(token)
            if token in ("<a>", "<b>"):
                opened.append(token[1:-1])
    return out + [f"</{name}>" for name in reversed(opened)]


def random_nodes(rng, depth):
    """Random nodes with no two neighboring strings and no empty string."""
    nodes = []
    for _ in range(rng.randint(0, 4)):
        kind = rng.random()
        if kind < 0.4:
            if not (nodes and isinstance(nodes[-1], str)):
                nodes.append("".join(rng.choice("ab &;<>\"'\n\u00e9") for _ in range(rng.randint(1, 6))))
        elif kind < 0.5:
            nodes.append(el("script", "if (a<b) x='&lt;'"))
        elif kind < 0.6:
            nodes.append(el("img", src=rng.choice(["", "a b", "x>y", "\"&amp;'"])))
        else:
            children = random_nodes(rng, depth - 1) if depth else []
            nodes.append(el(rng.choice(["div", "p", "h1"]), *children))
    return nodes


def slow_html(nodes):
    """Recursive reference writer that escapes one character at a time."""
    codes = {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}
    out = ""
    for node in nodes:
        if isinstance(node, str):
            out += "".join(codes.get(c, c) for c in node)
            continue
        out += "<" + node.tag
        for name, value in node.attributes.items():
            out += f' {name}="' + "".join(codes.get(c, c) for c in value) + '"'
        out += ">"
        if node.tag == "script":
            out += "".join(node.children) + "</script>"
        elif node.tag != "img":
            out += slow_html(node.children) + f"</{node.tag}>"
    return out


def slow_facts(nodes):
    """Recursive reference: (depth, raw visible strings, tags in document order)."""
    depth, texts, tags = 0, [], []
    for node in nodes:
        if isinstance(node, str):
            texts.append(node)
            continue
        d, t, g = slow_facts(node.children)
        depth = max(depth, d + 1)
        texts += [] if node.tag in ("script", "style") else t
        tags += [node.tag] + g
    return depth, texts, tags


class ParseTest(unittest.TestCase):
    def check(self, html, *expected):
        self.assertEqual(parse_html(html), list(expected))

    def rejects(self, *cases):
        for html in cases:
            with self.subTest(html=html), self.assertRaises(ValueError):
                parse_html(html)

    def test_question_examples(self):
        self.check("<p>Hi</p>", el("p", "Hi"))
        self.check(
            '<div id="a"><p>Hello <b>big</b> world</p><br></div>',
            el("div", el("p", "Hello ", el("b", "big"), " world"), el("br"), id="a"),
        )
        self.check("one<i></i>two", "one", el("i"), "two")
        self.check("<P Title='x > y'>1 &lt; 2</P>", el("p", "1 < 2", title="x > y"))
        self.check("")
        self.rejects("<b><i>x</b></i>", "<p>x")

    def test_text_is_kept_exactly(self):
        self.check(" \n ", " \n ")
        self.check("<p> a  b </p>\n", el("p", " a  b "), "\n")
        self.check("a > b", "a > b")

    def test_nesting_errors(self):
        self.rejects("</p>", "<p></p></p>", "<a></b>", "<a><b></a></b>", "<p><p></p>")

    def test_same_tag_nested(self):
        self.check("<a><a>x</a></a><a></a>", el("a", el("a", "x")), el("a"))

    def test_tag_syntax_errors(self):
        self.rejects(
            "<", "a < b", "<>", "</>", "< p></p>", "<1></1>", "<p", "<p ", "<p></p", "</",
            "<p></ p>", "<p></p x>", "<p></p/>", "<br / >", "<p/x></p>", "<p<b></b></p>",
        )

    def test_tag_names(self):
        self.check("<H1>x</h1 \n>", el("h1", "x"))
        self.check("<my-tag></my-tag>", el("my-tag"))
        self.rejects("<\u00e9></\u00e9>", "<h\u0661></h\u0661>")

    def test_void_and_self_closing(self):
        self.check("<br><BR/><br />x", el("br"), el("br"), el("br"), "x")
        self.check("<div/>x", el("div"), "x")
        self.check("<script/><b></b>", el("script"), el("b"))
        self.rejects("</br>", "<br></br>")

    def test_attributes(self):
        self.check(
            "<input disabled VALUE = 'a\"b' data-n=5 empty=\"\">",
            Element("input", {"disabled": "", "value": 'a"b', "data-n": "5", "empty": ""}),
        )
        self.check('<p a="1" A="2"></p>', el("p", a="1"))
        self.check('<p a="&lt;&quot;&amp;lt;"></p>', el("p", a='<"&lt;'))
        self.check('<p\ta="1"\n></p>', el("p", a="1"))
        self.check('<br a="</p>">', el("br", a="</p>"))
        self.check("<p \u00c9=1></p>", Element("p", {"\u00c9": "1"}))
        self.rejects(
            '<p a="1></p>', "<p a='1></p>", "<p a=></p>", "<p =1></p>", "<p a==1></p>",
            '<p a="1"b="2"></p>', '<p"a"></p>', "<p a=x\"y></p>",
        )

    def test_slash_belongs_to_an_unquoted_value(self):
        self.check("<a href=/x/>go</a>", el("a", "go", href="/x/"))

    def test_only_html_whitespace_separates(self):
        self.check("<p a\u00a0b></p>", Element("p", {"a\u00a0b": ""}))
        self.rejects("<p\u00a0a></p>", "<p\va></p>")

    def test_comments_and_doctype(self):
        self.check("<!DOCTYPE html><p>a<!-- <b> -- > -->b</p>", el("p", "ab"))
        self.check("<!---->")
        self.check("&am<!---->p;", "&amp;")
        self.rejects("<!-- x", "<!-->", "<!--->", "<!doctype html", "<!x>", "<!doctypehtml>", "<?x?>")

    def test_character_references(self):
        self.check("&amp;&lt;&gt;&quot;&#39;", "&<>\"'")
        self.check("&amp;lt; &copy; & &amp &AMP;", "&lt; &copy; & &amp &AMP;")

    def test_raw_text(self):
        self.check(
            "<script>if (a<b) '&lt;</p>'</SCRIPT >x", el("script", "if (a<b) '&lt;</p>'"), "x"
        )
        self.check("<style><!-- </b> --></style>", el("style", "<!-- </b> -->"))
        self.check("<script></script>", el("script"))
        self.check("<script></scripts></script>", el("script", "</scripts>"))
        # Lowercasing U+0130 changes its length, and U+017F matches "s" when case is ignored.
        self.check("<script>\u0130\u0130</\u017fcript></script>", el("script", "\u0130\u0130</\u017fcript>"))
        self.rejects("<script>x", "<style></script>")


class RepairTest(unittest.TestCase):
    def check(self, html, *expected):
        self.assertEqual(parse_html_repaired(html), list(expected))

    def test_question_examples(self):
        self.check("<p>x", el("p", "x"))
        self.check("a</b>c", "ac")
        self.check("<b><i>x</b>y</i>", el("b", el("i", "x")), "y")

    def test_more_repairs(self):
        self.check("<br></br>x", el("br"), "x")
        self.check("<a><b></a><c></b>", el("a", el("b")), el("c"))
        self.check("<script>a<b", el("script", "a<b"))
        self.check("</p>")
        self.check("<a><a>x</a>y", el("a", el("a", "x"), "y"))

    def test_bad_tags_still_fail(self):
        for html in ("<p", "a < b", "<!-- x", "</p x>", "<p a=></p>"):
            with self.subTest(html=html), self.assertRaises(ValueError):
                parse_html_repaired(html)


class QueryTest(unittest.TestCase):
    NODES = [
        el("div", " a \n b ", el("p", "c", el("b", "d")), el("style", "zz")),
        "\u00a0", " \n", el("p"),
    ]

    def test_max_depth(self):
        self.assertEqual(max_depth(self.NODES), 3)
        self.assertEqual(max_depth([]), 0)
        self.assertEqual(max_depth(["x"]), 0)
        self.assertEqual(max_depth([el("br")]), 1)

    def test_text_pieces(self):
        self.assertEqual(text_pieces(self.NODES), ["a b", "c", "d", "\u00a0"])
        self.assertEqual(text_pieces([]), [])

    def test_find_elements(self):
        inner = el("p", id="2")
        nodes = [el("p", inner, id="1"), el("div", el("p", id="3"))]
        self.assertEqual([e.attributes["id"] for e in find_elements(nodes, "P")], ["1", "2", "3"])
        self.assertIs(find_elements(nodes, "p")[1], inner)
        self.assertEqual(find_elements(nodes, "a"), [])
        for bad in ("", "<p>", "p\n", "p b", "1"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                find_elements(nodes, bad)


class ToHtmlTest(unittest.TestCase):
    def test_exact_output(self):
        nodes = [el("p", "a<&amp;", el("br"), a='"&'), el("script", "a<b")]
        self.assertEqual(
            to_html(nodes),
            '<p a="&quot;&amp;">a&lt;&amp;amp;<br></p><script>a<b</script>',
        )
        self.assertEqual(to_html([]), "")
        self.assertEqual(to_html([Element("p", {"hidden": ""})]), '<p hidden=""></p>')

    def test_nodes_without_an_html_form(self):
        bad = [
            el("br", "x"), el("a b"), el(""), Element("p", {"a b": "1"}), Element("p", {"": "1"}),
            el("script", el("b")), el("script", "</Script >"), el("style", "</sty", "le>"),
        ]
        for node in bad:
            with self.subTest(node=node), self.assertRaises(ValueError):
                to_html([node])


class RandomizedTest(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(15)
        valid = 0
        for _ in range(6000):
            tokens = rng.choices(["<a>", "</a>", "<b>", "</b>", "x", "<br>"], [3, 3, 2, 2, 1, 1], k=rng.randint(0, 9))
            html = "".join(tokens)
            expected = brute_parse(tokens)
            if expected is None:
                with self.assertRaises(ValueError, msg=html):
                    parse_html(html)
            else:
                valid += 1
                self.assertEqual(parse_html(html), expected, html)
            self.assertEqual(parse_html_repaired(html), brute_parse(brute_repair(tokens)), html)
        self.assertGreater(valid, 300)

    def test_round_trip_and_queries(self):
        rng = random.Random(2026)
        for _ in range(1500):
            nodes = random_nodes(rng, 4)
            html = slow_html(nodes)
            self.assertEqual(to_html(nodes), html)
            self.assertEqual(parse_html(html), nodes, html)
            depth, texts, tags = slow_facts(nodes)
            self.assertEqual(max_depth(nodes), depth)
            self.assertEqual(
                text_pieces(nodes), [" ".join(t.split()) for t in texts if t.split()]
            )
            for tag in ("div", "p", "script"):
                self.assertEqual(len(find_elements(nodes, tag)), tags.count(tag))


class FuzzTest(unittest.TestCase):
    PARTS = ["<a", "<p", "<script", "</a", "</p", "</script", "</", "<", ">", "/>", "<!--",
             "-->", "<!", " ", "=", "'", '"', "x", "&amp;", "&", "lt;", "<br>", "\u00a0", "<i>", "</i>"]

    def test_random_markup_round_trips_or_raises_value_error(self):
        rng = random.Random(7)
        accepted = 0
        for _ in range(30_000):
            html = "".join(rng.choice(self.PARTS) for _ in range(rng.randint(0, 9)))
            try:
                nodes = parse_html_repaired(html)
            except ValueError:
                with self.assertRaises(ValueError, msg=html):
                    parse_html(html)  # Strict mode never accepts more than repair mode.
                continue
            accepted += 1
            self.assertEqual(parse_html(to_html(nodes)), nodes, html)
            try:
                strict = parse_html(html)
            except ValueError:
                continue
            self.assertEqual(strict, nodes, html)
        self.assertGreater(accepted, 1000)


class LargeInputTest(unittest.TestCase):
    N = 50_000

    def nested(self):
        node = "x"
        for _ in range(self.N):
            node = el("a", node)
        return [node]

    def count_down(self, nodes):
        """Follow the only child at each level and return (levels, last node)."""
        levels = 0
        while nodes and isinstance(nodes[0], Element):
            self.assertEqual(len(nodes), 1)
            nodes = nodes[0].children
            levels += 1
        return levels, nodes

    def test_deep_parse(self):
        got = parse_html("<a>" * self.N + "x" + "</a>" * self.N)
        self.assertEqual(self.count_down(got), (self.N, ["x"]))

    def test_deep_queries(self):
        nodes = self.nested()
        self.assertEqual(max_depth(nodes), self.N)
        self.assertEqual(text_pieces(nodes), ["x"])
        self.assertEqual(len(find_elements(nodes, "a")), self.N)

    def test_deep_output(self):
        self.assertTrue(to_html(self.nested()) == "<a>" * self.N + "x" + "</a>" * self.N)

    def test_many_comments_between_text_pieces(self):
        self.assertEqual(parse_html("a<!---->" * self.N), ["a" * self.N])

    def test_many_stray_end_tags(self):
        got = parse_html_repaired("<a>" * self.N + "</b>" * self.N)
        self.assertEqual(self.count_down(got), (self.N, []))


if __name__ == "__main__":
    unittest.main()
