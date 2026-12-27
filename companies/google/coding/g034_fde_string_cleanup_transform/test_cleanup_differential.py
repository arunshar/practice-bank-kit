"""Rule-by-rule string cleanup, every removal order, and a scan of every key length at each position."""
from __future__ import annotations

import random
import unicodedata
import unittest

SEED = 20261211
TARGET = 20000

# Greek capital sigma is left out on purpose. Its lower case depends on the
# next letter when a whole string is lower-cased, and question.md does not say
# which form the cleanup must produce.
# The sharp s, the capital sharp s, the fi ligature and the full-width A are
# included because question.md fixes str.lower() for the base task. Their
# casefold() or NFKC forms differ from their lower() forms, so an
# implementation that uses casefold() or NFKC (follow-up 1 only) fails here.
NORM_CHARS = [
    "a", "Z", "q", "É", "İ", "7", ",", "#", "ß", "ẞ", "ﬁ", "Ａ",
    " ", " ", " ", "\t", "\n", "\r", "\x0b", "\x0c", "\x1c", "\x1f", "\x85",
    " ", " ", " ", "　",
    "\x00", "\x07", "\x7f", "\x9f", "​",
]
CASE_CHARS = "aAbBzZ019éÉ_- ."


def oracle_normalize(s):
    """Drop non-whitespace Cc characters, cut the rest into words at whitespace, join with one space."""
    kept = [c for c in s if c.isspace() or unicodedata.category(c) != "Cc"]
    words, cur = [], ""
    for c in kept:
        if c.isspace():
            if cur:
                words.append(cur)
            cur = ""
        else:
            cur += c
    if cur:
        words.append(cur)
    return " ".join("".join(c.lower() for c in w) for w in words)


def oracle_backspace(s, marker="#"):
    """Delete the leftmost marker and the character just before it, until no marker is left."""
    if len(marker) != 1:
        raise ValueError("marker must be one character")
    while marker in s:
        i = s.index(marker)
        s = s[: max(i - 1, 0)] + s[i + 1:]
    return s


def oracle_k_adjacent(s, k):
    """Try every order of removing a block of k equal characters and collect the end states."""
    if k < 2:
        raise ValueError("k must be at least 2")
    seen, finals, todo = set(), set(), [s]
    while todo:
        t = todo.pop()
        if t in seen:
            continue
        seen.add(t)
        moved = False
        for i in range(len(t) - k + 1):
            if t[i:i + k] == t[i] * k:
                moved = True
                todo.append(t[:i] + t[i + k:])
        if not moved:
            finals.add(t)
    return finals


def oracle_replace(text, table):
    """At each position try every key length from longest to shortest, else copy one character."""
    if any(key == "" for key in table):
        raise ValueError("empty key")
    longest = max((len(key) for key in table), default=0)
    out, i = [], 0
    while i < len(text):
        for size in range(longest, 0, -1):
            piece = text[i:i + size]
            if len(piece) == size and piece in table:
                out.append(table[piece])
                i += size
                break
        else:
            out.append(text[i])
            i += 1
    return "".join(out)


def oracle_split_words(s):
    """Cut at non-alphanumeric characters, then test the two capital-letter rules at every position."""
    segments, cur = [], ""
    for c in s:
        if c.isalnum():
            cur += c
        else:
            if cur:
                segments.append(cur)
            cur = ""
    if cur:
        segments.append(cur)
    words = []
    for seg in segments:
        cuts = [0]
        for i in range(1, len(seg)):
            prev, c = seg[i - 1], seg[i]
            nxt = seg[i + 1] if i + 1 < len(seg) else ""
            if c.isupper() and (prev.islower() or prev.isdigit()):
                cuts.append(i)
            elif c.isupper() and prev.isupper() and nxt.islower():
                cuts.append(i)
        cuts.append(len(seg))
        words.extend(seg[a:b] for a, b in zip(cuts, cuts[1:]))
    return words


def oracle_snake(s):
    return "_".join(w.lower() for w in oracle_split_words(s))


def oracle_camel(s):
    words = oracle_split_words(s)
    if not words:
        return ""
    return words[0].lower() + "".join(w[:1].upper() + w[1:].lower() for w in words[1:])


def oracle_pipeline(s, steps):
    for step in steps:
        s = step(s)
    return s


PLAIN_STEPS = [
    str.upper,
    lambda s: s[::-1],
    lambda s: s + "#",
    lambda s: s.replace(" ", ""),
    lambda s: s * 2,
]


def random_chunks(rng, s):
    cuts = sorted(rng.randint(0, len(s)) for _ in range(rng.randint(0, 5)))
    chunks, prev = [], 0
    for c in cuts + [len(s)]:
        chunks.append(s[prev:c])
        prev = c
    return chunks


class CleanupDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        def same(name, got, want, inp):
            nonlocal checked
            checked += 1
            if got != want:
                self.fail(f"{name} seed {SEED} {inp!r} got {got!r} want {want!r}")

        def check_normalize(s):
            same("normalize", solution.normalize(s), oracle_normalize(s), s)

        def check_stream(s, chunks):
            sn = solution.StreamingNormalizer()
            out, prefix = "", ""
            for ch in chunks:
                prefix += ch
                out += sn.feed(ch)
                same("stream feed", out, oracle_normalize(prefix), (s, chunks, prefix))
            out += sn.finish()
            same("stream finish", out, oracle_normalize(s), (s, chunks))
            same("normalize_stream", solution.normalize_stream(iter(chunks)), oracle_normalize(s), chunks)

        def check_backspace(s, marker):
            same("apply_backspaces", solution.apply_backspaces(s, marker), oracle_backspace(s, marker), (s, marker))

        def check_k(s, k):
            finals = oracle_k_adjacent(s, k)
            if len(finals) != 1:
                self.fail(f"oracle end state not unique seed {SEED} {(s, k)!r} {finals!r}")
            same("remove_k_adjacent", solution.remove_k_adjacent(s, k), finals.pop(), (s, k))

        def check_replace(table, texts):
            r = solution.Replacer(table)
            for text in texts:
                want = oracle_replace(text, table)
                same("Replacer.replace", r.replace(text), want, (text, table))
                same("replace_longest", solution.replace_longest(text, table), want, (text, table))

        def check_case(s):
            same("split_words", solution.split_words(s), oracle_split_words(s), s)
            same("to_snake_case", solution.to_snake_case(s), oracle_snake(s), s)
            same("to_camel_case", solution.to_camel_case(s), oracle_camel(s), s)

        # Hand-picked edge samples first.
        for s in [
            "  Hello,   World!  ", "Line1\n\tLine2", "a\x00b", "a \x07 b", "", "   \t\n ", "ACME Corp",
            "X", "\x00", "\x85a\x85", "a​b", "İ", "\x1cA\x1fB\x1e", "  Foo \t\x00Bar 　",
            "a\x7f\x9fb", " ", "#a#", "Stra\u00dfe \u1e9e \ufb01x \uff21\uff22",
        ]:
            check_normalize(s)
            check_stream(s, list(s))
            check_stream(s, [s])
        check_stream("", [])
        check_stream("ab    cd  ", ["ab  ", "  cd", "  "])
        check_stream("Hello     World  ", ["Hello  ", "  ", " World  "])
        check_stream("", ["", "", ""])

        for s, marker in [
            ("abc#d", "#"), ("ab##c", "#"), ("#a#", "#"), ("a##b#c", "#"), ("", "#"), ("#", "#"),
            ("a", "#"), ("ab<c", "<"), ("###a", "#"), ("aaab", "a"), ("x y  z", " "), ("abé#", "#"),
        ]:
            check_backspace(s, marker)
        for marker in ["", "##", "ab"]:
            with self.assertRaises(ValueError, msg=f"marker seed {SEED} {marker!r}"):
                solution.apply_backspaces("ab#", marker)
            checked += 1

        for s, k in [
            ("abcd", 2), ("deeedbbcccbdaa", 3), ("pbbcggttciiippooaais", 2), ("aaaa", 2), ("", 2),
            ("a", 2), ("aaaaa", 2), ("abba", 2), ("abbbaa", 3), ("aaa", 4), ("aabbaa", 2),
        ]:
            check_k(s, k)
        for k in [1, 0, -1]:
            with self.assertRaises(ValueError, msg=f"k seed {SEED} {k!r}"):
                solution.remove_k_adjacent("aab", k)
            checked += 1

        check_replace({"st": "street", "apt": "apartment"}, ["123 main st apt 4", "st", "s t", ""])
        check_replace({"a": "1", "ab": "2", "abc": "3"}, ["abcd", "abab", "aabc", "c"])
        check_replace({"a": "aa"}, ["aaa", "bab"])
        check_replace({}, ["hello", ""])
        check_replace({"x": ""}, ["x", "xyx"])
        check_replace({"abc": "Z", "b": "B"}, ["abx", "abcb"])
        check_replace({"ab": "X", "abcd": "Y"}, ["abcx", "abcd", "abcab"])
        check_replace({"a": "b", "b": "a"}, ["abba"])
        for table in [{"": "x"}, {"a": "1", "": "y"}]:
            with self.assertRaises(ValueError, msg=f"Replacer seed {SEED} {table!r}"):
                solution.Replacer(table)
            with self.assertRaises(ValueError, msg=f"replace_longest seed {SEED} {table!r}"):
                solution.replace_longest("abc", table)
            checked += 2

        for s in [
            "firstName", "HTTPServerError", "  Customer ID  ", "order-total_USD", "version2Beta", "__",
            "", "A", "ID", "getHTTP", "2fa_code", "ABc", "aBCd", "A2B", "AB2c", "a1B", "ÉÉé",
        ]:
            check_case(s)

        same("run_pipeline empty", solution.run_pipeline("x", []), "x", "x")
        same(
            "run_pipeline order",
            solution.run_pipeline("a  #b", [solution.apply_backspaces, solution.normalize]),
            oracle_normalize(oracle_backspace("a  #b")),
            "a  #b",
        )
        same(
            "run_pipeline order",
            solution.run_pipeline("a  #b", [solution.normalize, solution.apply_backspaces]),
            oracle_backspace(oracle_normalize("a  #b")),
            "a  #b",
        )

        # Random small inputs.
        while checked < TARGET:
            s = "".join(rng.choice(NORM_CHARS) for _ in range(rng.randint(0, 16)))
            check_normalize(s)
            check_stream(s, random_chunks(rng, s))

            marker = rng.choice("#<a ")
            b = "".join(rng.choice("ab#< ") for _ in range(rng.randint(0, 14)))
            check_backspace(b, marker)

            k = rng.randint(2, 4)
            letters = rng.choice(["ab", "abc"])
            check_k("".join(rng.choice(letters) for _ in range(rng.randint(0, 12))), k)

            table = {}
            for _ in range(rng.randint(0, 5)):
                key = "".join(rng.choice("abc") for _ in range(rng.randint(1, 4)))
                table[key] = rng.choice(["", "x", "a", "ab", "ba", "Q", str(len(table))])
            texts = ["".join(rng.choice("abc ") for _ in range(rng.randint(0, 16))) for _ in range(2)]
            check_replace(table, texts)

            check_case("".join(rng.choice(CASE_CHARS) for _ in range(rng.randint(0, 14))))

            steps = [rng.choice(PLAIN_STEPS) for _ in range(rng.randint(0, 4))]
            p = "".join(rng.choice("ab #") for _ in range(rng.randint(0, 6)))
            same("run_pipeline", solution.run_pipeline(p, iter(steps)), oracle_pipeline(p, steps), (p, len(steps)))
            mixed = rng.sample(
                [
                    (solution.normalize, oracle_normalize),
                    (solution.apply_backspaces, oracle_backspace),
                    (solution.to_snake_case, oracle_snake),
                ],
                rng.randint(1, 3),
            )
            same(
                "run_pipeline mixed",
                solution.run_pipeline(s, [pair[0] for pair in mixed]),
                oracle_pipeline(s, [pair[1] for pair in mixed]),
                (s, [pair[1].__name__ for pair in mixed]),
            )


if __name__ == "__main__":
    unittest.main()
