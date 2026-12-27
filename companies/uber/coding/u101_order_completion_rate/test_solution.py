import random
import unittest

from solution import (
    OPEN_STATUSES,
    TERMINAL_STATUSES,
    completion_breakdown,
    completion_rate,
    completion_rate_dict,
    completion_rate_pandas,
    completion_rate_terminal,
)

try:
    import pandas as pd
except ImportError:  # the pandas variant is optional
    pd = None


def row(order_id, city, order_type, status):
    return {"order_id": order_id, "city": city, "order_type": order_type, "status": status}


SOURCE_ROWS = [
    row(1, "SF", "grocery", "completed"),
    row(2, "SF", "grocery", "cancelled"),
    row(3, "SF", "ride", "completed"),
    row(4, "NYC", "grocery", "failed"),
]


def as_dict(rows):
    return {f"k{i}": r for i, r in enumerate(rows)}


def brute_rate(rows, city, order_type, keep=None):
    picked = [r for r in rows if (r["city"], r["order_type"]) == (city, order_type)]
    if keep is not None:
        picked = [r for r in picked if r["status"] in keep]
    if not picked:
        return 0.0
    return [r["status"] for r in picked].count("completed") / len(picked)


def random_rows(rng):
    statuses = ["completed", "cancelled", "failed", "pending", "in_progress"]
    return [
        row(i, rng.choice(["SF", "NYC", "LA"]), rng.choice(["grocery", "ride"]), rng.choice(statuses))
        for i in range(rng.randrange(0, 30))
    ]


class BaseTests(unittest.TestCase):
    def test_source_rows(self):
        for city, kind, want in [("SF", "grocery", 0.5), ("SF", "ride", 1.0),
                                 ("NYC", "grocery", 0.0), ("NYC", "ride", 0.0)]:
            self.assertEqual(completion_rate(SOURCE_ROWS, city, kind), want)
            self.assertEqual(completion_rate_dict(as_dict(SOURCE_ROWS), city, kind), want)

    def test_empty_table_returns_float_zero(self):
        for got in (completion_rate([], "SF", "ride"), completion_rate_dict({}, "SF", "ride"),
                    completion_rate_terminal([], "SF", "ride")):
            self.assertIsInstance(got, float)
            self.assertEqual(got, 0.0)

    def test_open_orders_stay_in_base_denominator(self):
        rows = [row(1, "SF", "ride", "completed"), row(2, "SF", "ride", "pending"),
                row(3, "SF", "ride", "in_progress"), row(4, "SF", "ride", None)]
        self.assertEqual(completion_rate(rows, "SF", "ride"), 0.25)

    def test_matching_is_exact(self):
        rows = [row(1, "SF", "ride", "Completed"), row(2, "SF", "ride", "completed "),
                row(3, "sf", "ride", "completed"), row(4, "SF ", "ride", "completed")]
        self.assertEqual(completion_rate(rows, "SF", "ride"), 0.0)
        self.assertEqual(completion_rate(rows, "sf", "ride"), 1.0)

    def test_one_shot_iterable(self):
        self.assertEqual(completion_rate(iter(SOURCE_ROWS), "SF", "grocery"), 0.5)

    def test_missing_field_is_rejected_even_outside_slice(self):
        for field in ("city", "order_type", "status"):
            bad = row(9, "LA", "ride", "completed")
            del bad[field]
            rows = SOURCE_ROWS + [bad]
            with self.assertRaises(ValueError):
                completion_rate(rows, "SF", "grocery")
            with self.assertRaises(ValueError):
                completion_rate_dict(as_dict(rows), "SF", "grocery")
            with self.assertRaises(ValueError):
                completion_rate_terminal(rows, "SF", "grocery")

    def test_random_against_brute_force(self):
        rng = random.Random(101)
        for _ in range(400):
            rows = random_rows(rng)
            city = rng.choice(["SF", "NYC", "LA", "Austin"])
            kind = rng.choice(["grocery", "ride"])
            want = brute_rate(rows, city, kind)
            self.assertAlmostEqual(completion_rate(rows, city, kind), want)
            self.assertAlmostEqual(completion_rate_dict(as_dict(rows), city, kind), want)
            self.assertAlmostEqual(
                completion_rate_terminal(rows, city, kind),
                brute_rate(rows, city, kind, keep={"completed", "cancelled", "failed"}),
            )


class TerminalTests(unittest.TestCase):
    def test_state_sets(self):
        self.assertEqual(TERMINAL_STATUSES, {"completed", "cancelled", "failed"})
        self.assertEqual(OPEN_STATUSES, {"pending", "in_progress"})

    def test_open_orders_left_out(self):
        rows = [row(1, "SF", "ride", "completed"), row(2, "SF", "ride", "failed"),
                row(3, "SF", "ride", "pending"), row(4, "SF", "ride", "in_progress")]
        self.assertEqual(completion_rate_terminal(rows, "SF", "ride"), 0.5)

    def test_only_open_orders(self):
        self.assertEqual(completion_rate_terminal([row(1, "SF", "ride", "pending")], "SF", "ride"), 0.0)

    def test_unknown_status(self):
        for status in ("Completed", "refunded", None):
            with self.assertRaises(ValueError):
                completion_rate_terminal([row(1, "SF", "ride", status)], "SF", "ride")

    def test_unknown_status_outside_slice_is_ignored(self):
        rows = [row(1, "SF", "ride", "completed"), row(2, "LA", "ride", "refunded")]
        self.assertEqual(completion_rate_terminal(rows, "SF", "ride"), 1.0)


class BreakdownTests(unittest.TestCase):
    def test_by_city(self):
        self.assertEqual(completion_breakdown(SOURCE_ROWS, "city"),
                         {"SF": (2, 3, 2 / 3), "NYC": (0, 1, 0.0)})

    def test_empty(self):
        self.assertEqual(completion_breakdown([], "city"), {})

    def test_missing_field(self):
        with self.assertRaises(ValueError):
            completion_breakdown(SOURCE_ROWS, "merchant")
        with self.assertRaises(ValueError):
            completion_breakdown([{"city": "SF"}], "city")

    def test_random_against_brute_force(self):
        rng = random.Random(7)
        for _ in range(200):
            rows = random_rows(rng)
            want = {}
            for city in {r["city"] for r in rows}:
                group = [r["status"] for r in rows if r["city"] == city]
                done = group.count("completed")
                want[city] = (done, len(group), done / len(group))
            self.assertEqual(completion_breakdown(rows, "city"), want)


class MixShiftExampleTests(unittest.TestCase):
    def test_every_segment_rises_while_total_falls(self):
        def week(a_done, a_total, b_done, b_total):
            rows = []
            for name, done, total in (("dinner", a_done, a_total), ("late", b_done, b_total)):
                for i in range(total):
                    r = row(len(rows), "SF", "grocery", "completed" if i < done else "failed")
                    r["period"] = name
                    rows.append(r)
            return rows

        before, after = week(810, 900, 60, 100), week(455, 500, 310, 500)
        for name in ("dinner", "late"):
            self.assertGreater(completion_breakdown(after, "period")[name][2],
                               completion_breakdown(before, "period")[name][2])
        self.assertAlmostEqual(completion_rate(before, "SF", "grocery"), 0.87)
        self.assertAlmostEqual(completion_rate(after, "SF", "grocery"), 0.765)


@unittest.skipIf(pd is None, "pandas is not installed")
class PandasTests(unittest.TestCase):
    COLUMNS = ["order_id", "city", "order_type", "status"]

    def frame(self, rows):
        return pd.DataFrame(rows, columns=self.COLUMNS)

    def test_source_rows(self):
        df = self.frame(SOURCE_ROWS)
        self.assertEqual(completion_rate_pandas(df, "SF", "grocery"), 0.5)
        self.assertEqual(completion_rate_pandas(df, "NYC", "ride"), 0.0)

    def test_empty_frame(self):
        self.assertEqual(completion_rate_pandas(self.frame([]), "SF", "ride"), 0.0)

    def test_null_status_counts_in_denominator(self):
        df = self.frame([row(1, "SF", "ride", "completed"), row(2, "SF", "ride", None)])
        self.assertEqual(completion_rate_pandas(df, "SF", "ride"), 0.5)

    def test_missing_column(self):
        for name in ("city", "order_type", "status"):
            with self.assertRaises(ValueError):
                completion_rate_pandas(self.frame(SOURCE_ROWS).drop(columns=name), "SF", "ride")

    def test_random_against_brute_force(self):
        rng = random.Random(55)
        for _ in range(100):
            rows = random_rows(rng)
            self.assertAlmostEqual(completion_rate_pandas(self.frame(rows), "SF", "ride"),
                                   brute_rate(rows, "SF", "ride"))


class AdversarialTests(unittest.TestCase):
    def test_duplicate_order_ids_are_not_removed(self):
        rows = [row(1, "SF", "ride", "completed"), row(1, "SF", "ride", "completed"),
                row(2, "SF", "ride", "failed")]
        self.assertAlmostEqual(completion_rate(rows, "SF", "ride"), 2 / 3)

    def test_null_city_matches_nothing(self):
        rows = [row(1, None, "ride", "failed"), row(2, "SF", None, "failed"),
                row(3, "SF", "ride", "completed")]
        self.assertEqual(completion_rate(rows, "SF", "ride"), 1.0)

    @unittest.skipIf(pd is None, "pandas is not installed")
    def test_nullable_dtype_keeps_null_status_in_denominator(self):
        df = pd.DataFrame({
            "city": pd.array(["SF", "SF", None], dtype="string"),
            "order_type": pd.array(["ride", "ride", "ride"], dtype="string"),
            "status": pd.array(["completed", None, "completed"], dtype="string"),
        })
        got = completion_rate_pandas(df, "SF", "ride")
        self.assertIsInstance(got, float)
        self.assertEqual(got, 0.5)


if __name__ == "__main__":
    unittest.main()
