import random
import threading
import time
import unittest

from solution import (
    ExpiringQuotaEnforcer,
    QuotaEnforcer,
    SharedQuotaEnforcer,
    run_commands,
)


class SlowEnforcer:
    """The rules written down directly: it adds up all reservations on every call."""

    def __init__(self, quota, lifetime=None):
        self.quota, self.lifetime = quota, lifetime
        self.rows = []  # [tenant, day, reserved, actual or None, start time]

    def _expired(self, row, now):
        return self.lifetime is not None and row[3] is None and now >= row[4] + self.lifetime

    def remaining(self, tenant, day, now=0):
        total = 0
        for row in self.rows:
            if (row[0], row[1]) == (tenant, day) and not self._expired(row, now):
                total += row[2] if row[3] is None else row[3]
        return self.quota - total

    def reserve(self, tenant, day, amount, now=0):
        if self.remaining(tenant, day, now) < amount:
            return None
        self.rows.append([tenant, day, amount, None, now])
        return len(self.rows)

    def commit(self, number, actual, now=0):
        if number < 1 or number > len(self.rows):
            return None
        row = self.rows[number - 1]
        if row[3] is not None or self._expired(row, now) or actual > row[2]:
            return None
        row[3] = actual
        return self.remaining(row[0], row[1], now)


def program(quota, operations):
    return "\n".join([str(quota), str(len(operations)), *operations])


class TestCommands(unittest.TestCase):
    def test_source_example(self):
        text = "100\n5\nRESERVE a 1 60\nRESERVE a 1 50\nCOMMIT 1 30\nRESERVE a 1 70\nQUERY a 1\n"
        self.assertEqual(run_commands(text), "OK 1\nDENIED\nOK 70\nOK 2\n0")

    def test_my_example(self):
        operations = ["RESERVE a 1 10", "RESERVE a 2 10", "RESERVE b 1 4", "COMMIT 1 11",
                      "COMMIT 1 0", "COMMIT 1 0", "COMMIT 0 0", "QUERY a 1", "QUERY a 2"]
        expected = ["OK 1", "OK 2", "OK 3", "ERROR", "OK 10", "ERROR", "ERROR", "10", "0"]
        self.assertEqual(run_commands(program(10, operations)).split("\n"), expected)

    def test_names_and_days(self):
        operations = ["RESERVE RESERVE -3 4", "QUERY RESERVE -3", "QUERY RESERVE 3",
                      "RESERVE 7 7 10", "QUERY 7 7", "QUERY a 1", "QUERY A 1"]
        self.assertEqual(run_commands(program(10, operations)).split("\n"),
                         ["OK 1", "6", "10", "OK 2", "0", "10", "10"])

    def test_blank_lines_are_ignored(self):
        self.assertEqual(run_commands("5\n0\n"), "")  # no operations give no output
        self.assertEqual(run_commands("5\n\n1\nQUERY a 1\n\n"), "5")

    def test_windows_line_ends_and_extra_spaces(self):
        text = "100\r\n 4\r\n  RESERVE  a\t1  60 \r\nCOMMIT 1 30\r\nCOMMIT 1 30\r\nQUERY a 01\r\n"
        self.assertEqual(run_commands(text), "OK 1\nOK 70\nERROR\n70")

    def test_malformed_input(self):
        for text in ("", "5", "5 1\nQUERY a 1", "5 1\n1\nQUERY a 1", "5\n1 1\nQUERY a 1", "5\n2\nQUERY a 1", "5\n1\nQUERY a 1\nQUERY a 1",
                     "5\n1\nRELEASE 1 1", "5\n1\nRESERVE a 1", "5\n1\nQUERY a one",
                     "5\n1\nCOMMIT x 1", "-1\n1\nQUERY a 1", "5\n1\nRESERVE a 1 -1",
                     "5\n1\nquery a 1", "5\n1\nCOMMIT 1 1 1"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    run_commands(text)

    def test_largest_input(self):
        n = 100_000
        operations = []
        for i in range(n // 2):
            operations.append(f"RESERVE t{i % 50} {i // 50 % 7} 1000000000")
            operations.append(f"COMMIT {i + 1} 0")
        output = run_commands(program(10**9, operations)).split("\n")
        self.assertEqual(len(output), n)
        self.assertEqual(output[-2:], [f"OK {n // 2}", "OK 1000000000"])


class TestRules(unittest.TestCase):
    """The base class and the shared class must give the same answers."""

    def both(self, quota):
        for cls in (QuotaEnforcer, SharedQuotaEnforcer):
            with self.subTest(cls=cls.__name__):
                yield cls(quota)

    def test_exact_fit_and_one_more(self):
        for e in self.both(10):
            self.assertEqual(e.reserve("a", 1, 10), 1)
            self.assertIsNone(e.reserve("a", 1, 1))
            self.assertEqual(e.reserve("a", 1, 0), 2)
            self.assertEqual(e.remaining("a", 1), 0)
            self.assertEqual(e.commit(1, 10), 0)
            self.assertIsNone(e.reserve("a", 1, 1))

    def test_bad_ids(self):
        for e in self.both(10):
            self.assertIsNone(e.commit(1, 0))
            self.assertEqual(e.reserve("a", 1, 5), 1)
            for bad in (0, -1, 2, 10**12):
                self.assertIsNone(e.commit(bad, 0))
            self.assertEqual(e.remaining("a", 1), 5)

    def test_failed_commit_keeps_the_reservation_open(self):
        for e in self.both(10):
            self.assertEqual(e.reserve("a", 1, 5), 1)
            self.assertIsNone(e.commit(1, 6))
            self.assertEqual(e.remaining("a", 1), 5)
            self.assertEqual(e.commit(1, 5), 5)
            self.assertIsNone(e.commit(1, 5))
            self.assertEqual(e.remaining("a", 1), 5)

    def test_zero_quota(self):
        for e in self.both(0):
            self.assertIsNone(e.reserve("a", 1, 1))
            self.assertEqual(e.reserve("a", 1, 0), 1)
            self.assertEqual(e.commit(1, 0), 0)

    def test_late_commit_counts_for_its_own_day(self):
        for e in self.both(10):
            self.assertEqual(e.reserve("a", 1, 8), 1)
            self.assertEqual(e.reserve("a", 2, 3), 2)
            self.assertEqual(e.commit(1, 2), 8)
            self.assertEqual(e.remaining("a", 2), 7)

    def test_negative_numbers(self):
        for cls in (QuotaEnforcer, SharedQuotaEnforcer):
            with self.assertRaises(ValueError):
                cls(-1)
        for e in self.both(10):
            self.assertEqual(e.reserve("a", 1, 4), 1)
            with self.assertRaises(ValueError):
                e.reserve("a", 1, -1)
            with self.assertRaises(ValueError):
                e.commit(1, -1)
            self.assertEqual(e.remaining("a", 1), 6)

    def test_random_against_slow_version(self):
        rng = random.Random(148)
        seen = set()
        for _ in range(300):
            quota = rng.randint(0, 12)
            slow, fast, shared = SlowEnforcer(quota), QuotaEnforcer(quota), SharedQuotaEnforcer(quota)
            for _ in range(25):
                kind = rng.choice(["reserve", "commit", "remaining"])
                tenant, day = rng.choice("ab"), rng.randint(-1, 1)
                args = {"reserve": (tenant, day, rng.randint(0, 9)),
                        "commit": (rng.randint(-1, 8), rng.randint(0, 9)),
                        "remaining": (tenant, day)}[kind]
                expected = getattr(slow, kind)(*args)
                seen.add((kind, expected is None))
                self.assertEqual(getattr(fast, kind)(*args), expected)
                self.assertEqual(getattr(shared, kind)(*args), expected)
        self.assertEqual(len(seen), 5)  # a query never fails


class TestExpiring(unittest.TestCase):
    def test_edges_of_the_lifetime(self):
        e = ExpiringQuotaEnforcer(100, 10)
        self.assertEqual(e.reserve("a", 1, 60, 0), 1)
        self.assertIsNone(e.reserve("a", 1, 60, 9))
        self.assertEqual(e.remaining("a", 1, 9), 40)
        self.assertEqual(e.remaining("a", 1, 10), 100)
        self.assertIsNone(e.commit(1, 0, 10))
        self.assertEqual(e.reserve("a", 1, 60, 10), 2)
        self.assertEqual(e.commit(2, 50, 19), 50)
        self.assertEqual(e.remaining("a", 1, 1000), 50)  # committed usage stays

    def test_one_call_frees_everything_that_ended(self):
        e = ExpiringQuotaEnforcer(10, 5)
        for number, tenant in enumerate("abcd", 1):
            self.assertEqual(e.reserve(tenant, 1, 10, number), number)  # these end at 6, 7, 8 and 9
        self.assertIsNone(e.commit(2, 11, 6))   # a failed commit does not extend the lifetime
        self.assertEqual(e.commit(3, 4, 7), 6)  # committed in time
        self.assertIsNone(e.commit(2, 1, 7))
        self.assertEqual(e.reserve("a", 1, 10, 8), 5)
        self.assertEqual([e.remaining(t, 1, 100) for t in "abcd"], [10, 10, 6, 10])
        self.assertIsNone(e.commit(5, 0, 100))

    def test_bad_arguments_change_nothing(self):
        for quota, lifetime in ((-1, 5), (5, 0), (5, -1)):
            with self.assertRaises(ValueError):
                ExpiringQuotaEnforcer(quota, lifetime)
        e = ExpiringQuotaEnforcer(10, 5)
        self.assertEqual(e.reserve("a", 1, 4, 20), 1)
        for call in (lambda: e.remaining("a", 1, 19), lambda: e.reserve("a", 1, 1, 19),
                     lambda: e.commit(1, 1, 19), lambda: e.reserve("a", 1, -1, 99),
                     lambda: e.commit(1, -1, 99)):
            with self.assertRaises(ValueError):
                call()
        self.assertEqual(e.remaining("a", 1, 20), 6)

    def test_random_against_slow_version(self):
        rng = random.Random(10)
        for _ in range(300):
            quota, lifetime = rng.randint(0, 12), rng.randint(1, 6)
            slow, fast = SlowEnforcer(quota, lifetime), ExpiringQuotaEnforcer(quota, lifetime)
            now = rng.randint(-5, 5)
            for _ in range(25):
                now += rng.choice([0, 0, 1, 2])
                kind = rng.choice(["reserve", "commit", "remaining"])
                tenant, day = rng.choice("ab"), rng.randint(0, 1)
                args = {"reserve": (tenant, day, rng.randint(0, 6), now),
                        "commit": (rng.randint(0, 10), rng.randint(0, 6), now),
                        "remaining": (tenant, day, now)}[kind]
                self.assertEqual(getattr(fast, kind)(*args), getattr(slow, kind)(*args))


class SlowName(str):
    """A tenant name whose comparison gives other threads time to run."""

    __hash__ = str.__hash__

    def __eq__(self, other):
        time.sleep(0.0002)
        return str.__eq__(self, other)


class SlowAmount(int):
    """An amount whose comparison gives other threads time to run."""

    def __gt__(self, other):
        time.sleep(0.001)
        return int(self) > other


def run_threads(count, work):
    """Start all threads together and return what each call of work(i) returned."""
    gate, results, errors = threading.Barrier(count), [None] * count, []

    def body(i):
        try:
            gate.wait(5)
            results[i] = work(i)
        except Exception as error:  # report it in the main thread
            errors.append(error)

    threads = [threading.Thread(target=body, args=(i,), daemon=True) for i in range(count)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(20)
    if errors or any(thread.is_alive() for thread in threads):
        raise AssertionError(f"threads failed or hang: {errors}")
    return results


class TestConcurrentCalls(unittest.TestCase):
    def test_the_last_units_are_sold_once(self):
        e = SharedQuotaEnforcer(50)
        results = run_threads(8, lambda i: [e.reserve(SlowName("a"), 1, 1) for _ in range(12)])
        ids = [x for part in results for x in part if x is not None]
        self.assertEqual(sorted(ids), list(range(1, 51)))
        self.assertEqual(e.remaining("a", 1), 0)

    def test_only_one_commit_wins(self):
        e = SharedQuotaEnforcer(100)
        for number in range(1, 31):
            self.assertEqual(e.reserve(SlowName("a"), number, 10), number)
            results = run_threads(4, lambda i, n=number: e.commit(n, SlowAmount(i)))
            winners = [(i, x) for i, x in enumerate(results) if x is not None]
            self.assertEqual(len(winners), 1)
            self.assertEqual(winners[0][1], 100 - winners[0][0])
            self.assertEqual(e.remaining("a", number), 100 - winners[0][0])

    def test_mixed_calls_keep_the_books(self):
        e = SharedQuotaEnforcer(10_000)

        def work(i):
            rng, used = random.Random(i), {}
            for _ in range(300):
                tenant, amount = rng.choice("abc"), rng.randint(0, 9)
                number = e.reserve(tenant, 1, amount)
                actual = rng.randint(0, amount)
                e.commit(number, actual)
                used[tenant] = used.get(tenant, 0) + actual
            return used

        results = run_threads(6, work)
        for tenant in "abc":
            total = sum(used.get(tenant, 0) for used in results)
            self.assertEqual(e.remaining(tenant, 1), 10_000 - total)


if __name__ == "__main__":
    unittest.main()
