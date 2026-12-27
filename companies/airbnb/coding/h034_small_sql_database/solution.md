# h034: Solution

**Clarifying questions:** The source says that these questions carry most of the grade, so spend about five minutes on them. Offer a default with each question.
1. Do I receive SQL text or method calls? I would start with method calls and add a parser if time allows.
2. Do columns have types, and does an insert check them? I would support `INT`, `FLOAT` and `TEXT`, and I would reject a value that does not fit.
3. Can a value be missing? I would allow `None` and follow the SQL rule that a comparison with it is unknown.
4. Which operators do you need, and do conditions join with `AND` only? I would start with a list joined by `AND`, and I would keep room for `OR` and `NOT`.
5. What should `select` return, and in which order? I would return tuples in insertion order.
6. Should a bad name or type raise an error? I would raise one before I touch any data.
7. Do you need updates, deletes, joins, sorting or several threads? I would leave them out of the first version.
8. How large are the tables, and which filters are common? The answer decides whether an index is worth its cost.

**Brute force:** Store each row as a dict, and interpret the filter again for every row. With $n$ rows and $p$ conditions, a query costs $O(np)$, and it repeats every name lookup and type check $n$ times. It has a worse problem too. An error appears only when some row reaches the bad condition, so a typo stays hidden on an empty table.

**Optimal approach:** Split a query into two steps, which are checking and scanning.

1. **Schema:** Each table keeps its column names, its types, and a map from name to position. Rows are tuples in table order.
2. **Insert:** Build and check the complete row first, and store it only at the end. A failed insert therefore changes nothing.
3. **Check the filter once:** `_compile` resolves each column to a position, checks the operator and the literal, and returns a small function of a row. All errors surface here, before any row is read.
4. **Scan:** Run that function on each row, and keep the row only when the answer is `True`. Then pick the requested positions.

The key insight is that a condition has three possible answers. They are true, false and unknown, and the code uses `True`, `False` and `None` for them. If a missing city simply gave `False`, then `NOT city = 'Paris'` would return the row without a city, and SQL does not do that.

**Why it is optimal:** Suppose that there is no index and that a query skips one row. Change that row between a match and a non-match. The query sees no difference, so it gives the same answer in both cases, and one of them is wrong. A correct scan must therefore read all $n$ rows. The result itself holds $mk$ values for $m$ matches and $k$ columns, so writing it takes $\Omega(mk)$ time. An index avoids the scan because it does the work at insert time.

**Complexity:** Let $c$ be the number of columns in the table and $i$ the number of indexes on it. Hash operations are expected constant time, and each value counts as one unit.

| Operation | Time |
|---|---|
| `create_table` | $O(c)$ |
| `insert` | $O(c + i)$ |
| `select` without an index | $O(np + mk)$ |
| `select` with an index | $O(bp + mk)$, where $b$ is the number of rows in the chosen bucket |
| `create_index` | $O(n)$ |
| `execute` | the cost of the method, plus $O(L)$ to read $L$ characters |

The tables take $O(nc)$ space, and each index adds $O(n)$.

**Variants:**

1. **Nested conditions:** `_compile` calls itself on each part. `AND` stops at the first `False`, `OR` stops at the first `True`, and `NOT` leaves unknown alone. The depth limit of 100 keeps the recursion well below Python's default limit of 1000 frames.
2. **SQL text:** A tokenizer splits the text into words, numbers, strings and symbols. A recursive descent parser then has one method for each precedence level. `either` handles `OR`, `both` handles `AND`, and `single` handles `NOT`, brackets and one comparison. The parser builds the same nested tuples as variant 1, so it needs no second evaluator.
3. **Repeated equality filters:** A hash index maps each value of a column to the rows that hold it. An index can serve a condition only when every result must meet that condition. The code therefore looks only at the conditions joined by the top `AND`. It takes the smallest bucket and still runs the full filter on it. A bucket keeps insertion order, so the result order does not change.

The tests run random SQL text through this class and through `sqlite3`, and the results must agree. These are some of the ways in which PostgreSQL differs from this class:
- It folds unquoted names to lower case, while this class keeps their case.
- It compares text by the collation of the database, so its order can differ from Python's.
- Its `INT` has 32 bits, while a Python `int` has no fixed size.
- It promises no row order without `ORDER BY`.

SQLite treats names as case-insensitive, and by default it accepts a value of the wrong type.

**Follow-ups:**

1. **`ORDER BY` and `LIMIT`:** Filter first, sort the matches, and then drop the columns that were not requested. The sort column may be missing from the output, so the projection comes last. Sorting costs $O(m \log m)$. With `LIMIT` $l$, a heap of size $l$ costs $O(m \log l)$. I would also agree on where missing values go, because databases differ on that.
2. **`UPDATE` and `DELETE`:** Give every row a stable id, keep the rows in a dict from id to row, and let each index bucket hold ids. An update finds all matching ids first, checks the new values, and then moves each id between buckets. Finding the matches first matters, because a write could otherwise change which rows match. An id that moves into a bucket late breaks insertion order there, so sort the candidate ids before the scan.
3. **Range filters:** A hash index does not keep values in order. Use a sorted structure, such as a B-tree or a sorted list with binary search. It finds the range in $O(\log n)$ and then walks the $r$ rows inside it. A Python sorted list still needs $O(n)$ time per insert, because the later items shift. An index helps little when most rows match.
4. **Joins:** For an equality join, build a hash map on the smaller table and probe it with each row of the larger one. This costs $O(n_1 + n_2 + \text{output})$, while nested loops cost $O(n_1 n_2)$. Missing keys never match. Column names then need a table prefix.
5. **Threads:** An insert writes the row list and then each index, so a reader could see one without the other. Start with one lock for each table around every call. If readers wait too long, use a readers-writer lock or give readers an unchanging snapshot. A transaction over several tables needs a fixed lock order to avoid deadlock.
6. **Restart:** Append each change to a log file and flush it before confirming the change. On start, load the last snapshot and replay the log after it. A checksum for each record finds a half-written last line.
7. **Primary key:** Keep a dict from key to row. Refuse a missing or repeated key during the check step, before the row is stored. For an insert of several rows, also check the new rows against each other.

**Pitfalls:**
- `bool` is a subclass of `int` in Python, so `True` passes a plain `isinstance(value, int)` check.
- The string `"ab"` is a sequence, so `insert("t", "ab")` would fill two text columns if you did not refuse it. A dict is worse, because `list` keeps its keys and drops its values.
- `NOT` with a two-valued filter returns rows that hold missing values.
- `if not value` treats `0` and `""` as missing. Compare with `None`.
- An index that is built once and not updated by `insert` loses new rows.
- An index on one side of an `OR` cannot limit the scan.
- An insert of several rows must check all of them before it stores the first one.
- Python's `eval` on the filter text would run any code that the caller sends.

**How to say it in the interview:**
1. "The prompt is open, so let me agree on the scope with you first." Ask the questions above, and write the answers down as comments.
2. Write the three method signatures and one worked example, and ask whether they match what the interviewer has in mind.
3. Build the schema and the insert with its checks. Say that a failed insert leaves the table unchanged.
4. Write `select` with a list of conditions. Explain that you check the filter once and then scan, and state $O(np + mk)$.
5. Run tests as you go. Use an unknown column, a wrong type, a missing value, an empty table and a filter that matches nothing.
6. Offer the next step and let the interviewer choose between `OR` and `NOT`, SQL text, and an index.
