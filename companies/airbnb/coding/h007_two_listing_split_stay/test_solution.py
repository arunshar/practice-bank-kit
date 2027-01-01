import random
import time
import unittest
from itertools import combinations, permutations

from solution import (
    MOST_BIT_DAYS,
    count_split_stay_pairs,
    disjoint_split_pairs,
    fewest_stays,
    handover_days,
    most_distinct_listings,
    ordered_split_pairs,
    split_stay_pairs,
    split_stay_pairs_bits,
    split_stay_plans,
    split_stay_triples,
)

REPORTED = {
    "A": [1, 2, 3, 6, 7, 10, 11],
    "B": [3, 4, 5, 6, 8, 9, 10, 13],
    "C": [7, 8, 9, 10, 11],
}
RANGE_CALLS = (
    split_stay_pairs,
    split_stay_pairs_bits,
    split_stay_plans,
    ordered_split_pairs,
    count_split_stay_pairs,
    disjoint_split_pairs,
    split_stay_triples,
    most_distinct_listings,
    fewest_stays,
)


def brute_handovers(homes, first, second, start, end):
    """Try each last day of the first host and check every requested day directly."""
    return [
        last
        for last in range(start, end)
        if all(day in homes[first] for day in range(start, last + 1))
        and all(day in homes[second] for day in range(last + 1, end + 1))
    ]


def brute_ordered(homes, start, end):
    return [
        (a, b)
        for a in sorted(homes)
        for b in sorted(homes)
        if a != b and brute_handovers(homes, a, b, start, end)
    ]


def brute_pairs(homes, start, end, include_full=False):
    days = range(start, end + 1)
    return [
        (a, b)
        for a, b in combinations(sorted(homes), 2)
        if (include_full or not any(all(day in homes[x] for day in days) for x in (a, b)))
        and (brute_handovers(homes, a, b, start, end) or brute_handovers(homes, b, a, start, end))
    ]


def brute_disjoint(homes, start, end):
    days = range(start, end + 1)
    return [
        (a, b)
        for a, b in brute_pairs(homes, start, end)
        if not any(day in homes[a] and day in homes[b] for day in days)
    ]


def brute_plans(homes, start, end):
    plans = []
    for pair in brute_pairs(homes, start, end):
        for first, second in (pair, pair[::-1]):
            days = brute_handovers(homes, first, second, start, end)
            if days:
                plans.append((first, second, days[0]))
    return sorted(plans)


def brute_triples(homes, start, end):
    """Try every order of every three listings and every pair of moving days."""
    found = []
    for trio in combinations(sorted(homes), 3):
        works = any(
            all(day in homes[a] for day in range(start, j + 1))
            and all(day in homes[b] for day in range(j + 1, k + 1))
            and all(day in homes[c] for day in range(k + 1, end + 1))
            for a, b, c in permutations(trio)
            for j in range(start, end)
            for k in range(j + 1, end)
        )
        if works:
            found.append(trio)
    return found


def brute_most_distinct(homes, start, end):
    """Give each day to any free listing, and keep every set of listings that results."""
    sets = {frozenset()}
    for day in range(start, end + 1):
        sets = {s | {name} for s in sets for name, days in homes.items() if day in days}
    return max((len(s) for s in sets), default=None)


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
    return dict(sorted(homes.items(), key=lambda _: rng.random()))


class ExampleTests(unittest.TestCase):
    def test_example_1_from_the_source(self):
        self.assertEqual(split_stay_pairs(REPORTED, 3, 11), [("B", "C")])
        self.assertEqual(split_stay_pairs_bits(REPORTED, 3, 11), [("B", "C")])
        self.assertEqual(split_stay_plans(REPORTED, 3, 11), [("B", "C", 6)])
        self.assertEqual(handover_days(REPORTED, "B", "C", 3, 11), [6])

    def test_example_2_later_name_hosts_first(self):
        homes = {"P": [3, 4], "Q": [1, 2]}
        self.assertEqual(split_stay_pairs(homes, 1, 4), [("P", "Q")])
        self.assertEqual(ordered_split_pairs(homes, 1, 4), [("Q", "P")])
        self.assertEqual(split_stay_plans(homes, 1, 4), [("Q", "P", 2)])

    def test_example_3_several_split_days(self):
        homes = {"P": [1, 2, 3, 4], "Q": [2, 3, 4, 5]}
        self.assertEqual(split_stay_pairs(homes, 1, 5), [("P", "Q")])
        self.assertEqual(split_stay_plans(homes, 1, 5), [("P", "Q", 1)])
        self.assertEqual(handover_days(homes, "P", "Q", 1, 5), [1, 2, 3, 4])

    def test_example_4_one_listing_covers_everything(self):
        homes = {"P": [1, 2, 3, 4], "Q": [1, 2, 3, 4], "R": [4]}
        self.assertEqual(split_stay_pairs(homes, 1, 4), [])
        self.assertEqual(
            split_stay_pairs(homes, 1, 4, include_full=True), [("P", "Q"), ("P", "R"), ("Q", "R")]
        )
        self.assertEqual(
            ordered_split_pairs(homes, 1, 4), [("P", "Q"), ("P", "R"), ("Q", "P"), ("Q", "R")]
        )

    def test_example_5_no_pair(self):
        self.assertEqual(split_stay_pairs({"P": [1, 2], "Q": [4, 5]}, 1, 5), [])


class SplitStayTests(unittest.TestCase):
    def test_blocks_that_touch_exactly(self):
        self.assertEqual(split_stay_pairs({"P": [1, 2], "Q": [3, 4]}, 1, 4), [("P", "Q")])

    def test_gap_of_one_day(self):
        self.assertEqual(split_stay_pairs({"P": [1], "Q": [3, 4]}, 1, 4), [])

    def test_union_covers_but_needs_two_moves(self):
        homes = {"P": [1, 3], "Q": [2]}
        self.assertEqual(split_stay_pairs(homes, 1, 3), [])
        self.assertEqual(split_stay_pairs_bits(homes, 1, 3), [])

    def test_full_listing_needs_a_partner_with_an_end_day(self):
        homes = {"full": [1, 2, 3], "head": [1], "tail": [3], "middle": [2]}
        self.assertEqual(ordered_split_pairs(homes, 1, 3), [("full", "tail"), ("head", "full")])
        self.assertEqual(
            split_stay_pairs(homes, 1, 3, include_full=True), [("full", "head"), ("full", "tail")]
        )
        self.assertEqual(count_split_stay_pairs(homes, 1, 3, include_full=True), 2)

    def test_listing_never_pairs_with_itself(self):
        self.assertEqual(split_stay_pairs({"P": [1, 2, 3]}, 1, 3, include_full=True), [])
        self.assertEqual(ordered_split_pairs({"P": [1, 2, 3]}, 1, 3), [])

    def test_one_day_range_has_no_pair(self):
        homes = {"P": [5], "Q": [5], "R": [5]}
        for call in (split_stay_pairs, split_stay_pairs_bits, split_stay_plans, ordered_split_pairs,
                     disjoint_split_pairs, split_stay_triples):
            self.assertEqual(call(homes, 5, 5), [], call.__name__)
        self.assertEqual(split_stay_pairs(homes, 5, 5, include_full=True), [])
        self.assertEqual(count_split_stay_pairs(homes, 5, 5, include_full=True), 0)
        self.assertEqual(handover_days(homes, "P", "Q", 5, 5), [])

    def test_two_day_range(self):
        self.assertEqual(split_stay_pairs({"P": [1], "Q": [2]}, 1, 2), [("P", "Q")])

    def test_empty_inputs(self):
        self.assertEqual(split_stay_pairs({}, 1, 3), [])
        self.assertEqual(ordered_split_pairs({"P": [], "Q": [1, 2, 3]}, 1, 3), [])
        self.assertEqual(count_split_stay_pairs({}, 1, 3), 0)
        self.assertEqual(split_stay_triples({}, 1, 3), [])

    def test_unsorted_and_repeated_days(self):
        homes = {"P": [2, 1, 2, 99], "Q": [4, 3, 4]}
        self.assertEqual(split_stay_pairs(homes, 1, 4), [("P", "Q")])
        self.assertEqual(disjoint_split_pairs(homes, 1, 4), [("P", "Q")])

    def test_result_is_ascending_for_any_insertion_order(self):
        homes = {"d": [3], "b": [2, 3], "c": [1], "a": [1, 2]}
        self.assertEqual(split_stay_pairs(homes, 1, 3), [("a", "b"), ("a", "d"), ("b", "c")])

    def test_input_is_not_changed(self):
        homes = {"P": [2, 1], "Q": [3]}
        for call in RANGE_CALLS:
            call(homes, 1, 3)
        self.assertEqual(homes, {"P": [2, 1], "Q": [3]})

    def test_ids_sort_as_strings_and_generators_are_accepted(self):
        homes = {"9": iter([1, 2]), "10": (day for day in (2, 1)), "é": {1}}
        self.assertEqual(
            ordered_split_pairs(homes, 1, 2),
            [("10", "9"), ("9", "10"), ("é", "10"), ("é", "9")],
        )


class VariantTests(unittest.TestCase):
    def test_count_matches_the_examples(self):
        self.assertEqual(count_split_stay_pairs(REPORTED, 3, 11), 1)
        homes = {"P": [1, 2], "Q": [1, 2], "R": [1]}
        self.assertEqual(count_split_stay_pairs(homes, 1, 2), 0)
        self.assertEqual(count_split_stay_pairs(homes, 1, 2, include_full=True), 3)

    def test_disjoint_refuses_a_shared_day(self):
        homes = {"P": [1, 2], "Q": [2, 3], "R": [3]}
        self.assertEqual(split_stay_pairs(homes, 1, 3), [("P", "Q"), ("P", "R")])
        self.assertEqual(disjoint_split_pairs(homes, 1, 3), [("P", "R")])

    def test_disjoint_ignores_days_outside_the_range(self):
        homes = {"P": [3, 4, 9], "Q": [1, 2, 9]}
        self.assertEqual(disjoint_split_pairs(homes, 1, 4), [("P", "Q")])

    def test_handover_days(self):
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


class BitsTests(unittest.TestCase):
    def test_limit(self):
        homes = {"P": [1], "Q": range(2, MOST_BIT_DAYS + 1)}
        self.assertEqual(split_stay_pairs_bits(homes, 1, MOST_BIT_DAYS), [("P", "Q")])
        with self.assertRaises(ValueError):
            split_stay_pairs_bits(homes, 1, MOST_BIT_DAYS + 1)


class MoreListingsTests(unittest.TestCase):
    def test_triples(self):
        self.assertEqual(split_stay_triples(REPORTED, 3, 11), [("A", "B", "C")])
        homes = {"P": [3], "Q": [1], "R": [2], "S": [2, 3]}
        self.assertEqual(
            split_stay_triples(homes, 1, 3), [("P", "Q", "R"), ("P", "Q", "S"), ("Q", "R", "S")]
        )
        self.assertEqual(split_stay_triples(homes, 1, 2), [])

    def test_triple_may_hold_a_full_listing(self):
        homes = {"P": [1, 2, 3], "Q": [1, 2, 3], "R": [2]}
        self.assertEqual(split_stay_triples(homes, 1, 3), [("P", "Q", "R")])

    def test_two_free_runs_of_the_middle_host_give_one_triple(self):
        homes = {"first": [1, 2, 3, 4, 5], "middle": [2, 3, 6, 7], "last": [4, 5, 6, 7, 8]}
        self.assertEqual(split_stay_triples(homes, 1, 8), [("first", "last", "middle")])

    def test_triples_are_fast_when_nobody_can_finish(self):
        # Every listing can host first or in the middle, and nobody is free on the last day.
        homes = {f"S{index:05d}": [1, 2, 3] for index in range(20_000)}
        began = time.perf_counter()
        self.assertEqual(split_stay_triples(homes, 1, 4), [])
        self.assertLess(time.perf_counter() - began, 3)

    def test_most_distinct(self):
        self.assertEqual(most_distinct_listings(REPORTED, 3, 11), 3)
        self.assertEqual(most_distinct_listings({"P": [1, 2, 3], "Q": [2]}, 1, 3), 2)
        self.assertEqual(most_distinct_listings({"P": [1], "Q": [1], "R": [1]}, 1, 1), 1)
        self.assertIsNone(most_distinct_listings({"P": [1, 3]}, 1, 3))
        self.assertIsNone(most_distinct_listings({}, 1, 1))

    def test_most_distinct_on_a_long_chain(self):
        # Each listing must give way to the next one before the last listing gets a day.
        size = 3000
        homes = {f"S{i:05d}": [i, i + 1] for i in range(1, size)}
        homes["last"] = [1]
        self.assertEqual(most_distinct_listings(homes, 1, size), size)


class ValidationTests(unittest.TestCase):
    def test_bad_range(self):
        for start, end in ((4, 3), (0, 3), (-2, 3), (1.0, 3), (True, 3), (1, "3")):
            for call in RANGE_CALLS:
                with self.subTest(call=call.__name__, start=start, end=end):
                    with self.assertRaises(ValueError):
                        call({"P": [1]}, start, end)

    def test_bad_day(self):
        for day in (0, -1, 2.0, "2", None, True):
            for call in RANGE_CALLS:
                with self.subTest(call=call.__name__, day=day):
                    with self.assertRaises(ValueError):
                        call({"P": [1, day]}, 1, 3)

    def test_handover_checks_its_listings(self):
        homes = {"P": [1], "Q": [2]}
        for first, second, start, end in (("P", "P", 1, 2), ("P", "Z", 1, 2), ("Z", "Q", 1, 2), ("P", "Q", 2, 1)):
            with self.assertRaises(ValueError):
                handover_days(homes, first, second, start, end)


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
                self.assertEqual(split_stay_pairs_bits(homes, start, end), expected)
                self.assertEqual(count_split_stay_pairs(homes, start, end), len(expected))
                with_full = brute_pairs(homes, start, end, include_full=True)
                self.assertEqual(split_stay_pairs(homes, start, end, include_full=True), with_full)
                self.assertEqual(
                    count_split_stay_pairs(homes, start, end, include_full=True), len(with_full)
                )
                self.assertEqual(
                    ordered_split_pairs(homes, start, end), brute_ordered(homes, start, end)
                )
                self.assertEqual(split_stay_plans(homes, start, end), brute_plans(homes, start, end))
                self.assertEqual(
                    disjoint_split_pairs(homes, start, end), brute_disjoint(homes, start, end)
                )
                self.assertEqual(fewest_stays(homes, start, end), brute_fewest(homes, start, end))
                for a, b in permutations(homes, 2):
                    self.assertEqual(
                        handover_days(homes, a, b, start, end),
                        brute_handovers(homes, a, b, start, end),
                    )
        self.assertGreater(seen_pairs, 200)

    def test_more_listings_against_brute_force(self):
        rng = random.Random(7008)
        for _ in range(500):
            homes = random_homes(rng)
            start = rng.randint(1, 8)
            end = rng.randint(start, min(12, start + 7))
            with self.subTest(homes=homes, start=start, end=end):
                self.assertEqual(
                    split_stay_triples(homes, start, end), brute_triples(homes, start, end)
                )
                self.assertEqual(
                    most_distinct_listings(homes, start, end), brute_most_distinct(homes, start, end)
                )

    def test_count_when_the_answer_is_very_large(self):
        # Listing these pairs would build about 100 million and 200 million tuples.
        homes = {f"S{index:05d}": [1 + index % 2] for index in range(20_000)}
        self.assertEqual(count_split_stay_pairs(homes, 1, 2), 10_000 * 10_000)
        homes = {f"S{index:05d}": [1, 2] for index in range(20_000)}
        self.assertEqual(count_split_stay_pairs(homes, 1, 2), 0)
        self.assertEqual(
            count_split_stay_pairs(homes, 1, 2, include_full=True), 20_000 * 19_999 // 2
        )

    def test_many_listings_with_few_pairs(self):
        # 20,000 listings start the stay, one finishes it, and the range is very long.
        homes = {f"S{index:05d}": [1, 2, 3] for index in range(20_000)}
        homes["finish"] = [999_999_999, 1_000_000_000]
        began = time.perf_counter()
        self.assertEqual(split_stay_pairs(homes, 1, 1_000_000_000), [])
        self.assertEqual(count_split_stay_pairs(homes, 999_999_998, 1_000_000_000), 0)
        self.assertIsNone(fewest_stays(homes, 1, 1_000_000_000))
        self.assertIsNone(most_distinct_listings(homes, 1, 1_000_000_000))
        self.assertLess(time.perf_counter() - began, 5)


if __name__ == "__main__":
    unittest.main()
