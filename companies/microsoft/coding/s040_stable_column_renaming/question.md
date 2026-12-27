# s040: Stable and unique column names across repeated calls

**Metadata:** kind coding, topic arrays, hashing and prefix sums, roles SWE (Software Engineer), level untagged, round onsite coding (round 3 of the reported loop), reported month Sep 2026, mentions 1, difficulty untagged, frequency Single report. The source tags are Hash Table, String, State Management and System Design. A trend guide lists it among implementation questions at senior or principal level that weigh design heavily.

**Source:** a reported Microsoft interview (Sep 2026). The candidate's report gives the signature and the rules. A practice version adds the three-call example, the size limits and one identity rule that the candidate did not state.

## Problem

You are writing a small library that decides which name each column of a table is shown under. That shown name is called the effective name. The library lives for a long time, and callers use it again whenever a table changes.

The reported signature is `List RenameColumns(string tableName, List columnNames)`. Each call passes a table name and the full list of columns that the table has right now. The call returns one effective name per column.

- Replace every `.` in a column name with `_`.
- Two different columns of one table must never have effective names that are equal when case is ignored.
- When the name is already taken, append `_1`, then `_2`, and so on, until you reach a name that is not taken.
- Between calls, columns can be added, dropped, reordered, or brought back after they were dropped.
- A column that once received an effective name must get exactly that name in every later call.
- The output has the same order as the input.
- Tables do not affect each other.

Implement `ColumnRenamer().rename_columns(table_name, column_names)`. One `ColumnRenamer` object serves many tables and many calls.

## Examples

**Example 1 (from the source):** three calls run in this order for the same table `"T"`.

- Call 1: `["colB", "colB_1", "col.B"]` returns `["colB", "colB_1", "col_B"]`
- Call 2: `["col.B", "colB", "new.col"]` returns `["col_B", "colB", "new_col"]`
- Call 3: `["colB_1", "col.B", "col_B"]` returns `["colB_1", "col_B", "col_B_1"]`
- In call 3, the column `col_B` is new. The name `col_B` already belongs to the column `col.B`, so the new column gets `col_B_1`.

**Example 2 (added for this bank):** a literal name looks like a numbered name.

- Call: `["a.b", "a_b_1", "a_b"]` returns `["a_b", "a_b_1", "a_b_2"]`

**Example 3 (added for this bank):** a dropped column comes back.

- Call 1: `["a.b"]` returns `["a_b"]`
- Call 2: `["a_b"]` returns `["a_b_1"]`
- Call 3: `["a_b", "a.b"]` returns `["a_b_1", "a_b"]`

**Example 4 (the identity rule is from the practice version, and the calls were added for this bank):** only the case changes.

- Call 1: `["Col.B"]` returns `["Col_B"]`
- Call 2: `["col.b"]` returns `["Col_B"]`

## Constraints

These limits come from the practice version.

- One call has 0 to $10^5$ columns.
- The number of calls and the number of columns ever seen can both be large.
- One call should take time proportional to the number of columns plus the total characters in their names, with amortized constant time per lookup.

## Variants

1. **One call only (from the source):** The name rules can be practiced alone, without memory between calls. Implement `make_unique_names(names)`. Every position is its own column here, so repeated names are allowed. For example, `["a", "a", "A"]` returns `["a", "a_1", "A_2"]` (example added for this bank).
2. **Case matters for identity (from the source, as an open question):** A second source treats the exact input string as the column's identity, so `colB` and `colb` are two columns. Effective names must still differ when case is ignored. Implement it as `ColumnRenamer(case_sensitive_identity=True)`. For example, `["colB", "colB_1", "colb"]` returns `["colB", "colB_1", "colb_2"]` (example added for this bank).
3. **Literal names first (from the source, as an open question):** A new column with no dot keeps its own name when that name is free, even if a dotted column comes earlier in the same call. Implement it as `ColumnRenamer(literal_names_first=True)`. For example, `["a.b", "a_b", "a_b_1"]` returns `["a_b_2", "a_b", "a_b_1"]` (example added for this bank).

## Follow-ups

1. **From the source:** After the first tests passed, the interviewer asked about names such as `colB` and `colB_1`. What happens when a real column already has a name that looks like a numbered one?
2. **From the source:** Compare a version that restarts its number search each time with a version that does not. Do they return the same names, and how much work does each one do?
3. **Added for this bank:** Many threads call the library at once. How do you keep it correct?
4. **Added for this bank:** The process restarts, or the service runs on several machines. How do names stay stable?
5. **Added for this bank:** The history keeps growing. When can you forget a column?

## Assumptions

- **Column identity:** Case is ignored, so `Col.B` and a later `col.b` are one column. The practice version says this, but the candidate's report does not, so confirm it. Variant 2 covers the other reading.
- **Dots and identity:** `col.B` and `col_B` are different columns, as Example 1 shows.
- **Spelling:** The first spelling seen decides the effective name, and later spellings of the same column get that name unchanged.
- **Repeated columns in one call:** Two entries with the same identity break the rule that shown names are unique, so the call raises `ValueError`. A failed call changes no state.
- **Order of new columns:** New columns receive names in input order. A literal name later in the same call has no priority. Variant 3 changes this.
- **Dropped columns:** A dropped column keeps its name forever, and no other column may take it.
- **Existing number endings:** An ending such as `_1` in the input is ordinary text. A conflict on `x_1` therefore gives `x_1_1`.
- **Comparing case:** Case is compared with Unicode case folding, as Python's `str.casefold` does it. No other Unicode normalization happens.
- **Table names:** Table names are compared exactly, including case.
- **Empty input:** An empty column list returns an empty list. An empty string is treated as an ordinary column name.
- **Wrong types:** A table name or a column name that is not a string raises `ValueError`. Passing one string where the column list belongs also raises `ValueError`.
