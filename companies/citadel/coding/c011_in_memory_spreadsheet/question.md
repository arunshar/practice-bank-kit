# c011: Spreadsheet cells with values and formulas

**Metadata:** kind coding | topic graph traversal, topological order and union-find | roles SWE on Treasury Engineering | level experienced hire | round phone screen, about 60 minutes | reported Oct 2026 | mentions 1 | difficulty medium

**Source:** a reported Citadel interview (Oct 2026). The source is a short statement with tips. It showed no examples and no formula syntax, and three of its panels were closed. The Assumptions section fills those gaps.

## Problem

Build a small spreadsheet in Python that lives in memory. It has three operations.

- `set_cell(name, value)` puts a number in a cell.
- `set_formula(name, formula)` puts a formula in a cell. A formula combines other cells with `+`, `-`, `*` and `/`.
- `get_cell(name)` returns the value that the cell has now. If an input changed after the formula was set, the result must show the change.

Then extend the sheet in three ways.

1. A formula may refer to cells that hold formulas themselves, to any depth.
2. A cell may end up depending on itself, either directly or through other cells. The sheet must raise an error and must not run forever.
3. A formula may use the same cell more than once. This is legal and must not be reported as circular.

About 15 minutes of the hour go to your background before the coding starts. Working code does not finish the round. The interviewer keeps asking about your design choices and what they mean for the business, and the report says that this closing talk weighs heavily.

Implement the base problem as the class `Spreadsheet`. A property `formula_evaluations` counts the formula evaluations done so far. `CycleError` is the error for a circular formula.

## Examples

The source showed no examples. All of these are mine.

**Example 1:** one formula.

```text
set_cell("A1", 10)
set_cell("B1", 4)
set_formula("C1", "A1 + B1 * 2")
get_cell("C1")  -> 18.0
```

**Example 2:** a nested formula, continuing from Example 1.

```text
set_formula("D1", "C1 / B1 - A1")
get_cell("D1")  -> -5.5
set_cell("B1", 5)
get_cell("C1")  -> 20.0
get_cell("D1")  -> -6.0
```

**Example 3:** repeated references, with A1 = 10.

```text
set_formula("E1", "A1 * A1 + A1")
get_cell("E1")  -> 110.0
```

**Example 4:** circular formulas in the base class.

```text
set_formula("G1", "G1 + 1")
get_cell("G1")  -> raises CycleError

set_formula("H1", "I1 + 1")
set_formula("I1", "J1 * 2")
set_formula("J1", "H1 - 3")
get_cell("H1")  -> raises CycleError
set_cell("J1", 4)
get_cell("H1")  -> 9.0
```

**Example 5:** an unset cell and a division by zero.

```text
get_cell("Z9")  -> 0.0
set_formula("Q1", "7 / Z9")
get_cell("Q1")  -> raises ZeroDivisionError
set_cell("Z9", 2)
get_cell("Q1")  -> 3.5
```

## Constraints

The source gave no limits. These are my choices.

- A chain of formulas can be 20,000 cells long, and parentheses can be nested 20,000 deep.
- One call to `get_cell` evaluates each formula that it needs at most once, and evaluates no other formula.
- Use the Python standard library only. Do not use `eval`.

## Variants

The source asks candidates to compare designs for different workloads. The two classes below turn that comparison into code, and their exact contracts are mine. Both have the same interface as `Spreadsheet`. In both, `set_formula` raises `CycleError` when the new formula would be circular, and the sheet stays as it was.

- **Variant 1:** `ReadHeavySpreadsheet` serves many reads per write. A read must do no formula evaluation. A write evaluates each affected formula once and leaves the others alone.
- **Variant 2:** `WriteHeavySpreadsheet` serves many writes per read. A write must do no formula evaluation. A read evaluates only the formulas that it needs and that may have changed since they were last evaluated, once each. A second read with no write in between evaluates nothing.

## Follow-ups

These come from the source.

1. How do you support nested formulas?
2. How do you find direct and indirect circular references, and when do you raise the error?
3. Why does a repeated reference not trip your circular check?
4. What do get and set cost in each design? Which design do you pick for a read-heavy load, and which for a write-heavy load?
5. What happens to dependent cells when a value or a formula is overwritten?
6. What do these choices mean for the business that uses the sheet?

These are my additions.

7. How would you add a range function such as `SUM(A1:A1000)`?
8. How would you make the sheet safe for several threads?
9. Would you keep floats for money?

## Assumptions

- **Formula syntax:** A formula is a string with numbers, cell names, `+ - * /`, parentheses, and a leading sign such as `-A1` or `2 * -3`. Spaces are ignored. One leading `=` is optional.
- **Precedence:** `*` and `/` come before `+` and `-`, and equal operators group from the left. A sign binds tighter than `*`.
- **Number literals:** They use the ten ASCII digits with at most one decimal point, so `.5` and `5.` are legal. Exponents such as `1e3` are not.
- **Cell names:** A name starts with a letter or an underscore. Letters, underscores and ASCII digits may follow. Letters from any alphabet are legal, and case matters.
- **Values:** Inputs are finite `int` or `float` numbers, and `bool` is refused. The sheet stores and returns floats.
- **Unset cells:** An unset cell reads as 0.0, both directly and inside a formula.
- **Bad input:** A bad name, value or formula raises `ValueError`, and the old content of the cell stays.
- **Division by zero:** Setting the formula is legal. Reading it, or any cell that needs it, raises `ZeroDivisionError`. This includes a divisor that is negative zero.
- **Overflow:** A result too large for a float raises `OverflowError` on a read, and the sheet never returns infinity.
- **Two errors at once:** The error that comes first when the formula is worked out from the left is raised. A circular reference wins over any arithmetic error.
- **When a circle is reported:** `Spreadsheet` accepts the formula and raises `CycleError` when you read a cell that is on the circle or that depends on it. The two variants refuse the formula in `set_formula`.
- **Overwriting:** Setting a cell replaces its old content completely, so its old references no longer count.
