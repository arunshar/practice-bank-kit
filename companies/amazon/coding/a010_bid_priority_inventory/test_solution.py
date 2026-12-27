import copy
import random
import unittest

from solution import (
    allocate_units,
    customers_without_items,
    minimum_inventory_to_reach_everyone,
)

SOURCE = [[1, 5, 5, 0], [2, 7, 8, 1], [3, 7, 5, 1], [4, 10, 3, 3]]
TURNS = [[10, 3, 5, 2], [11, 3, 5, 1], [12, 2, 5, 3], [13, 1, 4, 0]]


def simulate(requests, total_inventory):
    """Follow the rules literally, one unit at a time."""
    units = {row[0]: 0 for row in requests}
    stock = total_inventory
    for bid in sorted({row[2] for row in requests}, reverse=True):
        group = [row for row in requests if row[2] == bid]
        group.sort(key=lambda row: (row[3], row[0]))
        progress = True
        while progress:
            progress = False
            for customer_id, quantity, _, _ in group:
                if stock > 0 and units[customer_id] < quantity:
                    units[customer_id] += 1
                    stock -= 1
                    progress = True
    return units


def random_requests(rng):
    count = rng.randint(0, 7)
    ids = rng.sample(range(-5, 20), count)
    return [
        [i, rng.randint(0, 5), rng.randint(-1, 2), rng.randint(0, 3)] for i in ids
    ]


class CustomersWithoutItems(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(customers_without_items(SOURCE, 18), [4])

    def test_equal_bids_take_turns(self):
        self.assertEqual(customers_without_items(TURNS, 3), [13])

    def test_first_round_cut_short(self):
        self.assertEqual(customers_without_items(TURNS, 2), [12, 13])
        self.assertEqual(customers_without_items(TURNS, 1), [10, 12, 13])

    def test_surplus(self):
        self.assertEqual(customers_without_items(TURNS, 100), [])

    def test_exact_exhaustion_at_group_end(self):
        self.assertEqual(customers_without_items(TURNS, 8), [13])
        self.assertEqual(customers_without_items(TURNS, 9), [])

    def test_zero_stock(self):
        self.assertEqual(customers_without_items(SOURCE, 0), [1, 2, 3, 4])

    def test_no_requests(self):
        self.assertEqual(customers_without_items([], 0), [])
        self.assertEqual(customers_without_items([], 5), [])

    def test_zero_quantity_is_listed_and_takes_no_turn(self):
        requests = [[1, 0, 9, 0], [2, 1, 9, 1]]
        self.assertEqual(customers_without_items(requests, 1), [1])
        self.assertEqual(customers_without_items(requests, 50), [1])

    def test_equal_bid_and_timestamp_smaller_id_first(self):
        requests = [[7, 2, 4, 1], [3, 2, 4, 1]]
        self.assertEqual(customers_without_items(requests, 1), [7])
        self.assertEqual(customers_without_items(requests[::-1], 1), [7])

    def test_output_is_sorted_by_id(self):
        requests = [[9, 1, 1, 0], [2, 1, 2, 0], [5, 1, 3, 0]]
        self.assertEqual(customers_without_items(requests, 0), [2, 5, 9])

    def test_zero_and_negative_ids_bids_and_times(self):
        requests = [[0, 1, 0, -5], [-1, 1, -2, 0], [4, 1, 0, 0]]
        self.assertEqual(customers_without_items(requests, 1), [-1, 4])

    def test_huge_values(self):
        big = 10**12
        requests = [[1, big, big, 0], [2, big, big, big], [3, 1, 1, 0]]
        self.assertEqual(customers_without_items(requests, 2 * big), [3])
        self.assertEqual(customers_without_items(requests, 2 * big + 1), [])

    def test_many_customers(self):
        requests = [[i, 10**12, i % 3, -i] for i in range(50_000)]
        answer = customers_without_items(requests, 10)
        self.assertEqual(len(answer), 50_000 - 10)

    def test_zero_quantity_between_two_buyers(self):
        requests = [[1, 1, 4, 0], [2, 0, 4, 1], [3, 1, 4, 2], [4, 1, 3, 0]]
        self.assertEqual(customers_without_items(requests, 2), [2, 4])
        self.assertEqual(customers_without_items(requests, 3), [2])

    def test_stock_larger_than_group_size_but_below_its_demand(self):
        # Everyone in the first group gets a unit, and the next group gets none.
        requests = [[1, 9, 4, 0], [2, 9, 4, 1], [3, 1, 3, 0]]
        for stock in range(2, 19):
            self.assertEqual(customers_without_items(requests, stock), [3])
        self.assertEqual(customers_without_items(requests, 19), [])

    def test_input_is_unchanged(self):
        requests = copy.deepcopy(SOURCE)
        customers_without_items(requests, 18)
        self.assertEqual(requests, SOURCE)


class AllocateUnits(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(allocate_units(SOURCE, 18), {1: 5, 2: 7, 3: 6, 4: 0})

    def test_last_round_follows_timestamp(self):
        self.assertEqual(allocate_units(TURNS, 4), {10: 1, 11: 2, 12: 1, 13: 0})
        self.assertEqual(allocate_units(TURNS, 7), {10: 2, 11: 3, 12: 2, 13: 0})

    def test_exact_and_surplus(self):
        full = {10: 3, 11: 3, 12: 2, 13: 0}
        self.assertEqual(allocate_units(TURNS, 8), full)
        self.assertEqual(allocate_units(TURNS, 100), {**full, 13: 1})

    def test_zero_cases(self):
        self.assertEqual(allocate_units([], 3), {})
        self.assertEqual(allocate_units([[1, 0, 1, 1]], 3), {1: 0})
        self.assertEqual(allocate_units([[1, 4, 1, 1]], 0), {1: 0})

    def test_huge_values(self):
        big = 10**12
        requests = [[1, big, 5, 0], [2, 3, 5, 1], [3, big, 5, 2]]
        self.assertEqual(
            allocate_units(requests, big), {1: big // 2 - 1, 2: 3, 3: big // 2 - 2}
        )


class MinimumInventory(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(minimum_inventory_to_reach_everyone(SOURCE), 20)
        self.assertEqual(minimum_inventory_to_reach_everyone(TURNS), 9)

    def test_no_real_request(self):
        self.assertEqual(minimum_inventory_to_reach_everyone([]), 0)
        self.assertEqual(minimum_inventory_to_reach_everyone([[1, 0, 3, 3]]), 0)

    def test_zero_quantity_in_lowest_group_is_ignored(self):
        requests = [[1, 5, 9, 0], [2, 0, 1, 0]]
        self.assertEqual(minimum_inventory_to_reach_everyone(requests), 1)


class Validation(unittest.TestCase):
    def test_bad_rows(self):
        bad = [
            [5],
            [None],
            [[1, 2, 3]],
            [[1, 2, 3, 4, 5]],
            [[1, -1, 3, 4]],
            [[1, 2.0, 3, 4]],
            [[1, 2, "3", 4]],
            [[True, 2, 3, 4]],
            [[1, 2, 3, None]],
            [[1, 2, 3, 4], [1, 5, 6, 7]],
        ]
        for requests in bad:
            with self.subTest(requests=requests):
                with self.assertRaises(ValueError):
                    customers_without_items(requests, 1)
                with self.assertRaises(ValueError):
                    allocate_units(requests, 1)
                with self.assertRaises(ValueError):
                    minimum_inventory_to_reach_everyone(requests)

    def test_bad_inventory(self):
        for inventory in (-1, 1.5, True, None):
            with self.subTest(inventory=inventory):
                with self.assertRaises(ValueError):
                    customers_without_items(SOURCE, inventory)
                with self.assertRaises(ValueError):
                    allocate_units(SOURCE, inventory)


class RandomizedAgainstSimulation(unittest.TestCase):
    def test_random(self):
        rng = random.Random(10)
        for _ in range(4000):
            requests = random_requests(rng)
            demand = sum(row[1] for row in requests)
            inventory = rng.randint(0, demand + 2)
            expected = simulate(requests, inventory)
            with self.subTest(requests=requests, inventory=inventory):
                self.assertEqual(allocate_units(requests, inventory), expected)
                self.assertEqual(
                    customers_without_items(requests, inventory),
                    sorted(i for i, units in expected.items() if units == 0),
                )

    def test_random_minimum(self):
        rng = random.Random(11)
        for _ in range(500):
            requests = random_requests(rng)
            wanted = [row[0] for row in requests if row[1] > 0]
            stock = 0
            while any(simulate(requests, stock)[i] == 0 for i in wanted):
                stock += 1
            with self.subTest(requests=requests):
                self.assertEqual(minimum_inventory_to_reach_everyone(requests), stock)


if __name__ == "__main__":
    unittest.main()
