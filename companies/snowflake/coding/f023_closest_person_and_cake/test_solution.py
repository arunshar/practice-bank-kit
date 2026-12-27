import itertools
import random
import unittest

from solution import (
    assigned_cake,
    best_assignment,
    closest_pair_is_always_unique,
    closest_pairs_first,
    closest_pairs_total,
    closest_person_cake,
    nearest_opposite_distances,
)

SOURCE = [0, 1, 0, 0, 2, 0, 1]
GAP = [1, 0, 2, 1, 0, 2]  # people [0, 3], cakes [2, 5]


# --- brute-force helpers ---------------------------------------------------


def split(cells):
    people = [i for i, value in enumerate(cells) if value == 1]
    cakes = [i for i, value in enumerate(cells) if value == 2]
    return people, cakes


def brute_closest(cells):
    people, cakes = split(cells)
    return min((abs(p - c) for p in people for c in cakes), default=-1)


def brute_opposite(cells):
    people, cakes = split(cells)
    others = {1: cakes, 2: people}
    return [
        None if v == 0 else min((abs(i - j) for j in others[v]), default=-1)
        for i, v in enumerate(cells)
    ]


def brute_pairs(cells):
    """Scan all remaining pairs at every step. Also report whether ties exist."""
    people, cakes = split(cells)
    pairs, unique = [], True
    while people and cakes:
        options = sorted((abs(p - c), p, c) for p in people for c in cakes)
        if len(options) > 1 and options[0][0] == options[1][0]:
            unique = False
        _, p, c = options[0]
        pairs.append((p, c))
        people.remove(p)
        cakes.remove(c)
    return pairs, unique


def brute_assignment(cells):
    people, cakes = split(cells)
    if len(people) > len(cakes):
        return None
    chosen = min(
        itertools.permutations(cakes, len(people)),
        key=lambda c: (sum(abs(a - b) for a, b in zip(people, c)), c),
    )
    return dict(zip(people, chosen))


def random_line(rng, longest):
    weights = rng.choice([(1, 1, 1), (6, 1, 1), (1, 4, 1), (1, 1, 4)])
    return rng.choices([0, 1, 2], weights, k=rng.randint(0, longest))


# --- tests -----------------------------------------------------------------


class ClosestTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(closest_person_cake(SOURCE), 2)

    def test_own_examples(self):
        self.assertEqual(closest_person_cake([2, 0, 0, 1, 0, 2]), 2)
        self.assertEqual(closest_person_cake([1, 1, 0, 0]), -1)

    def test_both_ends_and_touching(self):
        self.assertEqual(closest_person_cake([2, 0, 0, 1]), 3)
        self.assertEqual(closest_person_cake([1, 0, 0, 2]), 3)
        self.assertEqual(closest_person_cake([1, 2]), 1)
        self.assertEqual(closest_person_cake([2, 1]), 1)

    def test_latest_of_a_kind_is_used(self):
        self.assertEqual(closest_person_cake([1, 1, 1, 0, 2]), 2)
        self.assertEqual(closest_person_cake([2, 0, 0, 2, 0, 1, 1]), 2)

    def test_earlier_best_is_kept(self):
        self.assertEqual(closest_person_cake([1, 2, 0, 0, 0, 1]), 1)

    def test_missing_kind(self):
        for cells in ([], [0], [1], [2], [0, 0], [2, 2, 0]):
            self.assertEqual(closest_person_cake(cells), -1)

    def test_input_is_not_changed(self):
        cells = list(SOURCE)
        closest_person_cake(cells)
        closest_pairs_first(cells)
        self.assertEqual(cells, SOURCE)

    def test_long_line(self):
        n = 100_000
        self.assertEqual(closest_person_cake([1] + [0] * n + [2]), n + 1)

    def test_random_against_brute_force(self):
        rng = random.Random(23)
        for _ in range(2000):
            cells = random_line(rng, 14)
            self.assertEqual(closest_person_cake(cells), brute_closest(cells), cells)


class BadValueTests(unittest.TestCase):
    def test_every_function_rejects_bad_values(self):
        functions = (
            closest_person_cake,
            nearest_opposite_distances,
            closest_pairs_first,
            closest_pairs_total,
            closest_pair_is_always_unique,
            best_assignment,
            lambda cells: assigned_cake(cells, 0),
        )
        for function in functions:
            for bad in (3, -1, "1", None, True, 2.0):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    function([1, 2, bad])


class OppositeTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            nearest_opposite_distances(SOURCE), [None, 3, None, None, 2, None, 2]
        )

    def test_edges(self):
        self.assertEqual(nearest_opposite_distances([]), [])
        self.assertEqual(nearest_opposite_distances([0, 1, 1]), [None, -1, -1])
        self.assertEqual(nearest_opposite_distances([2, 1]), [1, 1])

    def test_random_against_brute_force(self):
        rng = random.Random(24)
        for _ in range(2000):
            cells = random_line(rng, 14)
            self.assertEqual(
                nearest_opposite_distances(cells), brute_opposite(cells), cells
            )


class MatchingTests(unittest.TestCase):
    def test_source_example_of_the_gap(self):
        self.assertEqual(closest_pairs_first(GAP), [(3, 2), (0, 5)])
        self.assertEqual(closest_pairs_total(GAP), 6)

    def test_three_steps(self):
        # people [4, 8, 19], cakes [0, 7, 14]
        cells = [2, 0, 0, 0, 1, 0, 0, 2, 1, 0, 0, 0, 0, 0, 2, 0, 0, 0, 0, 1]
        self.assertEqual(closest_pairs_first(cells), [(8, 7), (4, 0), (19, 14)])
        self.assertEqual(closest_pairs_total(cells), 10)
        self.assertTrue(closest_pair_is_always_unique(cells))

    def test_nested_pairs_open_up_from_the_inside(self):
        cells = [1, 1, 1, 2, 2, 2]
        self.assertEqual(closest_pairs_first(cells), [(2, 3), (1, 4), (0, 5)])
        self.assertEqual(closest_pairs_total(cells), 9)

    def test_stops_when_one_kind_runs_out(self):
        self.assertEqual(closest_pairs_first(SOURCE), [(6, 4)])
        self.assertEqual(closest_pairs_total(SOURCE), 2)

    def test_no_pair(self):
        for cells in ([], [0], [1, 0, 1], [2]):
            self.assertEqual(closest_pairs_first(cells), [])
            self.assertEqual(closest_pairs_total(cells), 0)
            self.assertTrue(closest_pair_is_always_unique(cells))

    def test_a_tie_changes_the_total(self):
        # The smaller person index wins, so mirrored lines differ.
        self.assertEqual(closest_pairs_first([1, 2, 1, 0, 0, 2]), [(0, 1), (2, 5)])
        self.assertEqual(closest_pairs_total([1, 2, 1, 0, 0, 2]), 4)
        self.assertEqual(closest_pairs_total([2, 0, 0, 1, 2, 1]), 6)

    def test_tie_between_two_cakes(self):
        self.assertEqual(closest_pairs_first([2, 1, 2]), [(1, 0)])

    def test_unique(self):
        # GAP has two pairs at distance 2, but neither is ever the smallest.
        self.assertTrue(closest_pair_is_always_unique(GAP))
        self.assertTrue(closest_pair_is_always_unique(SOURCE))
        self.assertFalse(closest_pair_is_always_unique([1, 2, 1]))
        # The tie shows up only at the second step.
        self.assertFalse(closest_pair_is_always_unique([1, 2, 0, 0, 1, 0, 2, 0, 1]))

    def test_random_against_brute_force(self):
        rng = random.Random(25)
        for _ in range(3000):
            cells = random_line(rng, 18)
            pairs, unique = brute_pairs(cells)
            self.assertEqual(closest_pairs_first(cells), pairs, cells)
            self.assertEqual(
                closest_pairs_total(cells), sum(abs(p - c) for p, c in pairs), cells
            )
            self.assertEqual(closest_pair_is_always_unique(cells), unique, cells)

    def test_long_nested_line(self):
        n = 20_000
        cells = [1] * n + [2] * n
        self.assertEqual(closest_pairs_total(cells), n * n)


class AssignmentTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(best_assignment(GAP), {0: 2, 3: 5})
        self.assertEqual(assigned_cake(GAP, 0), 2)
        self.assertEqual(assigned_cake(GAP, 3), 5)

    def test_more_people_than_cakes(self):
        self.assertIsNone(best_assignment(SOURCE))
        self.assertEqual(assigned_cake(SOURCE, 1), -1)

    def test_no_people(self):
        for cells in ([], [0], [2, 2]):
            self.assertEqual(best_assignment(cells), {})

    def test_ties(self):
        self.assertEqual(best_assignment([1, 1, 2, 2]), {0: 2, 1: 3})
        self.assertEqual(best_assignment([2, 1, 2]), {1: 0})

    def test_bad_person_index(self):
        for person in (-1, 6, 1, 2):
            with self.subTest(person=person), self.assertRaises(ValueError):
                assigned_cake(GAP, person)
        with self.assertRaises(ValueError):
            assigned_cake([2, 1], -1)  # Index -1 would reach a person.

    def test_random_against_brute_force(self):
        rng = random.Random(26)
        for _ in range(1000):
            cells = random_line(rng, 10)
            people, cakes = split(cells)
            if len(people) > 5 or len(cakes) > 7:
                continue
            expected = brute_assignment(cells)
            self.assertEqual(best_assignment(cells), expected, cells)
            for person in people:
                self.assertEqual(
                    assigned_cake(cells, person),
                    -1 if expected is None else expected[person],
                )

    def test_never_worse_than_closest_pairs_first(self):
        rng = random.Random(27)
        for _ in range(300):
            cells = random_line(rng, 40)
            best = best_assignment(cells)
            if best is not None:
                total = sum(abs(p - c) for p, c in best.items())
                self.assertLessEqual(total, closest_pairs_total(cells))


class AdversarialTests(unittest.TestCase):
    def test_index_zero_is_linked_after_a_removal(self):
        # The last pair uses the first and the last cell of the line.
        self.assertEqual(closest_pairs_first([2, 0, 1, 2, 0, 0, 1]), [(2, 3), (6, 0)])
        self.assertEqual(closest_pairs_first([1, 2, 1, 0, 2]), [(0, 1), (2, 4)])

    def test_new_pair_ties_with_an_old_pair(self):
        # After (2, 3) leaves, the pairs (0, 5) and (10, 15) both have distance 5.
        cells = [0] * 16
        for person in (0, 3, 10):
            cells[person] = 1
        for cake in (2, 5, 15):
            cells[cake] = 2
        self.assertEqual(closest_pairs_first(cells), [(3, 2), (0, 5), (10, 15)])
        self.assertFalse(closest_pair_is_always_unique(cells))

    def test_person_index_equal_to_the_length(self):
        with self.assertRaises(ValueError):
            assigned_cake([1, 2], 2)
        self.assertEqual(assigned_cake([2, 1], 1), 0)

    def test_deep_assignment(self):
        n = 1200  # This is deeper than the default recursion limit.
        self.assertEqual(best_assignment([1] * n + [2] * n), {i: n + i for i in range(n)})


if __name__ == "__main__":
    unittest.main()
