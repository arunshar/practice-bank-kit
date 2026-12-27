"""Tests for m011. They import only from the module `solution`."""

import random
import unittest

from solution import CityPicker, FastWeightedPicker, WeightedPicker, run_city_draws

BAD_WEIGHTS = ([], [0], [1, 0, 2], [3, -1], [1.5], [True], ["2"], [None])
BAD_TICKET_TYPES = (0.0, "0", None, True)


def owners_by_expansion(weights):
    """Brute force: write index i down weights[i] times."""
    return [i for i, weight in enumerate(weights) for _ in range(weight)]


def owned_tickets(picker, n):
    """Count how many tickets each index owns."""
    counts = [0] * n
    for ticket in range(picker.ticket_count):
        counts[picker.index_for_ticket(ticket)] += 1
    return counts


class DrawChecks:
    """Checks that both pickers share. Subclasses set picker_class."""

    picker_class = None

    def assert_frequencies(self, weights, draws=15000):
        picker = self.picker_class(weights, random.Random(11))
        counts = [0] * len(weights)
        for _ in range(draws):
            index = picker.pick_index()
            self.assertTrue(0 <= index < len(weights))
            counts[index] += 1
        total = sum(weights)
        for count, weight in zip(counts, weights):
            p = weight / total
            # Five standard deviations. The seed makes the result repeatable.
            slack = 5 * (draws * p * (1 - p)) ** 0.5
            self.assertLessEqual(abs(count - draws * p), slack)

    def test_draw_frequencies(self):
        for weights in ([1, 3], [1, 1, 1, 1], [1, 3, 4, 2], [1, 1], [50, 1, 7]):
            with self.subTest(weights=weights):
                self.assert_frequencies(weights)

    def test_single_weight(self):
        for weight in (1, 7, 10**9):
            picker = self.picker_class([weight], random.Random(1))
            self.assertEqual({picker.pick_index() for _ in range(200)}, {0})

    def test_works_without_a_generator(self):
        picker = self.picker_class([2, 5])
        self.assertLessEqual({picker.pick_index() for _ in range(50)}, {0, 1})

    def test_same_seed_gives_same_draws(self):
        first = self.picker_class([4, 1, 9], random.Random(3))
        second = self.picker_class([4, 1, 9], random.Random(3))
        self.assertEqual(
            [first.pick_index() for _ in range(100)],
            [second.pick_index() for _ in range(100)],
        )

    def test_bad_weights(self):
        for weights in BAD_WEIGHTS:
            with self.subTest(weights=weights), self.assertRaises(ValueError):
                self.picker_class(weights)

    def test_bad_ticket_types(self):
        picker = self.picker_class([2, 3])
        for ticket in BAD_TICKET_TYPES:
            with self.subTest(ticket=ticket), self.assertRaises(ValueError):
                picker.index_for_ticket(ticket)


class WeightedPickerTest(DrawChecks, unittest.TestCase):
    picker_class = WeightedPicker

    def test_source_example_one_three(self):
        picker = WeightedPicker([1, 3])
        self.assertEqual(picker.total, 4)
        self.assertEqual([picker.index_for_ticket(t) for t in range(4)], [0, 1, 1, 1])

    def test_source_example_uniform(self):
        picker = WeightedPicker([1, 1, 1, 1])
        self.assertEqual([picker.index_for_ticket(t) for t in range(4)], [0, 1, 2, 3])

    def test_ticket_on_a_boundary_goes_right(self):
        picker = WeightedPicker([2, 3, 5])
        found = [picker.index_for_ticket(t) for t in (0, 1, 2, 4, 5, 9)]
        self.assertEqual(found, [0, 0, 1, 1, 2, 2])

    def test_ticket_out_of_range(self):
        picker = WeightedPicker([2, 3])
        for ticket in (-1, -5, 5, 6):
            with self.subTest(ticket=ticket), self.assertRaises(ValueError):
                picker.index_for_ticket(ticket)

    def test_caller_list_is_not_shared(self):
        weights = [1, 3]
        picker = WeightedPicker(weights)
        weights[0] = 100
        weights.append(5)
        self.assertEqual(picker.total, 4)
        self.assertEqual(picker.index_for_ticket(1), 1)
        self.assertEqual(weights, [100, 3, 5])

    def test_random_against_expansion(self):
        rng = random.Random(528)
        for _ in range(300):
            weights = [rng.randint(1, 9) for _ in range(rng.randint(1, 12))]
            expected = owners_by_expansion(weights)
            picker = WeightedPicker(weights)
            self.assertEqual(picker.total, len(expected))
            found = [picker.index_for_ticket(t) for t in range(len(expected))]
            self.assertEqual(found, expected)

    def test_largest_reported_size(self):
        n, weight = 200000, 10**9
        picker = WeightedPicker([weight] * n)
        self.assertEqual(picker.total, n * weight)
        for index in range(0, n, 97):
            self.assertEqual(picker.index_for_ticket(index * weight), index)
            self.assertEqual(
                picker.index_for_ticket((index + 1) * weight - 1), index
            )


class FastWeightedPickerTest(DrawChecks, unittest.TestCase):
    picker_class = FastWeightedPicker

    def assert_exact_shares(self, weights):
        picker = FastWeightedPicker(weights)
        size = picker.ticket_count
        self.assertGreater(size, 0)
        counts = owned_tickets(picker, len(weights))
        total = sum(weights)
        # Cross-multiplied, so the comparison stays in integers.
        self.assertEqual([c * total for c in counts], [w * size for w in weights])

    def test_exact_shares_on_examples(self):
        for weights in ([1, 3], [1, 1, 1, 1], [1, 3, 4, 2], [9], [1, 100], [100, 1]):
            with self.subTest(weights=weights):
                self.assert_exact_shares(weights)

    def test_exact_shares_random(self):
        rng = random.Random(2026)
        for _ in range(120):
            top = rng.choice([1, 2, 9, 40])
            weights = [rng.randint(1, top) for _ in range(rng.randint(1, 12))]
            with self.subTest(weights=weights):
                self.assert_exact_shares(weights)

    def test_ticket_out_of_range(self):
        picker = FastWeightedPicker([2, 3])
        size = picker.ticket_count
        for ticket in (-1, -size, size, size + 1):
            with self.subTest(ticket=ticket), self.assertRaises(ValueError):
                picker.index_for_ticket(ticket)

    def test_caller_list_is_not_shared(self):
        weights = [1, 3]
        picker = FastWeightedPicker(weights)
        before = owned_tickets(picker, 2)
        weights[0] = 100
        self.assertEqual(owned_tickets(picker, 2), before)
        self.assertEqual(weights, [100, 3])

    def test_large_input(self):
        rng = random.Random(5)
        weights = [rng.randint(1, 10**9) for _ in range(50000)]
        picker = FastWeightedPicker(weights, random.Random(6))
        for _ in range(20000):
            self.assertTrue(0 <= picker.pick_index() < len(weights))

    def test_huge_total_keeps_the_smallest_share(self):
        # A float build would lose the weight of 1 next to 10**30.
        picker = FastWeightedPicker([10**30, 1])
        capacity = picker.ticket_count // 2
        # Index 1 owns 2 tickets of 2 * (10**30 + 1), inside one bucket.
        owners = [
            picker.index_for_ticket(start + offset)
            for start in (0, capacity)
            for offset in (0, 1, 2, 3, capacity - 2, capacity - 1)
        ]
        self.assertEqual(owners.count(1), 2)

    def test_one_dominant_weight(self):
        picker = FastWeightedPicker([1] * 999 + [10**9], random.Random(8))
        hits = sum(picker.pick_index() == 999 for _ in range(5000))
        # The expected number of misses is about 0.005.
        self.assertGreaterEqual(hits, 4999)


class CityPickerTest(unittest.TestCase):
    def test_source_example(self):
        picker = CityPicker(["A", "B", "C"], [1, 3, 6])
        self.assertEqual(picker.total, 10)
        found = [picker.city_for_ticket(t) for t in (0, 1, 3, 9)]
        self.assertEqual(found, ["A", "B", "B", "C"])

    def test_every_ticket_of_the_example(self):
        picker = CityPicker(["A", "B", "C"], [1, 3, 6])
        found = "".join(picker.city_for_ticket(t) for t in range(10))
        self.assertEqual(found, "ABBBCCCCCC")

    def test_draws(self):
        picker = CityPicker(["A", "B", "C"], [1, 3, 6], random.Random(4))
        draws = [picker.pick_city() for _ in range(20000)]
        for city, share in (("A", 0.1), ("B", 0.3), ("C", 0.6)):
            self.assertAlmostEqual(draws.count(city) / 20000, share, delta=0.02)

    def test_repeated_name_is_a_separate_entry(self):
        picker = CityPicker(["X", "Y", "X"], [1, 1, 1])
        found = [picker.city_for_ticket(t) for t in range(3)]
        self.assertEqual(found, ["X", "Y", "X"])

    def test_bad_input(self):
        for cities, populations in (
            ([], []),
            (["A"], [1, 2]),
            (["A", "B"], [1]),
            (["A"], [0]),
            (["A"], [-4]),
        ):
            with self.subTest(cities=cities), self.assertRaises(ValueError):
                CityPicker(cities, populations)

    def test_bad_ticket(self):
        picker = CityPicker(["A", "B"], [1, 2])
        for ticket in (-1, 3, 1.0):
            with self.subTest(ticket=ticket), self.assertRaises(ValueError):
                picker.city_for_ticket(ticket)


class RunCityDrawsTest(unittest.TestCase):
    def test_source_example(self):
        text = "3\nA 1\nB 3\nC 6\n4\n0 1 3 9\n"
        self.assertEqual(run_city_draws(text), "A\nB\nB\nC\n")

    def test_no_final_newline_and_windows_line_ends(self):
        self.assertEqual(run_city_draws("1\nA 2\n2\n1 0"), "A\nA\n")
        self.assertEqual(run_city_draws("1\r\nA 2\r\n1\r\n1\r\n"), "A\n")

    def test_non_ascii_city_name(self):
        self.assertEqual(run_city_draws("1\nZürich 5\n1\n4\n"), "Zürich\n")

    def test_unicode_spaces_belong_to_the_name(self):
        for name in ("New\u00a0York", "\u6771\u4eac\u3000", "A\u2028B", "\u0085"):
            with self.subTest(name=ascii(name)):
                self.assertEqual(run_city_draws(f"1\n{name} 5\n1\n4\n"), name + "\n")

    def test_tabs_and_repeated_blanks(self):
        self.assertEqual(run_city_draws("2\nA\t1\n B  3 \n3\n0\t1  3\n"), "A\nB\nB\n")

    def test_zero_draws(self):
        self.assertEqual(run_city_draws("1\nA 2\n0\n"), "")
        self.assertEqual(run_city_draws("1\nA 2\n0\n\n"), "")

    def test_malformed_input(self):
        for text in (
            "",
            "x\n",
            "0\n1\n0\n",
            "2\nA 1\n1\n0\n",
            "1\nA\n1\n0\n",
            "1\nNew York 5\n1\n0\n",
            "1\nA 0\n1\n0\n",
            "1\nA -2\n1\n0\n",
            "1\nA \u0665\n1\n0\n",
            "1\nA 5\n1\n5\n",
            "1\nA 5\n1\n-1\n",
            "1\nA 5\n1\n\u0661\n",
            "1\nA 5\n2\n0\n",
            "1\nA 5\n1\n0 1\n",
            "1\nA 5\n1\n0\n7\n",
            "1\nA 5\n",
        ):
            with self.subTest(text=text), self.assertRaises(ValueError):
                run_city_draws(text)

    def test_large_input(self):
        n = 200000
        lines = [str(n)] + [f"c{i} 1000000000" for i in range(n)]
        lines += [str(n), " ".join(str(i * 10**9) for i in range(n))]
        output = run_city_draws("\n".join(lines) + "\n")
        self.assertEqual(output.split("\n")[:-1], [f"c{i}" for i in range(n)])


if __name__ == "__main__":
    unittest.main()
