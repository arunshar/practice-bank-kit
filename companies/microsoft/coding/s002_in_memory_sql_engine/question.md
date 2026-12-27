# s002: In-memory single-table SQL engine built from a CSV string

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** MLE, SWE | **Level:** not stated | **Round:** onsite coding, 60 minutes | **Reported:** May 2026 | **Mentions:** 5

**Source:** a reported Microsoft interview (May 2026). The source is tagged hard, its frequency is Medium, and it lists 5 related discussions. The full write-up was available. A listing repeats a one-line summary of it.

## Problem

Write a class `InMemoryDB` that holds one table. Its constructor takes a CSV string. The first line names the columns, and every later line is one row. The interviewer then adds parts one at a time in a single round.

You must write the CSV parser yourself, because a library parser is not accepted. The test inputs are hostile on purpose. They contain commas inside quoted fields, quotes that are written as two quotes, and blanks around columns. Every text value must come back exactly as it was meant.

**Part 1:** `select(columns)` returns the requested columns of every row, in insertion order.

**Part 2:** `select(columns, where=[...])` filters the rows. Each condition is a tuple `(column, operator, value)`, and a row must meet all of them. A string that looks like a number is converted when it meets a number. A comparison between types that do not fit raises an error.

**Part 3:** `select(columns, where=[...], order_by=[...])` sorts the result. Each entry of `order_by` is `(column, "ASC")` or `(column, "DESC")`, and earlier entries count first. Rows that tie on all entries keep their insertion order.

Parts 4 and 5 came up only in some interviews. They are under Variants.

## Examples

Examples 1 to 3 use data and calls from the source. The source describes the result of example 1 in words, and it gives no printed output. The result format and examples 4 and 5 are ours.

**Example 1:** A filter with a projection.

```text
Key,location,weather,temperature,data
1,"Sunnyvale","sunny",100,"datetimestamp"
```

`db.select(["location", "temperature"], where=[("temperature", ">", 50)])` returns `[{"location": "Sunnyvale", "temperature": 100}]`. The cell `100` loads as an `int`, and the quoted cells stay strings.

**Example 2:** Two lines for parser practice.

| CSV text | Fields |
|---|---|
| `a,"b,c",d` | `a` and `b,c` and `d` |
| `"he said ""hi"""` | `he said "hi"` |

**Example 3:** The call shapes that the source shows.

```python
db.select(["col_a", "col_b"])
db.select(cols, where=[("age", ">", 18), ("city", "==", "NYC")])
db.select(cols, where=..., order_by=[("age", "DESC"), ("name", "ASC")])
```

**Example 4 (ours):** This table is used below. Eve has no age.

```text
name,age,city
Ann,30,NYC
Bob,17,NYC
Cid,30,LA
Dee,45,NYC
Eve,,LA
```

| Call | Names in the result |
|---|---|
| `select(["name"], where=[("age", ">", 18), ("city", "==", "NYC")])` | Ann, Dee |
| `select(["name"], where=[("age", ">", 0)], order_by=[("age", "DESC"), ("name", "ASC")])` | Dee, Ann, Cid, Bob |
| `select(["name"], where=[("city", "==", 5)])` | raises `TypeError` |

**Example 5 (ours):** `aggregate([("COUNT", "*"), ("AVG", "age")], group_by=["city"])` on the same table returns `[{"city": "NYC", "COUNT(*)": 3, "AVG(age)": 30.666666666666668}, {"city": "LA", "COUNT(*)": 2, "AVG(age)": 30.0}]`.

## Constraints

- The round lasts 60 minutes and covers about four parts.
- The parser must be your own code.
- The source gives no limit on the number of rows, columns or characters. Assume that the whole table fits in memory.
- The source shows the operators `<`, `>` and `==`.

## Variants

1. **Typing at load time (source):** In some versions, an unquoted numeric cell loads as an `int`, and a quoted cell stays a string. In other versions every cell is text, and conversion happens only in comparisons. Support both with `InMemoryDB(csv_string, typed=True)` and `typed=False`.
2. **Whitespace trimming (source):** Trimming of blanks around a field is optional. Support both with `trim=True` and `trim=False`.
3. **Part 4, aggregation (source, longer version only):** Compute `SUM`, `COUNT`, `AVG`, `MIN` and `MAX` over a column, with an optional `GROUP BY`. Write it as `aggregate(aggregates, where=None, group_by=None)`.
4. **Part 5, changes (source, some interviewers only):** Insert one row, update rows by a filter, and delete rows by a filter. Any order that you derived earlier must be right again when it is next needed. Write these as `insert(row)`, `update(changes, where=None)` and `delete(where=None)`.

## Follow-ups

The source names the four parts after Part 1 as its follow-ups. The questions below are ours, and an interviewer could ask them next.

1. How do you compute aggregates without keeping all rows of each group?
2. The same `ORDER BY` runs thousands of times between changes. What do you change?
3. A filter such as `age == 30` runs often on a large table. How do you avoid reading every row?
4. How would you add `OR` and nested conditions?
5. The CSV is larger than memory. What still works?
6. How would you accept a real SQL string such as `SELECT name FROM t WHERE age > 18`?
7. Several threads read and write the table. What breaks, and how do you fix it?

## Assumptions

The source leaves these points open. Each line states our choice.

**Results and errors**
- `select` returns a list of new dicts, with the keys in the requested order. Changing a result does not change the table.
- An unknown column, operator, direction or function raises `ValueError`. So does an empty or repeated list of requested columns.
- A type mismatch raises `TypeError`. This holds for every operator, `==` included.
- Every condition is checked on every row, so the order of the conditions does not decide whether an error appears.
- We also accept `<=`, `>=` and `!=`.

**CSV**
- Blanks are spaces and tabs. With `trim=True`, blanks around an unquoted field and outside the quotes of a quoted field are dropped. Blanks inside quotes stay. The header follows the same rule.
- With `trim=False`, every blank is data. A blank next to the outside of a quote is then an error.
- A quote inside an unquoted field, text after a closing quote, and a quote that is never closed all raise `ValueError`.
- A line ends with `\n`, `\r\n` or `\r`. Inside quotes, a line break is data. A final line break does not add a row.
- A blank line is skipped. A row with one empty text value is written as `""`.
- A row with the wrong number of fields, an empty header name or a repeated header name raises `ValueError`. So does a text without a header.

**Values**
- An unquoted empty cell is missing and loads as `None`. A quoted empty cell is the empty string.
- An unquoted decimal such as `2.5` or `1e3` loads as a `float`. The source mentions only `int`.
- Only ASCII digits form a number. `nan`, `inf`, `1_000` and a value that overflows a `float` stay text. An unquoted `007` loads as `7`, so quote it to keep the zeros.
- When either side is a number, both sides are compared as numbers. Two strings are compared as text, so `"10" < "9"` holds.
- A missing cell meets no condition, `!=` included. A literal must be text or a finite number. `None` and booleans raise `TypeError`, and NaN and infinity raise `ValueError`.

**Order**
- A column sorts as numbers or as text, and the whole table column decides which. In a typed table it sorts as numbers when at least one cell is a number. In an untyped table it sorts as numbers when every present cell looks numeric. `MIN` and `MAX` use the same rule.
- Sorting a numeric column raises `TypeError` when a selected row holds text that is not numeric.
- `None` counts as larger than every value, so it comes last for `ASC` and first for `DESC`.
- Ties keep insertion order for `DESC` too. Sorting by a column that is not in the result is allowed.

**Aggregates**
- `COUNT(*)` counts rows. The other functions skip `None`.
- Without `group_by` there is exactly one result row. If no value was seen, `COUNT` is 0 and the others are `None`. With `group_by` and no matching row, the result is empty.
- Groups appear in the order of their first row, and `None` forms its own group. Keys are compared as stored, so `5` and `"5"` are different groups.
- `MIN` and `MAX` return the stored cell, and a tie returns the earliest one. `SUM` and `AVG` return numbers.

**Changes**
- `insert` adds a row at the end, and a column that is left out becomes `None`. An untyped table stores inserted numbers as text.
- `update` and `delete` return the number of rows that matched. Without a filter they touch every row. When they raise an error, the table is unchanged.
