import random
import unittest
from fractions import Fraction
from itertools import product

from solution import (
    assign_fingers,
    count_lifts_when_sliding_is_free,
    count_moves,
    count_moves_covered_keys,
    count_moves_two_hands,
    least_travel,
    print_groups,
    stream_groups,
)


# The brute forces below share no code with the solution.

def fits(group, k):
    return all(abs(a - b) <= k for a in group for b in group)


def brute_moves(notes, k):
    """Try every way to cut the notes into consecutive groups."""
    if not notes:
        return 0
    best = len(notes)
    for cuts in product([False, True], repeat=len(notes) - 1):
        groups = [[notes[0]]]
        for note, cut in zip(notes[1:], cuts):
            if cut:
                groups.append([])
            groups[-1].append(note)
        if all(fits(group, k) for group in groups):
            best = min(best, len(groups) - 1)
    return best


def brute_two_hands(notes, k):
    """Try every split of the notes between the hands."""
    best = len(notes)
    for split in product([0, 1], repeat=len(notes)):
        parts = [[n for n, s in zip(notes, split) if s == hand] for hand in (0, 1)]
        best = min(best, sum(brute_moves(part, k) for part in parts))
    return best


def brute_travel(notes, k):
    """Return the fewest moves and, separately, the least distance."""
    if not notes:
        return 0, 0
    positions = range(min(notes) - k, max(notes) + 1)
    lifts = travel = {p: 0 for p in positions if p <= notes[0] <= p + k}
    for note in notes[1:]:
        here = [p for p in positions if p <= note <= p + k]
        lifts = {p: min(c + (p != q) for q, c in lifts.items()) for p in here}
        travel = {p: min(c + abs(p - q) for q, c in travel.items()) for p in here}
    return min(lifts.values()), min(travel.values())


def random_notes(rng, longest, top=14):
    return [rng.randint(1, top) for _ in range(rng.randint(0, longest))]


class BaseTests(unittest.TestCase):
    def test_reported_examples(self):
        self.assertEqual(count_moves(list(range(10, 0, -1)), 4), 1)
        self.assertEqual(count_moves([1, 2, 3, 4, 5], 4), 0)
        self.assertEqual(count_moves([5, 9, 1], 4), 1)

    def test_contradictory_example(self):
        # The report says k = 4 gives 2. That needs k to count covered keys.
        notes = [1, 3, 5, 7, 9, 11]
        self.assertEqual(count_moves(notes, 4), 1)
        self.assertEqual(count_moves_covered_keys(notes, 4), 2)

    def test_spans_that_fit_the_older_examples(self):
        fitting = [
            k for k in range(12)
            if count_moves([1, 2, 3, 4, 5], k) == 0 and count_moves([5, 9, 1], k) == 1
        ]
        self.assertEqual(fitting, [4, 5, 6, 7])

    def test_edges(self):
        self.assertEqual(count_moves([], 4), 0)
        self.assertEqual(count_moves([7], 0), 0)
        self.assertEqual(count_moves([7] * 20, 0), 0)
        self.assertEqual(count_moves([7, 8, 7], 0), 2)

    def test_slow_rise_and_alternation(self):
        self.assertEqual(count_moves([1, 2, 3, 4, 5, 6], 4), 1)
        self.assertEqual(count_moves([1, 5] * 5, 4), 0)
        self.assertEqual(count_moves([1, 6] * 5, 4), 9)

    def test_accepts_a_generator_and_long_input(self):
        self.assertEqual(count_moves((i for i in range(100_000)), 4), 19_999)

    def test_bad_reach(self):
        for k in (-1, -0.5, True, "4", None, float("nan")):
            for function in (count_moves, stream_groups, least_travel,
                             count_moves_two_hands, count_lifts_when_sliding_is_free):
                with self.subTest(k=k, f=function.__name__):
                    with self.assertRaises(ValueError):
                        function([1, 2], k)
        for keys in (0, -1, True, 2.5):
            with self.subTest(keys=keys), self.assertRaises(ValueError):
                count_moves_covered_keys([1], keys)

    def test_random_against_brute_force(self):
        rng = random.Random(113)
        for _ in range(600):
            notes, k = random_notes(rng, 9), rng.randint(0, 7)
            expected = brute_moves(notes, k)
            self.assertEqual(count_moves(notes, k), expected, (notes, k))
            self.assertEqual(count_moves_covered_keys(notes, k + 1), expected)


class GroupTests(unittest.TestCase):
    def test_reported_fingers(self):
        self.assertEqual(
            assign_fingers(range(10, 0, -1)), (1, [4, 3, 2, 1, 0, 4, 3, 2, 1, 0])
        )

    def test_lower_note_arrives_later(self):
        self.assertEqual(assign_fingers([3, 5, 1]), (0, [2, 4, 0]))

    def test_finger_edges(self):
        self.assertEqual(assign_fingers([]), (0, []))
        self.assertEqual(assign_fingers([9]), (0, [0]))
        self.assertEqual(assign_fingers([9, 9]), (0, [0, 0]))

    def test_print_version(self):
        seen = []
        self.assertEqual(print_groups([5, 9, 1], emit=seen.append), 1)
        self.assertEqual(seen, [[5, 9], [1]])
        self.assertEqual(print_groups([], emit=seen.append), 0)
        self.assertEqual(len(seen), 2)

    def test_group_is_emitted_at_the_move(self):
        def notes():
            yield from (1, 2, 9)
            raise AssertionError("read too far")

        self.assertEqual(next(stream_groups(notes(), 4)), [1, 2])

    def test_random_groups_and_fingers(self):
        rng = random.Random(5)
        for _ in range(500):
            notes = random_notes(rng, 25)
            groups = list(stream_groups(notes, 4))
            self.assertEqual([n for g in groups for n in g], notes)
            for group, following in zip(groups, groups[1:]):
                self.assertTrue(fits(group, 4))
                self.assertFalse(fits(group + following[:1], 4))
            moves, fingers = assign_fingers(notes)
            self.assertEqual(moves, count_moves(notes, 4))
            expected = [n - min(g) for g in groups for n in g]
            self.assertEqual(fingers, expected)
            self.assertTrue(all(0 <= f <= 4 for f in fingers))


class SlidingTests(unittest.TestCase):
    def test_slow_rise_needs_no_lift(self):
        self.assertEqual(count_lifts_when_sliding_is_free([1, 2, 3, 4, 5, 6], 4), 0)
        self.assertEqual(count_lifts_when_sliding_is_free([1, 6, 7], 4), 1)
        self.assertEqual(count_lifts_when_sliding_is_free([], 4), 0)

    def test_random_against_reachable_positions(self):
        rng = random.Random(8)
        for _ in range(300):
            notes, k = random_notes(rng, 10), rng.randint(0, 5)
            lifts = 0
            for a, b in zip(notes, notes[1:]):
                # Some placement must hold both keys during the slide.
                if not any(p <= min(a, b) and max(a, b) <= p + k for p in range(-6, 15)):
                    lifts += 1
            self.assertEqual(count_lifts_when_sliding_is_free(notes, k), lifts)


class FollowUpTests(unittest.TestCase):
    def test_black_keys(self):
        half = Fraction(1, 2)
        self.assertEqual(count_moves([1, 5, 5 + half], 4), 1)
        self.assertEqual(count_moves([1 + half, 5 + half], 4), 0)
        self.assertEqual(assign_fingers([1, 1.5, 3.5]), (0, [0, 0, 2]))

    def test_doubled_positions_give_the_same_answer(self):
        rng = random.Random(3)
        for _ in range(300):
            doubled = random_notes(rng, 12, 28)
            notes = [Fraction(n, 2) for n in doubled]
            self.assertEqual(count_moves(notes, 4), count_moves(doubled, 8))

    def test_two_hands_small(self):
        self.assertEqual(count_moves_two_hands([], 4), 0)
        self.assertEqual(count_moves_two_hands([1, 20] * 6, 4), 0)
        self.assertEqual(count_moves_two_hands([1, 20, 40], 4), 1)
        self.assertEqual(count_moves_two_hands([1, 20, 40, 1, 20, 40], 4), 2)

    def test_two_hands_needs_look_ahead(self):
        # The hand on 1 must stay, because 1 returns. Hand 20 must move.
        self.assertEqual(count_moves_two_hands([1, 20, 11, 1, 11], 4), 1)
        self.assertEqual(count_moves_two_hands([1, 20, 11, 20, 11], 4), 1)

    def test_two_hands_random(self):
        rng = random.Random(17)
        for _ in range(150):
            notes, k = random_notes(rng, 7, 12), rng.randint(0, 4)
            self.assertEqual(
                count_moves_two_hands(notes, k), brute_two_hands(notes, k), (notes, k)
            )

    def test_travel_small(self):
        self.assertEqual(least_travel([], 4), (0, 0))
        self.assertEqual(least_travel([5], 4), (0, 0))
        self.assertEqual(least_travel(range(10, 0, -1), 4), (1, 5))
        self.assertEqual(least_travel([1, 6, 1], 4), (2, 2))

    def test_travel_random(self):
        rng = random.Random(29)
        for _ in range(500):
            notes, k = random_notes(rng, 12), rng.randint(0, 6)
            self.assertEqual(least_travel(notes, k), brute_travel(notes, k), (notes, k))


if __name__ == "__main__":
    unittest.main()
