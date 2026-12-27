import itertools
import random
import unittest

from solution import (
    count_paths_for_types,
    count_shop_paths,
    list_shop_paths,
    shortest_shop_path,
)

SHOPS = [1, 0, 3, 2, 2]
ROADS = [[0, 1], [1, 2], [1, 4], [2, 3], [2, 4]]
ALL_JOINED = [[0, 1], [0, 2], [0, 3], [1, 2], [1, 3], [2, 3]]


def brute_paths(shops, roads, type_count=4):
    """Try every ordered choice of type_count different shops."""
    joined = {(a, b) for a, b in roads} | {(b, a) for a, b in roads}
    return [
        list(order)
        for order in itertools.permutations(range(len(shops)), type_count)
        if sorted(shops[s] for s in order) == list(range(type_count))
        and all(pair in joined for pair in zip(order, order[1:]))
    ]


def random_case(rng, max_shops, type_count=4):
    size = rng.randint(0, max_shops)
    shops = [rng.randrange(type_count) for _ in range(size)]
    chance = rng.choice([0.2, 0.5, 0.8, 1.0])
    roads = [
        rng.choice([[a, b], [b, a]])
        for a, b in itertools.combinations(range(size), 2)
        if rng.random() < chance
    ]
    rng.shuffle(roads)
    return shops, roads


class CountShopPathsTest(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(count_shop_paths(SHOPS, ROADS), 6)

    def test_type_without_a_road(self):
        self.assertEqual(count_shop_paths([0, 1, 2, 3], [[0, 1], [1, 2]]), 0)

    def test_all_joined(self):
        self.assertEqual(count_shop_paths([0, 1, 2, 3], ALL_JOINED), 24)

    def test_empty_and_small_inputs(self):
        self.assertEqual(count_shop_paths([], []), 0)
        self.assertEqual(count_shop_paths([2], []), 0)
        self.assertEqual(count_shop_paths([0, 1, 2], [[0, 1], [1, 2]]), 0)
        self.assertEqual(count_shop_paths([0, 1, 2, 3], []), 0)

    def test_line_counts_both_directions(self):
        self.assertEqual(count_shop_paths([2, 0, 3, 1], [[0, 1], [1, 2], [2, 3]]), 2)

    def test_star_has_no_path(self):
        self.assertEqual(count_shop_paths([0, 1, 2, 3], [[0, 1], [0, 2], [0, 3]]), 0)

    def test_repeated_type_blocks_a_line(self):
        roads = [[0, 1], [1, 2], [2, 3], [3, 4]]
        self.assertEqual(count_shop_paths([0, 1, 1, 2, 3], roads), 0)

    def test_triangle_does_not_close_into_a_path(self):
        # Only [4, 2, 1, 0], [4, 2, 0, 1] and their reverses work, because shop 3 repeats type 0.
        shops = [0, 1, 2, 0, 3]
        roads = [[0, 1], [1, 2], [2, 0], [2, 3], [2, 4]]
        self.assertEqual(count_shop_paths(shops, roads), len(brute_paths(shops, roads)))
        self.assertEqual(count_shop_paths(shops, roads), 4)

    def test_missing_type(self):
        self.assertEqual(count_shop_paths([0, 1, 2, 2], ALL_JOINED), 0)

    def test_six_shops_of_each_type_all_joined(self):
        # 216 roads. Any of 6**4 shop choices works in any of 24 orders.
        shops = [i % 4 for i in range(24)]
        roads = [
            [a, b]
            for a, b in itertools.combinations(range(24), 2)
            if shops[a] != shops[b]
        ]
        self.assertEqual(count_shop_paths(shops, roads), 24 * 6**4)

    def test_input_is_not_changed(self):
        shops, roads = SHOPS.copy(), [r.copy() for r in ROADS]
        count_shop_paths(shops, roads)
        self.assertEqual((shops, roads), (SHOPS, ROADS))

    def test_random_against_brute_force(self):
        rng = random.Random(35)
        for _ in range(400):
            shops, roads = random_case(rng, 8)
            with self.subTest(shops=shops, roads=roads):
                expected = brute_paths(shops, roads)
                self.assertEqual(count_shop_paths(shops, roads), len(expected))
                self.assertEqual(list_shop_paths(shops, roads), expected)
                self.assertEqual(count_paths_for_types(shops, roads, 4), len(expected))

    def test_largest_size_agrees_across_functions(self):
        rng = random.Random(250)
        shops = [rng.randrange(4) for _ in range(50)]
        pairs = [list(p) for p in itertools.combinations(range(50), 2)]
        roads = rng.sample(pairs, 250)
        answer = count_shop_paths(shops, roads)
        self.assertGreater(answer, 0)
        self.assertEqual(len(list_shop_paths(shops, roads)), answer)
        self.assertEqual(count_paths_for_types(shops, roads, 4), answer)


class BadInputTest(unittest.TestCase):
    def check_all(self, shops, roads):
        calls = (
            lambda: count_shop_paths(shops, roads),
            lambda: list_shop_paths(shops, roads),
            lambda: count_paths_for_types(shops, roads, 4),
            lambda: shortest_shop_path(shops, roads, [1] * len(roads)),
        )
        for call in calls:
            with self.assertRaises(ValueError):
                call()

    def test_bad_types(self):
        for kind in (-1, 4, "1", 1.0, True, None):
            with self.subTest(kind=kind):
                self.check_all([0, kind], [])

    def test_bad_road_ends(self):
        for road in ([0, -1], [-1, 0], [0, 4], [4, 0], [0, 1.0], [0], [0, 1, 2]):
            with self.subTest(road=road):
                self.check_all([0, 1, 2, 3], [road])

    def test_road_to_itself(self):
        self.check_all([0, 1, 2, 3], [[2, 2]])

    def test_repeated_road(self):
        self.check_all([0, 1, 2, 3], [[0, 1], [0, 1]])
        self.check_all([0, 1, 2, 3], [[0, 1], [1, 0]])


class ListShopPathsTest(unittest.TestCase):
    def test_source_example(self):
        expected = [
            [0, 1, 2, 3],
            [0, 1, 2, 4],
            [0, 1, 4, 2],
            [2, 4, 1, 0],
            [3, 2, 1, 0],
            [4, 2, 1, 0],
        ]
        self.assertEqual(list_shop_paths(SHOPS, ROADS), expected)

    def test_empty(self):
        self.assertEqual(list_shop_paths([], []), [])


class CountPathsForTypesTest(unittest.TestCase):
    def test_one_type(self):
        self.assertEqual(count_paths_for_types([0, 0, 0], [[0, 1]], 1), 3)
        self.assertEqual(count_paths_for_types([], [], 1), 0)

    def test_two_types(self):
        roads = [[0, 1], [1, 2], [0, 2]]
        self.assertEqual(count_paths_for_types([0, 1, 1], roads, 2), 4)

    def test_long_line(self):
        roads = [[i, i + 1] for i in range(39)]
        self.assertEqual(count_paths_for_types(list(range(40)), roads, 40), 2)

    def test_bad_type_count(self):
        for type_count in (0, -1, 2.0, True):
            with self.subTest(type_count=type_count):
                with self.assertRaises(ValueError):
                    count_paths_for_types([], [], type_count)

    def test_type_range_follows_type_count(self):
        with self.assertRaises(ValueError):
            count_paths_for_types([0, 1, 2], [], 2)

    def test_random_against_brute_force(self):
        rng = random.Random(5)
        for _ in range(200):
            type_count = rng.randint(1, 5)
            shops, roads = random_case(rng, 7, type_count)
            with self.subTest(shops=shops, roads=roads, type_count=type_count):
                self.assertEqual(
                    count_paths_for_types(shops, roads, type_count),
                    len(brute_paths(shops, roads, type_count)),
                )


class ShortestShopPathTest(unittest.TestCase):
    def test_source_graph_with_lengths(self):
        # [0,1,2,3] costs 13, [0,1,2,4] costs 11 and [0,1,4,2] costs 9.
        self.assertEqual(shortest_shop_path(SHOPS, ROADS, [1, 5, 3, 7, 5]), 9)

    def test_no_path(self):
        self.assertIsNone(shortest_shop_path([], [], []))
        self.assertIsNone(shortest_shop_path([0, 1, 2, 3], [[0, 1]], [1]))

    def test_zero_length_is_a_real_answer(self):
        roads = [[0, 1], [1, 2], [2, 3]]
        self.assertEqual(shortest_shop_path([0, 1, 2, 3], roads, [0, 0, 0]), 0)

    def test_huge_lengths_stay_exact(self):
        roads = [[0, 1], [1, 2], [2, 3]]
        for big in (2**53, 10**400):
            with self.subTest(digits=len(str(big))):
                self.assertEqual(
                    shortest_shop_path([0, 1, 2, 3], roads, [big, 1, 0]), big + 1
                )

    def test_one_end_missing_gives_none(self):
        # A type 1 shop exists, but no road reaches it.
        roads = [[0, 1], [1, 2]]
        self.assertIsNone(shortest_shop_path([0, 2, 3, 1], roads, [0, 0]))

    def test_bad_lengths(self):
        for lengths in ([], [1, 2], [-1], [1.5], [True]):
            with self.subTest(lengths=lengths):
                with self.assertRaises(ValueError):
                    shortest_shop_path([0, 1, 2, 3], [[0, 1]], lengths)

    def test_random_against_brute_force(self):
        rng = random.Random(9)
        for _ in range(300):
            shops, roads = random_case(rng, 8)
            lengths = [rng.randint(0, 20) for _ in roads]
            cost = {}
            for (a, b), length in zip(roads, lengths):
                cost[a, b] = cost[b, a] = length
            totals = [
                sum(cost[pair] for pair in zip(path, path[1:]))
                for path in brute_paths(shops, roads)
            ]
            with self.subTest(shops=shops, roads=roads, lengths=lengths):
                self.assertEqual(
                    shortest_shop_path(shops, roads, lengths), min(totals, default=None)
                )


if __name__ == "__main__":
    unittest.main()
