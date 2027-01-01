"""Tests for j004. They import only from the module `solution`."""
import ast
import os
import random
import tempfile
import unittest
import warnings

from solution import (
    MAX_INCLUDE_DEPTH,
    Template,
    TemplateError,
    TemplateLookup,
    TemplateNotFound,
    TemplateSyntaxError,
    expression_source,
    scan_expression,
    signature_source,
)


def same_tree(left: str, right: str) -> bool:
    return ast.dump(ast.parse(left, mode="eval")) == ast.dump(ast.parse(right, mode="eval"))


def signature_tree(signature: str) -> str:
    return ast.dump(ast.parse(f"def {signature}: pass"))


def ignore_syntax_warnings(case: unittest.TestCase) -> None:
    """Python warns about odd but legal code such as (1)(2), which these tests build."""
    quiet = warnings.catch_warnings()
    quiet.__enter__()
    case.addCleanup(quiet.__exit__, None, None, None)
    warnings.simplefilter("ignore", SyntaxWarning)


class FileCase(unittest.TestCase):
    """Gives each test two empty template directories."""

    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.root = holder.name
        self.first = os.path.join(holder.name, "first")
        self.second = os.path.join(holder.name, "second")
        os.mkdir(self.first)
        os.mkdir(self.second)

    def put(self, directory, name, text):
        path = os.path.join(directory, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        return path


class LookupTest(FileCase):
    def test_example_directory_with_the_template_name(self):
        os.mkdir(os.path.join(self.first, "receipt"))
        self.put(self.second, "receipt", "Total: ${total}")
        lookup = TemplateLookup([self.first, self.second])
        self.assertEqual(lookup.get_template("receipt").render(total=5), "Total: 5")

    def test_first_directory_wins(self):
        path = self.put(self.first, "a.txt", "one")
        self.put(self.second, "a.txt", "two")
        lookup = TemplateLookup([self.first, self.second])
        self.assertEqual(lookup.resolve("a.txt"), path)
        self.assertEqual(lookup.get_template("a.txt").render(), "one")
        self.assertEqual(TemplateLookup([self.second, self.first]).get_template("a.txt").render(), "two")

    def test_only_a_directory_matches(self):
        os.mkdir(os.path.join(self.first, "receipt"))
        lookup = TemplateLookup([self.first, self.second])
        for uri in ("receipt", "receipt/", "", "/", "."):
            with self.subTest(uri=uri), self.assertRaises(TemplateNotFound):
                lookup.resolve(uri)

    @unittest.skipUnless(hasattr(os, "mkfifo"), "needs named pipes")
    def test_links_and_special_files(self):
        path = self.put(self.second, "page", "x")
        os.mkfifo(os.path.join(self.first, "page"))  # exists, and is neither a folder nor a file
        os.symlink(path, os.path.join(self.first, "link"))
        os.symlink(os.path.join(self.root, "gone"), os.path.join(self.first, "broken"))
        lookup = TemplateLookup([self.first, self.second])
        self.assertEqual(lookup.resolve("page"), path)
        self.assertEqual(lookup.resolve("link"), os.path.join(self.first, "link"))
        with self.assertRaises(TemplateNotFound):
            lookup.resolve("broken")

    def test_missing_and_no_directories(self):
        with self.assertRaises(TemplateNotFound):
            TemplateLookup([self.first]).get_template("nope")
        with self.assertRaises(TemplateNotFound):
            TemplateLookup([]).resolve("nope")

    def test_leading_slash_and_inner_dots(self):
        path = self.put(self.first, "mail/a.txt", "x")
        lookup = TemplateLookup([self.first])
        for uri in ("mail/a.txt", "/mail/a.txt", "mail/../mail/./a.txt"):
            with self.subTest(uri=uri):
                self.assertTrue(os.path.samefile(lookup.resolve(uri), path))

    def test_uri_may_not_leave_the_directories(self):
        self.put(self.root, "secret", "s")
        lookup = TemplateLookup([self.first])
        for uri in ("../secret", "/../secret", "a/../../secret", ".."):
            with self.subTest(uri=uri), self.assertRaises(TemplateNotFound):
                lookup.resolve(uri)

    def test_name_that_starts_with_two_dots_is_fine(self):
        path = self.put(self.first, "..notes", "x")
        self.assertTrue(os.path.samefile(TemplateLookup([self.first]).resolve("..notes"), path))


class IncludeTest(FileCase):
    def test_include_sees_the_render_context(self):
        self.put(self.first, "head", "Hi ${name}")
        self.put(self.first, "page", '<%include file="head"/>, bye ${name}')
        page = TemplateLookup([self.first]).get_template("page")
        self.assertEqual(page.render(name="Ann"), "Hi Ann, bye Ann")

    def test_include_does_not_see_loop_variables(self):
        self.put(self.first, "row", "[${x}]")
        self.put(self.first, "page", '% for x in xs:\n<%include file="row"/>\n% endfor\n')
        page = TemplateLookup([self.first]).get_template("page")
        self.assertEqual(page.render(xs=[1, 2], x="ctx"), "[ctx]\n[ctx]\n")
        with self.assertRaises(NameError):
            page.render(xs=[1, 2])

    def test_include_without_lookup_or_file(self):
        with self.assertRaises(TemplateNotFound):
            Template('<%include file="x"/>').render()
        with self.assertRaises(TemplateNotFound):
            Template('<%include file="x"/>', lookup=TemplateLookup([self.first])).render()

    def chain(self, length):
        for i in range(length):
            self.put(self.first, f"t{i}", f'<%include file="t{i + 1}"/>')
        self.put(self.first, f"t{length}", "end")
        return TemplateLookup([self.first]).get_template("t0")

    def test_depth_limit_is_inclusive(self):
        self.assertEqual(self.chain(MAX_INCLUDE_DEPTH).render(), "end")

    def test_one_past_the_depth_limit(self):
        page = self.chain(MAX_INCLUDE_DEPTH + 1)
        with self.assertRaises(TemplateError):
            page.render()

    def test_include_cycle(self):
        self.put(self.first, "a", '<%include file="a"/>')
        page = TemplateLookup([self.first]).get_template("a")
        with self.assertRaises(TemplateError):
            page.render()


class ExpressionTest(unittest.TestCase):
    def setUp(self):
        ignore_syntax_warnings(self)

    def test_example_lambda(self):
        code = "', '.join(map(lambda n: n.upper(), names))"
        self.assertTrue(same_tree(expression_source(code), code))
        self.assertEqual(Template("${" + code + "}").render(names=["ann", "bo"]), "ANN, BO")

    def test_every_parameter_kind(self):
        for code in ("lambda: 0", "lambda a: a", "lambda a, b=1: a", "lambda *a: a", "lambda **k: k",
                     "lambda *, k: k", "lambda *, j, k=2: k", "lambda a, /: a", "lambda a=1, /, b=2: a",
                     "lambda a, /, b, c=3, *d, e, f=6, **g: (a, g)", "lambda *a, k: k"):
            with self.subTest(code=code):
                self.assertTrue(same_tree(expression_source(code), code))

    def test_round_trip_keeps_the_tree(self):
        for code in ("(a + b) * c", "a + b * c", "a ** b ** c", "(a ** b) ** c", "-a ** b", "(-a) ** b",
                     "not a and (b or c) and d", "a and (b and c)", "a < b <= c != d", "(a < b) < c",
                     "x if c else y if d else z", "(x if c else y) if d else z", "a[1]", "a[1:2]", "a[:]",
                     "a[::2]", "a[1:2, 3]", "a[1:2,]", "a[()]", "a[(1, 2)]", "(1,)", "()", "[]", "{}",
                     "{1, 2}", "{'a': 1, **b}", "f(*a, k=1, **b)", "f()", "[x for x in a if x if y]",
                     "{x for x, in a}", "{x: y for x, *y in a for z in y}", "f(x for x in a)", "(1).real",
                     "1.5.real", "'a'.join", "...", "1e999", "2j", "1e999j", "b'x'", "None", "True",
                     "a is not b", "a not in b", "u'x'", "~a @ b // c % d", "a << b >> c | d & e ^ f",
                     "(lambda: 1)()", "(lambda x: x, 2)", "[y for y in (a if b else c)]"):
            with self.subTest(code=code):
                self.assertTrue(same_tree(expression_source(code), code))

    def test_integer_too_long_for_decimal_text(self):
        code = "0x" + "f" * 5000
        self.assertEqual(eval(expression_source(code)), 16 ** 5000 - 1)

    def test_unsupported_syntax_is_an_error(self):
        # A visitor that skips an unknown node would return wrong text here.
        for code in ("f'{x}'", "(y := 1)", "[(yield)]", "[x async for x in y]"):
            with self.subTest(code=code), self.assertRaises(TemplateSyntaxError):
                expression_source(code)

    def test_invalid_expressions(self):
        for code in ("", "a +", "x = 1", "a) + (b", "lambda x, x: 1", "a b", "a\x00"):
            with self.subTest(code=code), self.assertRaises(TemplateSyntaxError):
                expression_source(code)

    def test_very_deep_expression_is_a_clean_error(self):
        with self.assertRaises(TemplateSyntaxError):
            expression_source("+".join(["a"] * 20000))
        with self.assertRaises(TemplateSyntaxError):
            expression_source("(" * 5000 + "a" + ")" * 5000)

    def test_signatures(self):
        for signature in ("f()", "price(amount, currency='usd')", "f(a, /, b: int = 1, *c, d, e=2, **g)",
                          "f(*, a)", "f(a=lambda x: x)"):
            with self.subTest(signature=signature):
                self.assertEqual(signature_tree(signature_source(signature)), signature_tree(signature))

    def test_bad_signatures(self):
        for signature in ("", "f", "f(a, a)", "f(a=1, b)", "f(): pass\ndef g()", "f() -> int", "1()"):
            with self.subTest(signature=signature), self.assertRaises(TemplateSyntaxError):
                signature_source(signature)


class ScannerTest(unittest.TestCase):
    def test_example_pipe_inside_brackets(self):
        self.assertEqual(scan_expression("(read | write)}", 0), ("(read | write)", [], 15))
        self.assertEqual(scan_expression("${ f(a | b) | trim, h } rest", 2), ("f(a | b)", ["trim", "h"], 23))

    def test_braces_quotes_and_comments(self):
        for code in ("{'a': 1}['a']", "'}'", '"|"', r"'it\'s }'", r"'\\'", "'''a'}\n|'''", '""', "{'a': {1: [2]}}",
                     "f(a, # } ' |\n b)"):
            with self.subTest(code=code):
                self.assertEqual(scan_expression(code + "}tail}", 0), (code, [], len(code) + 1))

    def test_unbalanced_text(self):
        for text in ("a", "", "(a}", "a)}", "a]}", "[a)}", "'a}", "'a\n'}", "a | h", "{a}", "a # }", "'''a'}"):
            with self.subTest(text=text), self.assertRaises(TemplateSyntaxError):
                scan_expression(text, 0)

    def test_empty_expression_and_bad_filters(self):
        for text in ("}", "  }", "| h}", "a | nope}", "a |}", "a | h,}", "a || h}"):
            with self.subTest(text=text), self.assertRaises(TemplateSyntaxError):
                scan_expression(text, 0)

    def test_start_is_validated(self):
        for start in (-1, 3):
            with self.subTest(start=start), self.assertRaises(ValueError):
                scan_expression("a}", start)
        with self.assertRaises(TemplateSyntaxError):
            scan_expression("a}", 2)


class TemplateTest(unittest.TestCase):
    def test_example_pipe_in_a_template(self):
        self.assertEqual(Template("mode ${(read | write)}").render(read=4, write=2), "mode 6")

    def test_plain_text_is_unchanged(self):
        for text in ("", "a", "$5 and 10% off\n", "a\n\n b", "{x} } $ {", "é\t\\n '\"", "a % b\n"):
            with self.subTest(text=text):
                self.assertEqual(Template(text).render(), text)

    def test_filters_run_left_to_right(self):
        self.assertEqual(Template("${x | h}").render(x="<a & 'b'>"), "&lt;a &amp; &#x27;b&#x27;&gt;")
        self.assertEqual(Template("${x | h,u}").render(x="<"), "%26lt%3B")
        self.assertEqual(Template("${x | u,h}").render(x="<"), "%3C")
        self.assertEqual(Template("${x | trim,u}").render(x=" a b "), "a+b")
        self.assertEqual(Template("[${x}]").render(x=None), "[None]")

    def test_control_lines(self):
        text = ("% for n in ns:  # numbers\n  % if n < 0:\nneg\n  % elif n == 0:\nzero\n"
                "  % else:\n${n}\n  % endif\n% endfor\n")
        self.assertEqual(Template(text).render(ns=[-1, 0, 7]), "neg\nzero\n7\n")
        self.assertEqual(Template("% for a, b in xs:\n${a}${b};\\\n% endfor").render(xs=[(1, 2)]), "12;\\\n")
        self.assertEqual(Template("% if x:\n% endif").render(x=1), "")

    def test_example_control_line_with_a_comment(self):
        text = "% for n in ns:  ## every price\n${n}\n% endfor\n"
        self.assertEqual(Template(text).render(ns=[3, 4]), "3\n4\n")

    def test_comment_marks_inside_a_line(self):
        self.assertEqual(Template("color ${'##fff'}\n").render(), "color ##fff\n")
        text = "% if x:  ## a\n${1}\n% elif y:  ## b\n${2}\n% else:  ## c\n${3}\n% endif  ## d\nend ## e"
        for x, y, expected in ((1, 0, "1"), (0, 1, "2"), (0, 0, "3")):
            with self.subTest(x=x, y=y):
                self.assertEqual(Template(text).render(x=x, y=y), expected + "\nend ## e")

    def test_comment_marks_in_a_string_of_a_control_line(self):
        # Cutting the line at the first ## would break the string literal.
        text = "% if x == '##':\nyes\n% endif\n% for c in '##':  ## both\n${c}\n% endfor\n"
        self.assertEqual(Template(text).render(x="##"), "yes\n#\n#\n")
        self.assertEqual(Template(text).render(x="#"), "#\n#\n")

    def test_block_that_holds_only_comments(self):
        text = "% if x:\n  ## nothing yet\n% endif\n% for n in ns:\n## nor here\n% endfor\nok"
        self.assertEqual(Template(text).render(x=1, ns=[1, 2]), "ok")

    def test_example_missing_closing_tag(self):
        with self.assertRaisesRegex(TemplateSyntaxError, "^line 2:"):
            Template('Hi\n<%def name="sign()">\nBye ${name}\n')

    def test_comment_and_escaped_percent(self):
        self.assertEqual(Template("## gone ${\na\n  ## gone\n %% b\n").render(), "a\n % b\n")
        self.assertEqual(Template("a ## stays").render(), "a ## stays")

    def test_defs(self):
        text = "${price(5)}|${price(6, 'eur')}<%def name=\"price(amount, currency='usd')\">${amount} ${currency}</%def>"
        self.assertEqual(Template(text).render(), "5 usd|6 eur")

    def test_def_body_sees_the_context(self):
        text = '<%def name="row(x)">\n% for y in ys:\n${x}${y}\n% endfor\n</%def>${row(1)}'
        self.assertEqual(Template(text).render(ys="ab"), "\n1a\n1b\n")

    def test_names(self):
        self.assertEqual(Template("${self}${str}").render(self=1, str=2), "12")
        self.assertEqual(Template("${x}% if").render(x=1), "1% if")
        with self.assertRaises(NameError):
            Template("${missing}").render()
        self.assertEqual(Template("% if 0:\n${missing}\n% endif\nok").render(), "ok")
        with self.assertRaises(ValueError):
            Template("a").render(__out=1)

    def test_renders_do_not_share_state(self):
        template = Template("% for x in xs:\n${x}\n% endfor\n${x}")
        self.assertEqual(template.render(xs=[1], x=9), "1\n1")
        self.assertEqual(template.render(xs=[], x=9), "9")

    def test_structure_errors(self):
        for text in ("% if x:\n", "% endif\n", "% for x in y:\n% endif\n", "% else:\n", "% if x\n% endif\n",
                     "% if x:\n% else:\n% else:\n% endif", "% if x:\n% else:\n% elif y:\n% endif",
                     "% for x in y:\n% else:\n% endfor", "% while x:\n", "%\n", "% if x: y\n% endif", "% if x:\n% else: y\n% endif",
                     "<%def name=\"f()\">", "</%def>", "<%def name=\"f\"></%def>", "<%def name=\"__f()\"></%def>",
                     "% if x:\n<%def name=\"f()\"></%def>\n% endif", "<%def name=\"f()\">\n% if x:\n</%def>",
                     "<% x = 1 %>", "${", "${}", "${a b}"):
            with self.subTest(text=text), self.assertRaises(TemplateSyntaxError):
                Template(text)

    def test_reserved_names_are_refused(self):
        # These names would overwrite the variables of the generated module.
        for text in ("% for __str in xs:\n${1}\n% endfor", "% for a, (__out, b) in xs:\n% endfor",
                     "<%def name=\"f(__out)\">${__out}</%def>", "<%def name=\"f(a, *__str)\"></%def>",
                     "<%def name=\"f(**__k)\"></%def>"):
            with self.subTest(text=text), self.assertRaises(TemplateSyntaxError):
                Template(text)
        self.assertEqual(Template("% for _x in xs:\n${_x}\n% endfor").render(xs=[1]), "1\n")

    def test_too_many_open_blocks_is_a_clean_error(self):
        text = "% if x:\n" * 150 + "% endif\n" * 150
        with self.assertRaises(TemplateSyntaxError):
            Template(text)

    def test_errors_name_the_line(self):
        for text, line in (("a\nb ${x y}\n", 2), ("a\n\n% if x:\nb\n", 3), ("% if x:\n% endif\n% endfor", 3),
                           ("% if x:\n% else:\n% else:\n% endif", 3)):
            with self.subTest(text=text), self.assertRaisesRegex(TemplateSyntaxError, rf"^line {line}:"):
                Template(text)


# ---------------------------------------------------------------- randomized checks

NAMES = ("a", "b", "c")


def random_expression(rng, depth):
    """Source text of a random expression, with every operand in parentheses."""
    if depth == 0:
        return rng.choice(NAMES + ("1", "2.5", "'}'", "'|'", "None"))

    def sub():
        return "(" + random_expression(rng, depth - 1) + ")"

    kind = rng.randrange(12)
    if kind == 0:
        return f"{sub()} {rng.choice(('+', '-', '*', '|', '&', '**', '%'))} {sub()}"
    if kind == 1:
        return f"{rng.choice(('-', 'not ', '~'))}{sub()}"
    if kind == 2:
        return f" {rng.choice(('and', 'or'))} ".join(sub() for _ in range(rng.randint(2, 3)))
    if kind == 3:
        return f"{sub()} {rng.choice(('<', '==', 'in', 'is not'))} {sub()} < {sub()}"
    if kind == 4:
        return f"{sub()} if {sub()} else {sub()}"
    if kind == 5:
        parameters = rng.choice(("", "a", "a, b=" + sub(), "*a, c", "a, /, *, c=" + sub() + ", **b"))
        return f"lambda {parameters}: {sub()}"
    if kind == 6:
        return f"{sub()}({sub()}, *{sub()}, k={sub()}, **{sub()})"
    if kind == 7:
        return f"{sub()}[{sub()}:{sub()}, {sub()}]"
    if kind == 8:
        return "{" + f"{sub()}: {sub()}, **{sub()}" + "}"
    if kind == 9:
        return f"[{sub()} for a, b in {sub()} if {sub()}]"
    if kind == 10:
        return f"({sub()},)"
    return f"{sub()}.name"


def random_block(rng, depth):
    """A random template as (source text, function from a context to the expected text)."""
    pieces = []
    for _ in range(rng.randint(0, 3)):
        kind = rng.randrange(6 if depth else 4)
        if kind == 0:
            text = rng.choice(("x", "$ {", "} | %", "50%", "  y'\""))
            pieces.append((text + "\n", lambda env, text=text: text + "\n"))
        elif kind == 1:
            name = rng.choice(NAMES)
            pieces.append(("${" + name + "}\n", lambda env, name=name: f"{env[name]}\n"))
        elif kind == 2:
            left, right = rng.choice(NAMES), rng.choice(NAMES)
            pieces.append(("<${(%s | %s) | trim}>\n" % (left, right),
                           lambda env, l=left, r=right: f"<{env[l] | env[r]}>\n"))
        elif kind == 3:
            name, add = rng.choice(NAMES), rng.randint(0, 9)
            pieces.append(("${(lambda v, w=%d: v + w)(%s)}\n" % (add, name),
                           lambda env, n=name, k=add: f"{env[n] + k}\n"))
        elif kind == 4:
            name, limit = rng.choice(NAMES), rng.randint(0, 7)
            yes, yes_text = random_block(rng, depth - 1)
            no, no_text = random_block(rng, depth - 1)
            pieces.append((f"  % if {name} < {limit}:\n{yes}% else:\n{no}%endif\n",
                           lambda env, n=name, k=limit, y=yes_text, z=no_text: y(env) if env[n] < k else z(env)))
        else:
            name, count = rng.choice(NAMES), rng.randint(0, 3)
            body, body_text = random_block(rng, depth - 1)

            def loop(env, n=name, k=count, run=body_text):
                out = ""
                for value in range(k):
                    env[n] = value
                    out += run(env)
                return out

            pieces.append((f"% for {name} in range({count}):\n{body}% endfor\n", loop))
    return "".join(p[0] for p in pieces), lambda env: "".join([p[1](env) for p in pieces])


class RandomTest(FileCase):
    def setUp(self):
        super().setUp()
        ignore_syntax_warnings(self)

    def test_expressions_keep_their_tree(self):
        rng = random.Random(4)
        for _ in range(1500):
            code = random_expression(rng, rng.randint(0, 3))
            self.assertTrue(same_tree(expression_source(code), code), code)

    def test_scanner_finds_the_known_end(self):
        rng = random.Random(5)
        for _ in range(1500):
            code = "(" + random_expression(rng, rng.randint(0, 3)) + ")"
            filters = [rng.choice(("h", "u", "trim")) for _ in range(rng.randint(0, 2))]
            before = rng.choice(("", "x}", "'"))
            held = code + (" | " + " , ".join(filters) if filters else "") + "}"
            self.assertEqual(scan_expression(before + held + "}'", len(before)),
                             (code, filters, len(before) + len(held)), held)

    def test_templates_match_a_direct_interpreter(self):
        rng = random.Random(6)
        for _ in range(400):
            text, expected = random_block(rng, 3)
            env = {name: rng.randint(0, 9) for name in NAMES}
            self.assertEqual(Template(text).render(**env), expected(dict(env)), text)

    def test_lookup_matches_a_full_listing(self):
        rng = random.Random(7)
        for round_number in range(60):
            roots, expected = [], {}
            for index in range(3):
                root = os.path.join(self.root, f"r{round_number}_{index}")
                os.mkdir(root)
                roots.append(root)
                for name in "wxyz":
                    kind = rng.randrange(3)
                    if kind == 0:
                        os.mkdir(os.path.join(root, name))
                    elif kind == 1:
                        expected.setdefault(name, self.put(root, name, "t"))
            lookup = TemplateLookup(roots)
            for name in "wxyz":
                if name in expected:
                    self.assertEqual(lookup.resolve(name), expected[name])
                else:
                    with self.assertRaises(TemplateNotFound):
                        lookup.resolve(name)


if __name__ == "__main__":
    unittest.main()
