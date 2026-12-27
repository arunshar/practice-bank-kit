import random
import sqlite3
import unittest

from solution import (
    median_by_city,
    median_by_city_sql,
    median_by_city_without_sorting_prices,
    median_from_price_lists,
    median_from_rows,
    solve,
)

EXAMPLE_1 = "6\nParis 200\nAustin 150\nParis 100\nAustin 300\nParis 400\nOslo 90\n"


def run_sql(records):
    connection = sqlite3.connect(":memory:")
    try:
        connection.execute(
            "CREATE TABLE listings (city TEXT NOT NULL, price INTEGER NOT NULL)"
        )
        connection.executemany("INSERT INTO listings VALUES (?, ?)", records)
        return median_by_city_sql(connection)
    finally:
        connection.close()


def run_rows(records):
    return median_from_rows([{"city": c, "price": p} for c, p in records])


def run_price_lists(records):
    grouped = {}
    for city, price in records:
        grouped.setdefault(city, []).append(price)
    return median_from_price_lists(grouped)


def brute_force(records):
    """Drop one minimum and one maximum until one or two prices remain."""
    answer = []
    for city in sorted({c for c, _ in records}):
        left = [p for c, p in records if c == city]
        while len(left) > 2:
            left.remove(min(left))
            left.remove(max(left))
        total = sum(left)
        value = total / len(left)
        answer.append((city, int(value) if value == int(value) else value))
    return answer


ALL_VERSIONS = {
    "pairs": median_by_city,
    "no price sort": median_by_city_without_sorting_prices,
    "rows": run_rows,
    "price lists": run_price_lists,
    "sql": run_sql,
}


class Base(unittest.TestCase):
    def check_all(self, records, expected):
        for name, function in ALL_VERSIONS.items():
            with self.subTest(version=name):
                actual = function(records)
                self.assertEqual(actual, expected)
                # 200 == 200.0 in Python, so the types need their own check.
                self.assertEqual(
                    [type(m) for _, m in actual], [type(m) for _, m in expected]
                )


class TestExamples(unittest.TestCase):
    def test_example_1(self):
        self.assertEqual(solve(EXAMPLE_1), "Austin 225\nOslo 90\nParis 200")

    def test_example_2(self):
        self.assertEqual(solve("2\nLima 101\nLima 100"), "Lima 100.5")

    def test_example_3(self):
        self.assertEqual(
            solve("4\nRome 5\nRome 1000000000\nRome 5\nRome 5"), "Rome 5"
        )


class TestMedians(Base):
    def test_single_record(self):
        self.check_all([("Oslo", 7)], [("Oslo", 7)])

    def test_odd_count_unsorted(self):
        self.check_all([("A", 9), ("A", 1), ("A", 5)], [("A", 5)])

    def test_even_count_whole(self):
        self.check_all([("A", 10), ("A", 1), ("A", 4), ("A", 2)], [("A", 3)])

    def test_even_count_half(self):
        self.check_all([("A", 10), ("A", 1), ("A", 5), ("A", 2)], [("A", 3.5)])

    def test_repeated_records_count(self):
        self.check_all([("A", 1), ("A", 8), ("A", 8)], [("A", 8)])

    def test_order_is_case_sensitive(self):
        self.check_all(
            [("austin", 1), ("NYC", 2), ("Austin", 3), ("Aus", 4)],
            [("Aus", 4), ("Austin", 3), ("NYC", 2), ("austin", 1)],
        )

    def test_largest_prices(self):
        self.check_all(
            [("A", 10**9), ("A", 10**9 - 1), ("B", 10**9), ("B", 10**9)],
            [("A", 999999999.5), ("B", 10**9)],
        )

    def test_no_records(self):
        self.check_all([], [])

    def test_prices_compare_as_numbers(self):
        # As text, "1000" sorts before "200" and "30".
        self.check_all([("A", 1000), ("A", 200), ("A", 30)], [("A", 200)])

    def test_city_order_uses_code_points_beyond_ascii(self):
        # U+1F3E0 comes after U+FF21, but UTF-16 order would swap them.
        names = ["Zug", "a", "\u00c5rhus", "\uff21", "\U0001f3e0"]
        records = [(name, 2) for name in reversed(names)]
        self.check_all(records, [(name, 2) for name in names])

    def test_medians_of_parts_do_not_give_the_full_median(self):
        # Both pairs of parts have the medians 2 and 10. See follow-up 3.
        self.check_all([("A", p) for p in (1, 2, 3, 10)], [("A", 2.5)])
        self.check_all([("A", p) for p in (2, 10)], [("A", 6)])

    def test_input_is_not_changed(self):
        records = [("B", 3), ("A", 2), ("B", 1)]
        median_by_city(records)
        median_by_city_without_sorting_prices(records)
        self.assertEqual(records, [("B", 3), ("A", 2), ("B", 1)])
        grouped = {"B": [3, 1, 2]}
        median_from_price_lists(grouped)
        self.assertEqual(grouped, {"B": [3, 1, 2]})

    def test_random_against_brute_force(self):
        rng = random.Random(2026)
        for _ in range(300):
            top = rng.choice([3, 20, 10**9])
            records = [
                (rng.choice(["Oslo", "oslo", "Rome", "Lima"]), rng.randint(1, top))
                for _ in range(rng.randint(1, 30))
            ]
            self.check_all(records, brute_force(records))

    def test_full_size(self):
        half = 100_000
        # One big city holds 1..100000, and another holds one repeated price.
        records = [("Big", p) for p in range(half, 0, -1)] + [("Same", 6)] * half
        self.check_all(records, [("Big", 50000.5), ("Same", 6)])


class TestBadRecords(unittest.TestCase):
    def test_bad_values(self):
        bad = [
            ("", 5),
            ("New York", 5),
            (" Oslo", 5),
            (None, 5),
            ("Oslo", 0),
            ("Oslo", -1),
            ("Oslo", 10**9 + 1),
            ("Oslo", True),
            ("Oslo", 5.0),
            ("Oslo", "5"),
        ]
        for record in bad:
            for function in (
                median_by_city,
                median_by_city_without_sorting_prices,
                run_rows,
                run_price_lists,
            ):
                with self.subTest(record=record, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function([record])

    def test_row_without_a_key(self):
        for row in ({"city": "Oslo"}, {"price": 5}):
            with self.assertRaises(ValueError):
                median_from_rows([row])

    def test_city_without_prices(self):
        with self.assertRaises(ValueError):
            median_from_price_lists({"Oslo": [5], "Rome": []})


class TestText(unittest.TestCase):
    def test_trailing_blank_lines_and_windows_line_ends(self):
        self.assertEqual(solve("2\r\nB 4\r\nA 3\r\n\r\n"), "A 3\nB 4")

    def test_bad_text(self):
        bad = [
            "",
            "0",
            "x\nA 1",
            "-1\nA 1",
            "2\nA 1",
            "1\nA 1\nA 2",
            "2\nA 1\n\nA 2",
            "1\nA",
            "1\nNew York 5",
            "1\nA 0",
            "1\nA -5",
            "1\nA +5",
            "1\nA 1_0",
            "1\nA 5.0",
            "1\nA \u0665",  # An Arabic-Indic digit five.
            "1\nA 1000000001",
        ]
        for text in bad:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    solve(text)

    def test_record_limit(self):
        self.assertEqual(solve("200000" + "\nA 1" * 200_000), "A 1")
        with self.assertRaises(ValueError):
            solve("200001" + "\nA 1" * 200_001)


if __name__ == "__main__":
    unittest.main()
