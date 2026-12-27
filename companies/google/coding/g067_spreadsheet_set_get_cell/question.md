# g067: Spreadsheet set_cell and get_cell with formula follow-ups

**Metadata:** kind coding, topic graph traversal, topological order and union-find, roles SWE and Applied AI, level Senior, round Onsite Coding 1, reported Jul to Sep 2026 (report dated Oct 2026), mentions 1.

**Source:** A reported Google interview (Oct 2026).

## What the report recorded

The interviewer asked the candidate to implement `set_cell` and `get_cell` for a spreadsheet. The interviewer stated three requirements at once and did not say that the second and third were follow-ups. The report did not record the text of the second and third requirements. The tags on the report were "spreadsheet" and "dependency", so the follow-ups probably involved formulas that refer to other cells. No source text confirms this.

The round went badly for process reasons. The candidate tried to design for all three requirements at once. Halfway through, the interviewer said to build only the basic function first. The interviewer then asked for several dry runs and gave no feedback on them. Later the interviewer dropped the third requirement and asked for the second with about five minutes left. The candidate finished it quickly and was told it was fine, but the recruiter rated the round below expectations. The reporter also questioned why a senior loop held only two coding rounds and one design round. The other rounds of that loop are g036 and g081.

Because the follow-up text is missing, this bank entry reconstructs the most likely three-part question. The reconstruction is stated in the **Assumptions:** list below.

## Problem (reconstructed)

You are building the storage layer of a spreadsheet. Each cell has a name made of column letters and a row number, such as `A1` or `BC12`.

**Part 1 (base):** Implement `set_cell(cell, value)` and `get_cell(cell)`. A value is an integer. Reading a cell that was never set returns 0.

**Part 2 (formulas):** A value may also be a formula string that starts with `=`. A formula is a sum of terms joined by `+` or `-`. Each term is an integer literal or a cell name, for example `=A1+B2-3`. The method `get_cell` must return the evaluated integer. If a formula depends on itself, directly or through other cells, the spreadsheet must report a cycle.

**Part 3 (fast reads):** Reads are far more frequent than writes. Make `get_cell` run in $O(1)$ time. When a cell changes, every cell that depends on it must show the new value on the next read. A write that would create a cycle must be rejected, and the sheet must stay exactly as it was before that write.

## Examples

Part 1:

```
set_cell("A1", 5)
get_cell("A1")   -> 5
get_cell("Z9")   -> 0
set_cell("A1", 7)
get_cell("A1")   -> 7
```

Part 2:

```
set_cell("A1", 5)
set_cell("B1", "=A1+3")
set_cell("C1", "=A1+B1-1")
get_cell("C1")   -> 12      (5 + 8 - 1)
set_cell("A1", 10)
get_cell("C1")   -> 22      (10 + 13 - 1)
set_cell("A1", "=C1")
get_cell("A1")   -> cycle error (A1 -> C1 -> A1)
```

Part 3:

```
set_cell("A1", 1)
set_cell("B1", "=A1+A1")
set_cell("C1", "=B1+A1")
get_cell("C1")   -> 3
set_cell("A1", 4)
get_cell("C1")   -> 12      (B1 = 8, C1 = 8 + 4)
set_cell("A1", "=C1")      -> rejected with a cycle error
get_cell("A1")   -> 4       (the sheet is unchanged)
```

## Variants

1. **Part 1 only:** The plain key-value store with a default of 0.
2. **Lazy formulas (Part 2):** Store the raw formulas and evaluate on each read with depth-first search and a memo table. A cycle surfaces as an error at read time.
3. **Eager formulas (Part 3):** Keep cached values and a reverse dependency graph. Detect a cycle at write time and propagate changes to dependents in topological order.
4. **Range functions:** A formula may use `SUM(A1:B3)`, which expands to every cell in the rectangle. This changes only the parser, because the range becomes a list of dependencies.

## Follow-ups

1. Which requirements are follow-ups, and in what order should you build them? (The report's main lesson.)
2. What happens when a write would create a cycle? Should it fail at write time or at read time?
3. Reads dominate writes. How do you make reads $O(1)$, and what does a write cost then?
4. A cell that many cells depend on changes. How do you avoid recomputing a dependent more than once?
5. How would you add `SUM` over a range, or other functions such as `MAX`?
6. How would this work at the scale of a shared online spreadsheet with many concurrent editors?

## Assumptions

**Assumptions:**

1. The second requirement is formulas with cell references, and the third is $O(1)$ reads with propagation. The report tags support this, but the exact text is unrecorded.
2. Cell names match the pattern of one or more uppercase letters followed by a positive integer. Lowercase input is normalized to uppercase.
3. Values are Python integers, so large values never overflow.
4. A cell that was never set reads as 0, and a formula may refer to such a cell.
5. A formula holds only `+`, `-`, integer literals and cell names. Spaces are ignored. Multiplication and parentheses are out of scope unless the interviewer asks.
6. A cycle raises `ValueError`. In the eager version the write is rejected and the old state is kept. In the lazy version the write is accepted and the read raises.
7. Setting a cell to a plain integer removes its old formula and its old dependency edges.
8. A self reference such as `A1 = "=A1"` counts as a cycle.
