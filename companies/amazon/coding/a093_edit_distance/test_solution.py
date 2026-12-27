import heapq
import random
import tracemalloc
import unittest

from solution import (
    edit_distance,
    edit_distance_small_memory,
    edit_distance_with_reversal,
    edit_distance_with_rotation,
    edit_distance_with_swap,
    edit_script,
)

# The source shows no examples. Every case here was chosen for this bank.
PLAIN_CASES = [
    ("horse", "ros", 3),
    ("intention", "execution", 5),
    ("", "", 0),
    ("", "abc", 3),
    ("abc", "", 3),
    ("same", "same", 0),
    ("a", "b", 1),
    ("a", "ab", 1),
    ("ab", "b", 1),
    ("ab", "ba", 2),
    ("aaa", "a", 2),
    ("Ab", "ab", 1),
    ("caf\u00e9", "cafe", 1),
    ("x y", "xy", 1),
]


def search_cost(start, goal, reversal_cost=None, max_reversals=1, rotation_cost=None):
    """Cheapest path over real strings, with the reversal tried at every moment.

    reversal_cost None means that no reversal is allowed.
    """
    letters = sorted(set(start + goal))
    max_len = max(len(start), len(goal)) + 1
    queue = [(0, start, 0)]
    done = set()
    while queue:
        cost, word, used = heapq.heappop(queue)
        if word == goal:
            return cost
        if (word, used) in done:
            continue
        done.add((word, used))
        for i in range(len(word) + 1):
            if len(word) < max_len:
                for letter in letters:
                    heapq.heappush(queue, (cost + 1, word[:i] + letter + word[i:], used))
            if i < len(word):
                heapq.heappush(queue, (cost + 1, word[:i] + word[i + 1:], used))
                for letter in letters:
                    heapq.heappush(queue, (cost + 1, word[:i] + letter + word[i + 1:], used))
        if reversal_cost is not None and used < max_reversals:
            heapq.heappush(queue, (cost + reversal_cost, word[::-1], used + 1))
        if rotation_cost is not None and used < 1:
            for k in range(1, len(word)):
                heapq.heappush(queue, (cost + rotation_cost, word[k:] + word[:k], used + 1))
    raise AssertionError("the goal was not reached")


def random_word(rng, max_len, letters="abc"):
    return "".join(rng.choice(letters) for _ in range(rng.randint(0, max_len)))


def apply_script(word, script):
    for kind, index, letter in script:
        if kind == "insert":
            assert 0 <= index <= len(word) and len(letter) == 1
            word = word[:index] + letter + word[index:]
        elif kind == "delete":
            assert 0 <= index < len(word) and letter == ""
            word = word[:index] + word[index + 1:]
        elif kind == "replace":
            assert 0 <= index < len(word) and len(letter) == 1
            word = word[:index] + letter + word[index + 1:]
        else:
            raise AssertionError(f"unknown edit {kind!r}")
    return word


class TestPlainDistance(unittest.TestCase):
    def test_examples_and_edges(self):
        for a, b, expected in PLAIN_CASES:
            with self.subTest(a=a, b=b):
                self.assertEqual(edit_distance(a, b), expected)
                self.assertEqual(edit_distance_small_memory(a, b), expected)

    def test_random_against_search(self):
        rng = random.Random(93)
        for _ in range(150):
            a, b = random_word(rng, 4), random_word(rng, 4)
            with self.subTest(a=a, b=b):
                expected = search_cost(a, b)
                self.assertEqual(edit_distance(a, b), expected)
                self.assertEqual(edit_distance_small_memory(a, b), expected)

    def test_two_versions_agree_on_longer_words(self):
        rng = random.Random(94)
        for _ in range(60):
            a, b = random_word(rng, 40), random_word(rng, 40)
            self.assertEqual(edit_distance(a, b), edit_distance_small_memory(a, b))

    def test_letters_outside_ascii(self):
        # Two code points that look like one letter count as two letters.
        self.assertEqual(edit_distance("e\u0301", "\u00e9"), 2)
        self.assertEqual(edit_distance("\U0001f600a", "a"), 1)
        self.assertEqual(edit_distance_small_memory("\u0663", "3"), 1)

    def test_long_words_do_not_hit_a_recursion_limit(self):
        self.assertEqual(edit_distance("a" * 1500, "a" * 5), 1495)
        self.assertEqual(edit_distance_small_memory("a" * 5, "a" * 1500), 1495)

    def test_memory_stays_small_when_one_word_is_short(self):
        long_word = "abcd" * 5000
        for a, b in ((long_word, "bd"), ("bd", long_word)):
            tracemalloc.start()
            try:
                answer = edit_distance_small_memory(a, b)
                peak = tracemalloc.get_traced_memory()[1]
            finally:
                tracemalloc.stop()
            self.assertEqual(answer, len(long_word) - 2)
            self.assertLess(peak, 100_000)

    def test_rejects_non_strings(self):
        for function in (edit_distance, edit_distance_small_memory, edit_script):
            for a, b in ((None, "a"), ("a", 5), (["a"], "a")):
                with self.assertRaises(TypeError):
                    function(a, b)


class TestReversal(unittest.TestCase):
    def test_examples(self):
        for a, b, cost, expected in [
            ("abcd", "dcba", 1, 1),
            ("abcd", "dcba", 0, 0),
            ("abcd", "dcba", 3, 3),
            ("abcd", "dcba", 4, 4),
            ("abcd", "dcba", 9, 4),
            ("abcde", "edxba", 1, 2),
            ("horse", "ros", 1, 3),
            ("ab", "ba", 1, 1),
            ("level", "level", 1, 0),
            ("", "", 0, 0),
            ("", "ab", 0, 2),
            ("ab", "", 0, 2),
        ]:
            with self.subTest(a=a, b=b, cost=cost):
                self.assertEqual(edit_distance_with_reversal(a, b, cost), expected)

    def test_tie_and_one_extra_insert(self):
        # Both plans cost 2 here.
        self.assertEqual(edit_distance_with_reversal("ab", "ba", 2), 2)
        # Plain needs 4 edits. The reversed word needs one insert.
        self.assertEqual(edit_distance_with_reversal("abcd", "dcbax", 1), 2)
        self.assertEqual(edit_distance_with_reversal("abcd", "xdcba", 1), 2)

    def test_free_reversal_is_still_optional(self):
        self.assertEqual(edit_distance_with_reversal("abc", "abc", 0), 0)
        self.assertEqual(edit_distance_with_reversal("abc", "abd", 0), 1)

    def test_default_cost_is_one(self):
        self.assertEqual(edit_distance_with_reversal("abcd", "dcba"), 1)

    def test_random_with_reversal_at_any_moment(self):
        rng = random.Random(95)
        for _ in range(200):
            a, b, cost = random_word(rng, 4), random_word(rng, 4), rng.randint(0, 3)
            with self.subTest(a=a, b=b, cost=cost):
                self.assertEqual(
                    edit_distance_with_reversal(a, b, cost), search_cost(a, b, cost)
                )

    def test_more_reversals_do_not_help(self):
        rng = random.Random(96)
        for _ in range(60):
            a, b, cost = random_word(rng, 4), random_word(rng, 4), rng.randint(0, 2)
            with self.subTest(a=a, b=b, cost=cost):
                self.assertEqual(
                    edit_distance_with_reversal(a, b, cost),
                    search_cost(a, b, cost, max_reversals=3),
                )

    def test_rejects_bad_input(self):
        with self.assertRaises(ValueError):
            edit_distance_with_reversal("a", "b", -1)
        for bad in (1.5, "1", None, True):
            with self.assertRaises(TypeError):
                edit_distance_with_reversal("a", "b", bad)
        with self.assertRaises(TypeError):
            edit_distance_with_reversal(None, "b")


class TestRotationAndSwap(unittest.TestCase):
    def check(self, function, cases):
        for a, b, cost, expected in cases:
            with self.subTest(a=a, b=b, cost=cost):
                self.assertEqual(function(a, b, cost), expected)

    def test_rotation_examples_and_edges(self):
        self.check(edit_distance_with_rotation, [
            ("abcde", "cdeab", 1, 1),
            ("abcde", "cdeab", 9, 4),
            ("abcde", "cdeab", 0, 0),
            ("abcde", "cdeab", 4, 4),  # Both plans cost 4.
            ("abcde", "cdeab", 3, 3),
            ("abc", "bca", 1, 1),  # One letter moves from the front.
            ("abc", "cab", 1, 1),  # All but one letter move.
            ("abcd", "cdabx", 1, 2),
            ("abc", "abc", 0, 0),
            ("abc", "abd", 0, 1),
            ("", "", 0, 0),
            ("", "ab", 0, 2),
            ("ab", "", 0, 2),
            ("a", "b", 0, 1),
        ])

    def test_swap_examples_and_edges(self):
        self.check(edit_distance_with_swap, [
            ("abcde", "ebcda", 1, 1),
            ("abcde", "ebcda", 9, 2),
            ("abcde", "ebcda", 0, 0),
            ("abcde", "ebcda", 2, 2),
            ("ab", "ba", 1, 1),  # First and last positions of a short word.
            ("abc", "bac", 1, 1),
            ("abc", "acb", 1, 1),
            ("aa", "aa", 0, 0),
            ("abcd", "dbcax", 1, 2),
            ("abcd", "badc", 0, 2),  # Only one exchange is allowed.
            ("", "", 0, 0),
            ("", "ab", 0, 2),
            ("ab", "", 0, 2),
            ("a", "b", 0, 1),
        ])

    def test_default_costs_are_one(self):
        self.assertEqual(edit_distance_with_rotation("abcde", "cdeab"), 1)
        self.assertEqual(edit_distance_with_swap("abcde", "ebcda"), 1)

    def test_rotation_at_any_moment_against_search(self):
        rng = random.Random(98)
        for _ in range(150):
            a, b, cost = random_word(rng, 4), random_word(rng, 4), rng.randint(0, 3)
            with self.subTest(a=a, b=b, cost=cost):
                self.assertEqual(
                    edit_distance_with_rotation(a, b, cost),
                    search_cost(a, b, rotation_cost=cost),
                )

    def test_swap_against_search(self):
        rng = random.Random(99)
        for _ in range(80):
            a, b, cost = random_word(rng, 4), random_word(rng, 4), rng.randint(0, 3)
            expected = search_cost(a, b)
            for i in range(len(a)):
                for j in range(i + 1, len(a)):
                    letters = list(a)
                    letters[i], letters[j] = letters[j], letters[i]
                    expected = min(expected, cost + search_cost("".join(letters), b))
            with self.subTest(a=a, b=b, cost=cost):
                self.assertEqual(edit_distance_with_swap(a, b, cost), expected)

    def test_rejects_bad_input(self):
        for function in (edit_distance_with_rotation, edit_distance_with_swap):
            with self.assertRaises(ValueError):
                function("a", "b", -1)
            for bad in (1.5, "1", None, True):
                with self.assertRaises(TypeError):
                    function("a", "b", bad)
            with self.assertRaises(TypeError):
                function("a", None)


class TestScript(unittest.TestCase):
    def test_exact_scripts_and_ties(self):
        self.assertEqual(edit_script("ab", "ba"), [("replace", 1, "a"), ("replace", 0, "b")])
        self.assertEqual(edit_script("", "ab"), [("insert", 0, "b"), ("insert", 0, "a")])
        self.assertEqual(edit_script("ab", ""), [("delete", 1, ""), ("delete", 0, "")])
        self.assertEqual(edit_script("a", "ab"), [("insert", 1, "b")])
        self.assertEqual(edit_script("same", "same"), [])
        # Delete and insert tie at the first step here, and replace is not shortest.
        self.assertEqual(edit_script("aba", "bab"), [("delete", 2, ""), ("insert", 0, "b")])

    def test_scripts_work_and_are_shortest(self):
        rng = random.Random(97)
        pairs = [(a, b) for a, b, _ in PLAIN_CASES]
        pairs += [(random_word(rng, 4), random_word(rng, 4)) for _ in range(100)]
        for a, b in pairs:
            with self.subTest(a=a, b=b):
                script = edit_script(a, b)
                self.assertEqual(apply_script(a, script), b)
                if len(a) <= 4 and len(b) <= 4:
                    self.assertEqual(len(script), search_cost(a, b))

class TestAdversarial(unittest.TestCase):
    def test_reversal_on_long_words_uses_no_recursion(self):
        a = "a" * 1200 + "b"
        self.assertEqual(edit_distance_with_reversal(a, a[::-1]), 1)

    def test_huge_cost_and_reversal_by_code_point(self):
        self.assertEqual(edit_distance_with_reversal("abcd", "dcba", 10 ** 30), 4)
        self.assertEqual(edit_distance_with_reversal("\u0663e\u0301", "\u0301e\u0663"), 1)

    def test_reversal_that_saves_exactly_one_step(self):
        # Plain costs 2. The reversal costs 1 and then needs no edit.
        self.assertEqual(edit_distance_with_reversal("ab", "ba", 1), 1)
        self.assertEqual(edit_distance_with_rotation("ab", "ba", 1), 1)
        self.assertEqual(edit_distance_with_swap("ab", "ba", 1), 1)


if __name__ == "__main__":
    unittest.main()
