"""Tests for a073. Random results are compared with exact probabilities."""

import math
import random
import unittest
from collections import Counter
from fractions import Fraction
from itertools import permutations, product

from solution import (
    MAX_BID,
    MIN_BID,
    LiveLottery,
    pick_winners,
    pick_winners_few_reads,
    pick_winners_from_stream,
    pick_winners_large_bids,
    pick_winners_with_repeats,
)


def exact_law(bids, k):
    """Brute force: probability of every ordered list of k different winners."""
    law = {}
    for order in permutations(range(len(bids)), k):
        chance, left = Fraction(1), sum(bids)
        for person in order:
            chance *= Fraction(bids[person], left)
            left -= bids[person]
        law[order] = chance
    return law


def few_reads(bids, k, rng):
    return pick_winners_few_reads(len(bids), lambda i: bids[i], k, rng)


def from_iterator(bids, k, rng):
    return pick_winners_from_stream(iter(bids), k, rng)


def live(bids, k, rng):
    lottery = LiveLottery(rng)
    for person, bid in enumerate(bids):
        lottery.set_bid(person, bid)
    return [lottery.draw() for _ in range(k)]


DISTINCT = {
    "base": pick_winners,
    "large": pick_winners_large_bids,
    "stream": from_iterator,
    "few_reads": few_reads,
    "live": live,
}


class LawMixin:
    def assert_law(self, draw, law, trials):
        """Chi-square check. The limit is far above what chance produces."""
        seen = Counter(tuple(draw()) for _ in range(trials))
        self.assertLessEqual(set(seen), set(law))
        score = sum(
            (seen[key] - trials * float(p)) ** 2 / (trials * float(p))
            for key, p in law.items()
        )
        freedom = len(law) - 1
        self.assertLess(score, freedom + 8 * math.sqrt(2 * freedom) + 12)


class TestExamples(LawMixin, unittest.TestCase):
    def test_brute_force_matches_the_stated_probabilities(self):
        self.assertEqual(
            exact_law([1, 2, 3], 2),
            {
                (2, 1): Fraction(1, 3),
                (1, 2): Fraction(1, 4),
                (2, 0): Fraction(1, 6),
                (0, 2): Fraction(1, 10),
                (1, 0): Fraction(1, 12),
                (0, 1): Fraction(1, 15),
            },
        )

    def test_example_1_one_winner(self):
        law = {(0,): Fraction(1, 6), (1,): Fraction(1, 3), (2,): Fraction(1, 2)}
        for name, pick in DISTINCT.items():
            with self.subTest(name):
                rng = random.Random(1)
                self.assert_law(lambda: pick([1, 2, 3], 1, rng), law, 20000)

    def test_example_2_two_winners(self):
        law = exact_law([1, 2, 3], 2)
        for name, pick in DISTINCT.items():
            with self.subTest(name):
                rng = random.Random(2)
                self.assert_law(lambda: pick([1, 2, 3], 2, rng), law, 20000)

    def test_examples_3_and_4(self):
        for name, pick in DISTINCT.items():
            with self.subTest(name):
                self.assertEqual(pick([40], 1, random.Random(3)), [0])
                self.assertEqual(pick([7, 7], 0, random.Random(3)), [])
                self.assertEqual(pick([], 0, random.Random(3)), [])


class TestDistinctWinners(LawMixin, unittest.TestCase):
    def test_random_cases_against_brute_force(self):
        maker = random.Random(73)
        for case in range(8):
            n = maker.randint(2, 4)
            k = maker.randint(1, n)
            top = maker.choice([3, 10, 100])
            bids = [maker.randint(1, top) for _ in range(n)]
            # Rare results make the chi-square score unstable, so avoid them.
            if min(exact_law(bids, k).values()) < Fraction(1, 800):
                bids = [2 + bid % 3 for bid in bids]
            law = exact_law(bids, k)
            for name, pick in DISTINCT.items():
                with self.subTest(name=name, bids=bids, k=k):
                    rng = random.Random(case)
                    self.assert_law(lambda: pick(bids, k, rng), law, 6000)

    def test_equal_bids_have_equal_chances(self):
        for name, pick in DISTINCT.items():
            with self.subTest(name):
                rng = random.Random(4)
                law = exact_law([5, 5, 5, 5], 2)
                self.assert_law(lambda: pick([5, 5, 5, 5], 2, rng), law, 12000)

    def test_lowest_and_highest_bid(self):
        bids = [MIN_BID, MAX_BID, MAX_BID]
        self.assertEqual((MIN_BID, MAX_BID), (1, 100))
        for name, pick in DISTINCT.items():
            with self.subTest(name):
                rng = random.Random(5)
                law = exact_law(bids, 1)
                self.assert_law(lambda: pick(bids, 1, rng), law, 20000)

    def test_everyone_wins_when_k_equals_n(self):
        bids = [1, 100, 50, 50, 1, 100, 7]
        for name, pick in DISTINCT.items():
            with self.subTest(name):
                got = pick(bids, 7, random.Random(6))
                self.assertEqual(sorted(got), list(range(7)))

    def test_winners_are_different_and_input_is_unchanged(self):
        maker = random.Random(7)
        for name, pick in DISTINCT.items():
            for _ in range(40):
                n = maker.randint(1, 40)
                k = maker.randint(0, n)
                bids = [maker.randint(1, 100) for _ in range(n)]
                before = list(bids)
                got = pick(bids, k, maker)
                self.assertEqual(len(got), k, name)
                self.assertEqual(len(set(got)), k, name)
                self.assertTrue(all(0 <= person < n for person in got), name)
                self.assertEqual(bids, before, name)

    def test_same_seed_gives_same_result(self):
        bids = list(range(1, 101))
        for name, pick in DISTINCT.items():
            with self.subTest(name):
                one = pick(bids, 10, random.Random(8))
                two = pick(bids, 10, random.Random(8))
                self.assertEqual(one, two)

    def test_works_without_an_rng(self):
        self.assertEqual(sorted(pick_winners([3, 4], 2)), [0, 1])
        self.assertEqual(sorted(pick_winners_large_bids([3, 4], 2)), [0, 1])
        self.assertEqual(sorted(pick_winners_from_stream([3, 4], 2)), [0, 1])
        self.assertEqual(sorted(pick_winners_few_reads(2, lambda i: 9, 2)), [0, 1])
        self.assertEqual(pick_winners_with_repeats([3], 2), [0, 0])
        lottery = LiveLottery()
        lottery.set_bid("a", 1)
        self.assertEqual(lottery.draw(), "a")

    def test_large_input(self):
        n, k = 100_000, 20_000
        bids = [i % 100 + 1 for i in range(n)]
        for pick in (pick_winners, pick_winners_large_bids, pick_winners_from_stream):
            got = pick(bids, k, random.Random(9))
            self.assertEqual(len(set(got)), k)


class TestBadInput(unittest.TestCase):
    def test_bad_bids(self):
        for bad in (0, -1, 101, 2.0, "5", None, True):
            for name, pick in DISTINCT.items():
                with self.subTest(name=name, bad=bad):
                    if name == "large" and bad == 101:
                        continue
                    with self.assertRaises(ValueError):
                        pick([bad], 1, random.Random(0))
            with self.assertRaises(ValueError):
                pick_winners_with_repeats([bad], 1, random.Random(0))

    def test_bad_bid_is_found_even_when_k_is_zero(self):
        for pick in (pick_winners, pick_winners_with_repeats,
                     pick_winners_large_bids, from_iterator):
            with self.assertRaises(ValueError):
                pick([5, 0], 0, random.Random(0))

    def test_bad_k(self):
        picks = [pick_winners, pick_winners_large_bids, from_iterator,
                 few_reads, pick_winners_with_repeats]
        for pick in picks:
            for bad in (-1, 1.0, "1", None, True):
                with self.assertRaises(ValueError):
                    pick([5, 6], bad, random.Random(0))
        for pick in picks[:4]:
            with self.assertRaises(ValueError):
                pick([5, 6], 3, random.Random(0))
            with self.assertRaises(ValueError):
                pick([], 1, random.Random(0))

    def test_bad_count(self):
        for bad in (-1, 2.0, "2", None, True):
            with self.assertRaises(ValueError):
                pick_winners_few_reads(bad, lambda i: 5, 0, random.Random(0))


class TestWithRepeats(LawMixin, unittest.TestCase):
    def test_law(self):
        bids = [1, 2, 3]
        law = {
            pair: Fraction(bids[pair[0]] * bids[pair[1]], 36)
            for pair in product(range(3), repeat=2)
        }
        rng = random.Random(10)
        self.assert_law(lambda: pick_winners_with_repeats(bids, 2, rng), law, 20000)

    def test_k_can_exceed_n(self):
        got = pick_winners_with_repeats([1, 1], 50, random.Random(11))
        self.assertEqual(len(got), 50)
        self.assertEqual(set(got), {0, 1})

    def test_empty(self):
        self.assertEqual(pick_winners_with_repeats([], 0, random.Random(0)), [])
        with self.assertRaises(ValueError):
            pick_winners_with_repeats([], 1, random.Random(0))


class TestLargeBids(LawMixin, unittest.TestCase):
    def test_huge_bids_keep_their_ratio(self):
        unit = 10**18
        rng = random.Random(12)
        law = exact_law([1, 2, 3], 2)
        self.assert_law(
            lambda: pick_winners_large_bids([unit, 2 * unit, 3 * unit], 2, rng),
            law, 12000,
        )

    def test_several_sizes(self):
        for n in (1, 2, 3, 4, 5, 7, 8, 9):
            bids = [i + 101 for i in range(n)]
            law = {(i,): Fraction(bids[i], sum(bids)) for i in range(n)}
            rng = random.Random(n)
            self.assert_law(lambda: pick_winners_large_bids(bids, 1, rng), law, 4000)


class TestFewReads(unittest.TestCase):
    def test_reads_only_a_small_part(self):
        reads = []

        def read_bid(person):
            reads.append(person)
            return person % 100 + 1

        got = pick_winners_few_reads(10**9, read_bid, 50, random.Random(13))
        self.assertEqual(len(set(got)), 50)
        self.assertLess(len(reads), 5000)
        self.assertTrue(all(0 <= person < 10**9 for person in reads))


class TestStream(unittest.TestCase):
    def test_equal_random_values_keep_the_earlier_person_first(self):
        class Constant(random.Random):
            def random(self):
                return 0.5

        got = pick_winners_from_stream(iter([5, 5, 5]), 2, Constant(0))
        self.assertEqual(got, [0, 1])

    def test_reads_to_the_end_and_finds_a_late_bad_bid(self):
        with self.assertRaises(ValueError):
            pick_winners_from_stream(iter([5, 5, 0]), 1, random.Random(0))


class TestLiveLottery(LawMixin, unittest.TestCase):
    def test_law_after_changes(self):
        rng = random.Random(14)

        def draw_two():
            lottery = LiveLottery(rng)
            for person in ("x", "a", "b", "y", "c"):
                lottery.set_bid(person, 3)
            lottery.remove("x")
            lottery.set_bid("a", 1)
            lottery.set_bid("b", 2)
            lottery.remove("y")
            return ["abc".index(lottery.draw()) for _ in range(2)]

        self.assert_law(draw_two, exact_law([1, 2, 3], 2), 12000)

    def test_random_operations_against_a_plain_dictionary(self):
        rng = random.Random(15)
        lottery, model = LiveLottery(rng), {}
        for _ in range(5000):
            person, action = rng.randrange(30), rng.random()
            if action < 0.5:
                bid = rng.choice([1, 2, 100])
                lottery.set_bid(person, bid)
                model[person] = bid
            elif action < 0.75:
                if person in model:
                    lottery.remove(person)
                    del model[person]
                else:
                    with self.assertRaises(ValueError):
                        lottery.remove(person)
            elif model:
                del model[lottery.draw()]  # KeyError here means a wrong winner
            self.assertEqual(len(lottery), len(model))
        left = {lottery.draw() for _ in range(len(model))}
        self.assertEqual(left, set(model))
        with self.assertRaises(ValueError):
            lottery.draw()

    def test_bad_bid_leaves_the_lottery_unchanged(self):
        lottery = LiveLottery(random.Random(16))
        lottery.set_bid("a", 5)
        with self.assertRaises(ValueError):
            lottery.set_bid("a", 0)
        self.assertEqual(len(lottery), 1)
        self.assertEqual(lottery.draw(), "a")

    def test_winner_can_join_again(self):
        lottery = LiveLottery(random.Random(17))
        lottery.set_bid("a", 5)
        self.assertEqual(lottery.draw(), "a")
        self.assertEqual(len(lottery), 0)
        lottery.set_bid("a", 100)
        self.assertEqual(lottery.draw(), "a")


class ScriptedSource(random.Random):
    """Return prepared values from randrange, to test each ticket exactly."""

    def __new__(cls, values):
        return super().__new__(cls, 0)

    def __init__(self, values):
        super().__init__(0)
        self.values = list(values)

    def randrange(self, start, stop=None, step=1):
        value = self.values.pop(0)
        if stop is not None or not 0 <= value < start:
            raise AssertionError(f"unexpected call randrange({start}, {stop})")
        return value


class TestEveryTicket(unittest.TestCase):
    """Go through every ticket once. This finds a boundary error of one ticket."""

    PICKS = {
        "base": pick_winners,
        "large": pick_winners_large_bids,
        "repeats": pick_winners_with_repeats,
        "live": live,
    }

    def test_one_draw(self):
        for bids in ([1], [1, 1], [1, 2, 3], [100, 1, 100, 99], [3, 1, 3, 2, 1]):
            for name, pick in self.PICKS.items():
                with self.subTest(name=name, bids=bids):
                    seen = Counter(
                        pick(bids, 1, ScriptedSource([ticket]))[0]
                        for ticket in range(sum(bids))
                    )
                    self.assertEqual(seen, Counter(dict(enumerate(bids))))

    def test_two_draws(self):
        bids = [2, 1, 2, 4]
        total = sum(bids)
        for name in ("base", "large", "live"):
            with self.subTest(name):
                chances = Counter()
                for first in range(total):
                    one = self.PICKS[name](bids, 1, ScriptedSource([first]))[0]
                    left = total - bids[one]
                    for second in range(left):
                        pair = self.PICKS[name](bids, 2, ScriptedSource([first, second]))
                        chances[tuple(pair)] += Fraction(1, total * left)
                self.assertEqual(dict(chances), exact_law(bids, 2))


if __name__ == "__main__":
    unittest.main()
