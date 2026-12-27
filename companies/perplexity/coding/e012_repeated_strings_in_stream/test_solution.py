import random
import unittest
from functools import lru_cache
from itertools import count, islice

from solution import (
    NearDeduper,
    char_grams,
    dedupe_exact,
    dedupe_exact_bounded,
    dedupe_near,
    dedupe_near_by_edits,
    edit_similarity,
    gram_similarity,
)


# ---------------------------------------------------------------- brute force

def brute_grams(text, size):
    return {text[i:i + size] for i in range(len(text) - size + 1)} or {text}


def brute_gram_score(a, b, size):
    x, y = brute_grams(a, size), brute_grams(b, size)
    return len(x & y) / len(x | y)


def brute_edit_score(a, b):
    @lru_cache(maxsize=None)
    def distance(i, j):
        if i == 0 or j == 0:
            return i + j
        return min(
            distance(i - 1, j) + 1,
            distance(i, j - 1) + 1,
            distance(i - 1, j - 1) + (a[i - 1] != b[j - 1]),
        )

    longest = max(len(a), len(b))
    return (longest - distance(len(a), len(b))) / longest if longest else 1.0


def brute_near(items, threshold, score):
    kept = []
    for text in items:
        if all(score(text, other) < threshold for other in kept):
            kept.append(text)
    return kept


def brute_bounded(items, capacity):
    out, remembered = [], []
    for text in items:
        if text in remembered:
            remembered.remove(text)
        else:
            out.append(text)
        remembered = (remembered + [text])[-capacity:]
    return out


def random_text(rng, alphabet, longest):
    return "".join(rng.choice(alphabet) for _ in range(rng.randint(0, longest)))


# ---------------------------------------------------------------------- tests

class ExactTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(list(dedupe_exact(["b", "a", "b", "c", "a"])), ["b", "a", "c"])
        self.assertEqual(list(dedupe_exact(["Hi", "hi", "hi "])), ["Hi", "hi", "hi "])
        self.assertEqual(list(dedupe_exact([])), [])

    def test_empty_string_is_a_normal_item(self):
        self.assertEqual(list(dedupe_exact(["", "a", ""])), ["", "a"])

    def test_endless_stream(self):
        stream = (str(i // 3) for i in count())
        self.assertEqual(list(islice(dedupe_exact(stream), 4)), ["0", "1", "2", "3"])

    def test_yields_before_reading_the_next_item(self):
        read = []

        def source():
            for text in ["a", "b"]:
                read.append(text)
                yield text

        self.assertEqual(next(iter(dedupe_exact(source()))), "a")
        self.assertEqual(read, ["a"])

    def test_random_against_brute_force(self):
        rng = random.Random(1)
        for _ in range(200):
            items = [random_text(rng, "ab", 3) for _ in range(rng.randint(0, 25))]
            expected = [t for i, t in enumerate(items) if t not in items[:i]]
            self.assertEqual(list(dedupe_exact(items)), expected)


class GramTests(unittest.TestCase):
    def test_grams(self):
        self.assertEqual(char_grams("abcd"), {"abc", "bcd"})
        self.assertEqual(char_grams("abc"), {"abc"})
        self.assertEqual(char_grams("ab"), {"ab"})
        self.assertEqual(char_grams(""), {""})
        self.assertEqual(char_grams("aab", 1), {"a", "b"})
        self.assertIsInstance(char_grams("abcd"), frozenset)

    def test_score_examples(self):
        self.assertEqual(gram_similarity("abcdef", "bcdefg"), 0.6)
        self.assertEqual(gram_similarity("abcdef", "cdefgh"), 1 / 3)
        self.assertEqual(gram_similarity("ab", "abc"), 0)
        self.assertEqual(gram_similarity("aaa", "aaaa"), 1.0)
        self.assertEqual(gram_similarity("", ""), 1.0)
        self.assertEqual(gram_similarity("color", "colour"), 0.4)

    def test_size_argument(self):
        self.assertEqual(gram_similarity("ab", "bc", 1), 1 / 3)


class NearTests(unittest.TestCase):
    def test_examples(self):
        news = ["breaking news today", "breaking news today!", "weather report",
                "breaking news today"]
        self.assertEqual(list(dedupe_near(news, 0.8)),
                         ["breaking news today", "weather report"])
        self.assertEqual(list(dedupe_near([], 0.5)), [])

    def test_dropped_string_does_not_block(self):
        self.assertEqual(list(dedupe_near(["abcdef", "bcdefg", "cdefgh"], 0.6)),
                         ["abcdef", "cdefgh"])

    def test_order_changes_the_result(self):
        self.assertEqual(list(dedupe_near(["bcdefg", "abcdef", "cdefgh"], 0.6)),
                         ["bcdefg"])

    def test_tie_is_a_duplicate_and_just_above_is_not(self):
        pair = ["abcdef", "bcdefg"]  # the score is exactly 3 / 5
        self.assertEqual(list(dedupe_near(pair, 0.6)), ["abcdef"])
        self.assertEqual(list(dedupe_near(pair, 0.61)), pair)

    def test_threshold_one_is_not_exact_equality(self):
        self.assertEqual(list(dedupe_near(["aaa", "aaaa", "aab"], 1)), ["aaa", "aab"])

    def test_short_and_empty_strings(self):
        self.assertEqual(list(dedupe_near(["", "a", "ab", "", "a"], 0.1)), ["", "a", "ab"])

    def test_match_with_a_later_kept_string(self):
        self.assertEqual(list(dedupe_near(["zzzz", "abcdef", "abcdefg"], 0.8)),
                         ["zzzz", "abcdef"])

    def test_accept(self):
        deduper = NearDeduper(0.6)
        self.assertIs(deduper.accept("abcdef"), True)
        self.assertIs(deduper.accept("abcdef"), False)
        self.assertIs(deduper.accept("bcdefg"), False)
        self.assertIs(deduper.accept("cdefgh"), True)

    def test_instances_are_independent(self):
        self.assertTrue(NearDeduper(0.5).accept("abc"))
        self.assertTrue(NearDeduper(0.5).accept("abc"))

    def test_endless_stream(self):
        stream = (str(i // 2) for i in count(200))
        self.assertEqual(list(islice(dedupe_near(stream, 0.9), 3)), ["100", "101", "102"])

    def test_random_against_brute_force(self):
        rng = random.Random(2)
        for _ in range(500):
            size = rng.randint(1, 4)
            threshold = rng.choice([0.1, 0.25, 1 / 3, 0.5, 0.6, 0.75, 0.8, 1])
            items = [random_text(rng, "abc", 9) for _ in range(rng.randint(0, 25))]
            expected = brute_near(
                items, threshold, lambda a, b: brute_gram_score(a, b, size))
            self.assertEqual(list(dedupe_near(items, threshold, size)), expected)


class EditTests(unittest.TestCase):
    def test_scores(self):
        self.assertEqual(edit_similarity("color", "colour"), 5 / 6)
        self.assertEqual(edit_similarity("color", "colon"), 0.8)
        self.assertEqual(edit_similarity("kitten", "sitting"), 4 / 7)
        self.assertEqual(edit_similarity("", ""), 1.0)
        self.assertEqual(edit_similarity("", "ab"), 0)

    def test_exact_tie_in_floating_point(self):
        # Nine of ten characters differ, so the score is exactly one tenth.
        pair = ["abbbbbbbbb", "accccccccc"]
        self.assertEqual(edit_similarity(*pair), 0.1)
        self.assertEqual(list(dedupe_near_by_edits(pair, 0.1)), pair[:1])

    def test_example_and_order(self):
        self.assertEqual(
            list(dedupe_near_by_edits(["color", "colour", "colon", "cat"], 0.8)),
            ["color", "cat"])

    def test_length_bound_tie(self):
        # The lengths alone allow a score of exactly 0.8, and the pair reaches it.
        self.assertEqual(list(dedupe_near_by_edits(["abcd", "abcde"], 0.8)), ["abcd"])
        self.assertEqual(list(dedupe_near_by_edits(["abcde", "abcd"], 0.8)), ["abcde"])

    def test_empty_strings(self):
        self.assertEqual(list(dedupe_near_by_edits(["", "", "a"], 0.5)), ["", "a"])

    def test_random_against_brute_force(self):
        rng = random.Random(3)
        for _ in range(200):
            threshold = rng.choice([0.1, 0.25, 0.5, 0.6, 0.75, 0.8, 1])
            items = [random_text(rng, "ab", 6) for _ in range(rng.randint(0, 12))]
            for a, b in zip(items, items[1:]):
                self.assertEqual(edit_similarity(a, b), brute_edit_score(a, b))
            self.assertEqual(list(dedupe_near_by_edits(items, threshold)),
                             brute_near(items, threshold, brute_edit_score))


class BoundedTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(list(dedupe_exact_bounded(["a", "b", "a", "c", "a", "b"], 2)),
                         ["a", "b", "c", "b"])

    def test_capacity_one_drops_only_adjacent_repeats(self):
        self.assertEqual(list(dedupe_exact_bounded(["a", "a", "b", "a"], 1)),
                         ["a", "b", "a"])

    def test_exactly_full_forgets_nothing(self):
        self.assertEqual(list(dedupe_exact_bounded(["a", "b", "c", "a"], 3)),
                         ["a", "b", "c"])

    def test_random_against_brute_force(self):
        rng = random.Random(4)
        for _ in range(300):
            capacity = rng.randint(1, 5)
            items = [rng.choice("abcdefg") for _ in range(rng.randint(0, 40))]
            self.assertEqual(list(dedupe_exact_bounded(items, capacity)),
                             brute_bounded(items, capacity))


class ValidationTests(unittest.TestCase):
    def test_threshold_is_checked_at_the_call(self):
        for bad in (0, -0.5, 1.01, float("nan")):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    dedupe_near(["a"], bad)
                with self.assertRaises(ValueError):
                    dedupe_near_by_edits(["a"], bad)
                with self.assertRaises(ValueError):
                    NearDeduper(bad)

    def test_size_and_capacity(self):
        for bad in (0, -1, 2.0, True):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    char_grams("abc", bad)
                with self.assertRaises(ValueError):
                    dedupe_near(["a"], 0.5, bad)
                with self.assertRaises(ValueError):
                    NearDeduper(0.5, bad)
                with self.assertRaises(ValueError):
                    dedupe_exact_bounded(["a"], bad)

    def test_single_string_as_stream(self):
        with self.assertRaises(TypeError):
            dedupe_exact("abc")
        with self.assertRaises(TypeError):
            dedupe_near("abc", 0.5)
        with self.assertRaises(TypeError):
            dedupe_near_by_edits("abc", 0.5)
        with self.assertRaises(TypeError):
            dedupe_exact_bounded("abc", 2)

    def test_item_that_is_not_a_string(self):
        for run in (
            lambda s: dedupe_exact(s),
            lambda s: dedupe_near(s, 0.5),
            lambda s: dedupe_near_by_edits(s, 0.5),
            lambda s: dedupe_exact_bounded(s, 2),
        ):
            output = run(["a", 1])
            self.assertEqual(next(output), "a")
            with self.assertRaises(TypeError):
                next(output)


class AdversarialTests(unittest.TestCase):
    def test_unicode_is_compared_by_code_point(self):
        # ASCII digits, Arabic digits, one accented letter, and the same letter
        # written as two code points.
        items = ["123", "\u0661\u0662\u0663", "\u00e9", "e\u0301", "123"]
        self.assertEqual(list(dedupe_exact(items)), items[:4])
        self.assertEqual(list(dedupe_near(items, 0.01)), items[:4])
        self.assertEqual(edit_similarity("\u00e9", "e\u0301"), 0)
        self.assertEqual(char_grams("\U0001f600a", 1), {"\U0001f600", "a"})

    def test_repeated_grams_count_once(self):
        # Both texts have the gram set {ab, ba}, so the counts do not matter.
        self.assertEqual(gram_similarity("aba", "abababab", 2), 1.0)
        self.assertEqual(list(dedupe_near(["aba", "abababab"], 1, 2)), ["aba"])

    def test_every_exact_tie_is_dropped(self):
        # The first text has n grams and the second has the first m of them.
        text = "abcdefghijklmnopqrst"
        for n in range(1, len(text) + 1):
            for m in range(1, n + 1):
                pair = [text[:n], text[:m]]
                with self.subTest(n=n, m=m):
                    self.assertEqual(list(dedupe_near(pair, m / n, 1)), pair[:1])
                    self.assertEqual(list(dedupe_near_by_edits(pair, m / n)), pair[:1])

    def test_long_strings_do_not_recurse(self):
        self.assertEqual(edit_similarity("a" * 1500, "a" * 1499 + "b"), 1499 / 1500)

    def test_a_dropped_item_refreshes_the_memory(self):
        # Without the refresh, "a" would be forgotten when "c" arrives.
        items = ["a", "b", "a", "c", "a"]
        self.assertEqual(list(dedupe_exact_bounded(items, 2)), ["a", "b", "c"])


if __name__ == "__main__":
    unittest.main()
