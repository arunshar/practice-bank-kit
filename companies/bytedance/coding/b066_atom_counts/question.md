# b066: Count atoms in a chemical formula

**Kind:** coding | **Topic:** stack and parsing | **Roles:** SWE | **Level:** not stated | **Round:** not stated | **Reported month:** not shown | **Mentions:** 1 | **Difficulty:** not stated

**Source:** a reported ByteDance interview (month not shown). Only a short summary of this question was available. It gave the task, one example and a hint, and it named the question as the same problem as LeetCode 726. The grammar below follows the standard form of that problem, restated here. It is not text from the report.

## Problem

Write `count_atoms(formula: str) -> dict[str, int]`. The string `formula` is a chemical formula, and the function returns how many atoms of each element it contains.

A formula is one or more units written next to each other. A unit is one of two things.

- **Element:** The name is one uppercase letter followed by zero or more lowercase letters, such as `H`, `Mg` or `O`. A count can follow the name.
- **Group:** A group is a smaller formula inside round brackets. A count can follow the closing bracket, and it multiplies every atom inside the group. Groups can be nested.

A missing count means 1. Counts can have several digits.

Also write `count_of_atoms(formula: str) -> str`, which returns the same result as one string. It lists the element names in sorted order, and each name is followed by its total when the total is above 1.

## Examples

This example comes from the source, which gives the two counts.

| Input | Counts | As a string |
|---|---|---|
| `"H2(O(H)2)2"` | `H: 6, O: 2` | `"H6O2"` |

The string column follows from the rules above. The remaining examples are mine.

| Input | Counts | As a string | What it checks |
|---|---|---|---|
| `"H2O"` | `H: 2, O: 1` | `"H2O"` | a missing count |
| `"Mg(OH)2"` | `Mg: 1, O: 2, H: 2` | `"H2MgO2"` | a two-letter name and sorted output |
| `"(C6H12O6)10"` | `C: 60, H: 120, O: 60` | `"C60H120O60"` | counts with several digits |
| `"CoCO"` | `Co: 1, C: 1, O: 1` | `"CCoO"` | `Co` and `CO` are different |
| `"((H)2)3H"` | `H: 7` | `"H7"` | nested multipliers and a repeated element |

## Constraints

The source gives no limits. This entry uses the following limits.

- The formula has at most $10^5$ characters.
- Brackets can be nested to any depth that fits in that length, which is about 50,000 levels.
- Totals can exceed 64 bits, because nested counts multiply.

## Variants

The source reports no variant. These three are mine.

1. **Mixed brackets:** Write `count_atoms_mixed_brackets`. Groups can use `()`, `[]` or `{}`, and each closing bracket must match its own kind. For example, `"K4[ON(SO3)2]2"` gives `K: 4, O: 14, N: 2, S: 4`.
2. **Hydrates:** Write `count_atoms_hydrate`. A formula can have several parts joined by a middle dot, and each part can start with a coefficient. For example, `"CuSO4·5H2O"` gives `Cu: 1, S: 1, O: 9, H: 10`.
3. **Balanced equation:** Write `is_balanced`. It takes an equation such as `"2H2 + O2 = 2H2O"` and says whether both sides hold the same atoms.

## Follow-ups

The source reports no follow-up. These are mine.

1. The source hints at a stack of count maps or at recursion. When does the stack of maps become slow, and can you avoid the repeated merging?
2. How does the code report malformed text, such as `"H2)"`, `"()"` or `"2H"`?
3. What happens when the brackets are nested 50,000 levels deep?
4. The formula arrives one character at a time. Which method still works?
5. How would you compute the molar mass from the same parser?

## Assumptions

The source leaves these points open. This entry makes the following choices.

- **Return format:** The report shows counts per element and does not name a type. `count_atoms` returns a dictionary whose order does not matter. `count_of_atoms` returns the string of the standard form.
- **Sorted order:** Names are compared as ordinary strings, so a name comes before any longer name that starts with it. `C` comes before `Ca`, and `Ca` comes before `Cl`.
- **Unknown elements:** The code checks the shape of a name and does not check it against the periodic table. `Xyz` is accepted.
- **Counts:** A count starts with a digit from 1 to 9. So `H1` is accepted and means `H`, while `H0` and `H02` raise `ValueError`.
- **Zero length:** An empty formula and an empty group `()` raise `ValueError`.
- **Touching units:** Neighboring units need no separator. An element that appears again adds to its earlier total, so `HH` equals `H2`. Neighboring groups such as `(H)2(H)3` add up in the same way.
- **Malformed text:** Unmatched brackets, a lowercase letter with no uppercase letter before it, and a number with no unit before it raise `ValueError`.
- **Characters:** Only ASCII letters, the ten ASCII digits and brackets are legal. Spaces and non-ASCII digits raise `ValueError`. The base problem allows only round brackets.
- **Coefficients:** A leading number such as the one in `2H2O` is legal only in variants 2 and 3. It follows the same rule as a count, so it cannot start with zero.
- **Equations:** An equation has exactly one `=`, and `+` separates the terms. Spaces around a term are ignored. Ion charges such as `Na+` are not supported.
- **Very long numbers:** Python by default refuses to convert between integers and text above 4300 digits. It raises `ValueError` in that case, and this entry keeps that behavior.
