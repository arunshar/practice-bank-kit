import random
import unittest

from solution import DayWindowMonitor, TemperatureMonitor, run_ops


class BruteCount:
    """Reference: keep every reading and scan the last n on each query."""

    def __init__(self, n):
        self.n = n
        self.data = []

    def insert(self, t):
        self.data.append(t)

    def window(self):
        return self.data[-self.n:]

    def avg(self):
        w = self.window()
        return sum(w) / len(w)


class BruteDay:
    def __init__(self, days):
        self.days = days
        self.data = []
        self.now = None

    def insert(self, ts, t):
        self.now = ts
        self.data.append((ts, t))

    def window(self, now=None):
        if now is not None:
            self.now = now
        return [v for s, v in self.data if s > self.now - self.days]


class TestExamples(unittest.TestCase):
    def test_example1_driver(self):
        text = """3 10
        insert 10
        max
        insert 20
        avg
        insert 5
        max
        insert 7
        avg
        insert 1
        max"""
        self.assertEqual(run_ops(text), ["10", "15.00", "20", "10.67", "7"])

    def test_example2_n1(self):
        self.assertEqual(run_ops("1 4 insert -4 max insert 9 avg"), ["-4", "9.00"])

    def test_example3_duplicate_max(self):
        m = TemperatureMonitor(2)
        for t in (8, 8, 3):
            m.insert(t)
        self.assertEqual(m.get_max_temp(), 8)
        self.assertAlmostEqual(m.get_moving_average(), 5.5)


class TestEdges(unittest.TestCase):
    def test_empty_raises(self):
        m = TemperatureMonitor(3)
        with self.assertRaises(ValueError):
            m.get_max_temp()
        with self.assertRaises(ValueError):
            m.get_moving_average()
        with self.assertRaises(ValueError):
            m.get_min_temp()

    def test_bad_size(self):
        with self.assertRaises(ValueError):
            TemperatureMonitor(0)
        with self.assertRaises(ValueError):
            DayWindowMonitor(0)

    def test_single(self):
        m = TemperatureMonitor(5)
        m.insert(42)
        self.assertEqual(m.get_max_temp(), 42)
        self.assertEqual(m.get_min_temp(), 42)
        self.assertEqual(m.get_moving_average(), 42.0)

    def test_max_expires(self):
        m = TemperatureMonitor(3)
        for t in (100, 1, 2):
            m.insert(t)
        self.assertEqual(m.get_max_temp(), 100)
        m.insert(3)
        self.assertEqual(m.get_max_temp(), 3)

    def test_negative_and_large(self):
        m = TemperatureMonitor(200000)
        big = 10**9
        for _ in range(200000):
            m.insert(big)
        self.assertEqual(m._sum, 2 * 10**14)
        self.assertEqual(m.get_max_temp(), big)
        self.assertEqual(m.get_moving_average(), float(big))
        n = TemperatureMonitor(2)
        n.insert(-big)
        n.insert(-big + 1)
        self.assertEqual(n.get_max_temp(), -big + 1)
        self.assertEqual(n.get_min_temp(), -big)

    def test_decreasing_then_increasing(self):
        m = TemperatureMonitor(4)
        for t in (9, 7, 5, 3):
            m.insert(t)
        self.assertEqual(m.get_max_temp(), 9)
        m.insert(10)
        self.assertEqual(m.get_max_temp(), 10)
        self.assertEqual(m.get_min_temp(), 3)

    def test_unknown_op(self):
        with self.assertRaises(ValueError):
            run_ops("2 1 median")


class TestDayWindow(unittest.TestCase):
    def test_basic_expiry(self):
        d = DayWindowMonitor(3)
        d.insert(1, 50)
        d.insert(2, 10)
        d.insert(3, 20)
        self.assertEqual(d.get_max_temp(), 50)
        d.insert(4, 15)  # day 1 expires: window is (1, 4]
        self.assertEqual(d.get_max_temp(), 20)
        self.assertAlmostEqual(d.get_moving_average(), 15.0)

    def test_query_with_now_empties(self):
        d = DayWindowMonitor(2)
        d.insert(5, 7)
        d.insert(5, 9)  # same timestamp
        self.assertEqual(d.get_max_temp(), 9)
        with self.assertRaises(ValueError):
            d.get_max_temp(now=7)
        with self.assertRaises(ValueError):
            d.get_moving_average()

    def test_time_backwards(self):
        d = DayWindowMonitor(2)
        d.insert(5, 1)
        with self.assertRaises(ValueError):
            d.insert(4, 1)

    def test_empty_before_insert(self):
        d = DayWindowMonitor(2)
        with self.assertRaises(ValueError):
            d.get_moving_average()


class TestRandomized(unittest.TestCase):
    def test_count_window_vs_brute(self):
        rng = random.Random(69)
        for _ in range(300):
            n = rng.randint(1, 8)
            fast, slow = TemperatureMonitor(n), BruteCount(n)
            lo, hi = rng.choice([(-3, 3), (-10**9, 10**9)])
            for _ in range(rng.randint(1, 60)):
                t = rng.randint(lo, hi)
                fast.insert(t)
                slow.insert(t)
                w = slow.window()
                self.assertEqual(fast.get_max_temp(), max(w))
                self.assertEqual(fast.get_min_temp(), min(w))
                self.assertAlmostEqual(fast.get_moving_average(), slow.avg(), delta=1e-6 * max(1, abs(slow.avg())))

    def test_driver_vs_brute(self):
        rng = random.Random(7)
        for _ in range(100):
            n = rng.randint(1, 6)
            ops, expect, b = [], [], BruteCount(n)
            ops.append("insert %d" % rng.randint(-50, 50))
            b.insert(int(ops[0].split()[1]))
            for _ in range(rng.randint(0, 40)):
                r = rng.random()
                if r < 0.5:
                    t = rng.randint(-50, 50)
                    ops.append(f"insert {t}")
                    b.insert(t)
                elif r < 0.75:
                    ops.append("avg")
                    expect.append(f"{b.avg():.2f}")
                else:
                    ops.append("max")
                    expect.append(str(max(b.window())))
            text = f"{n} {len(ops)}\n" + "\n".join(ops)
            self.assertEqual(run_ops(text), expect)

    def test_day_window_vs_brute(self):
        rng = random.Random(2026)
        for _ in range(300):
            days = rng.randint(1, 5)
            fast, slow = DayWindowMonitor(days), BruteDay(days)
            ts = 0
            for _ in range(rng.randint(1, 40)):
                ts += rng.choice([0, 0, 1, 1, 2, 4])
                t = rng.randint(-20, 20)
                fast.insert(ts, t)
                slow.insert(ts, t)
                w = slow.window()
                self.assertEqual(fast.get_max_temp(), max(w))
                self.assertAlmostEqual(fast.get_moving_average(), sum(w) / len(w))
                if rng.random() < 0.2:
                    ts += rng.randint(0, 3)
                    w = slow.window(ts)
                    if w:
                        self.assertEqual(fast.get_max_temp(now=ts), max(w))
                    else:
                        with self.assertRaises(ValueError):
                            fast.get_max_temp(now=ts)


class TestAdversarial(unittest.TestCase):
    """Added in adversarial review."""

    def test_big_pop_after_long_decreasing_run(self):
        n = 1000
        m = TemperatureMonitor(n)
        for t in range(n, 0, -1):
            m.insert(t)
        self.assertEqual(len(m._maxq), n)
        m.insert(10**9)  # pops every stored pair
        self.assertEqual(len(m._maxq), 1)
        self.assertEqual(m.get_max_temp(), 10**9)
        self.assertEqual(m.get_min_temp(), 1)

    def test_equal_values_with_expiry(self):
        m = TemperatureMonitor(3)
        for t in (5, 5, 5, 5, 4, 4):
            m.insert(t)
        self.assertEqual(m.get_max_temp(), 5)
        m.insert(4)
        self.assertEqual(m.get_max_temp(), 4)
        self.assertEqual(m.get_min_temp(), 4)

    def test_most_negative_sum_and_rounding(self):
        out = run_ops("2 4 insert -1000000000 insert -999999999 avg max")
        self.assertEqual(out, ["-999999999.50", "-999999999"])

    def test_day_window_boundary_is_half_open(self):
        d = DayWindowMonitor(3)
        d.insert(0, 100)
        self.assertEqual(d.get_max_temp(now=2), 100)
        with self.assertRaises(ValueError):
            d.get_max_temp(now=3)  # 0 <= 3 - 3, so the reading expired


if __name__ == "__main__":
    unittest.main()
