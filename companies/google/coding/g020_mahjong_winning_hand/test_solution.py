"""Tests for g020. Run with: practicebank test g020 --target solution"""

import itertools
import random
import unittest

from solution import (
    ORPHAN_TILES,
    has_pair_and_melds_subset,
    is_seven_pairs,
    is_standard_win,
    is_thirteen_orphans,
    is_winning_hand,
    parse,
    winning_tiles,
)


# ---------------------------------------------------------------- brute force
def _all_melds():
    """Every possible meld as a sorted tuple."""
    melds = [(t, t, t) for t in range(34)]
    for t in range(27):
        if t % 9 <= 6:
            melds.append((t, t + 1, t + 2))
    return melds


ALL_MELDS = _all_melds()


def _brute_exact(tiles, melds):
    """Try every pair, then every multiset of melds, by direct enumeration."""
    if len(tiles) != 3 * melds + 2:
        return False
    target = sorted(tiles)
    for p in set(tiles):
        for combo in itertools.combinations_with_replacement(range(len(ALL_MELDS)), melds):
            hand = [p, p]
            for k in combo:
                hand.extend(ALL_MELDS[k])
            if sorted(hand) == target:
                return True
    return False


def _brute_exact_fast(tiles, melds):
    """Brute force restricted to melds that fit inside the hand (for speed)."""
    if len(tiles) != 3 * melds + 2:
        return False
    target = sorted(tiles)
    have = set(tiles)
    usable = [m for m in ALL_MELDS if set(m) <= have]
    for p in have:
        for combo in itertools.combinations_with_replacement(usable, melds):
            hand = [p, p]
            for m in combo:
                hand.extend(m)
            if sorted(hand) == target:
                return True
    return False


def _brute_subset(tiles, melds):
    """Try every subset of size 3*melds+2 against the exact brute force."""
    size = 3 * melds + 2
    if len(tiles) < size:
        return False
    seen = set()
    for idx in itertools.combinations(range(len(tiles)), size):
        sub = tuple(sorted(tiles[i] for i in idx))
        if sub in seen:
            continue
        seen.add(sub)
        if _brute_exact_fast(list(sub), melds):
            return True
    return False


def _random_hand(rng, n, tile_types):
    """Draw n tiles from a wall that holds 4 copies of each allowed type."""
    wall = [t for t in tile_types for _ in range(4)]
    return rng.sample(wall, n)


def _random_winning_hand(rng):
    """Build a legal 14-tile winning hand from a random pair and four melds."""
    while True:
        p = rng.randrange(34)
        hand = [p, p] + [t for _ in range(4) for t in rng.choice(ALL_MELDS)]
        if max(hand.count(t) for t in hand) <= 4:
            return hand


# ---------------------------------------------------------------- base problem
class TestStandardWin(unittest.TestCase):
    def test_constructed_example_1_all_runs(self):
        # 123m 456m 789m 123p + pair 55s
        self.assertTrue(is_standard_win(parse("123456789m123p55s")))

    def test_constructed_example_2_triplets_and_honors(self):
        # 111m 999p 555z 777z + pair 11s
        self.assertTrue(is_standard_win(parse("111m999p11s555777z")))

    def test_constructed_example_3_greedy_trap(self):
        # 111222333m: a greedy triplet-first or run-first choice must backtrack
        # depending on the pair. 111222333m 456p + 77s wins.
        self.assertTrue(is_standard_win(parse("111222333m456p77s")))
        # 1112345678999m + 5m: the nine-gates shape, needs the pair choice.
        self.assertTrue(is_standard_win(parse("11123456789995m")))

    def test_constructed_example_4_losing(self):
        # Four melds would need a pair, but 89m cannot finish.
        self.assertFalse(is_standard_win(parse("123456m123p11s89m1z")))

    def test_run_does_not_wrap_suits(self):
        # 8m 9m 1p is not a run because the suit changes.
        self.assertFalse(is_standard_win(parse("89m1p123456p789s11z")))

    def test_honors_cannot_run(self):
        self.assertFalse(is_standard_win(parse("123z456p789p123s55m")))

    def test_wrong_size(self):
        self.assertFalse(is_standard_win([]))
        self.assertFalse(is_standard_win(parse("11m")[:1]))
        self.assertFalse(is_standard_win(parse("123456789m123p5s")))  # 13 tiles

    def test_smallest_case_pair_only(self):
        self.assertTrue(is_standard_win(parse("11m"), melds=0))
        self.assertFalse(is_standard_win(parse("12m"), melds=0))

    def test_invalid_tiles(self):
        with self.assertRaises(ValueError):
            is_standard_win([0] * 5 + [9, 10, 11, 12, 13, 14, 15, 16, 17])
        with self.assertRaises(ValueError):
            is_standard_win([34] + [0] * 13)

    def test_four_of_a_kind_used_across_groups(self):
        # 1111m used as 111m + 123m-run start, plus 23m: 111 123 m and more.
        self.assertTrue(is_standard_win(parse("111123m456p789s22z")))

    def test_highest_tile_values(self):
        # Large values: red dragons and bamboo 9s.
        self.assertTrue(is_standard_win(parse("777s888s999s666z77z")))

    def test_randomized_vs_brute_force(self):
        rng = random.Random(20261211)
        # Use a small tile set so wins happen often enough to test both sides.
        types = list(range(0, 6)) + [9, 10, 11] + [27, 28]
        wins = 0
        for _ in range(150):
            hand = _random_hand(rng, 14, types)
            expected = _brute_exact_fast(hand, 4)
            self.assertEqual(is_standard_win(hand), expected, hand)
            wins += expected
        # Random draws rarely win, so also build winning hands from random
        # groups, then mutate one tile to get near misses.
        for _ in range(150):
            hand = _random_winning_hand(rng)
            self.assertTrue(is_standard_win(hand), hand)
            self.assertTrue(_brute_exact_fast(hand, 4), hand)
            wins += 1
            mutated = list(hand)
            mutated[rng.randrange(14)] = rng.randrange(34)
            if max(mutated.count(t) for t in mutated) <= 4:
                self.assertEqual(is_standard_win(mutated), _brute_exact_fast(mutated, 4), mutated)
        self.assertGreater(wins, 0)

    def test_full_brute_force_small(self):
        rng = random.Random(7)
        for _ in range(40):
            hand = _random_hand(rng, 5, list(range(0, 5)))
            self.assertEqual(is_standard_win(hand, melds=1), _brute_exact(hand, 1), hand)


# ---------------------------------------------------------------- variant
class TestSubsetVariant(unittest.TestCase):
    def test_eight_of_fourteen(self):
        # 123m 456p 99s is a valid small hand, and the other six are noise.
        hand = parse("123m456p99s1357z")
        self.assertEqual(len(hand), 12)
        hand += parse("2z")[:1] + parse("4z")[:1]
        self.assertEqual(len(hand), 14)
        self.assertTrue(has_pair_and_melds_subset(hand, 2))

    def test_no_subset(self):
        hand = parse("147m258p369s1234z")
        self.assertFalse(has_pair_and_melds_subset(hand, 2))

    def test_too_few_tiles(self):
        self.assertFalse(has_pair_and_melds_subset(parse("123m11p"), 2))

    def test_exact_size_matches_base(self):
        self.assertTrue(has_pair_and_melds_subset(parse("123456789m123p55s"), 4))

    def test_randomized_vs_brute_force(self):
        rng = random.Random(42)
        types = list(range(0, 5)) + [9, 10, 27]
        for _ in range(40):
            hand = _random_hand(rng, 10, types)
            self.assertEqual(has_pair_and_melds_subset(hand, 2), _brute_subset(hand, 2), hand)


# ---------------------------------------------------------------- follow-ups
class TestSpecialHands(unittest.TestCase):
    def test_seven_pairs(self):
        hand = parse("1199m2255p3388s11z")
        self.assertTrue(is_seven_pairs(hand))
        self.assertTrue(is_winning_hand(hand))
        self.assertFalse(is_standard_win(hand))

    def test_seven_pairs_with_four_of_a_kind(self):
        hand = parse("1111m2255p3388s11z")
        self.assertFalse(is_seven_pairs(hand))
        self.assertTrue(is_seven_pairs(hand, allow_duplicate_pairs=True))

    def test_seven_pairs_that_is_also_standard(self):
        # 112233m twice-run shape is both seven pairs and standard.
        hand = parse("112233m445566p77s")
        self.assertTrue(is_seven_pairs(hand))
        self.assertTrue(is_standard_win(hand))

    def test_thirteen_orphans(self):
        hand = list(ORPHAN_TILES) + [ORPHAN_TILES[0]]
        self.assertTrue(is_thirteen_orphans(hand))
        self.assertTrue(is_winning_hand(hand))
        self.assertFalse(is_winning_hand(hand, special_hands=False))

    def test_thirteen_orphans_missing_one(self):
        hand = list(ORPHAN_TILES[:-1]) + [ORPHAN_TILES[0], 4]
        self.assertFalse(is_thirteen_orphans(hand))

    def test_winning_tiles_nine_gates(self):
        # 1112345678999m waits on all nine characters.
        self.assertEqual(winning_tiles(parse("1112345678999m")), list(range(9)))

    def test_winning_tiles_single_wait(self):
        # 123m456p789s111z + 2z waits on 2z only (pair wait).
        self.assertEqual(winning_tiles(parse("123m456p789s1112z")), [28])

    def test_winning_tiles_thirteen_way(self):
        self.assertEqual(winning_tiles(list(ORPHAN_TILES)), list(ORPHAN_TILES))

    def test_winning_tiles_bad_size(self):
        with self.assertRaises(ValueError):
            winning_tiles(parse("123m"))


class TestParse(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(parse("19m1p9s17z"), [0, 8, 9, 26, 27, 33])
        with self.assertRaises(ValueError):
            parse("12")
        with self.assertRaises(ValueError):
            parse("8z")


class TestAdversarial(unittest.TestCase):
    def test_four_copies_with_brute_force(self):
        # Hands that hold four copies of a tile, checked against the brute force.
        for text in ("11112345678999m", "11112222333344m", "1111222233334p5p",
                     "111123m444456p77s", "11114444777z11m"):
            hand = parse(text)
            self.assertEqual(is_standard_win(hand), _brute_exact_fast(hand, 4), text)

    def test_pair_choice_with_brute_force(self):
        # 11223344m can split with the pair at either end, and 11122233m cannot split.
        self.assertTrue(is_standard_win(parse("11223344m"), melds=2))
        for text in ("11223344m", "11122233m", "11222333m", "12223334m"):
            hand = parse(text)
            self.assertEqual(is_standard_win(hand, melds=2), _brute_exact_fast(hand, 2), text)

    def test_terminal_and_honor_edges(self):
        # 789 of a suit is a run, but 9m 1p 2p is not, and honors never run.
        self.assertTrue(is_standard_win(parse("789m789p789s11z123m")))
        self.assertFalse(is_standard_win(parse("9m12p345p678p999s11z")))
        self.assertFalse(is_standard_win(parse("567z123m456m789m11p")))

    def test_many_melds_parameter(self):
        # 32 tiles: 10 melds plus a pair, built as a long valid hand.
        hand = parse("111222333m444555666p123777888999s11z")
        self.assertEqual(len(hand), 32)
        self.assertTrue(is_standard_win(hand, melds=10))
        self.assertFalse(is_standard_win(hand, melds=9))

    def test_subset_variant_agrees_with_exact_at_full_size(self):
        rng = random.Random(99)
        for _ in range(60):
            hand = _random_winning_hand(rng)
            self.assertTrue(has_pair_and_melds_subset(hand, 4))
            self.assertTrue(has_pair_and_melds_subset(hand, 2))


if __name__ == "__main__":
    unittest.main()
