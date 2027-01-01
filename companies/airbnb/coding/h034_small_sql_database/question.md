# h034: Small in-memory SQL database

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** untagged | **Round:** tech screen or phone screen, 45 minutes | **Reported:** Nov 2025 (last asked 25 Nov 2025) | **Mentions:** 1 | **Difficulty:** hard | **Frequency:** single report

**Source:** a reported Airbnb interview (Nov 2025). The source gives the open prompt, the usual agreed scope, the list of extra goals, the predicate `And(Eq("city", "SF"), Gt("age", 18))` and the advice on scoping. The exact rules, the examples, the other names and the follow-ups are ours.

## Problem

Build a small database that lives in memory and behaves like SQL. It must create tables, insert rows, and read rows back through a filter. The interviewer gives you little more than that sentence on purpose.

Your first job is to fix the scope. The source says that this conversation is what the interviewer grades, and that the usual failure is 20 minutes of code before the scope is clear. Spend the first 5 minutes on questions, and write yours down before you read the Assumptions section.

After the questions, the usual scope is a class `Engine` with three methods:

- `create_table(name, columns)` creates an empty table. `columns` maps each column name to its type, which is `"INT"`, `"FLOAT"` or `"TEXT"`.
- `insert(table, row)` adds one row. The row is a dictionary from column name to value.
- `select(table, columns, where=None)` returns the chosen columns of every row that passes the filter, as a list of dictionaries. `None` for the columns means all of them.

A filter is a predicate object. The source names `Eq`, `Gt`, `And` and `Or`, and it asks for equality and range filters. We add `Ne`, `Lt`, `Le`, `Ge`, `Not` and `IsNull`. Every predicate has a method `matches(row)`, which evaluates it against one row. `And` and `Or` take one or more predicates.

Do not write a parser for SQL text unless the interviewer asks for one.

## Examples

The predicate in Example 1 is from the source. All data and results are ours.

**Example 1:** `And(Eq("city", "SF"), Gt("age", 18))` is a filter for adults in San Francisco. `matches({"city": "SF", "age": 19})` is `True`, and `matches({"city": "SF", "age": 18})` is `False`.

Examples 2 to 4 use this table, in which `None` marks a missing value.

```python
db.create_table("listings", {"id": "INT", "city": "TEXT", "price": "FLOAT", "beds": "INT"})
```

| id | city | price | beds |
|---|---|---|---|
| 1 | Paris | 120.0 | 4 |
| 2 | Rome | 80.0 | 2 |
| 3 | Paris | 95.5 | 2 |
| 4 | Oslo | `None` | 6 |
| 5 | `None` | 60.0 | 1 |

**Example 2:** `select("listings", ["id", "price"], And(Eq("city", "Paris"), Lt("price", 100)))` returns `[{"id": 3, "price": 95.5}]`. The filter `Or(Eq("city", "Rome"), Gt("beds", 4))` keeps the rows with ids 2 and 4.

**Example 3:** These filters show how missing values behave.

| Filter | Ids in the result |
|---|---|
| `Ne("city", "Paris")` | 2, 4 |
| `Not(Eq("city", "Paris"))` | 2, 4 |
| `Eq("city", None)` | none |
| `IsNull("city")` | 5 |
| `Not(IsNull("price"))` | 1, 2, 3, 5 |

**Example 4 (for variant 2):** `group_by("listings", ["city"], {"homes": ("COUNT", "*"), "average": ("AVG", "price")})` returns four rows.

| city | homes | average |
|---|---|---|
| Paris | 2 | 107.75 |
| Rome | 1 | 80.0 |
| Oslo | 1 | `None` |
| `None` | 1 | 60.0 |

**Example 5 (for variant 4):** A table holds five rows. A transaction inserts two more. Its own `select` returns seven rows, and the `select` of the engine still returns five. After `commit()` the engine returns seven.

## Constraints

- The source gives no limits on tables, rows or columns. Assume that all data fits in memory.
- Assume one thread and no storage on disk. Several transactions may still be open at the same time.

## Variants

The source lists variants 1 to 4 as extra goals when time allows. It gives no interface for them, so the signatures are ours. Variant 5 is this bank's own practice.

1. **Indexes (reported):** `create_index(table, column, kind="hash")` prepares a column that is often filtered. The kind `"hash"` serves equality filters. The kind `"ordered"` serves equality and ranges. The results of `select` must stay the same.
2. **GROUP BY (reported):** `group_by(table, keys, aggregates, where=None)` returns one dictionary per group. `aggregates` maps an output name to a pair of a function and a column. The functions are `COUNT`, `SUM`, `AVG`, `MIN` and `MAX`, and `("COUNT", "*")` counts rows.
3. **JOIN (reported):** `join(left, right, on)` returns the pairs of rows whose two columns are equal, where `on` is a pair with one column of each table. Output names look like `listings.city`.
4. **Transactions with snapshots (reported):** `begin()` returns a `Transaction` with `insert`, `select`, `commit` and `rollback`. It reads the tables as they were at `begin()`, plus its own inserts. Nobody else sees its inserts before the commit. When two writers change the same table, the first one to finish wins, and the commit of the other raises `ConflictError`.
5. **SQL text (ours, optional):** `execute(sql)` runs one `CREATE TABLE`, `INSERT INTO ... VALUES` or `SELECT ... FROM ... WHERE` statement that is given as a string.

These statements run in this order on a new engine.

| Statement | Result |
|---|---|
| `CREATE TABLE guests (name TEXT, age INT, city TEXT)` | `[]` |
| `INSERT INTO guests VALUES ('Ann', 30, 'Rome'), ('O''Neil', 41, NULL)` | `[]` |
| `insert into guests (age, name) values (17, 'Bo');` | `[]` |
| `SELECT name FROM guests WHERE age >= 18 AND (city = 'Rome' OR city IS NULL)` | `[{"name": "Ann"}, {"name": "O'Neil"}]` |
| `SELECT * FROM guests WHERE age < 18` | `[{"name": "Bo", "age": 17, "city": None}]` |

## Follow-ups

These are ours. The reported extensions are variants 1 to 4.

1. How would you add `ORDER BY` and `LIMIT`?
2. How would you add `UPDATE` and `DELETE` when a column has an index?
3. Which wrong results can your transactions still allow?
4. Two transactions insert different rows into the same table. Must one of them fail?
5. Several threads read and write at once. What can go wrong, and how do you fix it?
6. How would you make the data survive a restart?
7. How would you add a primary key?

**Practice pairing:** The source suggests practicing this question together with the retry wrapper (h013), because the design talk decides both.

## Assumptions

**Interface and results**
- `select` returns new dictionaries with the requested columns in the requested order, and the rows keep their insertion order. Real SQL promises no order without `ORDER BY`.
- Equal rows are all kept. Changing a returned row, or the dictionary that was passed to `insert`, does not change the table.
- A filter that is `None` keeps every row. A column may be requested only once, and at least one column is needed.

**Names**
- A name starts with an ASCII letter or an underscore, and it continues with ASCII letters, digits or underscores. SQL keywords such as `select` and `or` are refused in any case.
- Table and column names are case-sensitive. Keywords and type names in SQL text are not.

**Types**
- `INT` takes only `int` values. `FLOAT` takes `int` and `float` values and stores a `float`, so a very large integer is rounded. `TEXT` takes only `str`. Booleans never fit.
- Any column may hold `None`. A column that is left out of an insert becomes `None`, so `{}` inserts a row of missing values.
- NaN and infinity are refused in inserts and filters.
- A numeric column may be compared with any finite number, so `Gt("id", 2.5)` is valid. Text compares character by character and is case-sensitive, so `"10" < "9"` holds.

**Filters**
- `Lt` and `Gt` leave out the equal value, and `Le` and `Ge` keep it. A predicate compares a column with a constant. Comparing two columns is out of scope.
- A comparison with a missing value is unknown, as in SQL, and `matches` then returns `None`. `Not` of unknown is unknown. A false part makes an `And` false, and a true part makes an `Or` true, even next to an unknown part. `IsNull` is never unknown. A row is kept only when its filter is true.
- `matches` needs a row that holds every named column. `select` checks the filter before it calls `matches`.
- `And`, `Or` and `Not` may nest up to `MAX_DEPTH`, which is 100 levels. In SQL text, brackets and `NOT` may also nest up to 100 levels.

**Errors**
- An unknown or repeated name, an unknown type, function or index kind, a NaN, and malformed SQL text raise `ValueError`. So does an `And` or `Or` without parts.
- A value of the wrong Python type raises `TypeError`. This also covers a row or a column map that is not a dictionary, a column list that is not a list or a tuple, and a filter that is not a predicate.
- A filter is checked in full before any row is read, so an error never depends on the data.
- A failed call changes nothing. A failed `INSERT` with several rows adds none of them.

**Variants**
- **Groups:** Missing keys form one group, as in SQL. `COUNT` of a column and the other functions skip missing values. A group without values gives `None`, and a count gives 0. Groups appear in the order of their first row. With no keys there is exactly one group, even for an empty table. `SUM` and `AVG` of a `TEXT` column raise `TypeError`. A sum of `FLOAT` values that is too large for a float raises `ValueError`, also when `AVG` needs that sum. So does an average that is too large for a float.
- **Joins:** A missing value matches nothing. Pairs follow the order of the left table and then of the right one. Joining a table with itself raises `ValueError`, because the output names would clash. Comparing `TEXT` with a number raises `TypeError`.
- **Transactions:** A conflict is decided per table. Any write to the table after the snapshot counts, and `create_index` is such a write. A transaction that only reads never conflicts. A transaction sees no table that was created after its start. After `commit` or `rollback`, and after a conflict, every call raises `ValueError`.
- **SQL text:** `NOT` binds tighter than `AND`, and `AND` binds tighter than `OR`. Text values use single quotes, and two single quotes stand for one. A number with a point or an exponent is a `float`. A number must not touch a following letter, so `1OR` is an error. One final semicolon is allowed. Comments and quoted names are not supported.
