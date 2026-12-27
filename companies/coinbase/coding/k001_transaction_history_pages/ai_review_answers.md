# k001 AI review answers

This is the answer key for `ai_candidate.py`. Line numbers refer to the original file. Read it only after your own attempt.

The tests in `HistoryContract` run once for each backend, so one bug can fail the same test twice.

**Bug 1:** `TransactionHistory.page_by_cursor`, lines 251 and 254. A full page always claims that more records exist.

- **What is wrong:** The code reads exactly `limit` rows and treats a full page as proof of another page. When the last page is exactly full, `next_cursor` is set although no later record exists. The client then fetches an empty page. On a backward page the same mistake sets `prev_cursor` on the first page. The assumption "Ends of the list" requires `None` in both cases.
- **Minimal input:**

```python
history = InMemoryTransactionHistory([
    Transaction(1, 1, 1, 1, 5),
    Transaction(2, 2, 1, 1, 5),
])
history.page_by_cursor(limit=2).next_cursor
```

- **Wrong output:** `"WzEsMCxbXSwyLDJd"`, and the page after that cursor is empty.
- **Right output:** `None`
- **Caught by:** `test_exact_multiple_has_no_empty_last_page` and `test_one_page_has_no_cursors` are the direct tests. With only this bug left, 8 test methods fail on each of the two backends. `test_cursor_forward_and_backward` shows the backward case.
- **Fix:**

```diff
-        found = self._fetch(where, descending, limit, above=above, below=below)
+        found = self._fetch(where, descending, limit + 1, above=above, below=below)
         if not found:
             return CursorPage((), None, None)
-        more_ahead = len(found) == limit
+        more_ahead = len(found) > limit
+        found = found[:limit]
```

- **Why an LLM makes this mistake:** The check `len(page) == limit` appears in many paging examples, and it is right whenever the last page is short. The mistake shows only when the number of matches is an exact multiple of the page size.

**Bug 2:** `SqlTransactionHistory._fetch`, line 424. Records at one time come out in the wrong id order when the walk is descending.

- **What is wrong:** In SQL, a direction applies only to the column in front of it. `ORDER BY time DESC, id` therefore sorts the ids upward. The assumption "Order" says that `newest_first` also reverses the ids at one time. The cursor condition compares `(time, id)` in full, so the wrong order also makes cursor paging skip records. Oldest-first paging is affected too, because a backward page walks in descending order.
- **Minimal input:**

```python
history = SqlTransactionHistory(sqlite3.connect(":memory:"), [
    Transaction(10, 20, 1, 1, 15),
    Transaction(10, 21, 1, 1, 16),
])
[row.id for row in history.page_by_offset(newest_first=True).items]
```

- **Wrong output:** `[20, 21]`
- **Right output:** `[21, 20]`
- **Effect on cursors:** With `limit=1` and `newest_first=True`, the first page holds record 20. The page after it is empty, so record 21 is never shown.
- **Caught by:** `test_offset_newest_first` and `test_page_boundary_between_equal_times` are the direct tests. With only this bug left, 8 test methods fail, and all of them are in `SqlHistoryTest`. The in-memory backend is correct.
- **Fix:**

```diff
-            f" ORDER BY time {direction}, id LIMIT ? OFFSET ?",
+            f" ORDER BY time {direction}, id {direction} LIMIT ? OFFSET ?",
```

- **Why an LLM makes this mistake:** The line reads like "sort by time and id in this direction". The model remembers to add the tie-break field but forgets that each field needs its own direction. The ascending case works, because `ASC` is the default.

**Bug 3:** `_encode_cursor`, line 146. Two different filters can produce the same cursor.

- **What is wrong:** The cursor stores only the values of the conditions that are present, without saying which condition each value belongs to. A filter on user 1 and a filter on currency 1 both become `[1]`. A start time and an end time with the same value collide in the same way. `_decode_cursor` builds the token again and compares, so it accepts a cursor from the other query. The assumptions "Cursor format" and "Invalid cursor" require `InvalidCursorError`.
- **Minimal input:**

```python
history = InMemoryTransactionHistory([
    Transaction(1, 1, 1, 1, 5),
    Transaction(2, 2, 1, 1, 5),
    Transaction(3, 3, 2, 1, 5),
])
token = history.page_by_cursor(TransactionFilter(user_id=1), limit=1).next_cursor
page = history.page_by_cursor(TransactionFilter(currency=1), limit=5, after=token)
[row.id for row in page.items]
```

- **Wrong output:** `[2, 3]`
- **Right output:** `InvalidCursorError`
- **Caught by:** silent: no existing test catches it. `test_cursor_is_tied_to_its_query_but_not_to_the_limit` takes its cursor from a request with no filter. The stored list is then empty, and it differs from the list of every other filter in that test. When bugs 1 and 2 are fixed and this one stays, all 51 tests pass.
- **Fix:**

```diff
     fields = [
         _CURSOR_VERSION,
         int(newest_first),
-        [value for value in conditions if value is not None],
+        list(conditions),
         *key,
     ]
```

- **Why an LLM makes this mistake:** Dropping absent values looks like a tidy way to keep the token short. The same pattern is safe for a dictionary, where each value keeps its name. In a list the position carries the meaning, so removing the `None` values destroys it.
- **Missing test:** Add this method to `HistoryContract`. It fails on both backends of the candidate and passes after the fix.

```python
def test_cursor_is_rejected_when_the_same_value_moves_to_another_condition(self):
    history = self.build(ROWS)
    for issued, other in (
        (TransactionFilter(user_id=1), TransactionFilter(currency=1)),
        (TransactionFilter(start_time=5), TransactionFilter(end_time=5)),
        (TransactionFilter(start_time=1, user_id=2), TransactionFilter(end_time=1, currency=2)),
    ):
        token = history.page_by_cursor(issued, 1).next_cursor
        self.assertIsNotNone(token)
        with self.subTest(issued=issued, other=other):
            with self.assertRaises(InvalidCursorError):
                history.page_by_cursor(other, 1, after=token)
```

**Scoring:** There are 3 bugs. Give each bug up to 3 points, for a total of 9.

- Give 1 point for naming the function and the reason for the error.
- Give 1 point for a failing input with both the wrong and the right output.
- Give 1 point for a correct small fix, together with the name of the test that catches it or a new test.

| Points | Meaning |
|---|---|
| 8 to 9 | This is a strong review. You found the silent bug and proved it. |
| 6 to 7 | This is a solid review. You handled both bugs that the tests show, and you may have seen the third. |
| 3 to 5 | You relied on the test output. Practice reading the code against the assumptions first. |
| 0 to 2 | Work through the reference solution again, and then repeat the card. |

Take away 1 point for each reported problem that is not a real bug and that you did not test. A comment on style is fine when you label it as style.
