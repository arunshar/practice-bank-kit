# o040: OpenSheet: spreadsheet with cell dependencies

**Metadata:** kind coding | topic graph traversal, topological order and union-find | roles SWE | level untagged | round untagged | reported month not shown | mentions 1 | frequency label single report

**Source:** a reported OpenAI interview (month not shown). Only a two-line summary was available, and its last sentence was cut off. It names the parts of the system and gives no interface, examples, limits or follow-ups. The Assumptions section fills those gaps.

## Problem

**What the summary says:** Design and build a spreadsheet system named OpenSheet. Its cells hold values or formulas, and the system works out the dependencies between cells by itself. It must handle cell names such as `A1` and `B2`, numeric literals, and arithmetic formulas that refer to other cells. The text then breaks off after the word "detecting". The missing words are probably about circular references, but the source does not confirm this.

**The task in this bank (my reconstruction):** Implement the class `OpenSheet` with three operations.

- `set_cell(name, value)` puts a number in a cell.
- `set_formula(name, formula)` puts a formula in a cell. A formula combines numbers and cells with `+`, `-`, `*`, `/` and parentheses.
- `get_cell(name)` returns the value that the cell has now.

The sheet must follow these rules.

1. A formula may refer to cells that hold formulas themselves, to any depth.
2. If an input changes after a formula was set, the next read shows the change.
3. A formula may be set before the cells that it refers to.
4. If a cell depends on itself, directly or through other cells, a read of it raises `CycleError`. The sheet must not run forever.
5. A formula may use the same cell more than once. This is legal and is not circular.

A property `formula_evaluations` counts the formula evaluations done so far.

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

**Example 4:** circular formulas in `OpenSheet`.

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

The source reported no variants. These are mine. The first two classes have the same interface as `OpenSheet`. In both, `set_formula` raises `CycleError` when the new formula would be circular, and the sheet stays as it was.

- **Variant 1:** `ReadHeavySheet` serves many reads per write. A read must do no formula evaluation. A write evaluates each affected formula once and leaves the others alone.
- **Variant 2:** `WriteHeavySheet` serves many writes per read. A write must do no formula evaluation. A read evaluates only the formulas that it needs and that may have changed since they were last evaluated, once each. A second read with no write in between evaluates nothing.
- **Variant 3:** `evaluate_sheet(contents)` gets a whole sheet at once, as a mapping from cell name to a number or a formula text. It returns the result of every listed cell in the order of the input. One bad cell must not stop the others, so a failed cell gets a text as its result. A cell on a circle, or one that depends on a circle, gets `#CYCLE!`. A division by zero gives `#DIV/0!`, and a result too large for a float gives `#NUM!`. A cell that needs a failed cell gets a failure text as well.

**Example 6:** Variant 3.

```text
evaluate_sheet({"C1": "=B1*2", "B1": "=A1+1", "A1": 5, "D1": "=1/E1",
                "F1": "=G1", "G1": "=F1", "H1": "=F1+A1", "I1": "=D1+1"})
-> {"C1": 12.0, "B1": 6.0, "A1": 5.0, "D1": "#DIV/0!",
    "F1": "#CYCLE!", "G1": "#CYCLE!", "H1": "#CYCLE!", "I1": "#DIV/0!"}
```

## Follow-ups

The source reported no follow-ups. These are mine.

1. How do you find direct and indirect circular references, and when do you raise the error?
2. Why does a repeated reference not trip your circular check?
3. What do get and set cost in each design? Which design do you pick for a read-heavy load, and which for a write-heavy load?
4. What happens to dependent cells when a value or a formula is overwritten?
5. What breaks if you write the evaluation with plain recursion?
6. How would you show the user which cells form the circle?
7. How would you add a range function such as `SUM(A1:A1000)`?
8. How would you make the sheet safe for several threads?
9. How would you grow this into a shared online sheet with many editors?

## Assumptions

- **Interface:** The three method names, their signatures and `CycleError` are my choice. A single setter that treats text as a formula would work as well.
- **Cut-off sentence:** I read it as circular reference detection.
- **Formula syntax:** A formula is a string with numbers, cell names, `+ - * /`, parentheses, and a leading sign such as `-A1` or `2 * -3`. Spaces between symbols are ignored. One leading `=` is optional.
- **Precedence:** `*` and `/` come before `+` and `-`, and equal operators group from the left. A sign binds tighter than `*`.
- **Number literals:** They use the ten ASCII digits with at most one decimal point, so `.5` and `5.` are legal. Exponents such as `1e3` are not.
- **Cell names:** A name is one or more capital letters from `A` to `Z`, then a row number in ASCII digits. Rows start at 1 and have no leading zero, so `A0`, `A01` and `a1` are bad names. The sheet has no last row or column.
- **Values:** Inputs are finite `int` or `float` numbers, and `bool` is refused. The sheet stores and returns floats.
- **Unset cells:** An unset cell reads as 0.0, both directly and inside a formula. In Variant 3, a cell that is not listed counts as unset.
- **Bad input:** A bad name, value or formula raises `ValueError`, and the old content of the cell stays. In Variant 3, any bad entry raises `ValueError` for the whole call.
- **Division by zero:** Setting the formula is legal. Reading it, or any cell that needs it, raises `ZeroDivisionError`. This includes a divisor that is negative zero.
- **Overflow:** A result too large for a float raises `OverflowError` on a read, and the sheet never returns infinity.
- **Two errors at once:** The error that comes first when the formula is worked out from the left is raised. A circular reference wins over any arithmetic error. Variant 3 follows the same order.
- **When a circle is reported:** `OpenSheet` accepts the formula and raises `CycleError` when you read a cell that is on the circle or that depends on it. Variants 1 and 2 refuse the formula in `set_formula`.
- **Overwriting:** Setting a cell replaces its old content completely, so its old references no longer count.
- **Threads:** The code serves one thread at a time.
