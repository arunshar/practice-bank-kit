# o023: In-memory database with SQL-like operations

**Kind:** coding. **Topic:** arrays, hashing and prefix sums. **Roles:** SWE. **Level:** not stated. **Round:** not stated. **Reported month:** not shown. **Mentions:** 3 linked discussions, and it is not in the Aug to Oct 2026 trend tables. **Frequency label:** low.

**Source:** a reported OpenAI interview (month not shown). Only a short summary was available. It says that the task has up to six parts and names the first five, and its text is cut off at the sixth. The method names, the type rules, every example and every tie rule below are mine.

## Problem

Build a small database that lives in memory and supports basic SQL-like operations. It has no server and no files. In the interview the parts arrive one at a time, so each part should build on the last one without a rewrite.

Write a class `Database` with these methods.

**Part 1, create a table:** `create_table(table, columns)` creates an empty table. `columns` is a list of `(column, type)` pairs, and a type is `"int"` or `"text"`.

**Part 2, insert rows:** `insert(table, row)` adds one row. `row` maps column names to values. A column that the row leaves out holds `None`.

**Part 3, project columns:** `select(table, columns)` returns the rows as a list of tuples. Each tuple holds the named columns in the order that the caller asked for. When `columns` is `None`, it returns all columns in the order of the table definition.

**Part 4, filter rows:** `select` also takes `where`, a list of `(column, operator, value)` conditions. A row is returned only when it meets all of them. The operators are `=`, `!=`, `<`, `<=`, `>` and `>=`.

**Part 5, sort rows:** `select` also takes `order_by`, a list of `(column, direction)` pairs. A direction is `"asc"` or `"desc"`. The first pair matters most, and each later pair breaks the ties that remain.

**Part 6:** The source text is cut off here. Variants 1 to 5 are my guesses at what an interviewer would add.

A wrong name, type, operator or direction raises `ValueError`, and a failed call changes nothing.

## Examples

All examples are mine. Examples 1 to 6 each start from this `people` table, except Example 4. The rows were inserted from top to bottom.

| name (text) | team (text) | age (int) |
|---|---|---|
| Ana | core | 31 |
| Bo | infra | 25 |
| Cy | core | 25 |
| Di | infra | None |
| Ed | core | 40 |

**Example 1, projection:**

```text
select("people", ["age", "name"])
-> [(31, "Ana"), (25, "Bo"), (25, "Cy"), (None, "Di"), (40, "Ed")]
```

**Example 2, filter:**

```text
select("people", ["name"], where=[("team", "=", "core"), ("age", ">", 25)])  -> [("Ana",), ("Ed",)]
select("people", ["name"], where=[("age", "!=", 25)])                        -> [("Ana",), ("Ed",)]
```

Di has no age, so no condition on `age` accepts that row.

**Example 3, sort:**

```text
select("people", ["name"], order_by=[("age", "desc"), ("name", "asc")])
-> [("Ed",), ("Ana",), ("Bo",), ("Cy",), ("Di",)]
select("people", ["name"], order_by=[("team", "asc"), ("age", "desc")])
-> [("Ed",), ("Ana",), ("Cy",), ("Bo",), ("Di",)]
```

The sort columns do not have to be among the returned columns.

**Example 4, index (variant 2):** A table holds 1000 rows with `a = i % 100` and `b = i` for `i` from 0 to 999. The conditions are `a = 7` and `b < 300`. The result is `[(7,), (107,), (207,)]` for column `b`. The call examines 1000 rows without an index, and 10 rows after `create_index("t", "a")`.

**Example 5, aggregates (variant 3):**

```text
aggregate("people", "count")                                   -> 5
aggregate("people", "count", "age")                            -> 4
aggregate("people", "sum", "age")                              -> 121
aggregate("people", "avg", "age")                              -> 30.25
aggregate("people", "max", "age", [("team", "=", "infra")])    -> 25
aggregate_by("people", "team", "avg", "age")                   -> [("core", 32.0), ("infra", 25.0)]
```

**Example 6, writes (variant 4):** The calls run in this order.

```text
update("people", {"age": 26}, [("age", "=", 25)])   -> 2
delete("people", [("team", "=", "core")])           -> 3
select("people", ["name"])                          -> [("Bo",), ("Di",)]
```

**Example 7, SQL text (variant 5):**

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
- Use the standard library only, and do not call a real database.

## Variants

The source describes none of these. They are my candidates for the sixth part, and each one adds to the class above.

1. **LIMIT:** `select` takes `limit`, the largest number of rows to return. It should do less work than a full sort when `limit` is small.
2. **Index:** `create_index(table, column)` makes conditions on that column faster. The result of every `select` must stay the same, including its row order. `rows_examined()` returns how many rows the latest successful `select`, `aggregate`, `aggregate_by`, `update` or `delete` tested against its conditions.
3. **Aggregates:** `aggregate(table, function, column=None, where=())` returns one value. The functions are `count`, `sum`, `min`, `max` and `avg`. `aggregate_by(table, group_column, function, column=None, where=())` returns one `(group value, result)` pair for each group.
4. **Update and delete:** `update(table, changes, where=())` writes the new values into every matching row. `delete(table, where=())` removes every matching row. Both return the number of matching rows, and both keep the indexes correct.
5. **SQL text:** `execute(sql)` runs one `CREATE TABLE`, `INSERT INTO ... VALUES` or `SELECT` statement given as text. A `SELECT` may have `WHERE` with `AND`, `ORDER BY` and `LIMIT`. It returns the rows of a `SELECT`, and `None` for the other statements.

## Follow-ups

The source reports none. These are the ones I would expect.

1. How would you support `OR`, parentheses and `NOT` in the filter?
2. How would you join two tables?
3. How would you make it safe for many threads, and how would you add transactions?
4. How would the design change if the rows had to survive a crash?
5. When does an index make things worse, and how would a real planner choose?
6. Analysts now read two columns out of a hundred, over millions of rows. What would you change?

## Assumptions

- **API form:** The base problem uses method calls, because the source does not say whether the input is SQL text. Variant 5 covers the text form.
- **Types:** An `int` column takes a Python `int` and a `text` column takes a `str`. A `bool` or a `float` raises `ValueError`, and nothing is converted.
- **Missing values:** `None` plays the role of SQL `NULL`, and every column may hold it.
- **Conditions with `None`:** A condition is false when the cell or the given value is `None`. This includes `!=`, so `None` never equals `None`.
- **Conditions are joined with AND:** An empty list accepts every row.
- **Sorting `None`:** It counts as smaller than every value, so it comes first in `asc` and last in `desc`.
- **Ties:** Rows that tie on every sort column stay in insertion order, for both directions. Without `order_by`, the result is in insertion order.
- **Text order:** Text is compared by Unicode code point, so `"B"` comes before `"a"`, and `"10"` comes before `"9"`.
- **Names:** They are non-empty strings and are case-sensitive. Creating a table twice or repeating a column in a table raises `ValueError`, and so does a table with no columns.
- **Projection:** A column may be named twice, and then it is returned twice. An empty list raises `ValueError`.
- **Duplicate rows:** They are all kept, because the table has no primary key.
- **Checks come first:** A bad condition raises `ValueError` even when the table is empty.
- **LIMIT:** It must be an integer of at least 0. A limit of 0 returns an empty list, and a limit above the row count returns every row.
- **Aggregates:** They skip `None`, except that `count` without a column counts rows. Over no values, `count` gives 0 and the others give `None`. `sum` and `avg` need an `int` column. `avg` returns a `float`, so an average too large for a `float` raises `OverflowError`. Rows with a `None` group value form one group, and groups come in increasing order with `None` first.
- **Second index:** Creating an index twice on one column raises `ValueError`.
- **Updated rows:** An updated row keeps its place in the insertion order. An empty set of changes raises `ValueError`.
- **SQL text:** Keywords may be in any case, and they cannot be used as names. A quote inside text is written twice. `<>` means `!=`. One trailing semicolon is allowed. `SELECT *` returns every column. `NULL` in a condition or in `VALUES` stands for `None`. An `INSERT` needs exactly one value for each column in its column list, or for each column of the table when it has no list. A wrong number of values or a repeated column in the list raises `ValueError`. Comments, `OR`, expressions and aggregate functions are not supported and raise `ValueError`.
