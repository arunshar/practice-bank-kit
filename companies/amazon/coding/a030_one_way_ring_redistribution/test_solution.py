"""Tests for a030. The brute force searches over real stock levels, one product move at a time."""

import heapq
import random
import unittest
from itertools import product

from solution import (
    edge_transfers,
    min_cost_best_direction,
    min_cost_one_way,
    min_cost_two_way,
    min_cost_weighted,
    min_moves_line,
)


def search_cost(counts, steps, edge_costs=None, ring=True):
    """Cheapest cost by Dijkstra over stock tuples. steps holds +1 (forward) and/or -1 (backward).

    With ring=False the first and last warehouses are not neighbors.
    """
    n = len(counts)
    if sum(counts) % n:
        return -1
    goal = (sum(counts) // n,) * n
    start = tuple(counts)
    best = {start: 0}
    heap = [(0, start)]
    while heap:
        cost, state = heapq.heappop(heap)
        if state == goal:
            return cost
        if cost > best[state]:
            continue
        for i in range(n):
            if state[i] == 0:
                continue
            for step in steps:
                if not ring and not 0 <= i + step < n:
                    continue
                j = (i + step) % n
                edge = i if step == 1 else j
                new_cost = cost + (1 if edge_costs is None else edge_costs[edge])
                following = list(state)
                following[i] -= 1
                following[j] += 1
                key = tuple(following)
                if new_cost < best.get(key, float("inf")):
                    best[key] = new_cost
                    heapq.heappush(heap, (new_cost, key))
    raise AssertionError("the goal was not reached")


def random_even_ring(rng):
    """A small ring whose total divides evenly."""
    n = rng.randint(1, 5)
    total = n * rng.randint(0, 2 if n > 3 else 3)
    counts = [0] * n
    for _ in range(total):
        counts[rng.randrange(n)] += 1
    return counts


# counts, one way, best direction, transfers, two way
EXAMPLES = [
    ([1, 11, 1, 1, 1], 20, 20, [0, 8, 6, 4, 2], 12),  # the source example
    ([1, 0, 5], 5, 4, [2, 0, 3], 3),
    ([4, 0, 0, 0], 6, 6, [3, 2, 1, 0], 4),
    ([2, 6, 1, 3], 5, 5, [0, 3, 1, 1], 3),
    ([3, 3, 3], 0, 0, [0, 0, 0], 0),
    ([7], 0, 0, [0], 0),
    ([1, 2], -1, -1, None, -1),
]


class ExampleTests(unittest.TestCase):
    def test_one_way(self):
        for counts, expected, *_ in EXAMPLES:
            with self.subTest(counts=counts):
                self.assertEqual(min_cost_one_way(counts), expected)

    def test_best_direction(self):
        for counts, _, expected, *_ in EXAMPLES:
            with self.subTest(counts=counts):
                self.assertEqual(min_cost_best_direction(counts), expected)

    def test_transfers(self):
        for counts, _, _, expected, _ in EXAMPLES:
            with self.subTest(counts=counts):
                self.assertEqual(edge_transfers(counts), expected)

    def test_two_way(self):
        for counts, _, _, _, expected in EXAMPLES:
            with self.subTest(counts=counts):
                self.assertEqual(min_cost_two_way(counts), expected)

    def test_line(self):
        for counts, expected in (
            ([1, 11, 1, 1, 1], 14),
            ([1, 0, 5], 4),
            ([4, 0, 0, 0], 6),
            ([0, 0, 0, 4], 6),
            ([3, 3, 3], 0),
            ([7], 0),
            ([1, 2], -1),
        ):
            with self.subTest(counts=counts):
                self.assertEqual(min_moves_line(counts), expected)

    def test_weighted(self):
        self.assertEqual(min_cost_weighted([1, 0, 5], [2, 1, 3]), 13)
        self.assertEqual(min_cost_weighted([1, 0, 5], [0, 9, 0]), 0)
        self.assertEqual(min_cost_weighted([1, 2], [1, 1]), -1)


class EdgeCaseTests(unittest.TestCase):
    def test_single_warehouse(self):
        for counts in ([0], [7]):
            self.assertEqual(min_cost_one_way(counts), 0)
            self.assertEqual(min_cost_best_direction(counts), 0)
            self.assertEqual(edge_transfers(counts), [0])
            self.assertEqual(min_cost_weighted(counts, [5]), 0)
            self.assertEqual(min_cost_two_way(counts), 0)

    def test_two_warehouses(self):
        self.assertEqual(edge_transfers([0, 2]), [0, 1])
        self.assertEqual(edge_transfers([2, 0]), [1, 0])
        self.assertEqual(min_cost_one_way([0, 2]), 1)

    def test_all_empty(self):
        self.assertEqual(min_cost_one_way([0, 0, 0]), 0)

    def test_products_must_wrap_past_the_end(self):
        # Warehouse 3 feeds 0, 1 and 2 across the closing edge.
        self.assertEqual(min_cost_one_way([0, 0, 0, 4]), 6)
        # Warehouse 1 is short and only warehouse 2 has extra, so the product goes the long way.
        self.assertEqual(min_cost_one_way([1, 0, 2, 1]), 3)
        self.assertEqual(min_cost_best_direction([1, 0, 2, 1]), 1)

    def test_total_that_does_not_divide(self):
        self.assertEqual(min_cost_one_way([0, 0, 1]), -1)
        self.assertEqual(min_cost_best_direction([0, 0, 1]), -1)
        self.assertIsNone(edge_transfers([0, 0, 1]))
        self.assertEqual(min_cost_two_way([0, 0, 1]), -1)

    def test_input_is_not_changed(self):
        counts = [1, 0, 5]
        for function in (
            min_cost_one_way,
            min_cost_best_direction,
            edge_transfers,
            min_cost_two_way,
            min_moves_line,
        ):
            function(counts)
        self.assertEqual(counts, [1, 0, 5])

    def test_large_ring(self):
        n = 100_000
        counts = [n] + [0] * (n - 1)
        self.assertEqual(min_cost_one_way(counts), n * (n - 1) // 2)

    def test_large_values_are_exact(self):
        self.assertEqual(min_cost_one_way([10**18, 0]), 5 * 10**17)


class ValidationTests(unittest.TestCase):
    def test_bad_counts(self):
        for function in (
            min_cost_one_way,
            min_cost_best_direction,
            edge_transfers,
            min_cost_two_way,
            min_moves_line,
        ):
            for bad in ([], [-1, 1], [3, -1], [1.0, 1], [True, 1], ["1", 1]):
                with self.subTest(function=function.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        function(bad)

    def test_bad_weighted_input(self):
        for counts, costs in (
            ([], []),
            ([1, 1], [1]),
            ([1, 1], [1, 1, 1]),
            ([1, 1], [1, -1]),
            ([1, 1], [1, 0.5]),
            ([1, -1], [1, 1]),
        ):
            with self.subTest(counts=counts, costs=costs):
                with self.assertRaises(ValueError):
                    min_cost_weighted(counts, costs)


class RandomTests(unittest.TestCase):
    def test_against_search(self):
        rng = random.Random(30)
        for _ in range(250):
            counts = random_even_ring(rng)
            costs = [rng.randint(0, 4) for _ in counts]
            with self.subTest(counts=counts, costs=costs):
                forward = search_cost(counts, (1,))
                backward = search_cost(counts, (-1,))
                self.assertEqual(min_cost_one_way(counts), forward)
                self.assertEqual(min_cost_best_direction(counts), min(forward, backward))
                self.assertEqual(min_cost_weighted(counts, costs), search_cost(counts, (1,), costs))
                self.assertEqual(min_cost_two_way(counts), search_cost(counts, (1, -1)))
                self.assertEqual(min_moves_line(counts), search_cost(counts, (1, -1), ring=False))

    def test_transfers_form_a_valid_plan(self):
        rng = random.Random(31)
        for _ in range(300):
            counts = random_even_ring(rng)
            moved = edge_transfers(counts)
            average = sum(counts) // len(counts)
            with self.subTest(counts=counts):
                self.assertEqual(len(moved), len(counts))
                self.assertGreaterEqual(min(moved), 0)
                self.assertEqual(sum(moved), min_cost_one_way(counts))
                for i, count in enumerate(counts):
                    self.assertEqual(count + moved[i - 1] - moved[i], average)


class AdversarialTests(unittest.TestCase):
    def test_every_small_ring(self):
        # All rings with up to four warehouses and counts from 0 to 3.
        for n in range(1, 5):
            for counts in product(range(4), repeat=n):
                with self.subTest(counts=counts):
                    self.assertEqual(min_cost_one_way(counts), search_cost(counts, (1,)))

    def test_start_of_the_list_does_not_matter(self):
        rng = random.Random(300)
        for _ in range(200):
            counts = random_even_ring(rng)
            expected = [f(counts) for f in (min_cost_one_way, min_cost_best_direction, min_cost_two_way)]
            for k in range(len(counts)):
                turned = counts[k:] + counts[:k]
                self.assertEqual(
                    [f(turned) for f in (min_cost_one_way, min_cost_best_direction, min_cost_two_way)],
                    expected,
                )

    def test_half_full_ring_at_the_limits(self):
        # This is the overflow example in solution.md: n * n * A / 8.
        n, top = 100_000, 10**9
        for counts in ([top] * (n // 2) + [0] * (n // 2), [0] * (n // 2) + [top] * (n // 2)):
            self.assertEqual(min_cost_one_way(counts), n * n * top // 8)

    def test_two_way_with_an_even_number_of_edges(self):
        # The two middle surplus values differ, and either one must give the same cost.
        self.assertEqual(min_cost_two_way([4, 0, 4, 0]), 4)
        self.assertEqual(min_cost_two_way([0, 4]), 2)

    def test_surplus_on_both_sides_of_zero(self):
        # The running surplus goes above and below zero, so a wrong sign in either
        # direction formula changes the answer.
        self.assertEqual(min_cost_one_way([4, 0, 0, 4]), 8)
        self.assertEqual(min_cost_best_direction([4, 0, 0, 4]), 8)
        self.assertEqual(min_cost_best_direction([0, 4, 1, 3]), min(
            search_cost([0, 4, 1, 3], (1,)), search_cost([0, 4, 1, 3], (-1,))))

    def test_uneven_total_off_by_one_on_a_large_ring(self):
        counts = [10**9] * 99_999 + [10**9 - 1]
        self.assertEqual(min_cost_one_way(counts), -1)
        self.assertEqual(min_cost_best_direction(counts), -1)
        self.assertIsNone(edge_transfers(counts))
        self.assertEqual(min_moves_line(counts), -1)


if __name__ == "__main__":
    unittest.main()
