import random
import unittest

from solution import (
    compress,
    compress_bounded,
    compress_stream,
    compress_to_length,
    compress_without_zero,
    compress_word,
)

SOURCE = "abcd/erfgsh/google.com.abc"
FULL = "a2d/e4h/g4e.c1m.a1c"
CAP_2 = "a2d/e4h/g4e.c4c"
CAP_1 = "a2d/e4h/g10c"
PATH = "docs.example.org/billing/invoices/draft.v2.final"


def brute(path, cap=None, plain=1):
    """Scan one character at a time and build each group of characters by hand.

    Groups of at most `plain` characters stay unchanged."""
    out = ""
    group = ""
    dots = 0

    def flush(text):
        if len(text) <= plain:
            return text
        inner = 0
        for position in range(len(text)):
            if 0 < position < len(text) - 1:
                inner += 1
        return text[0] + str(inner) + text[len(text) - 1]

    for ch in path:
        if ch == "/":
            out += flush(group) + "/"
            group = ""
            dots = 0
        elif ch == ".":
            dots += 1
            # The dot survives only while a new minor part is still allowed.
            if cap is None or dots < cap:
                out += flush(group) + "."
                group = ""
        else:
            group += ch
    return out + flush(group)


def random_path(rng, alphabet="ab7Z./", longest=30):
    return "".join(rng.choice(alphabet) for _ in range(rng.randint(0, longest)))


BAD_CAPS = (0, -1, 1.5, "2", True)


class SourceExampleTests(unittest.TestCase):
    def test_part_1(self):
        self.assertEqual(compress(SOURCE), FULL)

    def test_part_2(self):
        for m, expected in ((2, CAP_2), (1, CAP_1), (5, FULL), (3, FULL)):
            with self.subTest(m=m):
                self.assertEqual(compress_bounded(SOURCE, m), expected)


class WordTests(unittest.TestCase):
    def test_short_lengths(self):
        cases = {"": "", "ab": "a0b", "abc": "a1c", "abcd": "a2d"}
        for single in ("keep", "zero", "reject"):
            for text, expected in cases.items():
                with self.subTest(text=text, single=single):
                    self.assertEqual(compress_word(text, single), expected)

    def test_one_character(self):
        self.assertEqual(compress_word("c"), "c")
        self.assertEqual(compress_word("c", "zero"), "c0c")
        with self.assertRaises(ValueError):
            compress_word("c", "reject")

    def test_count_with_several_digits(self):
        for inner in (9, 10, 99, 100, 1234):
            self.assertEqual(compress_word("a" + "x" * inner + "b"), f"a{inner}b")

    def test_bad_input(self):
        for text in ("a/b", "a.b", ".", "/"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                compress_word(text)
        with self.assertRaises(ValueError):
            compress_word("abc", "drop")


class PathTests(unittest.TestCase):
    def test_examples(self):
        cases = {
            "a/ab/abc/abcd": "a/a0b/a1c/a2d",
            "/api//v1/": "/a1i//v01/",
            "": "",
            PATH: "d2s.e5e.o1g/b5g/i6s/d3t.v02.f3l",
        }
        for path, expected in cases.items():
            with self.subTest(path=path):
                self.assertEqual(compress(path), expected)

    def test_only_separators_are_kept(self):
        for path in ("/", ".", "//", "..", "./.", "/../"):
            with self.subTest(path=path):
                self.assertEqual(compress(path), path)

    def test_scheme_is_plain_text(self):
        self.assertEqual(compress("scheme://pay.example.com"), "s5://p1y.e5e.c1m")

    def test_digits_case_unicode_and_blanks(self):
        self.assertEqual(compress("12345/ABCd"), "135/A2d")
        self.assertEqual(compress("\u00e9t\u00e9s.\u6771\u4eac\u90fd"), "\u00e92s.\u67711\u90fd")
        text = " \n\t.\u0661\u0662\u0663/\u00a0"
        expected = " 1\t.\u06611\u0663/\u00a0"
        self.assertEqual(compress(text), expected)
        self.assertEqual("".join(compress_stream(text)), expected)

    def test_random_against_brute_force(self):
        rng = random.Random(41)
        for _ in range(3000):
            path = random_path(rng)
            self.assertEqual(compress(path), brute(path), path)


class BoundedTests(unittest.TestCase):
    def test_exactly_m_and_one_more(self):
        self.assertEqual(compress_bounded("aa.bb", 2), "a0a.b0b")
        self.assertEqual(compress_bounded("aa.bb.cc", 2), "a0a.b2c")
        self.assertEqual(compress_bounded("x.y.z/k", 2), "x.y0z/k")

    def test_cap_is_per_major_part(self):
        self.assertEqual(compress_bounded("a.b/c.d/e.f", 2), "a.b/c.d/e.f")
        self.assertEqual(compress_bounded("a.b.c/d.e", 2), "a.b0c/d.e")

    def test_empty_minors_count_toward_the_cap(self):
        self.assertEqual(compress_bounded("a..b", 3), "a..b")
        self.assertEqual(compress_bounded("a..b", 2), "a.b")
        self.assertEqual(compress_bounded("a...", 2), "a.")
        self.assertEqual(compress_bounded("...", 1), "")
        self.assertEqual(compress_bounded("", 1), "")

    def test_joining_uses_the_original_characters(self):
        # Compressing first and joining later would count the wrong characters.
        self.assertEqual(compress_bounded("a.hello.world", 2), "a.h8d")

    def test_empty_parts_inside_the_joined_tail(self):
        for path, m, expected in (("a..bc..", 2, "a.b0c"), ("x..y", 2, "x.y"), ("x...", 3, "x.."),
                                  (".ab.cd", 1, "a2d"), ("/..q/", 2, "/.q/")):
            with self.subTest(path=path, m=m):
                self.assertEqual(compress_bounded(path, m), expected)
                self.assertEqual("".join(compress_stream(path, m)), expected)

    def test_digits_in_the_input_are_plain_characters(self):
        self.assertEqual(compress_bounded("9.1.2", 2), "9.102")
        self.assertEqual(compress_bounded("9.1.2", 1), "912")
        self.assertEqual(compress(FULL), "a1d/e1h/g1e.c1m.a1c")  # compressing twice is not stable

    def test_a_new_digit_in_the_count(self):
        self.assertEqual(compress_bounded("k.aaaaa.bbbbbb", 2), "k.a9b")
        self.assertEqual(compress_bounded("k.aaaaaa.bbbbbb", 2), "k.a10b")

    def test_bad_cap(self):
        for m in BAD_CAPS + (None,):
            with self.subTest(m=m), self.assertRaises(ValueError):
                compress_bounded("a.b", m)

    def test_random_against_brute_force(self):
        rng = random.Random(42)
        for _ in range(3000):
            path, m = random_path(rng, alphabet="abc.../"), rng.randint(1, 6)
            got = compress_bounded(path, m)
            self.assertEqual(got, brute(path, m), (path, m))
            self.assertTrue(all(major.count(".") < m for major in got.split("/")))


class StreamTests(unittest.TestCase):
    def test_examples(self):
        for path in (SOURCE, PATH, "a/ab/abc/abcd", "/api//v1/", "", "a", "ab", "abc", "./"):
            for m in (None, 1, 2, 3, 5):
                with self.subTest(path=path, m=m):
                    self.assertEqual("".join(compress_stream(iter(path), m)), brute(path, m))

    def test_finished_part_is_out_before_more_input_is_read(self):
        for text, m, expected in (("abcd/", None, "a2d"), ("ab.cd.efg/", 2, "a0b.c3g")):
            def source():
                yield from text
                raise RuntimeError("read too far")

            seen = ""
            with self.assertRaises(RuntimeError):
                for piece in compress_stream(source(), m):
                    seen += piece
            self.assertTrue(seen.startswith(expected), seen)

    def test_bad_items_and_bad_cap(self):
        for items in (["ab"], [""], ["a", 7]):
            with self.subTest(items=items), self.assertRaises(ValueError):
                list(compress_stream(items))
        for m in BAD_CAPS:
            with self.subTest(m=m), self.assertRaises(ValueError):
                list(compress_stream("a.b", m))

    def test_random_against_brute_force(self):
        rng = random.Random(44)
        for _ in range(3000):
            path, m = random_path(rng, alphabet="abZ7../"), rng.choice([None, 1, 2, 3, 4])
            self.assertEqual("".join(compress_stream(path, m)), brute(path, m), (path, m))


class LengthTests(unittest.TestCase):
    def test_example_ranges(self):
        self.assertEqual((len(FULL), len(CAP_2), len(CAP_1)), (19, 15, 12))
        expected = {1000: FULL, 19: FULL, 18: CAP_2, 15: CAP_2, 14: CAP_1, 12: CAP_1, 11: None, 0: None}
        for limit, result in expected.items():
            with self.subTest(limit=limit):
                self.assertEqual(compress_to_length(SOURCE, limit), result)

    def test_empty_results(self):
        self.assertEqual(compress_to_length("", 0), "")
        self.assertEqual(compress_to_length("..", 0), "")
        self.assertIsNone(compress_to_length("a", 0))

    def test_uneven_major_parts(self):
        # The largest useful cap comes from the last major part, not from the first one.
        path = "a/b.c/d.e.fff.ggg"
        full = "a/b.c/d.e.f1f.g1g"
        self.assertEqual(compress_to_length(path, len(full)), full)
        self.assertEqual(compress_to_length(path, len(full) - 1), "a/b.c/d.e.f4g")

    def test_bad_limit(self):
        for limit in (-1, 2.0, None, False):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                compress_to_length("a", limit)

    def test_output_never_shrinks_when_the_cap_grows(self):
        # compress_to_length depends on this, so check every pair of part lengths near a digit change.
        for a in range(0, 16):
            for b in list(range(0, 16)) + [100, 101, 102, 103]:
                path = "z." + "a" * a + "." + "b" * b
                sizes = [len(compress_bounded(path, m)) for m in (1, 2, 3)]
                self.assertEqual(sizes, sorted(sizes), (a, b))

    def test_random_against_trying_every_cap(self):
        rng = random.Random(43)
        for _ in range(2000):
            path = random_path(rng, alphabet="abcd.../", longest=40)
            limit = rng.randint(0, 25)
            expected, best_cap = None, 0
            for m in range(1, path.count(".") + 2):
                candidate = brute(path, m)
                if len(candidate) <= limit:
                    expected, best_cap = candidate, m
            self.assertEqual(compress_to_length(path, limit), expected, (path, limit, best_cap))


class WithoutZeroTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(compress_without_zero("a/ab/abc/abcd"), "a/ab/a1c/a2d")
        self.assertEqual(compress_without_zero("x.y.z/k", 2), "x.yz/k")
        self.assertEqual(compress_without_zero(SOURCE), FULL)
        self.assertEqual(compress_without_zero(SOURCE, 1), CAP_1)

    def test_bad_cap(self):
        for m in BAD_CAPS:
            with self.subTest(m=m), self.assertRaises(ValueError):
                compress_without_zero("a.b", m)

    def test_random_against_brute_force(self):
        rng = random.Random(45)
        for _ in range(1500):
            path, m = random_path(rng), rng.choice([None, 1, 2, 3])
            self.assertEqual(compress_without_zero(path, m), brute(path, m, plain=2), (path, m))


class ScaleTests(unittest.TestCase):
    def test_many_minor_parts(self):
        path = "ab." * 100_000 + "ab"
        self.assertEqual(len(compress(path)), 4 * 100_000 + 3)
        self.assertEqual(compress_bounded(path, 1), "a200000b")
        self.assertEqual(compress_to_length(path, 11), "a200000b")
        self.assertEqual(compress_to_length(path, 12), "a0b.a199998b")


if __name__ == "__main__":
    unittest.main()
