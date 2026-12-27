import random
import re
import unittest

from solution import extract_contacts, extract_emails, extract_emails_from_chunks


def balanced(piece):
    """True when piece is one complete comment, checked by repeated deletion."""
    parens = re.sub(r"[^()]", "", re.sub(r"\\.", "", piece, flags=re.S))
    while "()" in parens:
        parens = parens.replace("()", "")
    return parens == "" and not re.search(r"\\$", re.sub(r"\\.", "", piece, flags=re.S))


def brute_contacts(log):
    """Slow reference: cut out quotes and comments, then use regexes per record."""
    quotes, records, text, i = [], [], "", 0
    closed = True
    while i < len(log):
        if log[i] == '"':
            m = re.compile(r'"(?:\\.|[^"\\])*"', re.S).match(log, i)
            if not m:
                closed = False
                break
            text += chr(0xE000 + len(quotes))
            quotes.append(m.group())
            i = m.end()
        elif log[i] == "(":
            end = next((j for j in range(i + 2, len(log) + 1)
                        if log[j - 1] == ")" and balanced(log[i:j])), None)
            if end is None:
                closed = False
                break
            i = end
        else:
            if log[i] == ";":
                records.append(text)
                text = ""
            else:
                text += log[i]
            i += 1
    if closed:
        records.append(text)

    def restore(s, raw):
        def one(m):
            q = quotes[ord(m.group()) - 0xE000]
            return q if raw else re.sub(r"\\(.)", r"\1", q[1:-1], flags=re.S)
        return re.sub("[\ue000-\uf8ff]", one, s)

    out = []
    for rec in records:
        name, addr = "", rec
        if "<" in rec or ">" in rec:
            m = re.fullmatch(r"([^<>]*)<([^<>]*)>[^<>]*", rec, re.S)
            if not m:
                continue
            name, addr = m.groups()
        m = re.fullmatch(
            r"\s*([^\s@,:\[\]\\)]+)\s*@\s*([^\s@,:\[\]\\)\ue000-\uf8ff]+)\s*", addr)
        if m:
            out.append((" ".join(restore(name, False).split()),
                        restore(m[1], True) + "@" + m[2]))
    return out


def brute_emails(log):
    out = []
    for _, a in brute_contacts(log):
        if all(a.lower() != b.lower() for b in out):
            out.append(a)
    return out


class TestExamples(unittest.TestCase):
    def check(self, log, expected):
        self.assertEqual(extract_emails(log), expected)
        self.assertEqual(brute_emails(log), expected)

    def test_question_table(self):
        self.check("ann@x.com;bob@y.org", ["ann@x.com", "bob@y.org"])
        self.check("Ann Lee <ann@x.com>; ann@x.com", ["ann@x.com"])
        self.check('"Lee; Ann" <ann@x.com>; bob@y.org', ["ann@x.com", "bob@y.org"])
        self.check("ann(home; (old))@x.com (main)", ["ann@x.com"])
        self.check("Bob (fake@z.com) <bob@y.org>", ["bob@y.org"])
        self.check("Ann@X.com; ann@x.COM", ["Ann@X.com"])
        self.check("; no address here ;; a@b@c ;", [])

    def test_empty_and_blank(self):
        for log in ("", " ", ";", ";;;", "\n;\t", "()", '""', "<>", "@", "<@>"):
            self.check(log, [])

    def test_trailing_semicolon_and_newlines(self):
        self.check("\n a@x ;\n b@y ;\n", ["a@x", "b@y"])
        self.check("a@x\nb@y", [])

    def test_missing_side(self):
        self.check("@x.com; ann@; ann @ ; b@y", ["b@y"])

    def test_whitespace_rule(self):
        self.check("ann (work) @ (hq) x.com", ["ann@x.com"])
        self.check("ann lee@x.com", [])
        self.check("ann@x .com", [])
        self.check("ann@x.com trailing", [])
        self.check("< ann@x.com\t>", ["ann@x.com"])

    def test_comment_rules(self):
        self.check("jo(x)e@x(y).com", ["joe@x.com"])
        self.check(r"a(\);b@y;\()@x", ["a@x"])
        self.check('a(")@x;b@y', ["a@x", "b@y"])
        self.check("(((;)))a@x", ["a@x"])
        self.check("<a(>)@x>", ["a@x"])
        self.check("a@x)", [])

    def test_quote_rules(self):
        self.check('"a;b"@x.com', ['"a;b"@x.com'])
        self.check(r'"a\";b c"@x.com', [r'"a\";b c"@x.com'])
        self.check('"(" <a@x>; b@y', ["a@x", "b@y"])
        self.check('"<z@z>" <a@x>', ["a@x"])
        self.check('a@"x"', [])
        self.check('Ann "b"@x', [])
        self.check(r'"\\" <a@x>', ["a@x"])

    def test_angle_rules(self):
        self.check("me@home <a@x> tail b@y", ["a@x"])
        self.check("<a@x> <b@y>; c@z", ["c@z"])
        self.check("<<a@x>; c@z", ["c@z"])
        self.check("<a@x>>; c@z", ["c@z"])
        self.check("a@x>; c@z", ["c@z"])
        self.check("<a@x; c@z", ["c@z"])
        self.check("<a@x", [])
        self.check("a@x <>", [])

    def test_unclosed_drops_only_last_record(self):
        self.check('a@x; b@y "open; c@z', ["a@x"])
        self.check("a@x; b@y (open; c@z", ["a@x"])
        self.check("a@x; b@y ((open); c@z", ["a@x"])
        self.check('a@x; "b\\', ["a@x"])

    def test_forbidden_characters(self):
        for bad in ("a,b@x", "a@x,", "mailto:a@x", "a@[1.2.3.4]", "a]@x", "a[@x", "a\\b@x"):
            self.check(bad + ";ok@x", ["ok@x"])
        self.check("Dr, Ann: <a@x>", ["a@x"])

    def test_non_ascii_text(self):
        self.check("Jos\u00e9 <JOS\u00c9@x>; jos\u00e9@X; \u0661@x", ["JOS\u00c9@x", "\u0661@x"])
        self.check("a@x\u00a0; b\u2003@y; c\u00a0d@z", ["a@x", "b@y"])
        # Lowercase keeps sharp s, so these two stay different.
        self.check("stra\u00dfe@x; strasse@x", ["stra\u00dfe@x", "strasse@x"])

    def test_state_does_not_leak_into_the_next_record(self):
        self.check(r"(a\\)b@x;c@y", ["b@x", "c@y"])
        self.check("a b@@x>; c@y", ["c@y"])
        self.check('Ann "q" (c) <a@x> "tail;"; b@y', ["a@x", "b@y"])
        self.check('<a@x> "open; b@y', [])
        self.check('""@x; a""@y', ['""@x', 'a""@y'])

    def test_duplicates_keep_first_order_and_spelling(self):
        self.check("B@x; a@x; b@X; A@x; c@x", ["B@x", "a@x", "c@x"])


class TestVariants(unittest.TestCase):
    def test_chunk_example(self):
        self.assertEqual(
            extract_emails_from_chunks(["Ann <an", "n@x.com>; b", "ob@y.org"]),
            ["ann@x.com", "bob@y.org"])
        self.assertEqual(extract_emails_from_chunks([]), [])

    def test_every_cut(self):
        log = r'"L\"; A" <a@x>; (n(;)\)) b @ y; "q;r"@z; A@X'
        want = ["a@x", "b@y", '"q;r"@z']
        self.assertEqual(extract_emails(log), want)
        for i in range(len(log) + 1):
            for j in range(i, len(log) + 1):
                self.assertEqual(
                    extract_emails_from_chunks(iter([log[:i], log[i:j], log[j:]])), want)

    def test_contacts(self):
        self.assertEqual(
            extract_contacts('"Lee; Ann" (work) <ann@x.com>; bob@y.org'),
            [("Lee; Ann", "ann@x.com"), ("", "bob@y.org")])
        self.assertEqual(
            extract_contacts('  Ann \n (x)  "\\"Ace\\""  Lee<a@x> Jr; Z <A@x>; <c@x>; "q"@x'),
            [('Ann "Ace" Lee', "a@x"), ("Z", "A@x"), ("", "c@x"), ("", '"q"@x')])


class TestRandomAndScale(unittest.TestCase):
    def test_random_characters(self):
        rng = random.Random(55)
        nonempty = 0
        for _ in range(90000):
            log = "".join(rng.choices('aB@;<>()"\\ ,', [6, 4, 7, 4, 3, 3, 2, 2, 2, 1, 3, 1],
                                      k=rng.randint(0, 16)))
            want = brute_contacts(log)
            nonempty += bool(want)
            self.assertEqual(extract_contacts(log), want, log)
            self.assertEqual(extract_emails(log), brute_emails(log), log)
        self.assertGreater(nonempty, 500)

    def test_random_pieces(self):
        rng = random.Random(56)
        pieces = ["a@x", "A@X", "b", "@", "x.com", ";", ";", " ", "<", ">", "<c@y>", "(;)",
                  "(a(b)", ")", '"p;q"', r'"\""', r"(\))", '"', "(", "\n", "Ann ", ","]
        for _ in range(15000):
            log = "".join(rng.choices(pieces, k=rng.randint(1, 9)))
            self.assertEqual(extract_contacts(log), brute_contacts(log), log)
            self.assertEqual(extract_emails(log), brute_emails(log), log)

    def test_deep_comment_and_long_log(self):
        deep = "(" * 100000 + ";" + ")" * 100000
        self.assertEqual(extract_emails("a" + deep + "@x;b@y"), ["a@x", "b@y"])
        log = ";".join("N%d <u%d@x.com>" % (i, i % 5000) for i in range(20000))
        self.assertEqual(extract_emails(log), ["u%d@x.com" % i for i in range(5000)])


if __name__ == "__main__":
    unittest.main()
