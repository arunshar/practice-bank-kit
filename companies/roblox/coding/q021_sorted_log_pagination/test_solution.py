"""Tests for q021. The tests do not depend on one token format."""

import random
import sqlite3
import unittest

from solution import (
    LogEntry,
    cursor_for,
    get_matching_page,
    get_page,
    get_page_from_shards,
    get_page_newest_first,
    get_page_sql,
    get_page_without_ids,
    get_previous_page,
    tail_page,
)


def sample():
    """The log from question.md. Three entries share timestamp 20."""
    return [
        LogEntry(10, 4, "boot"),
        LogEntry(20, 1, "login"),
        LogEntry(20, 3, "error"),
        LogEntry(20, 7, "retry"),
        LogEntry(30, 2, "error"),
    ]


def ids(page):
    return [entry.id for entry in page.entries]


def walk(fetch, max_calls=5000):
    """Follow cursors from None to None and return the list of pages."""
    pages, cursor = [], None
    for _ in range(max_calls):
        page = fetch(cursor)
        pages.append(page.entries)
        cursor = page.next_cursor
        if cursor is None:
            return pages
    raise AssertionError("the cursor chain did not end")


def random_log(rng, size, times=6):
    """Build a sorted log with many equal timestamps and shuffled ids."""
    chosen = rng.sample(range(-50, 200), size)
    return sorted(LogEntry(rng.randint(-2, times), i, "m%d" % (i % 3)) for i in chosen)


def brute_after(logs, limit, last):
    """Filter the whole log by key. last is the last entry consumed, or None."""
    rest = [e for e in logs if last is None or (e[0], e[1]) > (last[0], last[1])]
    return rest[:limit], len(rest) > limit


class CountingLog:
    """A read-only sequence that counts how many entries are read."""

    def __init__(self, size):
        self.size, self.reads = size, 0

    def __len__(self):
        return self.size

    def __getitem__(self, index):
        if isinstance(index, slice):
            return [self[i] for i in range(*index.indices(self.size))]
        if not 0 <= index < self.size:
            raise IndexError(index)
        self.reads += 1
        return LogEntry(index // 5, index, "x")


class BaseTests(unittest.TestCase):
    def test_example_walk(self):
        first = get_page(sample(), 2)
        self.assertEqual(first.entries, sample()[:2])
        second = get_page(sample(), 2, first.next_cursor)
        self.assertEqual(ids(second), [3, 7])
        third = get_page(sample(), 2, second.next_cursor)
        self.assertEqual(ids(third), [2])
        self.assertIsNone(third.next_cursor)

    def test_example_exact_end_has_no_cursor(self):
        page = get_page(sample(), 5)
        self.assertEqual(ids(page), [4, 1, 3, 7, 2])
        self.assertIsNone(page.next_cursor)

    def test_one_entry_left_keeps_cursor(self):
        page = get_page(sample(), 4)
        self.assertIsInstance(page.next_cursor, str)
        self.assertEqual(ids(get_page(sample(), 4, page.next_cursor)), [2])

    def test_empty_log(self):
        self.assertEqual(tuple(get_page([], 3)), ([], None))
        self.assertEqual(tuple(get_page([], 3, cursor_for(sample()[0]))), ([], None))

    def test_cursor_at_last_entry(self):
        self.assertEqual(tuple(get_page(sample(), 3, cursor_for(sample()[-1]))), ([], None))

    def test_all_timestamps_equal(self):
        logs = [LogEntry(5, i, "") for i in range(7)]
        pages = walk(lambda c: get_page(logs, 3, c))
        self.assertEqual(pages, [logs[0:3], logs[3:6], logs[6:7]])

    def test_same_call_twice_gives_same_page(self):
        logs = sample()
        cursor = get_page(logs, 1).next_cursor
        self.assertEqual(get_page(logs, 2, cursor), get_page(logs, 2, cursor))
        self.assertEqual(logs, sample())

    def test_example_entry_at_cursor_deleted(self):
        logs = sample()
        cursor = get_page(logs, 2).next_cursor
        del logs[1]
        self.assertEqual(ids(get_page(logs, 2, cursor)), [3, 7])

    def test_example_inserts_between_calls(self):
        logs = sample()
        cursor = get_page(logs, 3).next_cursor  # stops at (20, 3)
        logs = sorted(logs + [LogEntry(20, 2, "late"), LogEntry(20, 5, "new")])
        self.assertEqual(ids(get_page(logs, 5, cursor)), [5, 7, 2])

    def test_bad_limit(self):
        for limit in (0, -1, True, 2.0, "2", None):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                get_page(sample(), limit)

    def test_bad_cursor(self):
        good = cursor_for(sample()[1])
        bad = ["", "abc", "not a cursor", good + "!", " " + good, good[:-4], "\u0661", 7,
               (20, 1), b"x", "W10=", "bnVsbA=="]
        for cursor in bad:
            for log in (sample(), []):
                with self.subTest(cursor=cursor), self.assertRaises(ValueError):
                    get_page(log, 2, cursor)

    def test_large_and_negative_numbers(self):
        logs = [LogEntry(-5, -9, ""), LogEntry(-5, 0, ""), LogEntry(10**30, 10**25, "")]
        self.assertEqual(walk(lambda c: get_page(logs, 1, c)), [[e] for e in logs])

    def test_reads_few_entries(self):
        log = CountingLog(1_000_000)
        cursor = cursor_for(LogEntry(140_000, 700_000, "x"))
        page = get_page(log, 10, cursor)
        self.assertEqual(ids(page), list(range(700_001, 700_011)))
        self.assertLess(log.reads, 200)

    def test_random_against_brute_with_changes(self):
        rng = random.Random(21)
        for _ in range(400):
            logs = random_log(rng, rng.randint(0, 25))
            last, cursor = None, None
            for _ in range(60):
                limit = rng.randint(1, 5)
                page = get_page(logs, limit, cursor)
                expected, more = brute_after(logs, limit, last)
                self.assertEqual(page.entries, expected)
                self.assertEqual(page.next_cursor is not None, more)
                if not more:
                    break
                last, cursor = expected[-1], page.next_cursor
                if logs and rng.random() < 0.4:
                    logs.pop(rng.randrange(len(logs)))
                if rng.random() < 0.3:
                    new = LogEntry(rng.randint(-2, 6), rng.randint(300, 10**6), "n")
                    logs = sorted(logs + [new])
            else:
                self.fail("the walk did not end")


class TailTests(unittest.TestCase):
    def test_example_poll_then_grow(self):
        logs = sample()
        page = tail_page(logs, 10)
        self.assertEqual(ids(page), [4, 1, 3, 7, 2])
        idle = tail_page(logs, 10, page.next_cursor)
        self.assertEqual(tuple(idle), ([], page.next_cursor))
        logs.append(LogEntry(30, 9, "new"))
        self.assertEqual(ids(tail_page(logs, 10, idle.next_cursor)), [9])

    def test_empty_log_then_first_entry(self):
        page = tail_page([], 2)
        self.assertEqual(tuple(page), ([], None))
        self.assertEqual(ids(tail_page(sample(), 2, page.next_cursor)), [4, 1])


class BackwardTests(unittest.TestCase):
    def test_example_previous_page(self):
        page = get_previous_page(sample(), 2, cursor_for(sample()[3]))
        self.assertEqual(ids(page), [1, 3])
        page = get_previous_page(sample(), 2, page.next_cursor)
        self.assertEqual(ids(page), [4])
        self.assertIsNone(page.next_cursor)

    def test_exact_start_has_no_cursor(self):
        page = get_previous_page(sample(), 2, cursor_for(sample()[2]))
        self.assertEqual(ids(page), [4, 1])
        self.assertIsNone(page.next_cursor)

    def test_before_first_and_empty(self):
        self.assertEqual(
            tuple(get_previous_page(sample(), 2, cursor_for(sample()[0]))), ([], None))
        self.assertEqual(tuple(get_previous_page([], 2)), ([], None))

    def test_example_newest_first(self):
        pages = walk(lambda c: get_page_newest_first(sample(), 2, c))
        self.assertEqual([[e.id for e in p] for p in pages], [[2, 7], [3, 1], [4]])

    def test_random_walks_cover_the_log(self):
        rng = random.Random(5)
        for _ in range(200):
            logs = random_log(rng, rng.randint(1, 25))
            limit = rng.randint(1, 6)
            newest = walk(lambda c: get_page_newest_first(logs, limit, c))
            self.assertEqual([e for p in newest for e in p], logs[::-1])
            self.assertTrue(all(len(p) == limit for p in newest[:-1]))
            back = walk(lambda c: get_previous_page(logs, limit, c))
            self.assertEqual([e for p in back[::-1] for e in p], logs)

    def test_validation(self):
        for fetch in (get_previous_page, get_page_newest_first, tail_page):
            with self.assertRaises(ValueError):
                fetch(sample(), 0)
            with self.assertRaises(ValueError):
                fetch(sample(), 1, "abc")


class MatchingTests(unittest.TestCase):
    @staticmethod
    def is_error(entry):
        return entry.message == "error"

    def test_example_scan_budget(self):
        first = get_matching_page(sample(), 2, self.is_error, 2)
        self.assertEqual(first.entries, [])
        second = get_matching_page(sample(), 2, self.is_error, 2, first.next_cursor)
        self.assertEqual(ids(second), [3])
        third = get_matching_page(sample(), 2, self.is_error, 2, second.next_cursor)
        self.assertEqual(ids(third), [2])
        self.assertIsNone(third.next_cursor)

    def test_full_page_stops_early(self):
        seen = []

        def spy(entry):
            seen.append(entry.id)
            return self.is_error(entry)

        page = get_matching_page(sample(), 1, spy, 100)
        self.assertEqual(ids(page), [3])
        self.assertEqual(seen, [4, 1, 3])
        self.assertIsNotNone(page.next_cursor)

    def test_walk_examines_each_entry_once(self):
        seen = []

        def spy(entry):
            seen.append(entry.id)
            return self.is_error(entry)

        walk(lambda c: get_matching_page(sample(), 2, spy, 4, c))
        self.assertEqual(seen, [4, 1, 3, 7, 2])

    def test_no_match_at_all(self):
        self.assertEqual(
            tuple(get_matching_page(sample(), 1, lambda e: False, 5)), ([], None))
        self.assertEqual(tuple(get_matching_page([], 1, lambda e: True, 5)), ([], None))

    def test_random_walk(self):
        rng = random.Random(8)
        for _ in range(200):
            logs = random_log(rng, rng.randint(0, 25))
            limit, budget = rng.randint(1, 4), rng.randint(1, 6)
            pages = walk(lambda c: get_matching_page(
                logs, limit, lambda e: e.message == "m1", budget, c))
            self.assertEqual(
                [e for p in pages for e in p], [e for e in logs if e.message == "m1"])
            self.assertTrue(all(len(p) <= limit for p in pages))

    def test_validation(self):
        for limit, budget in ((0, 1), (1, 0), (1, -3)):
            with self.assertRaises(ValueError):
                get_matching_page(sample(), limit, self.is_error, budget)


class ShardTests(unittest.TestCase):
    def test_example(self):
        a, b, c = sample()[::2], sample()[1::2], []
        pages = walk(lambda cur: get_page_from_shards([a, b, c], 2, cur))
        self.assertEqual([[e.id for e in p] for p in pages], [[4, 1], [3, 7], [2]])

    def test_no_shards(self):
        self.assertEqual(tuple(get_page_from_shards([], 2)), ([], None))

    def test_validation(self):
        with self.assertRaises(ValueError):
            get_page_from_shards([sample()], 0)
        with self.assertRaises(ValueError):
            get_page_from_shards([sample()], 1, "abc")

    def test_random_equals_single_log(self):
        rng = random.Random(13)
        for _ in range(200):
            logs = random_log(rng, rng.randint(0, 30))
            shards = [[] for _ in range(rng.randint(1, 5))]
            for entry in logs:
                rng.choice(shards).append(entry)
            limit = rng.randint(1, 6)
            self.assertEqual(
                walk(lambda c: get_page_from_shards(shards, limit, c)),
                walk(lambda c: get_page(logs, limit, c)))


class WithoutIdsTests(unittest.TestCase):
    def test_example_repeated_lines(self):
        logs = [(1, "a"), (2, "b"), (2, "b"), (2, "b"), (3, "c")]
        pages = walk(lambda c: get_page_without_ids(logs, 2, c))
        self.assertEqual(pages, [logs[0:2], logs[2:4], logs[4:5]])

    def test_append_same_timestamp_between_calls(self):
        logs = [(1, "a"), (2, "b"), (2, "c")]
        cursor = get_page_without_ids(logs, 2).next_cursor
        logs.append((2, "d"))
        self.assertEqual(get_page_without_ids(logs, 5, cursor).entries, [(2, "c"), (2, "d")])

    def test_group_trimmed_by_retention(self):
        logs = [(2, "a"), (2, "b"), (2, "c"), (3, "d"), (4, "e")]
        cursor = get_page_without_ids(logs, 3).next_cursor
        self.assertEqual(get_page_without_ids(logs[2:], 5, cursor).entries, logs[3:])

    def test_partly_trimmed_group_keeps_later_timestamps(self):
        # The count is stale after the cut. Only the later timestamps are guaranteed.
        logs = [(2, "a"), (2, "b"), (2, "c"), (3, "d"), (3, "e")]
        cursor = get_page_without_ids(logs, 1).next_cursor
        got = get_page_without_ids(logs[1:], 5, cursor).entries
        self.assertEqual(got[-2:], logs[3:])
        self.assertNotIn(logs[0], got)

    def test_whole_group_at_cursor_trimmed(self):
        logs = [(2, "a"), (2, "b"), (3, "c"), (3, "d")]
        cursor = get_page_without_ids(logs, 1).next_cursor
        self.assertEqual(get_page_without_ids(logs[2:], 5, cursor).entries, logs[2:])

    def test_validation(self):
        logs = [(1, "a"), (1, "b")]
        with self.assertRaises(ValueError):
            get_page_without_ids(logs, 0)
        for cursor in ("abc", cursor_for(sample()[0])):
            with self.assertRaises(ValueError):
                get_page_without_ids(logs, 1, cursor)
        with self.assertRaises(ValueError):
            get_page(sample(), 1, get_page_without_ids(logs, 1).next_cursor)

    def test_forged_counts(self):
        # These texts decode to a count of 0, -1 and -5 in the reference token format.
        for cursor in ('WyJjb3VudCIsMSwwXQ==', 'WyJjb3VudCIsMSwtMV0=', 'WyJjb3VudCIsMSwtNV0='):
            with self.subTest(cursor=cursor), self.assertRaises(ValueError):
                get_page_without_ids([(1, "a"), (1, "b")], 1, cursor)

    def test_random_walk_with_appends(self):
        rng = random.Random(34)
        for _ in range(300):
            logs = sorted((rng.randint(0, 4), rng.choice("ab")) for _ in range(rng.randint(0, 20)))
            limit, got, cursor = rng.randint(1, 5), [], None
            while True:
                page = get_page_without_ids(logs, limit, cursor)
                self.assertLessEqual(len(page.entries), limit)
                got.extend(page.entries)
                cursor = page.next_cursor
                if cursor is None:
                    break
                if rng.random() < 0.3:
                    logs.append((logs[-1][0] + rng.randint(0, 1), "z"))
            self.assertEqual(got, logs)


class SqlTests(unittest.TestCase):
    @staticmethod
    def database(logs):
        connection = sqlite3.connect(":memory:")
        connection.execute(
            "CREATE TABLE logs (timestamp INTEGER, id INTEGER, message TEXT, "
            "PRIMARY KEY (timestamp, id))")
        connection.executemany("INSERT INTO logs VALUES (?, ?, ?)", logs)
        return connection

    def test_same_pages_as_memory(self):
        rng = random.Random(55)
        for _ in range(40):
            logs = random_log(rng, rng.randint(0, 25))
            shuffled = rng.sample(logs, len(logs))
            connection = self.database(shuffled)
            limit = rng.randint(1, 6)
            self.assertEqual(
                walk(lambda c: get_page_sql(connection, limit, c)),
                walk(lambda c: get_page(logs, limit, c)))
            connection.close()

    def test_limit_far_above_the_table_size(self):
        connection = self.database(sample())
        for limit in (2**63 - 2, 2**63 - 1, 2**63, 10**30):
            with self.subTest(limit=limit):
                self.assertEqual(tuple(get_page_sql(connection, limit)), (sample(), None))
                self.assertEqual(tuple(get_page(sample(), limit)), (sample(), None))
        connection.close()

    def test_entry_at_cursor_deleted(self):
        connection = self.database(sample())
        cursor = get_page_sql(connection, 2).next_cursor
        connection.execute("DELETE FROM logs WHERE id = 1")
        self.assertEqual(ids(get_page_sql(connection, 2, cursor)), [3, 7])
        connection.close()

    def test_validation(self):
        connection = self.database(sample())
        huge = cursor_for(LogEntry(10**30, 1, ""))
        for limit, cursor in ((0, None), (1, "abc"), (1, huge)):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                get_page_sql(connection, limit, cursor)
        connection.close()


if __name__ == "__main__":
    unittest.main()
