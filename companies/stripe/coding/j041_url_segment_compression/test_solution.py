import random
import unittest

from solution import (
    compress_path,
    compress_path_capped,
    compress_segment,
    compress_stream,
    compress_to_length,
)

PATH = "docs.example.org/billing/invoices/draft.v2.final"
FULL = "d2s.e5e.o1g/b5g/i6s/d3t.v2.f3l"
CAP_2 = "d2s.e8g/b5g/i6s/d3t.v5l"
CAP_1 = "d12g/b5g/i6s/d10l"


def brute(path, cap=None):
    """Scan one character at a time and build each group of characters by hand."""
    out = ""
    group = ""
    dots = 0

    def flush(text):
        inner = 0
        for position in range(len(text)):
            if 0 < position < len(text) - 1:
                inner += 1
        return text if inner == 0 else text[0] + str(inner) + text[len(text) - 1]

    for ch in path:
        if ch == "/":
            out += flush(group) + "/"
            group = ""
            dots = 0
        elif ch == ".":
            dots += 1
            # The dot survives only while a new minor segment is still allowed.
            if cap is None or dots < cap:
                out += flush(group) + "."
                group = ""
        else:
            group += ch
    return out + flush(group)


def random_path(rng, alphabet="ab7Z./", longest=30):
    return "".join(rng.choice(alphabet) for _ in range(rng.randint(0, longest)))


class SegmentTests(unittest.TestCase):
    def test_lengths_zero_to_four(self):
        cases = {"": "", "a": "a", "ab": "ab", "abc": "a1c", "abcd": "a2d"}
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(compress_segment(text), expected)

    def test_count_with_several_digits(self):
        self.assertEqual(compress_segment("a" + "x" * 9 + "b"), "a9b")
        self.assertEqual(compress_segment("a" + "x" * 10 + "b"), "a10b")
        self.assertEqual(compress_segment("a" + "x" * 1234 + "b"), "a1234b")

    def test_separator_is_rejected(self):
        for text in ("a/b", "a.b", ".", "/"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    compress_segment(text)


class PathTests(unittest.TestCase):
    def test_examples(self):
        cases = {
            PATH: FULL,
            "a/ab/abc/abcd": "a/ab/a1c/a2d",
            "/api//v1/": "/a1i//v1/",
            "": "",
        }
        for path, expected in cases.items():
            with self.subTest(path=path):
                self.assertEqual(compress_path(path), expected)

    def test_only_separators_are_kept(self):
        for path in ("/", ".", "//", "..", "./.", "/../"):
            with self.subTest(path=path):
                self.assertEqual(compress_path(path), path)

    def test_scheme_is_plain_text(self):
        self.assertEqual(compress_path("scheme://pay.example.com"), "s5://p1y.e5e.c1m")

    def test_digits_case_and_unicode(self):
        self.assertEqual(compress_path("12345/ABCd"), "135/A2d")
        self.assertEqual(compress_path("\u00e9t\u00e9s.\u6771\u4eac\u90fd"), "\u00e92s.\u67711\u90fd")

    def test_random_against_brute_force(self):
        rng = random.Random(41)
        for _ in range(3000):
            path = random_path(rng)
            self.assertEqual(compress_path(path), brute(path), path)


class CapTests(unittest.TestCase):
    def test_examples(self):
        for cap, expected in ((1, CAP_1), (2, CAP_2), (3, FULL), (4, FULL), (99, FULL)):
            with self.subTest(cap=cap):
                self.assertEqual(compress_path_capped(PATH, cap), expected)
        self.assertEqual(compress_path_capped("x.y.z/k", 2), "x.yz/k")

    def test_cap_is_per_major_segment(self):
        self.assertEqual(compress_path_capped("a.b/c.d/e.f", 2), "a.b/c.d/e.f")
        self.assertEqual(compress_path_capped("a.b.c/d.e", 2), "a.bc/d.e")

    def test_empty_minors_count_toward_the_cap(self):
        self.assertEqual(compress_path_capped("a..b", 3), "a..b")
        self.assertEqual(compress_path_capped("a..b", 2), "a.b")
        self.assertEqual(compress_path_capped("a...", 2), "a.")
        self.assertEqual(compress_path_capped("...", 1), "")

    def test_joining_happens_before_compression(self):
        # Compressing first and joining later would count the wrong characters.
        self.assertEqual(compress_path_capped("a.hello.world", 2), "a.h8d")

    def test_empty_path(self):
        self.assertEqual(compress_path_capped("", 1), "")

    def test_bad_cap(self):
        for cap in (0, -1, 1.5, "2", None, True):
            with self.subTest(cap=cap):
                with self.assertRaises(ValueError):
                    compress_path_capped("a.b", cap)

    def test_random_against_brute_force(self):
        rng = random.Random(42)
        for _ in range(3000):
            path = random_path(rng, alphabet="abc.../")
            cap = rng.randint(1, 6)
            got = compress_path_capped(path, cap)
            self.assertEqual(got, brute(path, cap), (path, cap))
            self.assertTrue(all(m.count(".") < cap for m in got.split("/")))


class LengthTests(unittest.TestCase):
    def test_example_ranges(self):
        self.assertEqual((len(FULL), len(CAP_2), len(CAP_1)), (30, 23, 17))
        expected = {1000: FULL, 30: FULL, 29: CAP_2, 23: CAP_2, 22: CAP_1, 17: CAP_1, 16: None, 0: None}
        for limit, result in expected.items():
            with self.subTest(limit=limit):
                self.assertEqual(compress_to_length(PATH, limit), result)

    def test_empty_results(self):
        self.assertEqual(compress_to_length("", 0), "")
        self.assertEqual(compress_to_length("..", 0), "")
        self.assertIsNone(compress_to_length("a", 0))

    def test_bad_limit(self):
        for limit in (-1, 2.0, None, False):
            with self.subTest(limit=limit):
                with self.assertRaises(ValueError):
                    compress_to_length("a", limit)

    def test_random_against_trying_every_cap(self):
        rng = random.Random(43)
        for _ in range(2000):
            path = random_path(rng, alphabet="abcd.../", longest=40)
            limit = rng.randint(0, 25)
            expected = None
            for cap in range(1, path.count(".") + 2):
                candidate = brute(path, cap)
                if len(candidate) <= limit:
                    expected = candidate
            self.assertEqual(compress_to_length(path, limit), expected, (path, limit))


class StreamTests(unittest.TestCase):
    def test_examples(self):
        for path in (PATH, "a/ab/abc/abcd", "/api//v1/", "", "a", "ab", "abc", "./"):
            with self.subTest(path=path):
                self.assertEqual("".join(compress_stream(iter(path))), brute(path))

    def test_finished_segment_is_out_before_more_input_is_read(self):
        def source():
            yield from "abcd/"
            raise RuntimeError("read too far")

        seen = ""
        with self.assertRaises(RuntimeError):
            for piece in compress_stream(source()):
                seen += piece
        self.assertTrue(seen.startswith("a2d"), seen)

    def test_bad_items(self):
        for items in (["ab"], [""], ["a", 7]):
            with self.subTest(items=items):
                with self.assertRaises(ValueError):
                    list(compress_stream(items))

    def test_random_against_brute_force(self):
        rng = random.Random(44)
        for _ in range(2000):
            path = random_path(rng)
            self.assertEqual("".join(compress_stream(path)), brute(path), path)


class ScaleTests(unittest.TestCase):
    def test_many_minor_segments(self):
        path = "ab." * 100_000 + "ab"
        self.assertEqual(compress_path(path), path)
        self.assertEqual(compress_path_capped(path, 1), "a200000b")
        self.assertEqual(compress_to_length(path, 10), "a200000b")
        self.assertEqual(compress_to_length(path, 11), "ab.a199998b")



class AdversarialTests(unittest.TestCase):
    def test_a_new_digit_in_the_count(self):
        # The joined tail has 11 or 12 characters, so its count is 9 or 10.
        self.assertEqual(compress_path_capped("k.aaaaa.bbbbbb", 2), "k.a9b")
        self.assertEqual(compress_path_capped("k.aaaaaa.bbbbbb", 2), "k.a10b")

    def test_whitespace_and_non_ascii_digits_are_plain_characters(self):
        text = " \n\t.\u0661\u0662\u0663/\u00a0"
        expected = " 1\t.\u06611\u0663/\u00a0"
        self.assertEqual(compress_path(text), expected)
        self.assertEqual("".join(compress_stream(text)), expected)

    def test_output_never_shrinks_when_the_cap_grows(self):
        # compress_to_length depends on this, so check every pair of part lengths near a digit change.
        for a in range(0, 16):
            for b in list(range(0, 16)) + [100, 101, 102, 103]:
                path = "z." + "a" * a + "." + "b" * b
                sizes = [len(compress_path_capped(path, cap)) for cap in (1, 2, 3)]
                self.assertEqual(sizes, sorted(sizes), (a, b))

    def test_length_limit_with_uneven_major_segments(self):
        # The largest useful cap comes from the last major segment, not from the first one.
        path = "a/b.c/d.e.f.g"
        self.assertEqual(compress_to_length(path, len(path)), path)
        self.assertEqual(compress_to_length(path, len(path) - 1), "a/b.c/d.e.fg")


if __name__ == "__main__":
    unittest.main()
