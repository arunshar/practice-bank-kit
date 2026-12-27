"""Tests for b007. The brute force compares letters pair by pair and grows whole chains."""
import random
import unittest

from solution import (
    all_shortest_ladders,
    ladder_length,
    ladder_length_large,
    shortest_ladder,
)


def one_letter_apart(a, b):
    return sum(x != y for x, y in zip(a, b)) == 1


def brute_all_shortest(begin, end, word_list):
    """Extend every simple chain by one word per round until some chain reaches the end word."""
    words = set(word_list)
    if end not in words:
        return []
    chains = [[begin]]
    while chains:
        finished = [chain for chain in chains if chain[-1] == end]
        if finished:
            return finished
        chains = [
            chain + [word]
            for chain in chains
            for word in words
            if word not in chain and one_letter_apart(chain[-1], word)
        ]
    return []


def counting_chain(length, steps):
    """Words that change one letter per step, left to right, then start again at the left.

    Two words of this list are neighbours only when they are next to each other in it.
    """
    letters = [0] * length
    words = ["".join(chr(ord("a") + x) for x in letters)]
    for step in range(steps):
        letters[step % length] += 1
        words.append("".join(chr(ord("a") + x) for x in letters))
    return words


class LadderCase(unittest.TestCase):
    def check(self, begin, end, words, expected_chains):
        """Check all four functions against the full set of shortest chains."""
        expected = len(expected_chains[0]) if expected_chains else 0
        self.assertEqual(ladder_length(begin, end, words), expected)
        self.assertEqual(ladder_length_large(begin, end, words), expected)
        one = shortest_ladder(begin, end, words)
        if expected_chains:
            self.assertIn(one, expected_chains)
        else:
            self.assertEqual(one, [])
        self.assertEqual(sorted(all_shortest_ladders(begin, end, words)), sorted(expected_chains))


class TestExamples(LadderCase):
    def test_source_chain(self):
        words = ["hot", "dot", "dog", "cog"]
        self.check("hit", "cog", words, [["hit", "hot", "dot", "dog", "cog"]])

    def test_two_shortest_chains(self):
        words = ["hot", "dot", "dog", "lot", "log", "cog"]
        self.check("hit", "cog", words, [
            ["hit", "hot", "dot", "dog", "cog"],
            ["hit", "hot", "lot", "log", "cog"],
        ])

    def test_end_word_not_in_list(self):
        self.check("hit", "cog", ["hot", "dot", "dog", "lot", "log"], [])

    def test_unreachable_end_word(self):
        self.check("cat", "dog", ["cot", "dog"], [])


class TestEdges(LadderCase):
    def test_direct_neighbour_counts_two_words(self):
        self.check("a", "c", ["a", "b", "c"], [["a", "c"]])

    def test_three_word_chain(self):
        self.check("aa", "bb", ["ab", "bb"], [["aa", "ab", "bb"]])

    def test_start_word_not_in_list(self):
        self.check("aa", "ab", ["ab"], [["aa", "ab"]])

    def test_start_word_in_list(self):
        self.check("aa", "bb", ["aa", "ab", "ba", "bb"], [["aa", "ab", "bb"], ["aa", "ba", "bb"]])

    def test_equal_ends(self):
        self.check("cat", "cat", ["cat", "cot"], [["cat"]])

    def test_equal_ends_but_missing_from_list(self):
        self.check("cat", "cat", ["cot"], [])

    def test_empty_list(self):
        self.check("cat", "cot", [], [])

    def test_duplicates_do_not_repeat_chains(self):
        self.check("aa", "bb", ["ab", "ab", "bb", "bb"], [["aa", "ab", "bb"]])

    def test_two_letter_change_is_not_a_step(self):
        self.check("ab", "ba", ["ba"], [])

    def test_same_letters_left_at_different_positions(self):
        # Removing one letter from "ab" or from "bc" can leave "b", but at different positions.
        self.check("ab", "bc", ["bc"], [])

    def test_longer_route_is_ignored(self):
        words = ["ba", "bb", "cb", "ca", "da"]
        self.check("aa", "da", words, [["aa", "da"]])

    def test_letter_case_and_other_symbols(self):
        self.check("a", "A", ["A"], [["a", "A"]])
        self.check("*a", "é*", ["é*", "**"], [["*a", "**", "é*"]])

    def test_accepts_any_iterable_and_leaves_input_alone(self):
        words = ["ab", "bb"]
        for solve in (ladder_length, ladder_length_large, shortest_ladder, all_shortest_ladders):
            solve("aa", "bb", words)
            self.assertEqual(words, ["ab", "bb"])
        self.assertEqual(ladder_length("aa", "bb", (w for w in words)), 3)


class TestValidation(unittest.TestCase):
    def test_bad_words_raise(self):
        cases = [
            ("cat", "cats", ["cats"]),
            ("cat", "cot", ["cot", "coat"]),
            ("cat", "dog", ["at"]),      # the length check comes before the missing-end check
            ("cat", "cot", ["cot", ""]),
            ("", "", [""]),
        ]
        for solve in (ladder_length, ladder_length_large, shortest_ladder, all_shortest_ladders):
            for begin, end, words in cases:
                with self.subTest(solve=solve.__name__, begin=begin, end=end, words=words):
                    with self.assertRaises(ValueError):
                        solve(begin, end, words)


class TestLarge(LadderCase):
    def test_chain_deeper_than_the_recursion_limit(self):
        chain = counting_chain(length=60, steps=1500)
        self.check(chain[0], chain[-1], chain[:0:-1], [chain])

    def test_all_orders_of_six_changes(self):
        # Every order of changing six letters is a shortest chain, so there are 6! = 720.
        words = [format(x, "06b") for x in range(64)]
        chains = all_shortest_ladders("000000", "111111", words)
        self.assertEqual(len(chains), 720)
        self.assertEqual(len({tuple(chain) for chain in chains}), 720)
        self.assertEqual(ladder_length("000000", "111111", words), 7)
        self.assertEqual(ladder_length_large("000000", "111111", words), 7)


class TestRandom(LadderCase):
    def test_against_brute_force(self):
        rng = random.Random(7)
        lengths_seen = set()
        for _ in range(3000):
            size = rng.randint(1, 4)
            alphabet = "abcd"[:rng.randint(2, 4)]

            def word():
                return "".join(rng.choice(alphabet) for _ in range(size))

            words = [word() for _ in range(rng.randint(0, 12))]
            begin = word()
            end = rng.choice(words) if words and rng.random() < 0.85 else word()
            expected = brute_all_shortest(begin, end, words)
            lengths_seen.add(len(expected[0]) if expected else 0)
            with self.subTest(begin=begin, end=end, words=words):
                self.check(begin, end, words, expected)
        self.assertTrue({0, 1, 2, 3, 4, 5, 6} <= lengths_seen)  # the inputs cover many depths


class HashCountingWord(str):
    """A word that counts its hash calls, so the cost test needs no clock."""

    calls = 0

    def __hash__(self):
        HashCountingWord.calls += 1
        return str.__hash__(self)


class TestAdversarial(LadderCase):
    """Cases added in the adversarial review."""

    def test_one_large_bucket_is_scanned_once(self):
        # All words but the goal end in "a", so they share one bucket of 1,500 words.
        # Scanning that bucket again for each of its words needs over two million hash calls.
        size = 1500
        words = [HashCountingWord(chr(0x4E00 + i) + "a") for i in range(size)]
        words.append(HashCountingWord("zz"))
        for solve in (ladder_length, ladder_length_large, shortest_ladder, all_shortest_ladders):
            for begin, end in (("!a", "zz"), (words[-1], words[0])):
                with self.subTest(solve=solve.__name__, begin=str(begin)):
                    HashCountingWord.calls = 0
                    self.assertFalse(solve(begin, end, words))
                    self.assertLess(HashCountingWord.calls, 20 * size)

    def test_two_large_buckets_with_no_link(self):
        # Both ends sit in a large bucket, so the search from both ends must expand a large layer.
        size = 1500
        near = [HashCountingWord(chr(0x4E00 + i) + "a") for i in range(size)]
        far = [HashCountingWord(chr(0x6E00 + i) + "b") for i in range(size)]
        for solve in (ladder_length, ladder_length_large, shortest_ladder, all_shortest_ladders):
            with self.subTest(solve=solve.__name__):
                HashCountingWord.calls = 0
                self.assertFalse(solve(near[0], far[0], near + far))
                self.assertLess(HashCountingWord.calls, 40 * size)

    def test_goal_word_with_no_neighbours(self):
        words = ["ab", "ac", "bb", "bc", "zz"]
        self.check("aa", "zz", words, [])
        self.check("zz", "ab", words, [])

    def test_larger_graphs_against_layered_search(self):
        rng = random.Random(77)
        depths = set()
        for _ in range(150):
            words = list({"".join(rng.choice("abcd") for _ in range(5)) for _ in range(250)})
            begin, end = rng.sample(words, 2)
            expected, layer, left = 0, {begin}, set(words) - {begin}
            count = 1
            while layer and not expected:
                if end in layer:
                    expected = count
                layer = {w for w in left if any(one_letter_apart(w, v) for v in layer)}
                left -= layer
                count += 1
            depths.add(expected)
            self.assertEqual(ladder_length(begin, end, words), expected)
            self.assertEqual(ladder_length_large(begin, end, words), expected)
            self.assertEqual(len(shortest_ladder(begin, end, words)), expected)
        self.assertGreater(max(depths), 6)


if __name__ == "__main__":
    unittest.main()
