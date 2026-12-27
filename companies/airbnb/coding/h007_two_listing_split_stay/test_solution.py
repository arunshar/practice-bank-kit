import random
import time
import unittest

from solution import (
    count_split_stay_pairs,
    disjoint_split_pairs,
    fewest_stays,
    handover_days,
    split_stay_pairs,
)

HOMES = {
    "A": [2, 3, 5, 8],
    "B": [4, 5, 6, 7, 9],
    "C": [8, 9, 10],
}


def brute_handovers(homes, first, second, start, end):
    """Try each last day of the first host and check every requested day directly."""
    return [
        last
        for last in range(start, end)
        if all(day in homes[first] for day in range(start, last + 1))
        and all(day in homes[second] for day in range(last + 1, end + 1))
    ]


def brute_pairs(homes, start, end):
    return [
        (a, b)
        for a in sorted(homes)
        for b in sorted(homes)
        if a != b and brute_handovers(homes, a, b, start, end)
    ]


def brute_disjoint(homes, start, end):
    days = range(start, end + 1)
    return [
        (a, b)
        for a, b in brute_pairs(homes, start, end)
        if not any(day in homes[a] and day in homes[b] for day in days)
    ]


def brute_fewest(homes, start, end):
    """Fill a table from the last day back: stays needed for the rest of the range."""
    best = {end + 1: 0}
    for day in range(end, start - 1, -1):
        options = []
        for days in homes.values():
            last = day
            while last <= end and last in days:
                if best[last + 1] is not None:
                    options.append(best[last + 1] + 1)
                last += 1
        best[day] = min(options) if options else None
    return best[start]


def random_homes(rng):
    homes = {}
    for index in range(rng.randint(0, 6)):
        density = rng.choice([0.3, 0.6, 0.85, 1.0])
        days = [day for day in range(1, 13) if rng.random() < density]
        rng.shuffle(days)
        homes[f"L{index}"] = days
    return homes


class ExampleTests(unittest.TestCase):
    def test_example_1_one_pair(self):
        self.assertEqual(split_stay_pairs(HOMES, 4, 10), [("B", "C")])

    def test_example_2_both_directions(self):
        homes = {"P": [1, 2, 3, 4], "Q": [1, 2, 3, 4]}
        self.assertEqual(split_stay_pairs(homes, 1, 4), [("P", "Q"), ("Q", "P")])

    def test_example_3_no_pair(self):
        self.assertEqual(split_stay_pairs({"P": [1, 2], "Q": [4, 5]}, 1, 5), [])


class SplitStayTests(unittest.TestCase):
    def test_blocks_that_touch_exactly(self):
        self.assertEqual(split_stay_pairs({"P": [1, 2], "Q": [3, 4]}, 1, 4), [("P", "Q")])

    def test_gap_of_one_day(self):
        self.assertEqual(split_stay_pairs({"P": [1], "Q": [3, 4]}, 1, 4), [])

    def test_union_covers_but_needs_two_moves(self):
        self.assertEqual(split_stay_pairs({"P": [1, 3], "Q": [2]}, 1, 3), [])

    def test_whole_range_listing_needs_a_partner_with_an_end_day(self):
        homes = {"full": [1, 2, 3], "head": [1], "tail": [3], "middle": [2]}
        self.assertEqual(
            split_stay_pairs(homes, 1, 3), [("full", "tail"), ("head", "full")]
        )

    def test_listing_never_pairs_with_itself(self):
        self.assertEqual(split_stay_pairs({"P": [1, 2, 3]}, 1, 3), [])

    def test_one_day_range_has_no_pair(self):
        homes = {"P": [5], "Q": [5]}
        self.assertEqual(split_stay_pairs(homes, 5, 5), [])
        self.assertEqual(count_split_stay_pairs(homes, 5, 5), 0)
        self.assertEqual(disjoint_split_pairs(homes, 5, 5), [])
        self.assertEqual(handover_days(homes, "P", "Q", 5, 5), [])

    def test_two_day_range(self):
        self.assertEqual(split_stay_pairs({"P": [1], "Q": [2]}, 1, 2), [("P", "Q")])

    def test_empty_inputs(self):
        self.assertEqual(split_stay_pairs({}, 1, 3), [])
        self.assertEqual(split_stay_pairs({"P": [], "Q": [1, 2, 3]}, 1, 3), [])
        self.assertEqual(count_split_stay_pairs({}, 1, 3), 0)

    def test_unsorted_and_repeated_days(self):
        homes = {"P": [2, 1, 2, 99], "Q": [4, 3, 4]}
        self.assertEqual(split_stay_pairs(homes, 1, 4), [("P", "Q")])
        self.assertEqual(disjoint_split_pairs(homes, 1, 4), [("P", "Q")])

    def test_result_is_ascending_for_any_insertion_order(self):
        homes = {"d": [3], "b": [2, 3], "c": [1], "a": [1, 2]}
        self.assertEqual(
            split_stay_pairs(homes, 1, 3), [("a", "b"), ("a", "d"), ("c", "b")]
        )

    def test_input_is_not_changed(self):
        homes = {"P": [2, 1], "Q": [3]}
        split_stay_pairs(homes, 1, 3)
        self.assertEqual(homes, {"P": [2, 1], "Q": [3]})


    def test_ids_sort_as_strings_and_generators_are_accepted(self):
        homes = {"9": iter([1, 2]), "10": (day for day in (2, 1)), "é": {1}}
        self.assertEqual(
            split_stay_pairs(homes, 1, 2),
            [("10", "9"), ("9", "10"), ("é", "10"), ("é", "9")],
        )


class VariantTests(unittest.TestCase):
    def test_count_matches_the_examples(self):
        self.assertEqual(count_split_stay_pairs(HOMES, 4, 10), 1)
        self.assertEqual(count_split_stay_pairs({"P": [1, 2], "Q": [1, 2]}, 1, 2), 2)

    def test_disjoint_refuses_a_shared_day(self):
        homes = {"P": [1, 2], "Q": [2, 3], "R": [3]}
        self.assertEqual(split_stay_pairs(homes, 1, 3), [("P", "Q"), ("P", "R")])
        self.assertEqual(disjoint_split_pairs(homes, 1, 3), [("P", "R")])

    def test_disjoint_ignores_days_outside_the_range(self):
        homes = {"P": [1, 2, 9], "Q": [3, 4, 9]}
        self.assertEqual(disjoint_split_pairs(homes, 1, 4), [("P", "Q")])

    def test_handover_days(self):
        self.assertEqual(handover_days(HOMES, "B", "C", 4, 10), [7])
        homes = {"P": [1, 2, 3, 4], "Q": [3, 4, 5]}
        self.assertEqual(handover_days(homes, "P", "Q", 1, 5), [2, 3, 4])
        self.assertEqual(handover_days(homes, "Q", "P", 1, 5), [])

    def test_handover_leaves_each_host_a_day(self):
        homes = {"P": [1, 2, 3], "Q": [1, 2, 3]}
        self.assertEqual(handover_days(homes, "P", "Q", 1, 3), [1, 2])

    def test_fewest_stays(self):
        self.assertEqual(fewest_stays({"P": [1, 2, 3]}, 1, 3), 1)
        self.assertEqual(fewest_stays({"P": [1, 3], "Q": [2]}, 1, 3), 3)
        self.assertEqual(fewest_stays({"P": [1, 2], "Q": [2, 3, 4], "R": [4, 5]}, 1, 5), 3)
        self.assertEqual(fewest_stays({"P": [5]}, 5, 5), 1)
        self.assertIsNone(fewest_stays({"P": [1], "Q": [3]}, 1, 3))
        self.assertIsNone(fewest_stays({}, 1, 1))


class ValidationTests(unittest.TestCase):
    def test_bad_range(self):
        for start, end in ((4, 3), (0, 3), (-2, 3), (1.0, 3), (True, 3), (1, "3")):
            for call in (split_stay_pairs, count_split_stay_pairs, disjoint_split_pairs, fewest_stays):
                with self.subTest(call=call.__name__, start=start, end=end):
                    with self.assertRaises(ValueError):
                        call({"P": [1]}, start, end)

    def test_bad_day(self):
        for day in (0, -1, 2.0, "2", None, True):
            for call in (split_stay_pairs, count_split_stay_pairs, disjoint_split_pairs, fewest_stays):
                with self.subTest(call=call.__name__, day=day):
                    with self.assertRaises(ValueError):
                        call({"P": [1, day]}, 1, 3)

    def test_handover_checks_its_listings(self):
        homes = {"P": [1], "Q": [2]}
        with self.assertRaises(ValueError):
            handover_days(homes, "P", "P", 1, 2)
        with self.assertRaises(ValueError):
            handover_days(homes, "P", "Z", 1, 2)
        with self.assertRaises(ValueError):
            handover_days(homes, "Z", "Q", 1, 2)
        with self.assertRaises(ValueError):
            handover_days(homes, "P", "Q", 2, 1)


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(7007)
        seen_pairs = 0
        for _ in range(1500):
            homes = random_homes(rng)
            start = rng.randint(1, 12)
            end = rng.randint(start, 12)
            with self.subTest(homes=homes, start=start, end=end):
                expected = brute_pairs(homes, start, end)
                seen_pairs += len(expected)
                self.assertEqual(split_stay_pairs(homes, start, end), expected)
                self.assertEqual(count_split_stay_pairs(homes, start, end), len(expected))
                self.assertEqual(
                    disjoint_split_pairs(homes, start, end), brute_disjoint(homes, start, end)
                )
                self.assertEqual(fewest_stays(homes, start, end), brute_fewest(homes, start, end))
                for a in homes:
                    for b in homes:
                        if a != b:
                            self.assertEqual(
                                handover_days(homes, a, b, start, end),
                                brute_handovers(homes, a, b, start, end),
                            )
        self.assertGreater(seen_pairs, 500)

    def test_count_when_every_listing_covers_the_range(self):
        # Listing these pairs would build about 400 million tuples.
        homes = {f"S{index:05d}": [1, 2] for index in range(20_000)}
        self.assertEqual(count_split_stay_pairs(homes, 1, 2), 20_000 * 19_999)

    def test_many_listings_with_few_pairs(self):
        # 20,000 listings start the stay, one finishes it, and the range is very long.
        homes = {f"S{index:05d}": [1, 2, 3] for index in range(20_000)}
        homes["finish"] = [999_999_999, 1_000_000_000]
        began = time.perf_counter()
        self.assertEqual(split_stay_pairs(homes, 1, 1_000_000_000), [])
        self.assertEqual(count_split_stay_pairs(homes, 999_999_998, 1_000_000_000), 0)
        self.assertIsNone(fewest_stays(homes, 1, 1_000_000_000))
        self.assertLess(time.perf_counter() - began, 5)


if __name__ == "__main__":
    unittest.main()
