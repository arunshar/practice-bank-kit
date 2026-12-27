# a065: Spreadsheet cells with values and formulas

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** SWE | **Level:** not tagged | **Round:** onsite coding, 30 minutes | **Reported:** Aug 2026 | **Mentions:** 1 | **Difficulty:** medium | **Frequency:** single report

**Source:** a reported Amazon interview (Aug 2026). The full page was available, but it is short. It gives no exact interface, no examples and no limits. It names two public problems as the family: LeetCode 631 (Design Excel Sum Formula) and LeetCode 3484 (Design Spreadsheet).

## Problem

Build a small spreadsheet in memory. A cell can hold a value, and a cell can also hold a formula that refers to other cells. When a cell changes, the formulas that use it must show the new result.

The source says that the interface is open, and that you should ask which one is wanted: direct assignment with sum formulas, evaluation of a formula, or both. I chose "both" for the base problem. The base class is `Spreadsheet(rows, columns)`, and it has these methods:

- `set(cell, value)` stores an integer in a cell.
- `set_formula(cell, formula)` stores a formula in a cell. The formula stays live, so later changes to its inputs change its result.
- `clear(cell)` makes a cell empty.
- `get(cell)` returns the current value of a cell. An empty cell counts as 0.
- `evaluate(formula)` returns the current result of a formula and stores nothing.

A cell name is a column label followed by a row number, such as `A1` or `C12`. A formula starts with `=` and joins one or more terms with `+`. Each term is one of these:

- a whole number, such as `5`
- a cell, such as `A1`
- a rectangle of cells, such as `A1:B3`, given by its top-left and bottom-right corners

A cell that appears several times in a formula counts that many times. Any write replaces what the cell held before. A formula that would make a cell depend on itself is rejected with `ValueError`, and the sheet stays as it was.

## Examples

The source page shows no examples. I wrote the examples below for the base problem. The examples under Variants 1 and 2 are the well-known ones of the public problems, recalled from memory.

**Example 1 (mine):** A formula follows its inputs.

| Call | Returns |
|---|---|
| `set("A1", 4)`, `set("B1", 6)`, `set_formula("C1", "=A1+B1+10")` | nothing |
| `get("C1")` | 20 |
| `set("A1", 1)` | nothing |
| `get("C1")` | 17 |

**Example 2 (mine):** A value replaces a formula in the middle of a chain.

| Call | Returns |
|---|---|
| `set("A1", 2)`, `set_formula("B1", "=A1+A1")`, `set_formula("C1", "=B1+1")` | nothing |
| `get("C1")` | 5 |
| `set("B1", 7)` | nothing |
| `get("C1")` | 8 |
| `set("A1", 100)` | nothing |
| `get("B1")`, `get("C1")` | 7, 8 |

**Example 3 (mine):** A range and a single cell overlap. After `set("A1", 1)`, `set("A2", 2)`, `set("B2", 5)` and `set_formula("D4", "=A1:B2+A1")`, `get("D4")` returns 9. After `set("A1", 10)`, it returns 27.

**Example 4 (mine):** A cycle is refused. After `set("B1", 3)` and `set_formula("A1", "=B1")`, the call `set_formula("B1", "=A1+1")` raises `ValueError`. Both cells still return 3.

## Constraints

The source states no numeric limits. The two public problems use these limits, which I recalled from memory:

- **LeetCode 631:** The height is 1 to 26 rows and the width is `A` to `Z`. Values are from -100 to 100, and there are at most 100 calls.
- **LeetCode 3484:** There are 1 to 1,000 rows and 26 columns. Values are from 0 to 100,000, and there are at most 10,000 calls.

For the base problem, plan for a chain of 20,000 cells in which each formula uses the cell before it. Also plan for 60 layers in which each cell uses two cells of the layer above. The source asks for tests of four cases: a formula cell that is overwritten, chains of dependencies, repeated references and invalid cell names.

## Variants

The source names the first two public problems. I added the third variant to support its follow-up.

1. **LeetCode 631 style:** `ExcelSumSheet(height, width)` takes a number of rows and the last column letter. All cells start at 0. `set(row, column, val)` stores a value, and `get(row, column)` returns one. `sum(row, column, numbers)` stores a live sum of a list of references, where each item is a cell or a range, and it returns the sum. Example: with `ExcelSumSheet(3, "C")`, call `set(1, "A", 2)`. Then `sum(3, "C", ["A1", "A1:B2"])` returns 4. After `set(2, "B", 2)`, `get(3, "C")` returns 6.
2. **LeetCode 3484 style:** `PairSumSheet(rows)` has columns `A` to `Z`, and its cells hold integers only. `set_cell(cell, value)` stores a value, and `reset_cell(cell)` puts it back to 0. `get_value(formula)` evaluates `=X+Y`, where each of X and Y is a cell or a whole number. Example: with 3 rows, `get_value("=5+7")` returns 12. After `set_cell("A1", 10)`, `get_value("=A1+6")` returns 16. After `set_cell("B2", 15)`, `get_value("=A1+B2")` returns 25. After `reset_cell("A1")`, `get_value("=A1+B2")` returns 15.
3. **Fast reads (mine):** `FastReadSpreadsheet` behaves exactly like `Spreadsheet`, but `get` may only look up a stored number. All formula work must finish before a write returns.

## Follow-ups

The first three come from the source. I added the others.

1. Compare recomputing on every write with evaluating at read time. When do you pick each one?
2. How does an update reach the cells that depend on the changed cell?
3. What happens when a formula creates a cycle?
4. What changes if formulas also support subtraction, multiplication or `MAX`?
5. How would you handle many formulas that each cover a very large range?
6. How would you make the sheet safe for several threads?

## Assumptions

- **Interface:** The base problem supports stored values, stored formulas and one-off evaluation. The source leaves this open.
- **Return values:** `set`, `set_formula` and `clear` return nothing. Only the `sum` method of Variant 1 returns a result.
- **Cycles:** A formula is rejected when its cell would depend on itself, directly, inside a range or through other cells. The check uses the sheet as it stands, so it ignores the old formula that is being replaced. Only the references matter for this rule, and the current values do not.
- **Failed calls:** Every invalid input raises `ValueError` and changes nothing.
- **Empty cells:** An empty cell counts as 0. A formula may refer to an empty cell, and the link stays live. Clearing a cell keeps the formulas that refer to it.
- **Cell names:** A name has one or more capital letters from `A` to `Z`, then a row number in the ten ASCII digits with no leading zero. Columns run `A` to `Z`, then `AA`, `AB` and so on. Lowercase letters, spaces and `$` are invalid. Rows start at 1, and a name outside the sheet is invalid.
- **Ranges:** Both corners are included. A range with equal corners, such as `B2:B2`, is one cell. Corners in any other order, such as `B2:A1` or `B1:A2`, are invalid.
- **Repeats:** Overlapping references add up, so `=A1:B2+A1` counts `A1` twice.
- **Formula text:** Only `+` is supported. Spaces, signs, decimals and empty terms are invalid. A whole number may have leading zeros. A number of more than 4,300 digits is also rejected, because Python limits that conversion by default.
- **Values:** Any Python integer is accepted, including negative ones. A `bool`, a float, a string or `None` is invalid.
- **Variant 1:** `numbers` is a non-empty list or tuple of cells and ranges. A plain number is not a valid item. The height has no upper limit here.
- **Variant 2:** The formula has exactly two terms, and ranges are invalid.
- **Threads:** The classes serve one thread at a time.
