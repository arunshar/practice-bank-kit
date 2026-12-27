# g056: Nested List Weight Sum (LC 339) with a string-parsing follow-up

**Metadata:** kind coding | topic trees, tries and linked lists | roles SWE | level not stated | round onsite coding, 45 minutes | reported Aug 2026 | mentions 1 | source: a reported Google interview (Aug 2026)

## Problem

You receive a list whose items are either integers or further lists of the same kind. Every integer has a depth. An integer in the outermost list has depth 1, and each extra level of brackets adds 1 to the depth.

Return the sum of every integer multiplied by its depth.

The interviewer expects two traversals of the parsed structure. The first is a depth-first search (DFS) that passes the current depth down. The second is a breadth-first search (BFS) that handles one level at a time. You should compare how the two use memory when the nesting is very deep.

## Examples

| Input | Output | Working |
| --- | --- | --- |
| `[3, 8, [2, 14], [2, [91]]]` | 320 | 3x1 + 8x1 + 2x2 + 14x2 + 2x2 + 91x3 |
| `[2, [91]]` | 184 | 2x1 + 91x2 (the hand-trace case for the string parser) |
| `[]` | 0 | The list holds no integers. |

## Variants

1. **DFS with depth passed down:** A recursive walk adds `value * depth` for each integer.
2. **BFS by level:** A queue holds one level at a time, and the depth counter rises after each level.
3. **Iterative DFS:** An explicit stack replaces recursion so very deep input cannot overflow the call stack.
4. **Related variant (not in the report):** The inverse weight sum (LC 364) gives the deepest integers weight 1 and the outermost integers the largest weight.

## Follow-ups

1. **Raw string input:** The nested structure arrives as a string such as `"[3, 8, [2, 14], [2, [91]]]"`. Compute the answer in one pass without building the list. The depth rises at `[` and falls at `]`. Digits build up multi-digit numbers. Each finished number adds its value times the current depth, so a number must be flushed at a comma, at a closing bracket and at the end of the input.
2. **Stack behavior:** Explain when recursion depth becomes unsafe and which version you would ship for input with very deep nesting.

## Assumptions

**Assumptions:**

- Integers may be negative or zero, and they may be large. Python integers do not overflow, but in Java or C++ the answer should use a 64-bit type.
- Empty lists are allowed at any level, and they add nothing to the sum.
- The string input is always one bracketed list. A bare integer such as `"5"` is treated as malformed.
- The string may contain spaces around numbers, commas and brackets. A space inside a number, as in `"[1 2]"`, is malformed.
- Malformed strings raise an error. They do not return a partial sum.
- A negative number is written as `-` followed directly by digits. A plus sign is not allowed.
- For the inverse variant, the maximum depth is the deepest level that holds an integer, so trailing empty lists do not change the answer.
