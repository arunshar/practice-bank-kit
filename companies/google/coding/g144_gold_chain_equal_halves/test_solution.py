import random
import unittest

from solution import (
    balance_link,
    can_split_after_removal,
    find_remove_cut_pairs,
    find_remove_cut_pairs_any_weights,
    removals_for_equal_pieces,
)


def brute(weights):
    """Remove each link, then try every cut that leaves both pieces non-empty."""
    pairs = []
    for removed in range(len(weights)):
        rest = weights[:removed] + weights[removed + 1 :]
        for cut in range(1, len(rest)):
            if sum(rest[:cut]) == sum(rest[cut:]):
                pairs.append((removed, cut))
    return pairs


def equal_pieces(chain, pieces, weight):
    """Try every first piece of the given weight, then solve the rest."""
    if pieces == 0:
        return not chain
    return any(
        sum(chain[:size]) == weight and equal_pieces(chain[size:], pieces - 1, weight)
        for size in range(1, len(chain) + 1)
    )


def brute_pieces(weights, pieces):
    answer = []
    for removed in range(len(weights)):
        rest = weights[:removed] + weights[removed + 1 :]
        if sum(rest) % pieces == 0 and equal_pieces(rest, pieces, sum(rest) // pieces):
            answer.append(removed)
    return answer


class BaseTests(unittest.TestCase):
    def check(self, weights, pairs):
        with self.subTest(weights=weights):
            self.assertEqual(brute(weights), pairs)
            self.assertEqual(find_remove_cut_pairs(weights), pairs)
            self.assertEqual(find_remove_cut_pairs_any_weights(weights), pairs)
            self.assertIs(can_split_after_removal(weights), bool(pairs))

    def test_my_examples(self):
        self.check([1, 2, 3, 3], [(2, 2), (3, 2)])
        self.check([2, 5, 2], [(1, 1)])
        self.check([9, 3, 1, 2], [(0, 1)])
        self.check([3, 1, 2, 9], [(3, 1)])
        self.check([4, 1, 2, 1], [])

    def test_too_short(self):
        for weights in ([], [1], [2], [1, 1], [4, 2], [2, 4]):
            self.check(weights, [])

    def test_three_equal_links(self):
        self.check([7, 7, 7], [(0, 1), (1, 1), (2, 1)])

    def test_cut_next_to_the_removed_link(self):
        self.check([1, 1, 5, 2], [(2, 2)])
        self.check([2, 2, 5], [(2, 1)])
        self.check([5, 2, 2], [(0, 1)])
        self.check([1, 4, 2, 3], [(1, 2)])
        self.check([3, 2, 4, 1], [(2, 1)])

    def test_random_positive(self):
        rng = random.Random(144)
        found = 0
        for _ in range(3000):
            weights = [rng.randint(1, 6) for _ in range(rng.randint(0, 9))]
            pairs = brute(weights)
            self.assertEqual(find_remove_cut_pairs(weights), pairs)
            self.assertIs(can_split_after_removal(weights), bool(pairs))
            self.assertEqual(len({removed for removed, _ in pairs}), len(pairs))
            found += bool(pairs)
        self.assertTrue(500 < found < 2500)

    def test_every_link_can_matter(self):
        """This is the case behind the lower bound in solution.md."""
        for n in (4, 6, 8, 10):
            chain = [2] * n
            self.assertFalse(can_split_after_removal(chain))
            for i in range(n):
                self.assertTrue(can_split_after_removal(chain[:i] + [4] + chain[i + 1 :]))

    def test_weights_must_be_positive(self):
        for bad in ([1, 0, 1], [3, -1, 2]):
            for call in (
                can_split_after_removal,
                find_remove_cut_pairs,
                balance_link,
                lambda weights: removals_for_equal_pieces(weights, 2),
            ):
                with self.assertRaises(ValueError):
                    call(bad)

    def test_large(self):
        n = 100_000
        self.assertEqual(find_remove_cut_pairs([2] * (n + 1)), [(i, n // 2) for i in range(n + 1)])
        self.assertEqual(find_remove_cut_pairs([2] * n), [])
        self.assertEqual(find_remove_cut_pairs([10**18, 1, 10**18]), [(1, 1)])


class AdversarialTests(unittest.TestCase):
    def test_long_chains_against_every_cut(self):
        rng = random.Random(148)
        for top in (1, 2, 3, 50):
            weights = [rng.randint(1, top) for _ in range(rng.choice([150, 151]))]
            pairs = brute(weights)
            self.assertEqual(find_remove_cut_pairs(weights), pairs)
            self.assertIs(can_split_after_removal(weights), bool(pairs))

    def test_only_one_heavy_link_can_go(self):
        # The heavy link may be first, last or in the middle, and nothing else works.
        for place in (0, 7, 500, 999, 1000):
            weights = [1] * 1000
            weights.insert(place, 10**15)
            self.assertEqual(find_remove_cut_pairs(weights), [(place, 500)])
            self.assertEqual(balance_link(weights), 500 if place == 500 else None)


class AnyWeightsTests(unittest.TestCase):
    def test_examples(self):
        call = find_remove_cut_pairs_any_weights
        self.assertEqual(call([0, 0, 0]), [(0, 1), (1, 1), (2, 1)])
        self.assertEqual(call([0, 0, 0, 0]), [(r, c) for r in range(4) for c in (1, 2)])
        self.assertEqual(call([1, 0, 1, 5]), [(3, 1), (3, 2)])
        self.assertEqual(call([0, 5]), [])

    def test_random_integers(self):
        rng = random.Random(145)
        for _ in range(3000):
            weights = [rng.randint(-3, 3) for _ in range(rng.randint(0, 9))]
            self.assertEqual(find_remove_cut_pairs_any_weights(weights), brute(weights))


class VariantTests(unittest.TestCase):
    def test_balance_link(self):
        self.assertEqual(balance_link([2, 5, 2]), 1)
        self.assertEqual(balance_link([1, 7, 3, 6, 5, 6]), 3)
        for weights in ([], [3], [1, 1], [1, 2, 3]):
            self.assertIsNone(balance_link(weights))

    def test_balance_link_is_the_cut_at_the_gap(self):
        rng = random.Random(146)
        for _ in range(1500):
            weights = [rng.randint(1, 5) for _ in range(rng.randint(0, 8))]
            gaps = [removed for removed, cut in brute(weights) if removed == cut]
            self.assertLessEqual(len(gaps), 1)
            self.assertEqual(balance_link(weights), gaps[0] if gaps else None)

    def test_equal_pieces(self):
        self.assertEqual(removals_for_equal_pieces([2, 9, 1, 1, 2], 3), [1])
        self.assertEqual(removals_for_equal_pieces([1, 1, 1], 3), [])
        self.assertEqual(removals_for_equal_pieces([4], 2), [])
        self.assertEqual(removals_for_equal_pieces([], 2), [])
        with self.assertRaises(ValueError):
            removals_for_equal_pieces([1, 2], 1)

    def test_equal_pieces_random(self):
        rng = random.Random(147)
        for _ in range(1500):
            weights = [rng.randint(1, 4) for _ in range(rng.randint(0, 9))]
            pieces = rng.randint(2, 4)
            self.assertEqual(
                removals_for_equal_pieces(weights, pieces), brute_pieces(weights, pieces)
            )


if __name__ == "__main__":
    unittest.main()
