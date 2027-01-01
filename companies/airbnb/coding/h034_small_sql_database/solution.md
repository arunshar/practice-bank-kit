# h034: Solution

**Clarifying questions:** The source says that these questions are the graded skill, so spend about five minutes on them. Ask the first four in any case, and offer a default with each.
1. Which part of SQL do you need? I would start with create, insert, and select with equality and range filters, as method calls and not as SQL text.
2. Is it one table or several, and do you need joins? I would support several separate tables and leave joins for later.
3. Do you need indexes? I would scan first and add an index for a column that is filtered often.
4. Do you need transactions, and what should a reader see during a write? I would start without them.
5. Do columns have types, and can a value be missing? I would support `INT`, `FLOAT` and `TEXT`, allow `None`, and follow the SQL rule that a comparison with it is unknown.
6. What should `select` return, and in which order? I would return dictionaries in insertion order.
7. Should a bad name or type raise an error? I would raise one before I touch any data.

**The class skeleton:** The source expects four parts, so have them ready.
- `Engine` owns the tables and offers the public methods.
- `_Table` holds the schema, the rows and the indexes.
- `Row` is a dictionary from column name to value.
- `Predicate` is a small tree. `Eq`, `Gt` and the other comparisons are leaves, and `And`, `Or` and `Not` are inner nodes.

**Brute force:** Accept any dictionary as a row, and evaluate the filter on each row without a check. With $n$ rows and $p$ nodes in the filter, a query costs $O(np)$. The cost is fine for a first version, but the behavior is not. An error appears only when some row reaches the bad condition, so a typo in a column name stays hidden on an empty table.

**Optimal approach:** Split a query into two steps, which are checking and scanning.

1. **Insert:** Build and check the complete row first, and store it only at the end. A failed insert therefore changes nothing. The row is a new dictionary, so the caller cannot change it later.
2. **Check the filter once:** `check` walks over the tree, looks up each column, and compares the type of each constant with the type of its column. All errors surface here, before any row is read.
3. **Scan:** Call `where.matches(row)` on each row, and keep the row only when the answer is `True`. Then copy the requested columns.

The key insight is that a condition has three possible answers. They are true, false and unknown, and the code uses `True`, `False` and `None` for them. If a missing city simply gave `False`, then `Not(Eq("city", "Paris"))` would return the row without a city, and SQL does not do that.

A tree of objects is easier to extend than a parser for text. A new condition is one small class, and nothing else changes except the check. An index serves only the comparisons that it knows, so the new condition uses the scan until somebody adds a rule for it.

**Why it is optimal:** Suppose that there is no index and that a query skips one row. Change that row between a match and a non-match. The query sees no difference, so it gives the same answer in both cases, and one of them is wrong. A correct scan must therefore read all $n$ rows. The result itself holds $mk$ values for $m$ matches and $k$ columns, so writing it takes $\Omega(mk)$ time. An index avoids the scan because it does the work at insert time.

**Complexity:** Let $c$ be the number of columns in the table, $p$ the number of nodes in the filter, $h$ the number of hash indexes and $r$ the number of ordered indexes. Hash operations are expected constant time, and each value counts as one unit.

| Operation | Time |
|---|---|
| `create_table` | $O(c)$ |
| `insert` without an ordered index | $O(c + h)$ |
| `insert` with ordered indexes | $O(c + h + rn)$, because a sorted Python list shifts its later items |
| first write to a table after a snapshot | $O(n(1 + h + r))$ more, because the table is copied |
| `select` without an index | $O(np + mk)$ |
| `select` with an index | $O(p \log n + bp + b \log b + mk)$, where $b$ is the number of rows that the chosen index returns |
| `create_index` | $O(n)$ for a hash index and $O(n \log n)$ for an ordered one |
| `group_by` | the cost of the filter, plus $O(m(g + a))$ for $g$ keys and $a$ aggregates |
| `join` | $O(n_1 + n_2 + \text{size of the output})$ |
| `begin`, `commit` | $O(t)$ for $t$ tables |
| `execute` | the cost of the method, plus $O(L)$ to read $L$ characters |

The tables take $O(nc)$ space, and each index adds $O(n)$. A snapshot takes $O(t)$ space until a write copies a table. The copy holds new lists and the same row dictionaries.

**Variants:**

1. **Indexes (reported):** A hash index maps each value of a column to the ids of its rows, so an equality lookup takes $O(1)$ expected time. The source suggests a set of ids. The code uses a list, because ids arrive in rising order and the list keeps that order. A range needs sorted data, so the ordered index is a sorted list of `(value, id)` pairs, and binary search finds both ends of the range. A database would use a B-tree here, which also makes the insert $O(\log n)$. An index can serve a condition only when every result must meet that condition. The code therefore looks only at the conditions joined by the top `And`. It takes the index with the fewest rows, sorts the ids to restore the insertion order, and still runs the full filter.
2. **GROUP BY (reported):** Put each matching row into a dictionary whose key is the tuple of its key values. Then compute each function per group. A missing value is a normal key, but the functions skip it. The code keeps the rows of each group, which is easy to read. A running count, sum, minimum and maximum per group would need less memory.
3. **JOIN (reported):** Build a dictionary from the join value to the rows of the right table, and probe it with each row of the left table. Nested loops would cost $O(n_1 n_2)$. Missing keys are left out of the dictionary, so they match nothing. Building on the smaller table saves memory, but then the output order needs extra care. The output names carry the table name, because both tables may have a column `id`.
4. **Transactions with snapshots (reported):**
   - **The idea:** Stored rows never change, so a snapshot needs no copy. `begin` keeps references to the current tables and marks them as shared. Any later write, inside or outside the transaction, first copies a shared table and then changes the copy. This is called copy on write.
   - **Commit:** The transaction puts its changed tables into the engine in one step. Before that, it checks that the engine still holds the table that the snapshot saw. If not, another writer finished first, and the commit raises `ConflictError`. The caller can start again from a new snapshot.
   - **The price:** One insert after a snapshot copies the whole row list. That is fine for a small table and a 45 minute round. Real databases keep several versions of each row, so a write copies only one row.
5. **SQL text (ours, optional):** A tokenizer splits the text into words, numbers, strings and symbols. A recursive descent parser then has one method for each precedence level. `either` handles `OR`, `both` handles `AND`, and `single` handles `NOT`, brackets and one comparison. The parser builds the same predicate objects, so it needs no second evaluator. I would offer this only after the interviewer asks.

The tests run random filters, random SQL text, random groups and random joins through this class and through `sqlite3`, and the results must agree. These are some of the ways in which PostgreSQL differs from this class:
- It folds unquoted names to lower case, while this class keeps their case.
- It compares text by the collation of the database, so its order can differ from Python's.
- Its `INT` has 32 bits, while a Python `int` has no fixed size.
- It promises no row order without `ORDER BY`.

SQLite treats names as case-insensitive, and by default it accepts a value of the wrong type.

**Follow-ups:**

1. **`ORDER BY` and `LIMIT`:** Filter first, sort the matches, and then drop the columns that were not requested. The sort column may be missing from the output, so the projection comes last. Sorting costs $O(m \log m)$. With `LIMIT` $l$, a heap of size $l$ costs $O(m \log l)$. I would also agree on where missing values go, because databases differ on that.
2. **`UPDATE` and `DELETE`:** Keep the rows in a dictionary from a stable id to the row, because positions move after a delete. An update finds all matching ids first, checks the new values, and then moves each id between the index entries. Finding the matches first matters, because a write could otherwise change which rows match. An update stores a new row dictionary and never changes the old one, or the snapshots would break.
3. **What snapshots still allow:** Two transactions can each read what the other one changes, and both can commit because they write to different tables. This is called write skew. An example is a rule that one of two hosts must stay on call, where each host checks the other and then signs off. In this class the two writes must go to different tables, and in a real database two different rows are enough. Snapshot isolation does not prevent it. A serializable database also checks the reads, or the application locks the rows that it relies on.
4. **Two inserts into one table:** Nothing forces a failure, because the rows are different. The code refuses the second commit since it compares whole tables. A finer version records the inserted rows and adds them to the newest table at commit time. It then needs a conflict only for the same row or the same unique key.
5. **Threads:** An insert writes the row list and then each index, so a reader could see one without the other. Start with one lock around every call. Snapshots help readers, because a copied table never changes. The check and the swap in `commit` must then run under one lock.
6. **Restart:** Append each change to a log file and flush it before confirming the change. On start, load the last saved copy and replay the log after it. A checksum for each record finds a half-written last line.
7. **Primary key:** Keep a dictionary from key to row id. Refuse a missing or repeated key during the check step, before the row is stored. For an insert of several rows, also check the new rows against each other.

**Pitfalls:**
- Writing code for 20 minutes before the scope is agreed is the failure that the source warns about most. Building a copy of PostgreSQL is the second one.
- `bool` is a subclass of `int` in Python, so `True` passes a plain `isinstance(value, int)` check.
- `Not` with a two-valued filter returns rows that hold missing values.
- `if not value` treats `0` and `""` as missing. Compare with `None`.
- Returning the stored dictionary lets the caller change the table and every snapshot.
- An index that is built once and not updated by `insert` loses new rows.
- An index on one side of an `Or` cannot limit the scan.
- A copied table needs copied index lists too. Sharing them leaks the rows of an open transaction.
- An insert of several rows must check all of them before it stores the first one.
- Python's `eval` on the filter text would run any code that the caller sends.

**How to say it in the interview:**
1. "The prompt is open, so let me agree on the scope with you first. Which part of SQL do you need? Is it one table? Do we need indexes or transactions?" Write the answers down as comments.
2. Write the three method signatures and one worked example, and ask whether they match what the interviewer has in mind.
3. Type the skeleton: the engine, the table, rows as dictionaries and the predicate classes.
4. Build the insert with its checks. Say that a failed insert leaves the table unchanged.
5. Write `select`. Evaluate `And(Eq("city", "SF"), Gt("age", 18))` against one row by hand, and state $O(np + mk)$.
6. Run tests as you go. Use an unknown column, a wrong type, a missing value, an empty table and a filter that matches nothing.
7. Offer the next step and let the interviewer choose between an index, a join, groups and transactions. A hash index on one column is the quickest to show.
