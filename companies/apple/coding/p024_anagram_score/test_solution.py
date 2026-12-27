import heapq
import random
import unittest
from fractions import Fraction
from itertools import permutations

from solution import (
    AnagramTracker,
    anagram_distance,
    anagram_score,
    clean_text,
    compare,
    is_anagram,
    percent_score,
    ten_point_score,
    weighted_score,
)


def cheapest_repair(first, second, add=1, drop=1, replace=1):
    """Search over real edits. Order is free, so a state is a sorted tuple."""
    goal, start = tuple(sorted(first)), tuple(sorted(second))
    alphabet = sorted(set(first))
    limit = max(len(first), len(second))
    best = {start: 0}
    heap = [(0, start)]
    while heap:
        cost, state = heapq.heappop(heap)
        if state == goal:
            return cost
        if cost > best[state]:
            continue
        moves = []
        if len(state) < limit:
            moves += [(add, state + (c,)) for c in alphabet]
        for i in range(len(state)):
            rest = state[:i] + state[i + 1:]
            moves.append((drop, rest))
            moves += [(replace, rest + (c,)) for c in alphabet]
        for price, following in moves:
            following = tuple(sorted(following))
            if cost + price < best.get(following, float("inf")):
                best[following] = cost + price
                heapq.heappush(heap, (cost + price, following))
    raise AssertionError("no repair found")


def random_pair(rng, longest, letters="abcd"):
    return tuple(
        "".join(rng.choice(letters) for _ in range(rng.randint(0, longest)))
        for _ in range(2)
    )


class ExactCheckTests(unittest.TestCase):
    def test_examples(self):
        self.assertIs(is_anagram("listen", "silent"), True)
        self.assertIs(is_anagram("aab", "abb"), False)
        self.assertIs(is_anagram("abc", "abcc"), False)
        self.assertIs(is_anagram("abcc", "abc"), False)

    def test_empty_and_identical(self):
        self.assertIs(is_anagram("", ""), True)
        self.assertIs(is_anagram("", "a"), False)
        self.assertIs(is_anagram("same", "same"), True)

    def test_case_spaces_and_non_ascii_count_as_they_are(self):
        self.assertFalse(is_anagram("Ab", "ab"))
        self.assertFalse(is_anagram("a b", "ab"))
        self.assertTrue(is_anagram("é日🙂", "🙂é日"))

    def test_random_against_permutations(self):
        rng = random.Random(24)
        for _ in range(400):
            a, b = random_pair(rng, 5, "abc")
            self.assertEqual(is_anagram(a, b), tuple(b) in set(permutations(a)), (a, b))


class ScoreTests(unittest.TestCase):
    def test_source_scores_with_a_ten_character_string(self):
        full = "abcdefghij"
        for short in range(11):
            other = full[short:][::-1]
            self.assertEqual(anagram_score(full, other), Fraction(10 - short, 10))
            self.assertEqual(ten_point_score(full, other), 10 - short)

    def test_example_table(self):
        rows = [
            ("listen", "silent", 0, Fraction(1), 10, 100),
            ("abcd", "abc", 1, Fraction(3, 4), 9, 75),
            ("abcd", "abce", 1, Fraction(3, 4), 9, 75),
            ("aab", "abb", 1, Fraction(2, 3), 9, 66),
            ("abc", "xyz", 3, Fraction(0), 7, 0),
            ("abc", "", 3, Fraction(0), 7, 0),
            ("", "", 0, Fraction(1), 10, 100),
        ]
        for a, b, distance, score, ten, percent in rows:
            with self.subTest(a=a, b=b):
                self.assertEqual(anagram_distance(a, b), distance)
                self.assertEqual(anagram_score(a, b), score)
                self.assertEqual(ten_point_score(a, b), ten)
                self.assertEqual(percent_score(a, b), percent)

    def test_ten_point_floor(self):
        self.assertEqual(ten_point_score("a" * 9, ""), 1)
        self.assertEqual(ten_point_score("a" * 10, ""), 0)
        self.assertEqual(ten_point_score("a" * 11, ""), 0)

    def test_near_miss_never_rounds_to_perfect(self):
        self.assertEqual(percent_score("a" * 1000, "a" * 999 + "b"), 99)

    def test_report_evidence(self):
        report = compare("aabcz", "abxxz")
        self.assertEqual(report.missing, (("a", 1), ("c", 1)))
        self.assertEqual(report.extra, (("x", 2),))
        self.assertEqual(report.distance, 2)
        self.assertEqual(report.score, Fraction(3, 5))

    def test_random_against_search(self):
        rng = random.Random(240)
        for _ in range(250):
            a, b = random_pair(rng, 5)
            want = cheapest_repair(a, b)
            self.assertEqual(anagram_distance(a, b), want, (a, b))
            self.assertEqual(anagram_distance(b, a), want, (a, b))
            longer = max(len(a), len(b))
            score = 1 - Fraction(want, longer) if longer else 1
            self.assertEqual(anagram_score(a, b), score)
            self.assertEqual(anagram_score(a, b) == 1, is_anagram(a, b))

    def test_non_ascii_digits_are_different_characters(self):
        self.assertFalse(is_anagram("12", "\u0661\u0662"))
        self.assertEqual(anagram_distance("1a", "\u0661a"), 1)

    def test_same_set_with_swapped_counts(self):
        report = compare("aaab", "abbb")
        self.assertEqual((report.missing, report.extra), ((("a", 2),), (("b", 2),)))
        self.assertEqual((report.distance, report.score), (2, Fraction(1, 2)))

    def test_large_input(self):
        n = 200_000
        self.assertTrue(is_anagram("ab" * n, "b" * n + "a" * n))
        self.assertEqual(anagram_distance("ab" * n, "a" * n), n)


class CleanTextTests(unittest.TestCase):
    def test_phrases(self):
        self.assertEqual(clean_text("Dormitory!"), "dormitory")
        self.assertTrue(is_anagram(clean_text("Dormitory"), clean_text("Dirty room!")))
        self.assertFalse(is_anagram("Dormitory", "Dirty room!"))

    def test_accent_forms_and_digits(self):
        self.assertEqual(clean_text("e\u0301"), clean_text("\u00c9"))
        self.assertEqual(clean_text("\u00c9"), "\u00e9")
        self.assertEqual(clean_text("A-1 b_2"), "a1b2")
        self.assertEqual(clean_text("?! "), "")

    def test_marks_without_a_joined_form_stay(self):
        # Two different Hindi words that differ only in the vowel sign.
        self.assertFalse(
            is_anagram(clean_text("\u0915\u0940"), clean_text("\u0915\u093e"))
        )
        self.assertEqual(clean_text("X\u0302!"), "x\u0302")
        self.assertEqual(clean_text("!\u0301 a"), "a")  # A mark on punctuation goes.

    def test_case_folding_that_changes_the_length(self):
        self.assertEqual(clean_text("Stra\u00dfe"), clean_text("STRASSE"))
        self.assertFalse(is_anagram("\u00df", "ss"))


class WeightedTests(unittest.TestCase):
    def test_default_equals_plain_score(self):
        rng = random.Random(7)
        for _ in range(200):
            a, b = random_pair(rng, 7)
            self.assertEqual(weighted_score(a, b), anagram_score(a, b))

    def test_costs_apply_to_the_right_direction(self):
        # Worst case is 3 replacements plus 1 addition: 3 * 2 + 5 = 11.
        self.assertEqual(weighted_score("abcd", "abc", 5, 1, 2), Fraction(6, 11))
        # Worst case is 3 replacements plus 1 removal: 3 * 2 + 1 = 7.
        self.assertEqual(weighted_score("abc", "abcd", 5, 1, 2), Fraction(6, 7))

    def test_empty(self):
        self.assertEqual(weighted_score("", "", 3, 2, 1), 1)
        self.assertEqual(weighted_score("a", "", 3, 2, 1), 0)

    def test_random_against_search(self):
        rng = random.Random(77)
        for _ in range(200):
            a, b = random_pair(rng, 4)
            costs = [rng.randint(1, 5) for _ in range(3)]
            worst = cheapest_repair("p" * len(a), "q" * len(b), *costs)
            actual = cheapest_repair(a, b, *costs)
            want = 1 - Fraction(actual, worst) if worst else 1
            self.assertEqual(weighted_score(a, b, *costs), want, (a, b, costs))

    def test_bad_costs(self):
        for bad in (0, -1, 1.5, True, "1"):
            for position in range(3):
                costs = [1, 1, 1]
                costs[position] = bad
                with self.subTest(costs=costs), self.assertRaises(ValueError):
                    weighted_score("a", "b", *costs)


class TrackerTests(unittest.TestCase):
    def test_small_walk(self):
        tracker = AnagramTracker()
        self.assertEqual((tracker.distance(), tracker.score()), (0, 1))
        tracker.add("first", "a")
        self.assertEqual((tracker.distance(), tracker.score()), (1, 0))
        tracker.add("second", "a")
        self.assertEqual((tracker.distance(), tracker.score()), (0, 1))
        tracker.remove("first", "a")
        self.assertEqual((tracker.distance(), tracker.score()), (1, 0))

    def test_random_against_recompute(self):
        rng = random.Random(9)
        tracker = AnagramTracker()
        held = {"first": [], "second": []}
        for _ in range(3000):
            side = rng.choice(["first", "second"])
            if held[side] and rng.random() < 0.48:
                char = held[side].pop(rng.randrange(len(held[side])))
                tracker.remove(side, char)
            else:
                char = rng.choice("abcde")
                held[side].append(char)
                tracker.add(side, char)
            a, b = "".join(held["first"]), "".join(held["second"])
            self.assertEqual(tracker.distance(), anagram_distance(a, b))
            self.assertEqual(tracker.score(), anagram_score(a, b))

    def test_bad_calls_change_nothing(self):
        tracker = AnagramTracker()
        tracker.add("first", "a")
        for call in (
            lambda: tracker.add("third", "a"),
            lambda: tracker.add("second", ""),
            lambda: tracker.add("second", "ab"),
            lambda: tracker.remove("second", "a"),
            lambda: tracker.remove("first", "b"),
            lambda: tracker.remove("third", "a"),
        ):
            with self.assertRaises(ValueError):
                call()
        self.assertEqual((tracker.distance(), tracker.score()), (1, 0))


if __name__ == "__main__":
    unittest.main()
