import math
import random
import sqlite3
import unittest
from datetime import datetime, timedelta

from solution import (
    cosine_similarity,
    kmeans_iteration,
    logistic_step,
    nth_recent_trade_change,
    nth_recent_trade_change_second_form,
    nth_recent_trade_gap_to_any_event,
    running_trade_totals,
)

SCHEMA = """CREATE TABLE events (
    event_id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, event_time TEXT NOT NULL,
    event_type TEXT NOT NULL, status TEXT NOT NULL, amount_cents INTEGER NOT NULL)"""

SAMPLE = [
    (1, 1, "2025-01-01 09:00:00", "trade", "completed", 100),
    (2, 1, "2025-01-01 10:00:00", "trade", "completed", 250),
    (3, 1, "2025-01-01 10:30:00", "trade", "failed", 999),
    (4, 1, "2025-01-01 11:00:00", "login", "completed", 0),
    (5, 1, "2025-01-01 12:00:00", "trade", "completed", 175),
    (6, 2, "2025-01-02 08:00:00", "trade", "completed", 500),
    (7, 3, "2025-01-03 08:00:00", "deposit", "completed", 900),
]

QUERIES = (nth_recent_trade_change, nth_recent_trade_change_second_form)


def make_db(rows):
    conn = sqlite3.connect(":memory:")
    conn.execute(SCHEMA)
    conn.executemany("INSERT INTO events VALUES (?,?,?,?,?,?)", rows)
    return conn


def seconds(later, earlier):
    fmt = "%Y-%m-%d %H:%M:%S"
    return int((datetime.strptime(later, fmt) - datetime.strptime(earlier, fmt)).total_seconds())


def qualifies(row):
    return row[3] == "trade" and row[4] == "completed"


def brute_queries(rows, n):
    """Return (base rows, any-previous rows, running rows) using plain Python."""
    base, any_prev, running = [], [], []
    for user in sorted({r[1] for r in rows}):
        every = sorted((r for r in rows if r[1] == user), key=lambda r: (r[2], r[0]))
        good = [r for r in every if qualifies(r)]
        total = 0
        for r in good:
            total += r[5]
            running.append((user, r[0], total))
        if len(good) < n:
            continue
        cur = good[-n]
        if len(good) > n:
            p = good[-n - 1]
            base.append((user, cur[0], cur[5], p[0], cur[5] - p[5], seconds(cur[2], p[2])))
        else:
            base.append((user, cur[0], cur[5], None, None, None))
        i = every.index(cur)
        if i > 0:
            p = every[i - 1]
            any_prev.append((user, cur[0], p[0], p[3], seconds(cur[2], p[2])))
        else:
            any_prev.append((user, cur[0], None, None, None))
    return base, any_prev, running


def random_rows(rng):
    start = datetime(2025, 1, 1, 23, 59, 0)
    ids = rng.sample(range(1, 500), rng.randint(0, 30))
    return [
        (
            i,
            rng.randint(1, 4),
            str(start + timedelta(seconds=rng.choice([0, 1, 59, 60, 61, 3600, 90000]))),
            rng.choice(["trade", "trade", "trade", "login"]),
            rng.choice(["completed", "completed", "completed", "failed"]),
            rng.randint(-50, 500),
        )
        for i in ids
    ]


class LogisticStepTests(unittest.TestCase):
    def test_example(self):
        w, b, loss = logistic_step([0.0], 0.0, [[1.0], [-1.0]], [1, 0], 1.0)
        self.assertEqual(w, [0.5])
        self.assertEqual(b, 0.0)
        self.assertAlmostEqual(loss, math.log(2))

    def test_bias_and_learning_rate(self):
        w, b, _ = logistic_step([0.0], 0.0, [[2.0]], [1], 0.1)
        self.assertAlmostEqual(w[0], 0.1)
        self.assertAlmostEqual(b, 0.05)

    def test_large_logits_do_not_overflow(self):
        for sign in (1, -1):
            _, _, right = logistic_step([1000.0 * sign], 0.0, [[1.0]], [1 if sign > 0 else 0], 0.1)
            self.assertAlmostEqual(right, 0.0)
            _, _, wrong = logistic_step([1000.0 * sign], 0.0, [[1.0]], [0 if sign > 0 else 1], 0.1)
            self.assertAlmostEqual(wrong, 1000.0)

    def test_overflowing_logit_gives_no_nan(self):
        for x, y, want in [(1e200, 1, 0.0), (1e200, 0, math.inf), (-1e200, 0, 0.0), (-1e200, 1, math.inf)]:
            with self.subTest(x=x, y=y):
                self.assertEqual(logistic_step([1e200], 0.0, [[x]], [y], 0.1)[2], want)

    def test_inputs_are_not_changed(self):
        w, x = [1.0, 2.0], [[1.0, 0.0]]
        logistic_step(w, 0.0, x, [0], 0.5)
        self.assertEqual((w, x), ([1.0, 2.0], [[1.0, 0.0]]))

    def test_invalid(self):
        bad = [
            ([], 0.0, [[]], [1], 0.1),
            ([0.0], 0.0, [], [], 0.1),
            ([0.0], 0.0, [[1.0, 2.0]], [1], 0.1),
            ([0.0], 0.0, [[1.0]], [1, 0], 0.1),
            ([0.0], 0.0, [[1.0]], [2], 0.1),
            ([0.0], 0.0, [[1.0]], [-1], 0.1),
            ([0.0], 0.0, [[float("nan")]], [1], 0.1),
            ([0.0], float("inf"), [[1.0]], [1], 0.1),
            ([0.0], 0.0, [[1.0]], [1], 0.0),
        ]
        for args in bad:
            with self.subTest(args=args), self.assertRaises(ValueError):
                logistic_step(*args)

    def test_random_against_numeric_gradient(self):
        rng = random.Random(38)

        def mean_loss(w, b, xs, ys):
            total = 0.0
            for row, y in zip(xs, ys):
                p = 1 / (1 + math.exp(-(b + sum(a * c for a, c in zip(w, row)))))
                total -= math.log(p) if y else math.log(1 - p)
            return total / len(xs)

        for _ in range(100):
            d, m, lr, h = rng.randint(1, 4), rng.randint(1, 6), rng.uniform(0.01, 1), 1e-5
            w = [rng.uniform(-1, 1) for _ in range(d)]
            b = rng.uniform(-1, 1)
            xs = [[rng.uniform(-2, 2) for _ in range(d)] for _ in range(m)]
            ys = [rng.randint(0, 1) for _ in range(m)]
            new_w, new_b, loss = logistic_step(w, b, xs, ys, lr)
            self.assertAlmostEqual(loss, mean_loss(w, b, xs, ys))
            for j in range(d):
                up, down = list(w), list(w)
                up[j] += h
                down[j] -= h
                slope = (mean_loss(up, b, xs, ys) - mean_loss(down, b, xs, ys)) / (2 * h)
                self.assertAlmostEqual(new_w[j], w[j] - lr * slope, places=6)
            slope = (mean_loss(w, b + h, xs, ys) - mean_loss(w, b - h, xs, ys)) / (2 * h)
            self.assertAlmostEqual(new_b, b - lr * slope, places=6)


class KMeansTests(unittest.TestCase):
    def test_example(self):
        labels, centers = kmeans_iteration([[0, 0], [0, 2], [10, 0]], [[0, 0], [9, 0]])
        self.assertEqual(labels, [0, 0, 1])
        self.assertEqual(centers, [[0.0, 1.0], [10.0, 0.0]])

    def test_tie_takes_lower_index_and_empty_cluster_stays(self):
        labels, centers = kmeans_iteration([[1]], [[0], [2], [50]])
        self.assertEqual(labels, [0])
        self.assertEqual(centers, [[1.0], [2.0], [50.0]])

    def test_invalid(self):
        for points, centers in [([], [[0]]), ([[0]], []), ([[]], [[]]), ([[0], [1, 2]], [[0]]),
                                ([[0]], [[0, 1]]), ([[float("inf")]], [[0]])]:
            with self.subTest(points=points, centers=centers), self.assertRaises(ValueError):
                kmeans_iteration(points, centers)

    def test_random(self):
        rng = random.Random(381)
        for _ in range(200):
            d = rng.randint(1, 3)
            points = [[rng.randint(-4, 4) for _ in range(d)] for _ in range(rng.randint(1, 12))]
            old = [[rng.randint(-4, 4) for _ in range(d)] for _ in range(rng.randint(1, 4))]
            labels, new = kmeans_iteration(points, old)
            expected = []
            for p in points:
                dist = [sum((a - b) ** 2 for a, b in zip(p, c)) for c in old]
                expected.append(dist.index(min(dist)))
            self.assertEqual(labels, expected)
            for k, center in enumerate(new):
                mine = [p for p, label in zip(points, expected) if label == k]
                want = [sum(col) / len(mine) for col in zip(*mine)] if mine else old[k]
                for got, value in zip(center, want):
                    self.assertAlmostEqual(got, value)


class CosineTests(unittest.TestCase):
    def test_values(self):
        self.assertAlmostEqual(cosine_similarity([1, 0], [1, 1]), 1 / math.sqrt(2))
        self.assertAlmostEqual(cosine_similarity([1, 2], [-2, -4]), -1.0)
        self.assertAlmostEqual(cosine_similarity([1, 0], [0, 7]), 0.0)

    def test_zero_vector(self):
        self.assertEqual(cosine_similarity([0, 0], [1, 1]), 0.0)
        self.assertEqual(cosine_similarity([1, 1], [0, 0]), 0.0)

    def test_huge_entries(self):
        self.assertAlmostEqual(cosine_similarity([1e200, 1e200], [1e200, 1e200]), 1.0)

    def test_extreme_magnitudes(self):
        for v in (1.5e308, 5e-324, 1e-320):
            with self.subTest(v=v):
                self.assertAlmostEqual(cosine_similarity([v, v], [v, v]), 1.0)
                self.assertAlmostEqual(cosine_similarity([v, 0], [v, v]), 1 / math.sqrt(2))

    def test_result_stays_in_range(self):
        rng = random.Random(382)
        for _ in range(500):
            a = [rng.uniform(-3, 3) for _ in range(rng.randint(1, 6))]
            self.assertLessEqual(abs(cosine_similarity(a, [3 * x for x in a])), 1.0)

    def test_invalid(self):
        for a, b in [([], []), ([1], [1, 2]), ([float("nan")], [1])]:
            with self.subTest(a=a, b=b), self.assertRaises(ValueError):
                cosine_similarity(a, b)


class QueryTests(unittest.TestCase):
    def test_examples(self):
        conn = make_db(SAMPLE)
        for query in QUERIES:
            self.assertEqual(query(conn, 1), [(1, 5, 175, 2, -75, 7200), (2, 6, 500, None, None, None)])
            self.assertEqual(query(conn, 2), [(1, 2, 250, 1, 150, 3600)])
            self.assertEqual(query(conn, 3), [(1, 1, 100, None, None, None)])
            self.assertEqual(query(conn, 4), [])

    def test_any_previous_event(self):
        conn = make_db(SAMPLE)
        self.assertEqual(
            nth_recent_trade_gap_to_any_event(conn, 1),
            [(1, 5, 4, "login", 3600), (2, 6, None, None, None)],
        )

    def test_running_totals(self):
        self.assertEqual(
            running_trade_totals(make_db(SAMPLE)),
            [(1, 1, 100), (1, 2, 350), (1, 5, 525), (2, 6, 500)],
        )

    def test_timestamp_tie_uses_event_id(self):
        t = "2025-01-01 00:00:00"
        conn = make_db([(9, 1, t, "trade", "completed", 10), (4, 1, t, "trade", "completed", 30)])
        for query in QUERIES:
            self.assertEqual(query(conn, 1), [(1, 9, 10, 4, -20, 0)])
        self.assertEqual(nth_recent_trade_gap_to_any_event(conn, 1), [(1, 9, 4, "trade", 0)])
        self.assertEqual(running_trade_totals(conn), [(1, 4, 30), (1, 9, 40)])

    def test_empty_table(self):
        conn = make_db([])
        for query in QUERIES + (nth_recent_trade_gap_to_any_event,):
            self.assertEqual(query(conn, 1), [])
        self.assertEqual(running_trade_totals(conn), [])

    def test_invalid_n(self):
        conn = make_db(SAMPLE)
        for query in QUERIES + (nth_recent_trade_gap_to_any_event,):
            for n in (0, -1, 1.5, "1", True, None):
                with self.subTest(n=n), self.assertRaises(ValueError):
                    query(conn, n)

    def test_huge_n_returns_no_rows(self):
        conn = make_db(SAMPLE)
        for query in QUERIES + (nth_recent_trade_gap_to_any_event,):
            for n in (2**62, 2**63, 10**30):
                with self.subTest(n=n):
                    self.assertEqual(query(conn, n), [])

    def test_zero_and_negative_ids_and_amounts(self):
        conn = make_db([
            (-5, 0, "2025-01-01 00:00:00", "trade", "completed", -100),
            (0, 0, "2025-01-01 00:00:00", "trade", "completed", 0),
            (3, -1, "2025-01-01 00:00:00", "trade", "completed", 7),
        ])
        for query in QUERIES:
            self.assertEqual(query(conn, 1), [(-1, 3, 7, None, None, None), (0, 0, 0, -5, 100, 0)])
        self.assertEqual(running_trade_totals(conn), [(-1, 3, 7), (0, -5, -100), (0, 0, -100)])

    def test_random_against_brute_force(self):
        rng = random.Random(383)
        for _ in range(300):
            rows, n = random_rows(rng), rng.randint(1, 4)
            conn = make_db(rows)
            base, any_prev, running = brute_queries(rows, n)
            for query in QUERIES:
                self.assertEqual(query(conn, n), base)
            self.assertEqual(nth_recent_trade_gap_to_any_event(conn, n), any_prev)
            self.assertEqual(running_trade_totals(conn), running)
            conn.close()


if __name__ == "__main__":
    unittest.main()
