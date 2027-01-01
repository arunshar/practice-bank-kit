# o040: OpenSheet: spreadsheet with cell dependencies

**Metadata:** kind coding | topic graph traversal, topological order and union-find | roles SWE | level untagged | round onsite coding, length not shown | last asked Nov 2025 | mentions 1 | difficulty medium | frequency label single report

**Source:** a reported OpenAI interview (Nov 2025). The interface, the three parts and the source examples below follow the full source page.

## Problem

Build a small spreadsheet named OpenSheet, like a tiny version of Excel. A cell has a name such as `A1` or `B2`. It holds a number or a formula that uses other cells.

**Part 1, calculate on demand:** Write a class `Spreadsheet` with these methods.

- `setCell(key, value)` stores a string in a cell. The string is a number such as `"42"`, or a formula that starts with `=`, such as `"=A1+A2"`. Formulas use `+`, `-`, `*` and `/`.
- `getCell(key)` returns the current result of the cell as a float. For a formula, it looks up the other cells.

The sheet saves the text in `setCell` and does the math only in `getCell`. These rules hold:

1. A formula may use cells that hold formulas themselves.
2. If an input changes, the next read of a cell that uses it shows the change.
3. A cell that was never set returns 0 (the source also allows `None`). It counts as 0 inside a formula.
4. When the cells form a circle, `getCell` raises an error. The program must not run forever.

**Part 2, a fast `getCell`:** The interviewer may ask for a `getCell` that takes $O(1)$ time. Write a class `OptimizedSpreadsheet` with the same two methods. A call to `setCell` now brings the changed cell and every cell that depends on it up to date. It raises an error for a formula that would close a circle.

**Part 3, tests:** Write tests for both versions. Cover the four operators, several levels of formulas, circles of one, two and three cells, cells that were never set, and the names `A1` and `A10` in one formula.

## Examples

Examples 1 to 4 come from the source. Examples 5 to 8 are mine.

**Example 1:** both parts.

```text
setCell("A1", "1")
setCell("A2", "2")
setCell("A3", "=A1 + A2")
setCell("A4", "=A3 + A2")
setCell("A5", "=A3 + A4")
getCell("A3") -> 3.0
getCell("A4") -> 5.0
getCell("A5") -> 8.0
setCell("A1", "10")
getCell("A3") -> 12.0
getCell("A5") -> 26.0
getCell("Z99") -> 0.0
```

**Example 2:** circles.

```text
# Part 1: the error comes on the read.
A1 = "=A2 + 1", A2 = "=A3 + 1", A3 = "=A1 + 1"
getCell("A1") -> raises an error
B1 = "=B1 + 1"
getCell("B1") -> raises an error

# Part 2: the error comes on the write, in a new sheet.
setCell("A1", "=A1 + 1") -> raises an error
A1 = "=A2", then setCell("A2", "=A1") -> raises an error
B1 = "=B2", B2 = "=B3", then setCell("B3", "=B1") -> raises an error
```

**Example 3:** names that start alike.

```text
A1 = "5", A10 = "100", A2 = "=A1 + A10"
getCell("A2") -> 105.0
setCell("A1", "10")
getCell("A2") -> 110.0
```

**Example 4:** short cases, each in a new sheet.

| Cells | Read | Result |
|---|---|---|
| `A1="5"`, `A2="=A1 + 3"` | `A2` | 8.0, and 13.0 after `A1` becomes `"10"` |
| `A1="1"`, `A2="2"`, `B1="=A1 + A2"`, `B2="=B1 * 2"`, `C1="=B1 + B2"` | `C1` | 9.0, and 21.0 after `A1` becomes `"5"` |
| `A1="10"`, `A2="3"`, and one formula for each operator on `A1` and `A2` | `+`, `-`, `*`, `/` | 13.0, 7.0, 30.0 and about 3.333 |
| `A1="=Z99 + 5"` | `A1` | 5.0 |

**Example 5:** a repeated reference is legal.

```text
A1 = "10", E1 = "=A1 * A1 + A1"
getCell("E1") -> 110.0
```

**Example 6:** division by zero.

```text
setCell("Q1", "=7 / Z9")
getCell("Q1") -> raises ZeroDivisionError
setCell("Z9", "2")
getCell("Q1") -> 3.5
```

**Example 7:** brackets and `SUM` (follow-ups 1 and 2), with A1 = 1, A2 = 2, A3 = 3, B1 = 10 and B2 = 20.

```text
"=(A1 + A2) * -A3"      -> -9.0
"=SUM(A1:B2)"           -> 33.0
"=SUM(A1:A3, B1, -4)"   -> 12.0
```

**Example 8:** undo and redo (follow-up 5).

```text
setCell("A1", "1")
setCell("B1", "=A1 + 1")
setCell("A1", "5")
getCell("B1") -> 6.0
undo()        -> True
getCell("B1") -> 2.0
redo()        -> True
getCell("B1") -> 6.0
redo()        -> False
```

## Constraints

The source gives no limits. These are this bank's choices.

- A chain of formulas can be 20,000 cells long, and brackets can be nested 20,000 deep.
- One call to `getCell` in Part 1 evaluates each formula that it needs at most once.
- In Part 2, `getCell` evaluates no formula. `setCell` evaluates each affected formula once and leaves the others alone.
- One range in `SUM` covers at most 100,000 cells.
- Use the Python standard library only. Do not use `eval`.

The tests read a property `formula_evaluations`, which counts the formula evaluations so far. The property is this bank's addition, and it exists in all the sheet classes.

## Variants

These two are this bank's own practice variants. Nobody reported them.

- **Write-heavy sheet:** `WriteHeavySheet` has the same two methods and serves many writes per read. `setCell` must do no formula evaluation, and it raises the circle error as in Part 2. `getCell` evaluates only the formulas that it needs and that may have changed since they were last evaluated, once each. A second read with no write in between evaluates nothing.
- **Whole sheet at once:** `evaluate_sheet(contents)` gets a mapping from cell name to text. It returns the result of every listed cell in the order of the input. One bad cell must not stop the others, so a failed cell gets a text as its result. A cell on a circle, or one that depends on a circle, gets `#CYCLE!`. A division by zero gives `#DIV/0!`, and a result too large for a float gives `#NUM!`. A cell that needs a failed cell gets a failure text as well.

```text
evaluate_sheet({"C1": "=B1*2", "B1": "=A1+1", "A1": "5", "D1": "=1/E1",
                "F1": "=G1", "G1": "=F1", "H1": "=F1+A1", "I1": "=D1+1"})
-> {"C1": 12.0, "B1": 6.0, "A1": 5.0, "D1": "#DIV/0!",
    "F1": "#CYCLE!", "G1": "#CYCLE!", "H1": "#CYCLE!", "I1": "#DIV/0!"}
```

## Follow-ups

**Reported:**

1. How do you support brackets, and functions such as `SUM`?
2. How do you handle a range, as in `=SUM(A1:A10)`?
3. What happens when a formula divides by zero?
4. How do you save the sheet to a file?
5. How can a user undo and redo changes?
6. How do you handle two people who edit at the same time?

In this bank, every sheet class accepts the formulas of follow-ups 1 and 2. The class `HistorySpreadsheet` covers follow-ups 4 and 5. It works like Part 2 and adds `undo()`, `redo()`, `to_json()` and the class method `from_json(text)`.

**Written for this bank:**

7. Why does a repeated reference not trip your circle check?
8. What do `getCell` and `setCell` cost in each design? Which design do you pick for a read-heavy load, and which for a write-heavy load?
9. What breaks if you write the evaluation with plain recursion?
10. How would you show the user which cells form the circle?
11. How would you make the sheet safe for several threads?

## Assumptions

- **Errors:** The source raises `ValueError` for a circle, with a message that starts with "Circular dependency". This bank raises `CycleError`, which is a kind of `ValueError`.
- **A refused formula:** When Part 2 refuses a formula, the cell keeps its old content. The source's sample deletes the cell and names the old content as the other choice, so ask.
- **Missing cells:** They return 0.0.
- **Number text:** A number has ASCII digits, at most one decimal point and an optional sign in front, so `-5`, `.5` and `5.` are legal. Exponents such as `1e3` and words such as `nan` are not.
- **Spaces:** Spaces at both ends of the text and between symbols are ignored.
- **Precedence:** `*` and `/` come before `+` and `-`, and equal operators group from the left.
- **Signs:** A sign in front of an operand, as in `=-A1` or `=2 * -3`, belongs to follow-up 1. It binds tighter than `*`.
- **Cell names:** A name is one or more capital letters from `A` to `Z`, then a row number in ASCII digits. Rows start at 1 and have no leading zero, so `A0`, `A01` and `a1` are bad names. The sheet has no last row or column.
- **Bad input:** A bad name, number or formula raises `ValueError`, and the old content of the cell stays. A value that is not a string is bad input. In `evaluate_sheet`, any bad entry raises `ValueError` for the whole call.
- **Division by zero:** Setting the formula is legal. Reading it, or any cell that needs it, raises `ZeroDivisionError`. This includes a divisor that is negative zero.
- **Overflow:** A result too large for a float raises `OverflowError` on a read, and the sheet never returns infinity.
- **Two errors at once:** The error that comes first when the formula is worked out from the left is raised. A circle wins over any arithmetic error.
- **Circles in Part 1:** `setCell` accepts the formula. A read raises the error for a cell on the circle and for a cell that depends on it.
- **`SUM`:** It takes one or more arguments, separated by commas. Each argument is a formula or a range. The name is written in capital letters.
- **Ranges:** `A1:B2` is the rectangle between two opposite corners, in either order. Cells that were never set count as 0. A range is legal only as a whole argument of `SUM`. Its cells are added row by row, from left to right.
- **Undo and redo:** Each successful `setCell` is one step, and there is no limit on the number of steps. `undo` and `redo` return `False` when nothing is left. A new change clears the redo steps. A refused change is not a step and leaves both histories alone.
- **Saving:** The saved form is JSON with a version number and the original text of each cell. The history is not saved. Loading raises `ValueError` for text in another form and `CycleError` for a sheet with a circle.
- **Threads:** The code serves one thread at a time.
