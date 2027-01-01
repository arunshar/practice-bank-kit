import random
import unittest
from functools import lru_cache
from string import ascii_lowercase

from solution import (
    WORD_LENGTH,
    identify_from_candidates,
    identify_word,
    identify_word_maybe_listed,
    identify_word_with_samples,
)

CATCH = ["batch", "catch", "hatch", "latch", "match", "patch", "watch"]
MIXED = ["almon", "patty", "quake", "rebop", "runby", "vexer"]
SMALL = ["grape", "graph", "grasp", "apple", "angle", "eagle", "zebra", "pizza", "jazzy", "queue"]


class Oracle:
    """Answers for one hidden word, counts the questions and refuses repeats."""

    def __init__(self, hidden):
        self.hidden = hidden
        self.asked = []

    def __call__(self, position, letter):
        if position not in range(WORD_LENGTH) or letter not in ascii_lowercase or len(letter) != 1:
            raise AssertionError(f"bad question {position!r}, {letter!r}")
        if (position, letter) in self.asked:
            raise AssertionError(f"repeated question {position}, {letter}")
        self.asked.append((position, letter))
        return self.hidden[position] == letter


class Base(unittest.TestCase):
    def cost(self, method, hidden):
        """Check the result for one hidden word and return the number of questions."""
        oracle = Oracle(hidden)
        self.assertEqual(method(oracle), hidden)
        return len(oracle.asked)


def random_word(rng, letters=ascii_lowercase):
    return "".join(rng.choices(letters, k=WORD_LENGTH))


class Opponent(Oracle):
    """Has not chosen a word yet, and says "no" as long as another letter is possible."""

    def __init__(self):
        super().__init__("?????")
        self.left = [set(ascii_lowercase) for _ in range(WORD_LENGTH)]

    def __call__(self, position, letter):
        super().__call__(position, letter)
        if self.left[position] == {letter}:
            return True
        self.left[position].discard(letter)
        return False


class WithoutListTests(Base):
    def test_source_example(self):
        self.cost(identify_word, "grape")

    def test_worst_case_and_best_case(self):
        costs = [self.cost(identify_word, letter * WORD_LENGTH) for letter in ascii_lowercase]
        # The last letter of an order needs no question, so it costs as much as the one before it.
        self.assertEqual(max(costs), 125)
        self.assertEqual(min(costs), 5)
        self.assertEqual(sum(costs), WORD_LENGTH * (sum(range(1, 26)) + 25))

    def test_opponent_who_answers_no_as_long_as_possible(self):
        for method in (identify_word, lambda query: identify_word_with_samples(query, SMALL),
                       lambda query: identify_word_maybe_listed(SMALL, query)):
            opponent = Opponent()
            word = method(opponent)
            self.assertEqual(len(opponent.asked), 125)
            self.assertEqual([{letter} for letter in word], opponent.left)

    def test_common_letters_cost_less(self):
        self.assertLess(self.cost(identify_word, "tease"), self.cost(identify_word, "jazzy"))

    def test_random_words(self):
        rng = random.Random(133)
        for _ in range(200):
            self.assertLessEqual(self.cost(identify_word, random_word(rng)), 125)


class SampleTests(Base):
    def test_words_in_and_out_of_the_samples(self):
        rng = random.Random(1)
        for hidden in SMALL + ["zzzzz", "abcde"] + [random_word(rng) for _ in range(100)]:
            cost = self.cost(lambda query: identify_word_with_samples(query, SMALL), hidden)
            self.assertLessEqual(cost, 125)

    def test_no_samples_is_the_same_as_no_list(self):
        for hidden in ("grape", "jazzy"):
            self.assertEqual(self.cost(lambda query: identify_word_with_samples(query, []), hidden),
                             self.cost(identify_word, hidden))

    def test_the_letter_before_is_used(self):
        samples = ["quaaa", "quaab", "biaaa", "biaab", "biaac"]
        # In the second place, i is more common than u. After q, the letter u comes first.
        cost = self.cost(lambda query: identify_word_with_samples(query, samples), "quaaa")
        self.assertEqual(cost, 6)

    def test_a_common_ending_is_tried_first_after_an_unseen_letter(self):
        oracle = Oracle("xxxxz")
        identify_word_with_samples(oracle, ["abcdz", "bbcez", "cbcfz"])
        self.assertEqual([letter for position, letter in oracle.asked if position == 4], ["z"])

    def test_bad_samples(self):
        for bad in (["four"], ["sixsix"], ["GRAPE"], ["caf\u00e9s"], ["ab de"], [12345], "grape"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                identify_word_with_samples(Oracle("grape"), bad)


@lru_cache(maxsize=None)
def best_worst_case(words):
    """Try every order of questions. Return the smallest possible worst case."""
    if len(words) == 1:
        return 0
    best = len(words)
    for position in range(WORD_LENGTH):
        for letter in {word[position] for word in words}:
            yes = tuple(word for word in words if word[position] == letter)
            no = tuple(word for word in words if word[position] != letter)
            if yes and no:
                best = min(best, 1 + max(best_worst_case(yes), best_worst_case(no)))
    return best


class CandidateTests(Base):
    def costs(self, words):
        return [self.cost(lambda query: identify_from_candidates(words, query), word) for word in words]

    def test_one_candidate_needs_no_question(self):
        self.assertEqual(self.costs(["grape"]), [0])
        self.assertEqual(identify_from_candidates(["grape"] * 3, Oracle("grape")), "grape")

    def test_even_splits(self):
        words = [a + "r" + b + "p" + c for a in "gt" for b in "ai" for c in "es"]
        self.assertEqual(self.costs(words), [3] * 8)

    def test_words_that_differ_in_one_place(self):
        # Each question rules out only one word, so halving does not work here.
        costs = self.costs(CATCH)
        self.assertEqual((max(costs), sum(costs)), (6, 27))
        self.assertEqual(best_worst_case(tuple(CATCH)), 6)

    def test_all_letters_at_one_position(self):
        # After 25 answers of "no", the 26th word is certain.
        words = [letter + "atch" for letter in ascii_lowercase]
        costs = self.costs(words)
        self.assertEqual((max(costs), sum(costs)), (25, sum(range(1, 26)) + 25))

    def test_even_split_is_not_always_best(self):
        # An even first split needs four questions here. A perfect plan needs three.
        self.assertIn(max(self.costs(MIXED)), (3, 4))
        self.assertEqual(best_worst_case(tuple(MIXED)), 3)

    def test_any_order_and_repeats_in_the_list(self):
        rng = random.Random(2)
        for hidden in SMALL:
            words = rng.sample(SMALL * 2, 2 * len(SMALL))
            cost = self.cost(lambda query: identify_from_candidates(iter(words), query), hidden)
            self.assertLess(cost, len(SMALL))

    def test_random_lists(self):
        rng = random.Random(3)
        for _ in range(150):
            letters = rng.choice(["ab", "abcd", ascii_lowercase])
            words = sorted({random_word(rng, letters) for _ in range(rng.randint(1, 7))})
            costs = self.costs(words)
            self.assertLessEqual(max(costs), len(words) - 1)
            self.assertGreaterEqual(max(costs), best_worst_case(tuple(words)))
            self.assertGreaterEqual(2 ** max(costs), len(words))

    def test_larger_list(self):
        rng = random.Random(4)
        words = sorted({random_word(rng) for _ in range(300)})
        costs = [self.cost(lambda query: identify_from_candidates(words, query), word)
                 for word in words[::15]]
        self.assertLess(max(costs), 40)

    def test_bad_lists(self):
        for bad in ([], ["four"], ["grape", "GRAPE"], ["grape", ""], [None], "grape"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                identify_from_candidates(bad, Oracle("grape"))


class MaybeListedTests(Base):
    def find(self, query):
        return identify_word_maybe_listed(SMALL, query)

    def test_listed_words_cost_little(self):
        for hidden in SMALL:
            extra = self.cost(self.find, hidden) - self.cost(
                lambda query: identify_from_candidates(SMALL, query), hidden)
            self.assertTrue(0 <= extra <= WORD_LENGTH)

    def test_words_that_are_not_listed(self):
        rng = random.Random(5)
        for hidden in ["grapy", "zzzzz", "graps"] + [random_word(rng) for _ in range(200)]:
            self.assertLessEqual(self.cost(self.find, hidden), 125)

    def test_plain_candidates_give_a_wrong_word_here(self):
        self.assertNotEqual(identify_from_candidates(SMALL, Oracle("grapy")), "grapy")

    def test_a_ruled_out_letter_counts_as_known(self):
        oracle = Oracle("qaaaa")
        words = ["zaaaa", "zbaaa", "cdaaa", "efaaa"]
        self.assertEqual(identify_word_maybe_listed(words, oracle), "qaaaa")
        self.assertEqual(oracle.asked[0], (0, "z"))
        first_place = [letter for position, letter in oracle.asked if position == 0]
        self.assertEqual(sorted(first_place + ["q"]), list(ascii_lowercase))

    def test_empty_list_and_full_position(self):
        self.cost(lambda query: identify_word_maybe_listed([], query), "grape")
        # The list names every first letter, so all questions about it can be used up.
        words = [letter + "atch" for letter in ascii_lowercase]
        for hidden in words + ["zatca"]:
            self.assertLessEqual(
                self.cost(lambda query: identify_word_maybe_listed(words, query), hidden), 125)

    def test_bad_lists(self):
        for bad in (["four"], ["GRAPE"], "grape"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                identify_word_maybe_listed(bad, Oracle("grape"))


if __name__ == "__main__":
    unittest.main()
