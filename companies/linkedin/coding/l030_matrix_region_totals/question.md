# l030: Matrix rectangle sums with updates (online assessment)

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE, listed for a part-time AI trainer (LLM code rater) position | **Level:** untagged | **Round:** online assessment on HackerRank, 90 minutes, camera on, no outside help, shared with five TypeScript multiple choice questions about code quality | **Reported month:** Apr 2026 (last asked 8 Apr 2026) | **Difficulty:** medium | **Mentions:** 1 report

**Source:** a reported LinkedIn interview (Apr 2026). The full page is available. It gives the two query kinds, one console example with its expected output, and the input layout. It shows no limits.

## Problem

Read a matrix of integers and a list of queries. Handle the queries in order. There are two kinds:

- A `get` query asks for the sum of all cells in a rectangle.
- A `set r c v` query replaces the value at row `r` and column `c` with `v`. Every later `get` must see the new value.

Rows and columns are numbered from 0. Return the answers of the `get` queries in order. The assessment asks for Python, and reading the input correctly is part of the grade.

There are two ways to name a rectangle here, so read this carefully:

- **In the classes and in `answer_queries`:** `get r1 c1 r2 c2` names the top left corner `(r1, c1)` and the bottom right corner `(r2, c2)`. Both corners belong to the rectangle. This is my practice form.
- **In the console input of `run_text`:** `get a b c d` covers rows `a` to `b - 1` and columns `c` to `d - 1`. The two row bounds come first. This is the only reading I found that fits the source's later outputs.

Write three pieces:

1. `RectangleSums(matrix)` is a class with the methods `get(r1, c1, r2, c2)` and `set(r, c, value)`.
2. `answer_queries(matrix, queries)` takes queries as tuples such as `("get", 0, 0, 1, 1)` and `("set", 1, 1, 2)`. It returns a list of integers.
3. `run_text(text)` reads the whole console input as text and returns the console output as text.

The console input has this layout, which the source shows:

```text
R
C
R lines with C space-separated integers each
Q
Q lines, each one a get or a set query
```

The output holds one answer per line.

## Examples

Example 1 is from the source:

```text
input:
2
3
1 2 3
4 5 6
5
get 0 2 1 3
set 0 1 10
get 0 2 1 3
set 0 0 -3
get 0 1 0 2

output shown by the source:   14, 24, 7
output under the stated rule: 16, 24, 7
```

The source explains its first value as 1 + 2 + 5 + 6. Those four cells are not a rectangle. Rows 0 to 1 and columns 1 to 2 hold 2, 3, 5 and 6, so the tests expect 16.

Examples 2 to 4 are mine. Example 2 uses inclusive corners:

```text
matrix =  3  0  1
          5  6 -2
          1  2  0

get 0 0 1 1   ->  14
set 1 1 2
get 0 0 2 2   ->  12
get 1 1 1 1   ->  2
set 2 2 -4
get 1 1 2 2   ->  -2

answers = [14, 12, 2, -2]
```

Example 3 shows the compact text form of Variant 3, also with inclusive corners:

```text
input:
2 3 3
1 2 3
4 5 6
get 0 1 1 2
set 0 1 -2
get 0 0 0 2

output:
16
2
```

Example 4 has one cell:

```text
matrix = 7
get 0 0 0 0 -> 7
set 0 0 0
get 0 0 0 0 -> 0
```

## Constraints

The source gives no limits. These are my practice limits:

- $1 \le R, C \le 500$.
- $0 \le Q \le 20000$, and the two kinds of query can be mixed in any order.
- Values are integers in $[-10^9, 10^9]$.
- Adding up every cell of the rectangle for each `get` should be treated as too slow.

## Variants

The source shows none. I added all three for practice.

1. **Add to a rectangle:** `RectangleAddSums(matrix)` has `add(r1, c1, r2, c2, delta)`, which adds `delta` to every cell of a rectangle, and the same `get`. With the matrix of Example 2, `add 0 0 1 1 10` makes `get 0 0 2 2` return 56 and `get 1 1 2 2` return 16.
2. **Set a whole rectangle:** `RectangleSetSums(matrix)` has `set(r1, c1, r2, c2, value)`, which replaces every cell of a rectangle with `value`, and the same `get`. With the matrix of Example 2, `set 0 1 2 1 4` makes `get 0 0 2 2` return 20 and `get 1 1 2 2` return 6.
3. **Compact input layout:** `run_header_text(text)` reads a first line `R C Q`, then R rows and Q query lines. Its `get r1 c1 r2 c2` uses inclusive corners. Example 3 shows it.

## Follow-ups

The source shows no follow-up questions. These are mine. Numbers 6 to 8 grow out of the source's notes.

1. What would you change if there were a million `get` queries and only a few `set` queries?
2. What would you change if the matrix had a billion rows and columns but only a few nonzero cells?
3. How would you make the class safe when several threads call it?
4. What changes in a language with fixed-size integers?
5. The same assessment has five TypeScript questions that ask you to judge code quality. The questions are not shown. What would you check in each snippet?
6. The source names the arguments `r1 c1 r2 c2`, but its outputs fit a different order. What do you do in a test where you cannot ask anyone?
7. The assessment text shows the matrix rows with commas, but the real input uses spaces. How do you make sure your parser reads the real input?
8. Why is it risky to rebuild a full table of totals after every `set`?

## Assumptions

- **Meaning of set:** `set r c v` assigns `v` to one cell. The source states this.
- **Corners in the classes:** Both corners are inside the rectangle, so equal corners name one cell. A reversed pair raises `ValueError`.
- **Ranges in `run_text`:** The source writes the names `r1 c1 r2 c2` and is unsure about the upper bounds. I read the four numbers as `a b c d`, rows `[a, b)` and columns `[c, d)`. This matches the values 24 and 7. The value 14 matches no rectangle reading that I found, so it is not confirmed.
- **Empty ranges in `run_text`:** `a == b` or `c == d` is legal and sums to 0. `a > b`, `c > d` or a bound outside 0 to R (or 0 to C) raises `ValueError`.
- **Indices:** Numbering starts at 0. A negative index, or one past the end, raises `ValueError`.
- **Matrix shape:** The matrix has at least one row and one column, and all rows have the same length. Any other shape raises `ValueError`, and so does a flat list of numbers.
- **Values:** Every index and value is an integer. Floats and booleans raise `ValueError`.
- **Caller data:** The code copies the matrix and leaves the caller's lists unchanged.
- **Order of effects:** A `set` affects only the queries after it. Setting a cell to its current value is legal and changes no answer.
- **Bad queries:** An unknown name or a wrong number of arguments raises `ValueError`. Names are lowercase.
- **Text input of `run_text`:** Values are separated by any whitespace, and line breaks carry no meaning. A comma is not a separator and raises `ValueError`. Too few or too many values raise `ValueError`.
- **Text input of `run_header_text`:** Blank lines are skipped, and the number of rows and queries must match the first line, or `ValueError` is raised.
- **Integers in text:** An integer is an optional sign followed by the ASCII digits 0 to 9.
- **Text output:** Answers are joined by newlines with no newline at the end. The output is an empty string when there is no `get`.
