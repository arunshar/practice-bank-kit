import random
import unittest

from solution import count_city_triplets, count_city_triplets_large, solve


def brute_force(trips):
    """For every triplet, ask each traveler whether they ever made it."""
    routes = []
    for name in {t[0] for t in trips}:
        mine = sorted((t[1], t[2]) for t in trips if t[0] == name)
        routes.append([c for _, c in mine])
    seen = []
    for route in routes:
        for i in range(len(route) - 2):
            triplet = tuple(route[i : i + 3])
            if triplet not in seen:
                seen.append(triplet)
    rows = []
    for triplet in sorted(seen):
        count = sum(
            any(tuple(r[i : i + 3]) == triplet for i in range(len(r) - 2))
            for r in routes
        )
        rows.append(triplet + (count,))
    return rows


def as_lines(trips):
    return [f"{n} {t} {c}" for n, t, c in trips]


class SourceExamples(unittest.TestCase):
    def test_example_one(self):
        text = "6\nalice 3 C\nalice 1 A\nalice 2 B\nbob 12 C\nbob 10 A\nbob 11 B\n"
        self.assertEqual(solve(text), "A B C 2")

    def test_example_two(self):
        text = "5\nalice 1 A\nalice 2 B\nalice 3 C\nbob 1 A\nbob 2 B\n"
        self.assertEqual(solve(text), "A B C 1")

    def test_own_example_with_repeats(self):
        text = "6\ncara 1 A\ncara 2 B\ncara 3 A\ncara 4 B\ncara 5 A\ndev 9 A"
        self.assertEqual(solve(text), "A B A 1\nB A B 1")


class Rules(unittest.TestCase):
    def test_no_triplet(self):
        self.assertEqual(solve("0"), "")
        self.assertEqual(solve("2\na 1 X\na 2 Y"), "")
        self.assertEqual(count_city_triplets([]), [])
        self.assertEqual(count_city_triplets_large([], 3), [])

    def test_exactly_three_and_four_trips(self):
        trips = [("a", 1, "P"), ("a", 2, "Q"), ("a", 3, "R")]
        self.assertEqual(count_city_triplets(trips), [("P", "Q", "R", 1)])
        trips.append(("a", 4, "S"))
        self.assertEqual(
            count_city_triplets(trips), [("P", "Q", "R", 1), ("Q", "R", "S", 1)]
        )

    def test_windows_do_not_cross_travelers(self):
        trips = [("a", 1, "P"), ("a", 2, "Q"), ("b", 3, "R")]
        self.assertEqual(count_city_triplets(trips), [])

    def test_timestamps_compare_as_numbers(self):
        self.assertEqual(solve("3\na 10 C\na 9 B\na 2 A"), "A B C 1")

    def test_equal_timestamps_use_city_order(self):
        for text in ("3\na 1 B\na 1 A\na 2 C", "3\na 1 A\na 1 B\na 2 C"):
            self.assertEqual(solve(text), "A B C 1")

    def test_same_city_and_duplicate_lines_stay_separate(self):
        self.assertEqual(solve("3\na 1 A\na 1 A\na 2 B"), "A A B 1")

    def test_rows_sort_by_city_not_by_count(self):
        trips = [
            ("a", 1, "b"), ("a", 2, "b"), ("a", 3, "b"),
            ("c", 1, "b"), ("c", 2, "b"), ("c", 3, "b"),
            ("d", 1, "AB"), ("d", 2, "A"), ("d", 3, "A"),
            ("e", 1, "A"), ("e", 2, "Z"), ("e", 3, "Z"),
            ("f", 1, "B"), ("f", 2, "B"), ("f", 3, "B"),
        ]
        self.assertEqual(
            count_city_triplets(trips),
            [("A", "Z", "Z", 1), ("AB", "A", "A", 1), ("B", "B", "B", 1),
             ("b", "b", "b", 2)],
        )

    def test_names_are_case_sensitive(self):
        trips = [(n, t, "A") for n in ("Al", "al") for t in (1, 2, 3)]
        self.assertEqual(count_city_triplets(trips), [("A", "A", "A", 2)])

    def test_blank_lines_are_ignored(self):
        self.assertEqual(solve("\n3\n\na 1 A\na 2 B\n\na 3 C\n\n"), "A B C 1")
        lines = ["a 1 A\n", "\n", "a 2 B\n", "a 3 C\n"]
        self.assertEqual(count_city_triplets_large(lines), [("A", "B", "C", 1)])


class BadInput(unittest.TestCase):
    def test_bad_text(self):
        bad = [
            "", "x", "-1", "2\na 1 A", "0\na 1 A", "1\na 1", "1\na 1 A B",
            "1\na -1 A", "1\na 1.5 A", "1\na \u0663 A", "1\na \u00b2 A",
            "\u0661\na 1 A",
        ]
        for text in bad:
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve(text)

    def test_bad_tuples(self):
        bad = [
            ("", 1, "A"), ("a", 1, ""), ("a b", 1, "A"), ("a", 1, "A "),
            ("a", -1, "A"), ("a", True, "A"), ("a", "1", "A"),
        ]
        for trip in bad:
            with self.subTest(trip=trip), self.assertRaises(ValueError):
                count_city_triplets([trip])

    def test_timestamp_zero_is_valid(self):
        self.assertEqual(solve("3\na 0 A\na 1 B\na 2 C"), "A B C 1")

    def test_bad_large_arguments(self):
        for num_files in (0, -1, 129, True, 2.0):
            with self.subTest(num_files=num_files), self.assertRaises(ValueError):
                count_city_triplets_large(["a 1 A"], num_files)
        with self.assertRaises(ValueError):
            count_city_triplets_large(["a 1"], 2)


class LargeAndRandom(unittest.TestCase):
    def test_limits_of_num_files_and_one_pass_input(self):
        trips = [(f"u{i}", t, c) for i in range(40) for t, c in enumerate("ABC")]
        for num_files in (1, 128):
            rows = count_city_triplets_large(iter(as_lines(trips)), num_files)
            self.assertEqual(rows, [("A", "B", "C", 40)])

    def test_random_against_brute_force(self):
        rng = random.Random(98)
        for _ in range(400):
            trips = [
                (rng.choice("pqrs"), rng.randrange(8), rng.choice(["A", "B", "Ab"]))
                for _ in range(rng.randrange(0, 25))
            ]
            want = brute_force(trips)
            self.assertEqual(count_city_triplets(trips), want)
            text = "\n".join([str(len(trips))] + as_lines(trips))
            self.assertEqual(
                solve(text), "\n".join(" ".join(map(str, r)) for r in want)
            )

    def test_random_large_matches_brute_force(self):
        rng = random.Random(7)
        for _ in range(40):
            trips = [
                (f"n{rng.randrange(12)}", rng.randrange(20), rng.choice("ABC"))
                for _ in range(rng.randrange(0, 60))
            ]
            num_files = rng.randrange(1, 9)
            self.assertEqual(
                count_city_triplets_large(as_lines(trips), num_files),
                brute_force(trips),
            )

    def test_full_size_log(self):
        trips = [("solo", i, "ABC"[i % 3]) for i in range(100_000)]
        random.Random(1).shuffle(trips)
        self.assertEqual(
            count_city_triplets(trips),
            [("A", "B", "C", 1), ("B", "C", "A", 1), ("C", "A", "B", 1)],
        )


class Adversarial(unittest.TestCase):
    def test_city_names_do_not_run_together(self):
        trips = [("a", 1, "ab"), ("a", 2, "c"), ("a", 3, "d"),
                 ("b", 1, "a"), ("b", 2, "bc"), ("b", 3, "d")]
        self.assertEqual(
            count_city_triplets(trips), [("a", "bc", "d", 1), ("ab", "c", "d", 1)]
        )

    def test_leading_zeros_and_long_timestamps(self):
        self.assertEqual(solve("3\na 010 C\na 009 B\na 2 A"), "A B C 1")
        big = 10 ** 30
        self.assertEqual(
            count_city_triplets([("a", big + 2, "C"), ("a", big, "A"), ("a", big + 1, "B")]),
            [("A", "B", "C", 1)],
        )

    def test_non_ascii_names_and_cities_in_both_versions(self):
        trips = [(name, t, city) for name in ("Zo\u00eb", "\u674e")
                 for t, city in enumerate(["Z\u00fcrich", "\u6771\u4eac", "A"])]
        want = [("Z\u00fcrich", "\u6771\u4eac", "A", 2)]
        self.assertEqual(count_city_triplets(trips), want)
        self.assertEqual(count_city_triplets_large(as_lines(trips), 5), want)


if __name__ == "__main__":
    unittest.main()
