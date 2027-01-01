# o023: In-memory database with SQL-like operations

**Kind:** coding. **Topic:** arrays, hashing and prefix sums. **Roles:** SWE. **Level:** not stated. **Round:** onsite coding. **Reported month:** Nov 2025 (last asked). **Mentions:** 3 linked discussions, and it is not in the Aug to Oct 2026 trend tables. **Difficulty:** medium. **Frequency label:** low.

**Source:** a reported OpenAI interview (Nov 2025). The full page gives the parts, the signatures and the example calls below. The edge rules that it leaves open are marked as mine in Assumptions.

## Problem

Build a small database that lives in memory and supports basic SQL-like operations. It has no server and no files. The task has up to six parts, and they arrive one at a time. Ask how many parts there are, so that you can plan your time.

The interviewer expects you to design the arguments yourself. Do not parse SQL text, because that takes too long. Keep the code readable, and write your own tests.

Write a class `Database`. The method `query` grows from part to part.

**Part 1, create, insert and project:**

```python
create_table(table_name, columns)        # columns is a list of names, without types
insert(table_name, row)                  # row is a dictionary from column to value
query(table_name, columns)               # a list of dictionaries
```

`query` returns every row, and each returned dictionary holds only the requested columns.

**Part 2, one condition:** `query(table_name, columns, where=None)`. Here `where` is an optional function. It takes the dictionary of one row and returns whether the row is kept.

**Part 3, several conditions:** A row must meet all of the conditions. Two designs are acceptable, and `query` here supports both.

1. The function from part 2 joins its tests with `and`.
2. `where` is a list of rules `(column, operator, value)`, and all of them must hold. The operators are `=`, `>`, `<`, `>=`, `<=` and `!=`.

**Part 4, sort by one column:** `query(table_name, columns, where=None, order_by=None)`. Here `order_by` is a column name, and the order is ascending.

**Part 5, sort by several columns:** `order_by` may also be a pair `(column_list, is_ascending)`. The first column matters most, and each later column breaks the ties that remain. The one direction applies to all of the columns.

**Part 6, discussion without code:** How can these queries be made faster?

Three rules come from the source. An unknown table raises `ValueError`. A filter that matches nothing gives an empty list and never `None`. A change to the caller's dictionary after `insert` must not change the table.

## Examples

The calls in examples 1 to 7 come from the source. The source prints only the result of example 1, and I computed the other results. Examples 8 to 13 are mine.

Examples 1, 2, 3 and 5 use this `users` table. Every value is a string, and the rows were inserted from top to bottom.

| id | name | birthday |
|---|---|---|
| 1 | Alice | 1990-05-15 |
| 2 | Bob | 1985-08-20 |
| 3 | Charlie | 1992-03-10 |

**Example 1, projection:**

```text
query("users", ["id", "name"])
-> [{"id": "1", "name": "Alice"}, {"id": "2", "name": "Bob"}, {"id": "3", "name": "Charlie"}]
```

**Example 2, one condition:**

```text
query("users", ["name", "birthday"], where=lambda row: row["birthday"] > "1990-01-01")
-> Alice and Charlie, with their birthdays
```

**Example 3, two conditions in both designs:**

```text
query("users", ["id", "name"], where=lambda row: int(row["id"]) > 1 and row["name"].startswith("C"))
query("users", ["id", "name"], where=[("id", ">", "1"), ("name", "=", "Charlie")])
-> [{"id": "3", "name": "Charlie"}] for both calls
```

The source also joins two tests on the first four rows of the larger table below:

```text
query("users", ["name", "age"], where=lambda row: int(row["age"]) > 28 and row["name"][0] in ["A", "C"])
-> Alice 30, Charlie 35
```

Examples 4, 6, 7 and 8 use a larger table with the columns `id`, `name`, `age` and `birthday`. The values are strings again. Example 4 runs before the fifth row is inserted.

| id | name | age | birthday |
|---|---|---|---|
| 1 | Alice | 30 | 1990-05-15 |
| 2 | Bob | 25 | 1985-08-20 |
| 3 | Charlie | 35 | 1992-03-10 |
| 4 | Diana | 28 | 1995-12-25 |
| 5 | Alice | 30 | 1993-01-01 |

**Example 4, sort by one column:**

```text
query("users", ["name", "age"], order_by="name")
-> Alice 30, Bob 25, Charlie 35, Diana 28
query("users", ["name", "age"], where=lambda row: int(row["age"]) > 28, order_by="name")
-> Alice 30, Charlie 35
```

**Example 5, two columns in descending order, on the first table:**

```text
query("users", ["id", "name", "birthday"], order_by=(["name", "birthday"], False))
-> Charlie, Bob, Alice
```

**Example 6, age and then name, both descending:**

```text
query("users", ["name", "age"], order_by=(["age", "name"], False))
-> Charlie 35, Alice 30, Alice 30, Diana 28, Bob 25
```

**Example 7, filter and sort:**

```text
query("users", ["id", "name"], where=lambda row: int(row["age"]) >= 28, order_by=(["name"], True))
-> 1 Alice, 5 Alice, 3 Charlie, 4 Diana
```

**Example 8, mixed directions (variant 1):**

```text
query_mixed_order("users", ["id"], order_by=[("age", False), ("birthday", False)])  -> ids 3, 5, 1, 4, 2
query_mixed_order("users", ["id"], order_by=[("age", False), ("name", True)])       -> ids 3, 1, 5, 4, 2
```

Examples 9 to 13 belong to the bank's own practice class `TypedDatabase` (variants 2 to 6). Examples 9, 11 and 12 each start from this `people` table.

| name (text) | team (text) | age (int) |
|---|---|---|
| Ana | core | 31 |
| Bo | infra | 25 |
| Cy | core | 25 |
| Di | infra | None |
| Ed | core | 40 |

**Example 9, typed select (variant 2):**

```text
select("people", ["age", "name"])
-> [(31, "Ana"), (25, "Bo"), (25, "Cy"), (None, "Di"), (40, "Ed")]
select("people", ["name"], where=[("team", "=", "core"), ("age", ">", 25)])  -> [("Ana",), ("Ed",)]
select("people", ["name"], where=[("age", "!=", 25)])                        -> [("Ana",), ("Ed",)]
select("people", ["name"], order_by=[("age", "desc"), ("name", "asc")])
-> [("Ed",), ("Ana",), ("Bo",), ("Cy",), ("Di",)]
select("people", ["name"], order_by=[("team", "asc"), ("age", "desc")])
-> [("Ed",), ("Ana",), ("Cy",), ("Bo",), ("Di",)]
```

Di has no age, so no condition on `age` accepts that row.

**Example 10, index (variant 3):** A table holds 1000 rows with `a = i % 100` and `b = i` for `i` from 0 to 999. The conditions are `a = 7` and `b < 300`. The result is `[(7,), (107,), (207,)]` for column `b`. The call examines 1000 rows without an index, and 10 rows after `create_index("t", "a")`.

**Example 11, aggregates (variant 4):**

```text
aggregate("people", "count")                                   -> 5
aggregate("people", "count", "age")                            -> 4
aggregate("people", "sum", "age")                              -> 121
aggregate("people", "avg", "age")                              -> 30.25
aggregate("people", "max", "age", [("team", "=", "infra")])    -> 25
aggregate_by("people", "team", "avg", "age")                   -> [("core", 32.0), ("infra", 25.0)]
```

**Example 12, writes (variant 5):** The calls run in this order.

```text
update("people", {"age": 26}, [("age", "=", 25)])   -> 2
delete("people", [("team", "=", "core")])           -> 3
select("people", ["name"])                          -> [("Bo",), ("Di",)]
```

**Example 13, SQL text (variant 6):**

```text
CREATE TABLE pets (name TEXT, age INT);
INSERT INTO pets VALUES ('O''Neil', 3)
INSERT INTO pets (age, name) VALUES (-2, 'x;y')
INSERT INTO pets (name) VALUES ('Zed')
SELECT name FROM pets WHERE age >= -2 AND name <> 'Zed' ORDER BY age DESC, name LIMIT 1
-> [("O'Neil",)]
```

## Constraints

- The source states no limits. Plan for up to about $10^5$ rows in a table and a small number of columns.
- One thread uses the database, and nothing has to survive a restart.
- Standard dictionaries and lists are enough. Use the standard library only, and do not call a real database.

## Variants

The source notes that mixed directions need extra logic, so variant 1 is its natural next step. Variants 2 to 6 are the bank's own practice version, which was written before the full page was available. They use a second class, `TypedDatabase`.

1. **Mixed directions:** Add `query_mixed_order(table_name, columns, where=None, order_by=())` to `Database`. Here `order_by` is a list of `(column, is_ascending)` pairs, and each column has its own direction.
2. **Typed columns, tuples and a limit:** `create_table(table, columns)` takes `(column, type)` pairs, and a type is `"int"` or `"text"`. `insert(table, row)` checks the types. `select(table, columns=None, where=(), order_by=(), limit=None)` returns tuples, in the order that the caller asked for. With `columns=None` it returns all columns in table order. `where` is a list of rules as in part 3, `order_by` is a list of `(column, "asc" or "desc")` pairs, and `limit` is the largest number of rows to return. With a sort, a small `limit` should do less work than a full sort.
3. **Index:** `create_index(table, column)` makes conditions on that column faster. The result of every `select` must stay the same, including its row order. `rows_examined()` returns how many rows the latest successful `select`, `aggregate`, `aggregate_by`, `update` or `delete` tested against its conditions.
4. **Aggregates:** `aggregate(table, function, column=None, where=())` returns one value. The functions are `count`, `sum`, `min`, `max` and `avg`. `aggregate_by(table, group_column, function, column=None, where=())` returns one `(group value, result)` pair for each group.
5. **Update and delete:** `update(table, changes, where=())` writes the new values into every matching row. `delete(table, where=())` removes every matching row. Both return the number of matching rows, and both keep the indexes correct.
6. **SQL text:** `execute(sql)` runs one `CREATE TABLE`, `INSERT INTO ... VALUES` or `SELECT` statement given as text. A `SELECT` may have `WHERE` with `AND`, `ORDER BY` and `LIMIT`. It returns the rows of a `SELECT`, and `None` for the other statements. The reported round tells you not to do this, so treat it as extra parsing practice.

## Follow-ups

Part 6 of the source is the first one. The others are the ones I would expect.

1. How would you make the queries faster, and what does that cost? Cover exact matches, ranges and conditions on two columns.
2. How would you support `OR`, parentheses and `NOT` in the filter?
3. How would you join two tables?
4. How would you make it safe for many threads, and how would you add transactions?
5. How would the design change if the rows had to survive a crash?
6. When does an index make things worse, and how would a real planner choose?
7. Analysts now read two columns out of a hundred, over millions of rows. What would you change?

## Assumptions

These rules hold for `Database`, unless a line says otherwise. All of them are mine.

- **Unknown columns:** The source suggests a test for a column that does not exist and asks you to handle the error. I raise `ValueError` for an unknown column in `insert`, in the requested columns, in a rule and in `order_by`. This happens before any row is read, so it also happens on an empty table. The sample code of the source silently leaves the column out, so ask which one the interviewer wants.
- **Creating a table:** A table that already exists raises `ValueError`. So does a table with no columns or with a repeated column name.
- **Missing values:** A column that `row` leaves out holds `None`.
- **Values:** A table has no types, and nothing is converted. Text is compared by Unicode code point, so `"10"` comes before `"9"`. Ordering a text against a number raises `TypeError`, as in Python. For `=`, a text never equals a number.
- **Rules with `None`:** A rule is false when the cell or the given value is `None`. This includes `!=`, and it follows SQL. A filter function sees the `None` and decides for itself.
- **Filter function:** It only reads the row. An error that it raises reaches the caller unchanged.
- **Empty lists:** An empty list of rules accepts every row. An empty list of requested columns gives one empty dictionary for each row. An empty list of sort columns means no sort.
- **Unknown operators:** They raise `ValueError`, even on an empty table.
- **Sort columns:** They do not have to be among the returned columns.
- **Sorting `None`:** It counts as smaller than every value, so it comes first in ascending order and last in descending order.
- **Ties:** Rows that tie on every sort column stay in insertion order, for both directions. Without `order_by`, the result is in insertion order.
- **Duplicate rows:** They are all kept, because the table has no primary key.
- **Copies:** `insert` copies the dictionary and not the values inside it. A list stored as a value is still shared with the caller.

These rules belong to `TypedDatabase` only.

- **Types:** An `int` column takes a Python `int` and a `text` column takes a `str`. A `bool` or a `float` raises `ValueError`. Every column may hold `None`.
- **Names:** They are non-empty strings and are case-sensitive. A wrong name, type, operator or direction raises `ValueError`, and a failed call changes nothing.
- **Projection:** A column may be named twice, and then it is returned twice. An empty list raises `ValueError`.
- **Limit:** It must be an integer of at least 0. A limit of 0 returns an empty list, and a limit above the row count returns every row.
- **Aggregates:** They skip `None`, except that `count` without a column counts rows. Over no values, `count` gives 0 and the others give `None`. `sum` and `avg` need an `int` column. `avg` returns a `float`, so an average too large for a `float` raises `OverflowError`. Rows with a `None` group value form one group, and groups come in increasing order with `None` first.
- **Second index:** Creating an index twice on one column raises `ValueError`.
- **Updated rows:** An updated row keeps its place in the insertion order. An empty set of changes raises `ValueError`.
- **SQL text:** Keywords may be in any case, and they cannot be used as names. A quote inside text is written twice. `<>` means `!=`. One trailing semicolon is allowed. `SELECT *` returns every column. `NULL` in a condition or in `VALUES` stands for `None`. An `INSERT` needs exactly one value for each column in its column list, or for each column of the table when it has no list. A wrong number of values or a repeated column in the list raises `ValueError`. Comments, `OR`, expressions and aggregate functions are not supported and raise `ValueError`.
