# o023: In-memory database with SQL-like operations (solution)

`Database` in `solution.py` covers the reported parts 1 to 5 and the mixed directions of variant 1. `TypedDatabase` covers the bank's own variants 2 to 6.

**Clarifying questions:**

- How many parts are there? The source tells you to ask, so that you can plan your time.
- May I pass the filter and the sort as arguments? The source says yes, and it warns against parsing SQL text.
- Do you want the filter as a function or as a list of rules? I support both, and I explain the difference in part 6.
- What should an unknown column do? I raise an error before I read any row.
- Are the values text or numbers? In the examples even `id` is text, and then `"10"` comes before `"9"`.
- Can a value be missing? I store `None`, and a rule on `None` never accepts a row, as in SQL.
- What order do tied rows keep? I assume insertion order.

**Brute force:** Write a separate loop for each kind of query, and compare rows pair by pair with a selection sort. With $n$ rows, $m$ matching rows, $c$ rules and $s$ sort columns, this takes $O(nc + m^2 s)$ time. It also finds a bad column name only when it reaches a row, so an empty table hides the mistake.

**Optimal approach:** Treat `query` as a pipeline with a fixed order: check, filter, sort, project.

The key insight is that each part of the question is one stage of this pipeline. A new part then adds a stage and leaves the others alone.

1. **Storage:** A table is a list of row dictionaries plus one blank row, in which every column holds `None`. The blank row is also the schema. `insert` builds a new dictionary from the blank row and the given row. That copies the input and fills in missing columns in one step.
2. **Check:** Look up the table and every named column first. Bad input fails here, even on an empty table.
3. **Filter:** Keep the rows that pass, in insertion order. A function is called once for each row. A list of rules is checked once and then tested with `all`, which stops at the first rule that fails.
4. **Sort:** Part 4 is part 5 with one column and ascending order, so both share one code path. The sort key of a row is the list of its sort values, and lists compare from left to right. That gives the first column the most weight. `reverse=True` turns all of the columns around together, which is exactly what the one shared direction means. It also keeps tied rows in their original order.
5. **Project:** This stage comes last, because a query may sort by a column that it does not return.

The key for a value is the pair `(value is not None, value)`. `False` sorts before `True`, so `None` comes first and is never compared with a number.

**Trace:** Take Example 6 with `(["age", "name"], False)`. The keys are 30 Alice, 25 Bob, 35 Charlie, 28 Diana and 30 Alice. In descending order that gives Charlie, the two rows named Alice, Diana and Bob. The two Alice rows tie on both columns, so row 1 stays before row 5.

**Why it is optimal:** Without an index, any correct filter must test all $n$ rows. If it skipped one, that row could match or not match, and the answer would be wrong in one of the two cases. So the filter needs $\Omega(n)$ tests. A sort that learns the order only by comparing rows needs $\Omega(m \log m)$ comparisons in the worst case for $m$ matching rows with distinct keys, because it must tell apart $m!$ orders. The pipeline meets both bounds when the numbers of rules and columns are constants. An index changes the first bound, because it does part of the reading ahead of time.

**Complexity:** Here $n$ is the number of rows, $m$ is the number of matching rows, $w$ is the number of columns in the table, $c$ is the number of rules, $s$ is the number of sort columns and $p$ is the number of requested columns. Dictionary lookups take expected constant time. I count comparing two values, and one call of the filter function, as constant.

| `Database` operation | Time | Extra space |
|---|---|---|
| `create_table` | $O(w)$ | $O(w)$ |
| `insert` | $O(w)$ | $O(w)$ |
| `query` with rules | $O((n + 1)(c + 1) + s\,m\log m + mp + p + s)$ | $O(m(s + p) + p + s + c)$ |
| `query` with a function | $O(n + s\,m\log m + mp + p + s)$ | $O(m(s + p) + p + s)$ |
| `query_mixed_order` | the same as `query` | $O(m(p + 1) + p + s + c)$ |

The term $(n + 1)(c + 1)$ covers the case without rules, where the code still copies the list of rows, and an empty table, where it still checks the rules. The $m \log m$ factor stands for $m$ when there is at most one match.

**Part 6, how to make the queries faster:**

1. **Exact matches:** Keep a dictionary for a column, from each value to the positions of its rows. A lookup for `name = "Alice"` then takes expected $O(1)$ time, and reading the $r$ rows with that name takes $O(r)$. A full scan takes $O(n)$. The source calls this an inverted index. That name usually means a map from words to documents in text search, so I would call this one a hash index.
2. **Ranges:** A hash index cannot answer `>` or `<=`. A B-tree keeps the values in sorted order and finds the start of a range in $O(\log n)$. It then reads the $r$ matches in order. It also answers exact matches, and it can return rows already sorted by that column. Many real databases therefore use a B+ tree by default.
3. **Two columns:** A composite index on `(age, name)` sorts by age and then by name. It helps a query that fixes `age` and limits `name`, and it also helps a query on `age` alone. It does not help much for a query on `name` alone, because equal names are spread over all ages.
4. **Cost:** Each index uses memory, and each insert must update every index. So an index pays off when reads are much more common than writes, and when a condition keeps only a small share of the rows.
5. **The filter design matters:** An index cannot see inside a Python function, so a query with a lambda must still test every row. A list of rules names the column, the operator and the value, and the database can choose an index from that. This is the best reason to offer the second design in part 3.
6. **Smaller steps:** Run the rule that removes the most rows first. When only the first $k$ rows are needed, a heap of size $k$ replaces the full sort.

`TypedDatabase` has a tested index, in which one sorted list for each column answers both exact matches and ranges.

**Variants:**

1. **Mixed directions:** One `reverse` flag cannot turn one column and leave another. Python's sort is stable, which means that tied rows keep their earlier order. So I sort once for each column, from the last column to the first. After the final pass, rows are ordered by the first column, and ties still show the order from the passes before. Negating a number also works, but it does not work for text.
2. **Typed columns, tuples and a limit:** A row is stored as a tuple, and names become positions during the check. With a sort and a limit, `heapq.nsmallest` keeps only the best $k$ rows seen so far. It gives the same result as a full sort cut at $k$, ties included. It needs one combined key, so a small wrapper class reverses the comparison for `desc` columns. Without a sort, the filter stops as soon as it has $k$ rows.
3. **Index:** An index is a sorted list of `(value, row id)` pairs. Two binary searches give the range for `=`, `<`, `<=`, `>` or `>=`. When several conditions have an index, I take the shortest range. I still test every condition on each row in the range. I then sort the row ids of the range, because ids grow with insertion and this restores the promised order. `!=` does not use the index, since it usually accepts most rows. A real system uses a B-tree, which avoids the $O(n)$ move on each write.
4. **Aggregates:** They reuse the filter stage. The code collects the values of each group and then combines them. Running totals would cut the extra memory to $O(g)$ for $g$ groups, and I would offer that as an improvement.
5. **Update and delete:** I collect the matching rows first and write afterwards. Otherwise an update could change the rows that the same scan is still reading. Each write also fixes every index on a changed column. Rows sit in a dictionary from row id to tuple, so a deletion leaves the other rows alone and their order stays the same.
6. **SQL text:** One regular expression splits the text into tokens. A small class then reads the tokens from left to right, with one method for each piece of grammar. It ends by calling the same public methods, so those methods check names, value types and limits. The reader checks the grammar, and it also checks that an `INSERT` gives exactly one value for each column. The grammar has no nesting, so no recursion is needed. Quoted text is a single token, so a semicolon or a keyword inside quotes causes no trouble.

**Cost of the typed version:** The letters are the same as above, and $k$ is the limit.

| `TypedDatabase` operation | Time | Extra space |
|---|---|---|
| `select`, no index | $O(nc + n + s\,m\log m + mp)$ | $O(mp)$ |
| `select` with sort and limit | $O(nc + n + s\,m\log k + kp)$ for $2 \le k < m$ | $O(ks + kp)$ |
| `create_index` | $O(n \log n)$ | $O(n)$ |
| `select` with an index, $r$ rows in the range | $O(c\log n + r\log r + rc)$ before the sort | $O(r)$ |
| Index change for one written row | $O(n)$ worst case, as a fast memory move | $O(1)$ |
| `aggregate` | $O(nc + n)$ | $O(m)$ |
| `aggregate_by`, $g$ groups | $O(nc + n + g\log g)$ | $O(m)$ |
| `execute` | linear in the text for normal statements, plus the call it makes | linear in the text |

**What differs in SQLite and PostgreSQL:** The tests compare both classes with SQLite through `sqlite3`. SQLite puts `NULL` first in ascending order, as I do. PostgreSQL puts `NULL` last by default in ascending order, and `NULLS FIRST` changes that. PostgreSQL orders text by the collation of the database, which may differ from code point order. SQL promises no order for ties, so the SQLite queries in the tests add the row id as the last sort column. PostgreSQL returns a `numeric` for `avg` over integers, and my code returns a `float`.

**Follow-ups:**

1. **Faster queries:** See part 6 above.
2. **OR, parentheses and NOT:** I would replace the list with a small tree. A leaf is one condition, and an inner node is AND, OR or NOT. SQL uses three truth values, so `NOT (age = 25)` must stay unknown when `age` is `NULL`. The evaluator therefore returns true, false or `None`, and the filter keeps a row only on true. An OR can use indexes only when every branch has one, and then it takes the union of the row ids. The text form needs a parser where AND binds tighter than OR.
3. **Joins:** For an equality join, I would build a dictionary from join value to rows on the smaller table, and then look up each row of the larger one. This hash join takes $O(n_1 + n_2 + \text{output})$ expected time, and nested loops take $O(n_1 n_2)$. `NULL` keys match nothing. Column names now need a table prefix. For a join on `<`, I would use an index on one side or fall back to nested loops.
4. **Threads and transactions:** The first step is one lock around each public call. A read-write lock lets readers run together. For transactions, I would keep several versions of each row with the ids of the transactions that created and removed them. A reader then sees the versions that were committed when it started, so it does not block writers. Two writers of the same row still need a rule, for example that the second one fails and retries. Snapshot reads alone still allow write skew, so I would say which isolation level we promise.
5. **Crash safety:** I would append each change to a log file and flush it before I report success. After a restart, the database replays the log. A snapshot from time to time keeps the log short. Each record carries a length and a checksum, so a half-written last record is detected and dropped.
6. **When an index hurts:** It slows every write. It also hurts reads when a condition accepts most rows, because the range is then almost the whole table and needs an extra sort of ids. `TypedDatabase` always uses the shortest range, even then. A planner estimates the number of matching rows, from statistics or here exactly from the two binary searches, and scans the table when that share is large. An index can also give the sort order for free when it is on the sort column.
7. **Column storage:** I would store each column in its own typed array. A query then reads only the two columns it needs, and values of one type compress well. The filter produces a list of positions, and only those positions are read from the other columns. The price is that inserting or returning a whole row touches many arrays. Row storage stays better for single-row reads and writes.

**Pitfalls:**

- Storing the caller's dictionary without a copy lets a later change reach the table. `dict.copy()` is also shallow, so a list inside a row is still shared.
- Calling `.sort()` on the stored list changes the insertion order for every later query. Sort a new list.
- Projecting before sorting loses the sort column.
- Comparing ids as text gives `"10" < "9"`. Convert inside the filter function, or store numbers.
- `if where:` skips an empty list of rules, which is fine, but `if order_by:` also accepts a column name as a true value. A two-letter name such as `"id"` even unpacks into two parts without an error. Test the type before you unpack the pair.
- Filling the result with `if column in row` hides a wrong column name.
- Reversing the finished list for descending order also reverses the ties. `reverse=True` does not.
- Comparing `None` with a number raises `TypeError` in Python.
- Checking names inside the row loop hides mistakes when the table is empty.
- With an index, returning rows in index order silently changes the result order.
- An update that forgets the index leaves old entries behind.
- `isinstance(True, int)` is true, so a `bool` slips into an `int` column of the typed version unless the type is checked exactly.
- `itertools.islice` rejects a limit above `sys.maxsize`, so cut the limit down to the row count first.

**How to say it in the interview:**

1. "How many parts are there, and may I pass arguments instead of SQL text? I also want to agree on unknown columns, missing values and ties."
2. "I will store each table as a list of dictionaries, and `query` as a pipeline: check, filter, sort, project. Each new part should become one stage."
3. "I copy each row on insert, and I check names before I read any row. Let me run a small test before I go on."
4. "For the filter, a function is the quickest to write. A list of rules is better later, because an index can read it."
5. "One column is a special case of several columns, so parts 4 and 5 share the code. For mixed directions, I use stable passes from the last column to the first."
6. "A filter without an index must test every row. For exact matches I would add a hash index, for ranges a B-tree, and for two columns a composite index. Each one makes inserts slower."
7. "I will finish with tests for two tables, an empty result, `None`, ties and a wrong column."
