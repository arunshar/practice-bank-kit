"""Tests for g034. Run with: practicebank test g034 --target solution"""

import random
import re
import unicodedata
import unittest

from solution import (
    Replacer,
    StreamingNormalizer,
    apply_backspaces,
    normalize,
    normalize_stream,
    remove_k_adjacent,
    replace_longest,
    run_pipeline,
    split_words,
    to_camel_case,
    to_snake_case,
)


# ----------------------------- brute forces --------------------------------
def brute_normalize(s):
    kept = "".join(
        " " if c.isspace() else c
        for c in s
        if c.isspace() or unicodedata.category(c) != "Cc"
    )
    return " ".join(kept.split()).lower()


def brute_backspace(s, marker="#"):
    while True:
        idx = s.find(marker)
        if idx == -1:
            return s
        s = s[: idx - 1] + s[idx + 1 :] if idx > 0 else s[1:]


def brute_k_adjacent(s, k):
    changed = True
    while changed:
        changed = False
        for i in range(len(s) - k + 1):
            if len(set(s[i : i + k])) == 1:
                s = s[:i] + s[i + k :]
                changed = True
                break
    return s


def brute_replace(text, table):
    out, i = [], 0
    while i < len(text):
        best = max((k for k in table if text.startswith(k, i)), key=len, default=None)
        if best is None:
            out.append(text[i])
            i += 1
        else:
            out.append(table[best])
            i += len(best)
    return "".join(out)


# ------------------------------- tests --------------------------------------
class TestNormalize(unittest.TestCase):
    def test_examples(self):
        cases = [
            ("  Hello,   World!  ", "hello, world!"),
            ("Line1\n\tLine2", "line1 line2"),
            ("a\x00b", "ab"),
            ("a \x07 b", "a b"),
            ("", ""),
            ("   \t\n ", ""),
            ("ACME Corp", "acme corp"),
        ]
        for raw, want in cases:
            self.assertEqual(normalize(raw), want, repr(raw))

    def test_single_and_idempotent(self):
        self.assertEqual(normalize("X"), "x")
        self.assertEqual(normalize("\x00"), "")
        s = "  Mixed\tCASE \x01 text\r\n"
        self.assertEqual(normalize(normalize(s)), normalize(s))

    def test_large(self):
        s = ("  Ab \t" * 50000) + "\x00"
        self.assertEqual(normalize(s), " ".join(["ab"] * 50000))

    def test_random_vs_brute(self):
        rng = random.Random(34)
        alphabet = "aB z\t\n\r\x00\x07 .,Q"
        for _ in range(2000):
            s = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 25)))
            self.assertEqual(normalize(s), brute_normalize(s), repr(s))


class TestStreaming(unittest.TestCase):
    def test_split_whitespace_run(self):
        self.assertEqual(normalize_stream(["Hello  ", "  ", " World  "]), "hello world")
        self.assertEqual(normalize_stream([]), "")
        self.assertEqual(normalize_stream(["", "   ", ""]), "")

    def test_incremental_emit(self):
        sn = StreamingNormalizer()
        self.assertEqual(sn.feed("ab  "), "ab")
        self.assertEqual(sn.feed("  cd"), " cd")
        self.assertEqual(sn.feed("  "), "")
        self.assertEqual(sn.finish(), "")

    def test_random_chunking(self):
        rng = random.Random(7)
        alphabet = "ab C\t\n\x00 "
        for _ in range(1000):
            s = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 30)))
            cuts = sorted(rng.sample(range(len(s) + 1), rng.randint(0, min(5, len(s) + 1))))
            chunks, prev = [], 0
            for c in cuts + [len(s)]:
                chunks.append(s[prev:c])
                prev = c
            self.assertEqual(normalize_stream(chunks), normalize(s), repr((s, chunks)))


class TestBackspace(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(apply_backspaces("abc#d"), "abd")
        self.assertEqual(apply_backspaces("ab##c"), "c")
        self.assertEqual(apply_backspaces("#a#"), "")
        self.assertEqual(apply_backspaces("a##b#c"), "c")

    def test_edges(self):
        self.assertEqual(apply_backspaces(""), "")
        self.assertEqual(apply_backspaces("#"), "")
        self.assertEqual(apply_backspaces("a"), "a")
        self.assertEqual(apply_backspaces("ab<c", marker="<"), "ac")
        with self.assertRaises(ValueError):
            apply_backspaces("x", marker="##")

    def test_random_vs_brute(self):
        rng = random.Random(1)
        for _ in range(2000):
            s = "".join(rng.choice("ab#") for _ in range(rng.randint(0, 20)))
            self.assertEqual(apply_backspaces(s), brute_backspace(s), s)


class TestKAdjacent(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(remove_k_adjacent("abcd", 2), "abcd")
        self.assertEqual(remove_k_adjacent("deeedbbcccbdaa", 3), "aa")
        self.assertEqual(remove_k_adjacent("pbbcggttciiippooaais", 2), "ps")
        self.assertEqual(remove_k_adjacent("aaaa", 2), "")

    def test_edges(self):
        self.assertEqual(remove_k_adjacent("", 2), "")
        self.assertEqual(remove_k_adjacent("a", 2), "a")
        self.assertEqual(remove_k_adjacent("aaaaa", 2), "a")
        with self.assertRaises(ValueError):
            remove_k_adjacent("aa", 1)

    def test_large(self):
        self.assertEqual(remove_k_adjacent("ab" * 100000 + "ba" * 100000, 2), "")

    def test_random_vs_brute(self):
        rng = random.Random(2)
        for _ in range(1500):
            k = rng.randint(2, 4)
            s = "".join(rng.choice("abc") for _ in range(rng.randint(0, 18)))
            self.assertEqual(remove_k_adjacent(s, k), brute_k_adjacent(s, k), (s, k))


class TestReplace(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(
            replace_longest("123 main st apt 4", {"st": "street", "apt": "apartment"}),
            "123 main street apartment 4",
        )
        self.assertEqual(replace_longest("abcd", {"a": "1", "ab": "2", "abc": "3"}), "3d")
        self.assertEqual(replace_longest("aaa", {"a": "aa"}), "aaaaaa")
        self.assertEqual(replace_longest("hello", {}), "hello")

    def test_edges(self):
        self.assertEqual(replace_longest("", {"a": "b"}), "")
        self.assertEqual(replace_longest("x", {"x": ""}), "")
        # A prefix of a key that never completes must fall back to one char.
        self.assertEqual(replace_longest("abx", {"abc": "Z", "b": "B"}), "aBx")
        with self.assertRaises(ValueError):
            Replacer({"": "x"})

    def test_reuse(self):
        r = Replacer({"rd": "road"})
        self.assertEqual(r.replace("main rd"), "main road")
        self.assertEqual(r.replace("rdrd"), "roadroad")

    def test_random_vs_brute(self):
        rng = random.Random(3)
        for _ in range(1500):
            keys = {
                "".join(rng.choice("ab") for _ in range(rng.randint(1, 3))): str(i)
                for i in range(rng.randint(0, 5))
            }
            text = "".join(rng.choice("abc") for _ in range(rng.randint(0, 20)))
            self.assertEqual(replace_longest(text, keys), brute_replace(text, keys), (text, keys))


class TestCase_(unittest.TestCase):
    def test_examples(self):
        cases = [
            ("firstName", "first_name", "firstName"),
            ("HTTPServerError", "http_server_error", "httpServerError"),
            ("  Customer ID  ", "customer_id", "customerId"),
            ("order-total_USD", "order_total_usd", "orderTotalUsd"),
            ("version2Beta", "version2_beta", "version2Beta"),
            ("__", "", ""),
        ]
        for raw, snake, camel in cases:
            self.assertEqual(to_snake_case(raw), snake, raw)
            self.assertEqual(to_camel_case(raw), camel, raw)

    def test_edges(self):
        self.assertEqual(split_words(""), [])
        self.assertEqual(split_words("A"), ["A"])
        self.assertEqual(split_words("ID"), ["ID"])
        self.assertEqual(split_words("getHTTP"), ["get", "HTTP"])
        self.assertEqual(split_words("2fa_code"), ["2fa", "code"])

    def test_random_properties(self):
        rng = random.Random(4)
        pattern = re.compile(r"^([a-z0-9]+(_[a-z0-9]+)*)?$")
        for _ in range(2000):
            s = "".join(rng.choice("aAbB1_- ") for _ in range(rng.randint(0, 15)))
            snake = to_snake_case(s)
            self.assertRegex(snake, pattern)
            self.assertEqual(to_snake_case(snake), snake)  # idempotent
            self.assertEqual(to_snake_case(to_camel_case(s)).replace("_", ""), snake.replace("_", ""))
            # No letters or digits are lost or invented.
            self.assertEqual(snake.replace("_", ""), "".join(c for c in s if c.isalnum()).lower())


class TestPipeline(unittest.TestCase):
    def test_order_matters(self):
        raw = "  Main  ST#t  "
        a = run_pipeline(raw, [apply_backspaces, normalize, lambda s: replace_longest(s, {"st": "street"})])
        self.assertEqual(a, "main street")
        b = run_pipeline(raw, [lambda s: replace_longest(s, {"st": "street"}), normalize])
        self.assertEqual(b, "main st#t")
        self.assertEqual(run_pipeline("x", []), "x")


class TestAdversarial(unittest.TestCase):
    def test_order_example_from_solution(self):
        raw = "a  #b"
        self.assertEqual(run_pipeline(raw, [apply_backspaces, normalize]), "a b")
        self.assertEqual(run_pipeline(raw, [normalize, apply_backspaces]), "ab")

    def test_longer_prefix_without_completion_falls_back(self):
        table = {"ab": "X", "abcd": "Y"}
        self.assertEqual(replace_longest("abcx", table), "Xcx")
        self.assertEqual(replace_longest("abcd", table), "Y")

    def test_streaming_one_char_chunks_with_unicode_space(self):
        raw = "\u00a0 Foo\u2003\t\x00Bar \u3000"
        self.assertEqual(normalize_stream(list(raw)), normalize(raw))
        self.assertEqual(normalize(raw), "foo bar")

    def test_k_adjacent_cascade_large(self):
        # "a"*k + ... nested so every removal exposes a new block.
        k = 3
        s = "".join("ab"[i % 2] for i in range(2000))
        nested = "".join(c * (k - 1) for c in s) + "".join(c for c in reversed(s))
        self.assertEqual(remove_k_adjacent(nested, k), "")

    def test_backspace_large_alternating(self):
        s = "ab#" * 100000
        self.assertEqual(apply_backspaces(s), "a" * 100000)


if __name__ == "__main__":
    unittest.main()
