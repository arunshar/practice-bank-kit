# h034: Small in-memory SQL database

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** not stated | **Round:** 45 minutes, stage not shown | **Reported:** month not shown | **Mentions:** 1

**Source:** a reported Airbnb interview (month not shown). Only a two-sentence summary and a few tags were available. The summary names three operations, which are table creation, insertion, and `SELECT` with `WHERE` filters. It also warns that the prompt leaves a lot open and that clarification carries most of the signal. The method names, the examples, the variants and the rules below are ours. The medium difficulty is an estimate.

## Problem

Build a small database that lives in memory and behaves like SQL. It must create tables, insert rows, and read rows back through a filter. The interviewer gives you little more than that sentence, so your first job is to ask questions and to agree on an interface.

Write a class `Database` with these methods:

- `create_table(table, schema)` creates an empty table. The schema is a list of `(column name, type)` pairs, and a type is `"INT"`, `"FLOAT"` or `"TEXT"`.
- `insert(table, values, columns=None)` adds one row. The values follow the table order, or the order of `columns` when it is given.
- `select(table, columns=None, where=None)` returns the chosen columns of every row that passes the filter. The filter is a list of `(column, operator, value)` conditions, and a row must meet all of them.

Before you read the Assumptions section, write down the questions that you would ask.

## Examples

The source gives no examples. All five are ours. Examples 1 to 4 use this table, in which `None` marks a missing value.

```python
db.create_table("listings", [("id", "INT"), ("city", "TEXT"), ("price", "FLOAT"), ("beds", "INT")])
```

| id | city | price | beds |
|---|---|---|---|
| 1 | Paris | 120.0 | 4 |
| 2 | Rome | 80.0 | 2 |
| 3 | Paris | 95.5 | 2 |
| 4 | Oslo | `None` | 6 |
| 5 | `None` | 60.0 | 1 |

**Example 1:** `select("listings", ["city", "id"])` returns `[("Paris", 1), ("Rome", 2), ("Paris", 3), ("Oslo", 4), (None, 5)]`. Without a column list, each result row holds all four columns.

**Example 2:** `select("listings", ["id", "price"], [("city", "=", "Paris"), ("price", "<", 100)])` returns `[(3, 95.5)]`.

**Example 3:** These filters show how missing values behave.

| Filter | Ids in the result |
|---|---|
| `[("city", "!=", "Paris")]` | 2, 4 |
| `[("city", "=", None)]` | none |
| `[("city", "IS", None)]` | 5 |
| `[("price", "IS NOT", None)]` | 1, 2, 3, 5 |

**Example 4 (for variant 1):**

| Filter | Ids in the result |
|---|---|
| `("OR", ("city", "=", "Rome"), ("AND", ("city", "=", "Paris"), ("beds", ">", 2)))` | 1, 2 |
| `("NOT", ("city", "=", "Paris"))` | 2, 4 |

**Example 5 (for variant 2):** The statements run in this order on a new database.

| Statement | Result |
|---|---|
| `CREATE TABLE guests (name TEXT, age INT, city TEXT)` | `[]` |
| `INSERT INTO guests VALUES ('Ann', 30, 'Rome'), ('O''Neil', 41, NULL)` | `[]` |
| `insert into guests (age, name) values (17, 'Bo');` | `[]` |
| `SELECT name FROM guests WHERE age >= 18 AND (city = 'Rome' OR city IS NULL)` | `[("Ann",), ("O'Neil",)]` |
| `SELECT * FROM guests WHERE age < 18` | `[("Bo", 17, None)]` |

## Constraints

- The listing shows a 45 minute round.
- The source gives no limits on tables, rows or columns. Assume that all data fits in memory.
- Assume one thread and no storage on disk.

## Variants

The source shows no variants. These three are ours, and they cover readings of the prompt that it leaves open.

1. **Nested conditions:** The filter can also be a nested tuple, such as `("AND", c1, c2, ...)`, `("OR", c1, c2, ...)` or `("NOT", c)`.
2. **SQL text:** `execute(sql)` runs one `CREATE TABLE`, `INSERT INTO ... VALUES` or `SELECT ... FROM ... WHERE` statement that is given as a string.
3. **Repeated equality filters:** `create_index(table, column)` prepares a column that is often filtered with `=`. The results of `select` must stay the same.

## Follow-ups

The source shows no follow-ups. These are ours.

1. How would you add `ORDER BY` and `LIMIT`?
2. How would you add `UPDATE` and `DELETE` when a column has an index?
3. Many filters ask for a range, such as `price < 100`. What do you change?
4. How would you join two tables?
5. Several threads read and write at once. What can go wrong, and how do you fix it?
6. How would you make the data survive a restart?
7. How would you add a primary key?

## Assumptions

**Interface and results**
- The base problem uses method calls. SQL text is variant 2.
- `select` returns a list of tuples in the requested column order, and the rows keep their insertion order. Real SQL promises no order without `ORDER BY`.
- Equal rows are all kept. A column may be requested twice. Changing the returned list does not change the table.
- A filter that is `None` or empty keeps every row.

**Names**
- A name starts with an ASCII letter or an underscore, and it continues with ASCII letters, digits or underscores. SQL keywords such as `select` and `or` are refused in any case.
- Table and column names are case-sensitive. Keywords and type names in SQL text are not.

**Types**
- `INT` takes only `int` values. `FLOAT` takes `int` and `float` values and stores a `float`, so a very large integer is rounded. `TEXT` takes only `str`. Booleans never fit.
- Any column may hold `None`. A column that is left out of an insert becomes `None`.
- NaN and infinity are refused in inserts and filters.
- A numeric column may be compared with any finite number, so `id > 2.5` is valid. Text compares character by character and is case-sensitive, so `"10" < "9"` holds.

**Filters**
- The operators are `=`, `!=`, `<>`, `<`, `<=`, `>`, `>=`, `IS` and `IS NOT`. `<` and `>` leave out the equal value, and `<=` and `>=` keep it. `IS` and `IS NOT` work only with `None`.
- A condition compares a column with a constant. Comparing two columns is out of scope.
- Any other comparison with a missing value is unknown, as in SQL. `NOT` of unknown is unknown. A false part makes an `AND` false, and a true part makes an `OR` true, even next to an unknown part. A row is kept only when its filter is true.
- `AND` and `OR` take one or more conditions, and `NOT` takes exactly one.
- `AND`, `OR` and `NOT` may nest up to `MAX_DEPTH`, which is 100 levels. A list of conditions counts as one `AND` level. In SQL text, brackets and `NOT` may also nest up to 100 levels.

**Errors**
- An unknown or repeated name, an unknown type or operator, a wrong number of values, and malformed input raise `ValueError`. A value of the wrong Python type raises `TypeError`, and so does a string, `bytes`, a dict or a set where a list is expected.
- A filter is checked in full before any row is read, so an error never depends on the data.
- A failed call changes nothing. A failed `INSERT` with several rows adds none of them.

**SQL text**
- `NOT` binds tighter than `AND`, and `AND` binds tighter than `OR`.
- Text values use single quotes, and two single quotes stand for one. A number with a point or an exponent is a `float`. A number must not touch a following letter, so `1OR` is an error.
- One final semicolon is allowed. Comments and quoted names are not supported.
