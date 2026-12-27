# a016: Merge two commit branches with the fewest priority conflicts

**Metadata:** kind coding | topic dynamic programming on sequences, knapsack and intervals | roles SWE | level untagged | round online assessment (OA) | reported Sep 2026 | mentions 3 | difficulty untagged | frequency low

**Source:** This is a reported Amazon interview (Sep 2026). The full question page was available.

## Problem

Two branches of a repository are given as strings, `primary` and `secondary`. Each character is one commit, and the character is the priority of that commit. A letter that comes earlier in the alphabet has a higher priority, so `a` outranks `b`.

You merge the branches into one string that uses every commit once. Commits that came from the same branch must keep their original order. Commits from different branches may be interleaved in any way.

A conflict is a pair of positions in the merged string where the earlier commit has a lower priority than the later commit. In letters, the earlier character is greater than the later one. The pair counts whether its two commits came from the same branch or from different branches.

Return the smallest number of conflicts that any valid merge can have.

Write `get_minimum_conflicts(primary, secondary) -> int`. The source calls the function `getMinimumConflicts`. Also write the helper `count_conflicts(merged) -> int`, which counts the conflicts in one finished string.

## Examples

Examples 1 and 2 come from the source. Examples 3 to 6 are mine.

| # | call | output | why |
|---|---|---|---|
| 1 | `get_minimum_conflicts("zc", "d")` | `2` | `"zcd"` has 2 conflicts, `"zdc"` has 3 and `"dzc"` has 2. |
| 2 | `count_conflicts("zab")` | `2` | Both `a` and `b` come after the lower-priority `z`. |
| 3 | `get_minimum_conflicts("ace", "bdf")` | `0` | The merge `"abcdef"` has no conflict. |
| 4 | `get_minimum_conflicts("zaa", "y")` | `3` | The merge `"zaay"` has 3 conflicts, and `"yzaa"` has 4. |
| 5 | `get_minimum_conflicts("ba", "ba")` | `3` | The merge `"baba"` has 3 conflicts, and `"bbaa"` has 4. |
| 6 | `get_minimum_conflicts("aaa", "aa")` | `0` | Equal priorities never conflict. |

## Constraints

- Each string has between 1 and 1000 characters.
- The source shows only lowercase letters and does not state the character set.

## Variants

The source shows no variants. These three are mine, for practice.

1. **Cross-branch conflicts only:** Count only the pairs whose two commits came from different branches. Write `minimum_cross_conflicts(primary, secondary) -> int`. For `("zc", "d")` the answer is `1`.
2. **Return the merge:** Return one merged string with the fewest conflicts. Write `best_merge(primary, secondary) -> str`. When several merges are equally good, take the next commit from `primary` whenever a best merge still allows it. For `("zc", "d")` the answer is `"zcd"`.
3. **Branches given as runs:** Each branch is a list of `(priority, count)` pairs, where a pair stands for `count` equal commits in a row. The counts can be very large. Write `minimum_conflicts_of_runs(primary_runs, secondary_runs) -> int`. For `[("z", 1), ("a", 2)]` and `[("y", 1)]` the answer is `3`.

## Follow-ups

The source shows no follow-ups. These are mine, for practice.

1. Why not take the smaller of the two next commits at every step?
2. How do you return the merge itself when memory is tight?
3. What changes when there are `k` branches?
4. What changes when a conflict costs the size of the priority gap?
5. How would you test this before you submit it?

## Assumptions

- **Character order:** Characters compare by their code point. This matches the alphabet for lowercase letters. An uppercase letter ranks before every lowercase letter.
- **Character set:** Any character is accepted, because the source does not state an alphabet.
- **Equal priorities:** Two equal characters never form a conflict, in either order.
- **Pairs, not neighbors:** A conflict can join two positions that are far apart.
- **Empty branch:** The source promises at least one commit per branch. The code also accepts an empty string, and the only valid merge is then the other branch.
- **Length limit:** The code does not reject strings longer than 1000 characters.
- **Runs:** A priority must be a string of exactly one character, and a count must be an integer of at least 1. Anything else raises `ValueError`. Neighboring runs may repeat a priority, and an empty list means an empty branch.
