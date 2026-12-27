import base64
import json
import random
import sqlite3
import unittest

from solution import (
    InMemoryTransactionHistory,
    InvalidCursorError,
    SqlTransactionHistory,
    Transaction,
    TransactionFilter,
    list_transactions,
)

# (time, id, user_id, currency, amount): the 15 rows from the source.
ROWS = [
    (1, 11, 1, 1, 10), (2, 12, 1, 3, 11), (3, 13, 2, 2, -10), (4, 14, 2, 2, 12),
    (5, 15, 1, 1, 10), (6, 16, 1, 2, 13), (7, 17, 1, 2, 13), (8, 18, 1, 2, 10),
    (9, 19, 1, 1, 15), (10, 20, 1, 1, 15), (10, 21, 1, 1, 16), (11, 22, 1, 1, 5),
    (11, 23, 1, 2, 5), (12, 24, 1, 2, 6), (13, 25, 1, 1, 10),
]
ALL_IDS = list(range(11, 26))
MAX_PAGE_SIZE = 100  # from the assumptions in question.md
INT64_MIN, INT64_MAX = -(2**63), 2**63 - 1


def make(rows):
    return [Transaction(*row) for row in rows]


def ids(items):
    return [row.id for row in items]


def brute(rows, start=None, end=None, user=None, currency=None, newest_first=False):
    """Expected ids, computed from plain tuples without the solution."""
    kept = []
    for time, row_id, row_user, row_currency, _ in rows:
        if start is not None and time < start:
            continue
        if end is not None and time >= end:
            continue
        if user is not None and row_user != user:
            continue
        if currency is not None and row_currency != currency:
            continue
        kept.append((time, row_id))
    kept.sort()
    if newest_first:
        kept.reverse()
    return [row_id for _, row_id in kept]


class ListTransactionsTest(unittest.TestCase):
    def test_no_filter_returns_everything(self):
        self.assertEqual(list_transactions(make(ROWS)), make(ROWS))

    def test_each_filter_alone(self):
        rows = make(ROWS)
        self.assertEqual(ids(list_transactions(rows, TransactionFilter(user_id=2))), [13, 14])
        self.assertEqual(ids(list_transactions(rows, TransactionFilter(currency=3))), [12])
        self.assertEqual(
            ids(list_transactions(rows, TransactionFilter(start_time=11))), [22, 23, 24, 25]
        )
        self.assertEqual(ids(list_transactions(rows, TransactionFilter(end_time=3))), [11, 12])

    def test_combined_filter(self):
        where = TransactionFilter(start_time=5, end_time=11, user_id=1, currency=1)
        self.assertEqual(ids(list_transactions(make(ROWS), where)), [15, 19, 20, 21])

    def test_time_range_keeps_start_and_drops_end(self):
        where = TransactionFilter(start_time=10, end_time=12)
        self.assertEqual(ids(list_transactions(make(ROWS), where)), [20, 21, 22, 23])

    def test_zero_length_range_is_empty(self):
        where = TransactionFilter(start_time=10, end_time=10)
        self.assertEqual(list_transactions(make(ROWS), where), [])

    def test_unsorted_input_and_newest_first(self):
        rows = make(ROWS[::-1])
        self.assertEqual(ids(list_transactions(rows)), ALL_IDS)
        self.assertEqual(ids(list_transactions(rows, newest_first=True)), ALL_IDS[::-1])

    def test_zero_is_a_real_time_bound(self):
        rows = make([(-1, 1, 1, 1, 5), (0, 2, 1, 1, 5), (1, 3, 1, 1, 5)])
        self.assertEqual(ids(list_transactions(rows, TransactionFilter(start_time=0))), [2, 3])
        self.assertEqual(ids(list_transactions(rows, TransactionFilter(end_time=0))), [1])


class ValidationTest(unittest.TestCase):
    def test_bad_transactions(self):
        for bad in [
            (1, 0, 1, 1, 5), (1, -1, 1, 1, 5), (1, 1, 0, 1, 5), (1, 1, 1, -2, 5),
            ("1", 1, 1, 1, 5), (1, True, 1, 1, 5), (1, 1, 1, 1, 0.5), (2**63, 1, 1, 1, 5),
        ]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                Transaction(*bad)

    def test_bad_filters(self):
        for bad in [
            {"start_time": 5, "end_time": 4}, {"user_id": 0}, {"user_id": -1},
            {"currency": 0}, {"currency": "1"}, {"start_time": 1.5}, {"end_time": False},
        ]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                TransactionFilter(**bad)


class HistoryContract:
    """Every backend must pass these tests."""

    def build(self, rows=()):
        raise NotImplementedError

    def walk(self, history, where, limit, newest_first=False):
        """Follow next_cursor to the end and return the pages."""
        pages = [history.page_by_cursor(where, limit, newest_first=newest_first)]
        while pages[-1].next_cursor is not None:
            self.assertLess(len(pages), 1000, "paging does not end")
            pages.append(
                history.page_by_cursor(
                    where, limit, after=pages[-1].next_cursor, newest_first=newest_first
                )
            )
        return pages

    # Offset pages

    def test_offset_pages(self):
        history = self.build(ROWS)
        where = TransactionFilter(user_id=1, currency=1)
        first = history.page_by_offset(where, limit=3)
        self.assertEqual(ids(first.items), [11, 15, 19])
        self.assertEqual((first.offset, first.limit, first.total), (0, 3, 7))
        self.assertEqual(ids(history.page_by_offset(where, 3, 3).items), [20, 21, 22])
        self.assertEqual(ids(history.page_by_offset(where, 3, 6).items), [25])
        for past_end in (7, 8, 1000):
            page = history.page_by_offset(where, 3, past_end)
            self.assertEqual((page.items, page.total), ((), 7))

    def test_offset_newest_first(self):
        history = self.build(ROWS)
        self.assertEqual(
            ids(history.page_by_offset(limit=4, offset=2, newest_first=True).items),
            [23, 22, 21, 20],
        )
        last = history.page_by_offset(limit=4, offset=13, newest_first=True)
        self.assertEqual(ids(last.items), [12, 11])
        self.assertEqual(
            history.page_by_offset(limit=4, offset=99, newest_first=True).items, ()
        )

    # Cursor pages

    def test_cursor_forward_and_backward(self):
        history = self.build(ROWS)
        where = TransactionFilter(user_id=1, currency=1)
        one = history.page_by_cursor(where, 3)
        self.assertEqual(ids(one.items), [11, 15, 19])
        self.assertIsNone(one.prev_cursor)
        two = history.page_by_cursor(where, 3, after=one.next_cursor)
        self.assertEqual(ids(two.items), [20, 21, 22])
        three = history.page_by_cursor(where, 3, after=two.next_cursor)
        self.assertEqual(ids(three.items), [25])
        self.assertIsNone(three.next_cursor)
        self.assertEqual(history.page_by_cursor(where, 3, before=three.prev_cursor), two)
        self.assertEqual(history.page_by_cursor(where, 3, before=two.prev_cursor), one)

    def test_page_boundary_between_equal_times(self):
        history = self.build(ROWS)
        where = TransactionFilter(start_time=10, end_time=12)
        self.assertEqual(
            [ids(p.items) for p in self.walk(history, where, 1)], [[20], [21], [22], [23]]
        )
        self.assertEqual(
            [ids(p.items) for p in self.walk(history, where, 1, True)],
            [[23], [22], [21], [20]],
        )

    def test_exact_multiple_has_no_empty_last_page(self):
        pages = self.walk(self.build(ROWS), TransactionFilter(), 5)
        self.assertEqual([len(p.items) for p in pages], [5, 5, 5])

    def test_one_page_has_no_cursors(self):
        page = self.build(ROWS).page_by_cursor(limit=15)
        self.assertEqual(ids(page.items), ALL_IDS)
        self.assertIsNone(page.next_cursor)
        self.assertIsNone(page.prev_cursor)

    def test_short_first_page_when_going_back_with_a_new_limit(self):
        history = self.build(ROWS)
        first = history.page_by_cursor(limit=2)
        second = history.page_by_cursor(limit=2, after=first.next_cursor)
        back = history.page_by_cursor(limit=5, before=second.prev_cursor)
        self.assertEqual(ids(back.items), [11, 12])
        self.assertIsNone(back.prev_cursor)
        self.assertEqual(back.next_cursor, first.next_cursor)

    def test_empty_results(self):
        for history in (self.build(), self.build(ROWS)):
            where = TransactionFilter(user_id=999)
            page = history.page_by_cursor(where, 5)
            self.assertEqual((page.items, page.next_cursor, page.prev_cursor), ((), None, None))
            self.assertEqual(history.page_by_offset(where, 5).total, 0)
        zero = TransactionFilter(start_time=10, end_time=10)
        self.assertEqual(self.build(ROWS).page_by_cursor(zero, 5).items, ())
        self.assertEqual(self.build(ROWS).page_by_offset(zero, 5).total, 0)

    def test_nothing_beyond_the_cursor_gives_an_empty_page(self):
        history = self.build([(1, 1, 1, 1, 5), (2, 2, 1, 1, 5)])
        last = self.walk(history, TransactionFilter(), 1)[-1]
        # prev_cursor points at the last row, and no row follows that row.
        page = history.page_by_cursor(limit=1, after=last.prev_cursor)
        self.assertEqual((page.items, page.next_cursor, page.prev_cursor), ((), None, None))

    # New rows between two requests

    def test_new_row_shifts_offset_pages_but_not_cursor_pages(self):
        history = self.build(ROWS)
        by_offset = ids(history.page_by_offset(limit=3, newest_first=True).items)
        by_cursor = history.page_by_cursor(limit=3, newest_first=True)
        self.assertEqual(by_offset, [25, 24, 23])
        self.assertEqual(ids(by_cursor.items), [25, 24, 23])
        history.add(Transaction(14, 26, 1, 1, 7))
        self.assertEqual(
            ids(history.page_by_offset(limit=3, offset=3, newest_first=True).items),
            [23, 22, 21],  # 23 is shown a second time
        )
        following = history.page_by_cursor(
            limit=3, after=by_cursor.next_cursor, newest_first=True
        )
        self.assertEqual(ids(following.items), [22, 21, 20])

    def test_late_row_beyond_the_cursor_is_seen(self):
        history = self.build([(1, 1, 1, 1, 5), (5, 5, 1, 1, 5), (9, 9, 1, 1, 5)])
        first = history.page_by_cursor(limit=1)
        history.add(Transaction(3, 30, 1, 1, 5))
        self.assertEqual(
            ids(history.page_by_cursor(limit=1, after=first.next_cursor).items), [30]
        )

    def test_rows_that_arrive_ahead_of_the_page_open_the_way_back(self):
        history = self.build([(5, 5, 1, 1, 5), (6, 6, 1, 1, 5), (7, 7, 1, 1, 5)])
        first = history.page_by_cursor(limit=1)
        self.assertIsNone(first.prev_cursor)
        history.add(Transaction(5, 4, 1, 1, 5))  # the same time, but a smaller id
        history.add(Transaction(5, 8, 1, 1, 5))  # the same time, but a larger id
        second = history.page_by_cursor(limit=1, after=first.next_cursor)
        self.assertEqual(ids(second.items), [8])
        back = history.page_by_cursor(limit=2, before=second.prev_cursor)
        self.assertEqual(ids(back.items), [4, 5])
        self.assertIsNone(back.prev_cursor)

    def test_extreme_64_bit_values(self):
        rows = [
            (INT64_MIN, INT64_MAX, 1, 1, INT64_MIN), (INT64_MIN, 1, 1, 1, 0),
            (INT64_MAX, INT64_MAX - 1, INT64_MAX, 1, INT64_MAX), (INT64_MAX, 2, 1, 1, 0),
        ]
        history = self.build(rows)
        full = TransactionFilter(start_time=INT64_MIN)
        for newest_first in (False, True):
            pages = self.walk(history, full, 1, newest_first)
            self.assertEqual(
                [ids(p.items)[0] for p in pages],
                brute(rows, INT64_MIN, newest_first=newest_first),
            )
        self.assertEqual(
            ids(history.page_by_cursor(TransactionFilter(end_time=INT64_MAX)).items),
            [1, INT64_MAX],
        )
        self.assertEqual(history.page_by_offset(offset=INT64_MAX).items, ())

    # Bad requests

    def test_duplicate_id_changes_nothing(self):
        history = self.build(ROWS)
        with self.assertRaises(ValueError):
            history.add(Transaction(99, 11, 5, 5, 5))
        self.assertEqual(ids(history.page_by_cursor(limit=100).items), ALL_IDS)
        self.assertEqual(history.page_by_offset(TransactionFilter(user_id=5)).total, 0)
        with self.assertRaises(ValueError):
            self.build([ROWS[0], ROWS[0]])

    def test_limit_and_offset_limits(self):
        history = self.build(ROWS)
        self.assertEqual(len(history.page_by_cursor(limit=MAX_PAGE_SIZE).items), 15)
        self.assertEqual(len(history.page_by_offset(limit=MAX_PAGE_SIZE).items), 15)
        for bad in (0, -1, MAX_PAGE_SIZE + 1, True, 2.0, "3"):
            with self.subTest(limit=bad):
                with self.assertRaises(ValueError):
                    history.page_by_cursor(limit=bad)
                with self.assertRaises(ValueError):
                    history.page_by_offset(limit=bad)
        for bad in (-1, True, 1.0):
            with self.subTest(offset=bad), self.assertRaises(ValueError):
                history.page_by_offset(offset=bad)

    def test_bad_cursors(self):
        history = self.build(ROWS)
        token = history.page_by_cursor(limit=3).next_cursor
        bad_tokens = [
            "", "abc", "!!!!", "\u00e9", token + "\n", token[:-4], token + token, 7,
            base64.urlsafe_b64encode(b"{}").decode(),
            base64.urlsafe_b64encode(b"[1,2]").decode(),
            base64.urlsafe_b64encode(b"\xff\xfe").decode(),
            base64.urlsafe_b64encode(b"[" * 200_000).decode(),
        ]
        for bad in bad_tokens:
            with self.subTest(token=str(bad)[:20]):
                with self.assertRaises(InvalidCursorError):
                    history.page_by_cursor(limit=3, after=bad)
                with self.assertRaises(InvalidCursorError):
                    history.page_by_cursor(limit=3, before=bad)

    def test_cursor_is_tied_to_its_query_but_not_to_the_limit(self):
        history = self.build(ROWS)
        token = history.page_by_cursor(limit=3).next_cursor
        for other in (
            TransactionFilter(user_id=1), TransactionFilter(currency=1),
            TransactionFilter(start_time=1), TransactionFilter(end_time=99),
        ):
            with self.subTest(other=other), self.assertRaises(InvalidCursorError):
                history.page_by_cursor(other, 3, after=token)
        with self.assertRaises(InvalidCursorError):
            history.page_by_cursor(limit=3, after=token, newest_first=True)
        self.assertEqual(ids(history.page_by_cursor(limit=2, after=token).items), [14, 15])

    def test_forged_position_cannot_leave_the_time_range(self):
        # The cursor is not signed, so a client can write any position into it. This test
        # relies on the reference format: base64 of a JSON list that ends in time and id.
        history = self.build(ROWS)
        where = TransactionFilter(start_time=5, end_time=11)
        fields = json.loads(base64.urlsafe_b64decode(history.page_by_cursor(where, 1).next_cursor))

        def forged(time):
            raw = json.dumps(fields[:-2] + [time, 1], separators=(",", ":"))
            return base64.urlsafe_b64encode(raw.encode()).decode()

        late, early = forged(13), forged(1)
        self.assertEqual(ids(history.page_by_cursor(where, 2, before=late).items), [20, 21])
        self.assertEqual(history.page_by_cursor(where, 2, after=late).items, ())
        self.assertEqual(ids(history.page_by_cursor(where, 2, after=early).items), [15, 16])
        self.assertEqual(history.page_by_cursor(where, 2, before=early).items, ())
        edge = forged(11)  # exactly the excluded end
        self.assertEqual(ids(history.page_by_cursor(where, 2, before=edge).items), [20, 21])

    def test_both_cursors_are_rejected(self):
        history = self.build(ROWS)
        token = history.page_by_cursor(limit=3).next_cursor
        with self.assertRaises(ValueError):
            history.page_by_cursor(limit=3, after=token, before=token)

    # Randomized comparison

    def test_random_against_brute_force(self):
        rng = random.Random(1001)
        for _ in range(120):
            size = rng.randrange(0, 30)
            rows = [
                (rng.randint(-3, 6), row_id, rng.randint(1, 3), rng.randint(1, 3), rng.randint(-9, 9))
                for row_id in rng.sample(range(1, 200), size)
            ]
            half = size // 2
            history = self.build(rows[:half])
            for row in rows[half:]:
                history.add(Transaction(*row))
            for _ in range(5):
                start, end = sorted((rng.randint(-4, 8), rng.randint(-4, 8)))
                start = rng.choice([None, start])
                end = rng.choice([None, end])
                user = rng.choice([None, 1, 2, 3, 4])
                currency = rng.choice([None, 1, 2, 3, 4])
                newest = rng.random() < 0.5
                limit = rng.randint(1, 7)
                where = TransactionFilter(start, end, user, currency)
                expected = brute(rows, start, end, user, currency, newest)
                chunks = [expected[i : i + limit] for i in range(0, len(expected), limit)] or [[]]

                self.assertEqual(ids(list_transactions(make(rows), where, newest)), expected)

                pages = self.walk(history, where, limit, newest)
                self.assertEqual([ids(p.items) for p in pages], chunks)
                self.assertIsNone(pages[0].prev_cursor)
                for i in range(len(pages) - 1, 0, -1):
                    back = history.page_by_cursor(
                        where, limit, before=pages[i].prev_cursor, newest_first=newest
                    )
                    self.assertEqual(back, pages[i - 1])

                offset = rng.randint(0, len(expected) + 2)
                page = history.page_by_offset(where, limit, offset, newest)
                self.assertEqual(ids(page.items), expected[offset : offset + limit])
                self.assertEqual(page.total, len(expected))


class InMemoryHistoryTest(HistoryContract, unittest.TestCase):
    def build(self, rows=()):
        return InMemoryTransactionHistory(make(rows))


class SqlHistoryTest(HistoryContract, unittest.TestCase):
    def build(self, rows=()):
        connection = sqlite3.connect(":memory:")
        self.addCleanup(connection.close)
        return SqlTransactionHistory(connection, make(rows))

    def test_rows_survive_a_second_open(self):
        connection = sqlite3.connect(":memory:")
        self.addCleanup(connection.close)
        SqlTransactionHistory(connection, make(ROWS))
        again = SqlTransactionHistory(connection)
        self.assertEqual(ids(again.page_by_cursor(limit=100).items), ALL_IDS)

    def test_a_failed_load_stores_nothing(self):
        connection = sqlite3.connect(":memory:")
        self.addCleanup(connection.close)
        with self.assertRaises(ValueError):
            SqlTransactionHistory(connection, make([ROWS[0], ROWS[1], ROWS[0]]))
        self.assertEqual(SqlTransactionHistory(connection).page_by_offset().total, 0)


if __name__ == "__main__":
    unittest.main()
