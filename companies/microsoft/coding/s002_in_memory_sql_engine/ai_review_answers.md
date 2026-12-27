# s002 AI review card, answers

`ai_candidate.py` has three planted bugs. The existing tests catch two of them. The line numbers refer to the original file.

| Bug | Function | Line | Caught by an existing test |
|---|---|---|---|
| 1 | `InMemoryDB._sort` | 379 to 381 | yes |
| 2 | `InMemoryDB.update` | 297 to 300 | yes |
| 3 | `InMemoryDB._sort` | 371 | no |

**Bug 1:** `_sort`, lines 379 to 381, sorts in ascending order and then reverses the list for `DESC`.

- **What is wrong:** Rows that tie must keep their insertion order for `DESC` too. `rows.reverse()` also reverses the tied rows. The damage spreads to queries with several keys, because each pass must keep the order that the earlier passes made. With `[("age", "DESC"), ("name", "ASC")]`, people of the same age come out with their names in descending order.
- **Minimal input:** `InMemoryDB("name,k\na,1\nb,1").select(["name"], order_by=[("k", "DESC")])` returns the names b, a. The right output is a, b.
- **Caught by:** `test_ties_keep_insertion_order_in_both_directions`, `test_two_keys` and `test_against_the_slow_version`.
- **Fix:**

```diff
-            rows.sort(key=sort_key)
-            if direction == "DESC":
-                rows.reverse()
+            rows.sort(key=sort_key, reverse=direction == "DESC")
```

- **Why an LLM makes this mistake:** "Sort, then reverse" is a common way to write a descending sort, and it gives the same result when no keys tie. The nearby comment about a stable sort is true for the sort alone, so the code looks as if ties were already handled.

**Bug 2:** `update`, lines 297 to 300, tests a row and writes to it in the same loop.

- **What is wrong:** The assumptions say that the table is unchanged when `update` raises an error. A type mismatch can appear in a late row, after the loop has already changed earlier rows. The caller then gets a `TypeError` and a table that is only partly updated. `delete` is safe, because it builds the whole new list before it assigns it.
- **Minimal input:** Load `db = InMemoryDB("v\n5\nabc")` and call `db.update({"v": 1}, where=[("v", ">", 0)])`. The call raises `TypeError`, which is right. Then `db.select(["v"])` returns `[{"v": 1}, {"v": "abc"}]`, and the right output is `[{"v": 5}, {"v": "abc"}]`.
- **Caught by:** `test_failed_change_leaves_the_table_alone`.
- **Fix:**

```diff
-        updated = 0
-        for row in self._rows:
-            if matches(row):
-                row.update(values)
-                updated += 1
-        return updated
+        matched = [row for row in self._rows if matches(row)]
+        for row in matched:
+            row.update(values)
+        return len(matched)
```

- **Why an LLM makes this mistake:** One loop that tests, writes and counts is the most common form of an update, and it saves a list. The model checks the new values before the loop, so the method seems fully validated. The filter can still raise an error inside the loop, and that is easy to forget.

**Bug 3:** `_sort`, line 371, passes the filtered rows to `_is_numeric`.

- **What is wrong:** The assumptions say that the whole table column decides whether a column sorts as numbers or as text. Here only the rows that pass the filter decide. The same `ORDER BY` can then switch between number order and text order when the `where` changes. `aggregate` passes `self._rows`, so `MIN` and `MAX` follow the rule, and `select` can disagree with them.
- **Minimal input:** Load the table below, and call `select(["v"], where=[("keep", "==", 1)], order_by=[("v", "ASC")])`. The code returns `"10"`, `"9"`, and the right output is `"9"`, `"10"`. The cell `5` makes the column numeric, although the filter removes its row.

```text
v,keep
"10",1
"9",1
5,0
```

- **Two related failures:** In an untyped table, the opposite happens. If the filter removes the only text cell, the code sorts by number where the rule asks for text order. In a typed table with the rows `5,0` and `abc,1`, the same query must raise `TypeError`, but the code returns `abc`.
- **Caught by:** silent: no existing test catches it. The tests for numbers and text sort without a filter. The random test never puts numbers and numeric text in the same column.
- **Fix:**

```diff
-            numeric = self._is_numeric(column, rows)
+            numeric = self._is_numeric(column, self._rows)
```

- **Test that catches it:** Add this method to `OrderTest`.

```python
    def test_whole_column_decides_the_order_after_a_filter(self):
        typed = InMemoryDB('v,keep\n"10",1\n"9",1\n5,0\n')
        self.assertEqual(typed.select(["v"], [("keep", "==", 1)], [("v", "ASC")]),
                         [{"v": "9"}, {"v": "10"}])
        untyped = InMemoryDB("v,keep\nabc,0\n10,1\n9,1\n", typed=False)
        self.assertEqual(untyped.select(["v"], [("keep", "==", 1)], [("v", "ASC")]),
                         [{"v": "10"}, {"v": "9"}])
        mixed = InMemoryDB("v,keep\n5,0\nabc,1\n")
        with self.assertRaises(TypeError):
            mixed.select(["v"], [("keep", "==", 1)], [("v", "ASC")])
```

- **Why an LLM makes this mistake:** The helper takes a list of rows, and `rows` is the variable at hand inside `_sort`. Looking only at the rows that will be sorted also seems natural and cheaper. The rule about the whole column is one sentence in the assumptions, and no example shows it.

**Lines that look wrong but are right:**

- `matches` calls `all` on a list, so it never stops early. That is needed, because every condition must be checked on every row.
- The parser skips a row that holds one unquoted empty cell. That is the rule for blank lines, and a row with one empty text value is written as `""`.
- `None` sorts first for `DESC`. That is right, because it counts as larger than every value.
- `_to_number` returns `None` for `1e999`. A value that overflows a `float` must stay text.

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

| Points | What the candidate did for one bug |
|---|---|
| 1 | Found the line and said what is wrong. |
| 1 | Proved it with a small input, the wrong output and the right output. |
| 1 | Fixed it with a small change that breaks nothing else. |

- **8 to 9 points:** This is a strong result. The candidate found the silent bug by comparing the code with the assumptions.
- **5 to 7 points:** This is a pass. The usual gap is Bug 3, because the test run gives no sign of it.
- **0 to 4 points:** This is not a pass yet. Practice reading each method against its assumptions before you run the tests.
- **Bonus:** Add 1 point for a working test that catches Bug 3.
- **Penalty:** Take away 1 point for each correct line that the candidate reports as a bug without a failing input.
