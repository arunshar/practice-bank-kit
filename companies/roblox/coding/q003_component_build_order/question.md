# q003: Build order from dependency declarations with a fixed tie-break

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** SWE, MLE | **Level:** not stated | **Round:** phone screen and onsite coding, including the MLE coding round, 45 minutes | **Reported:** Jun 2026 and Oct 2026 | **Mentions:** 3 | **Difficulty:** medium

**Source:** a reported Roblox interview (Oct 2026). The full question page was available, except for its solution panel, which was closed.

## Problem

You receive a list of declarations. Each declaration is a list of strings. Its first string names a component, and every later string names something that this component depends on.

Return a list of all the components in an order that can be built. A component may appear only after everything it depends on has appeared.

Many orders can be legal, so the output order is fixed by a rule. Building happens in waves:

- The first wave holds every component that depends on nothing.
- Each later wave holds every component that became buildable because of the waves before it.
- One whole wave is output before the next one starts.
- Inside a wave, components follow the order of their declarations in the input.

Return the one-element list `["Error"]` in either of these cases:

- Some component depends on a name that has no declaration of its own.
- The dependencies form a cycle.

```python
def build_order(declarations: list[list[str]]) -> list[str]: ...
```

## Examples

These five examples come from the source.

| Declarations | Result | Reason |
|---|---|---|
| `[["head"],["torso"],["leg"]]` | `["head","torso","leg"]` | Nothing depends on anything, so input order decides. |
| `[["head","leg"],["leg","head"]]` | `["Error"]` | The two components wait for each other. |
| `[["head"],["leg","torso"]]` | `["Error"]` | `torso` has no declaration. |
| `[["hair","head"],["torso"],["leg","torso"],["head"]]` | `["torso","head","hair","leg"]` | The waves are `torso, head` and then `hair, leg`. |
| `[["Hair","Head"],["Hat","Hair"],["Head"]]` | `["Head","Hair","Hat"]` | Each wave holds one component. |

These examples are mine.

| Declarations | Result | Reason |
|---|---|---|
| `[]` | `[]` | There is nothing to build. |
| `[["head","head"]]` | `["Error"]` | A component cannot wait for itself. |
| `[["d","b","c"],["c","a"],["b","a"],["a"]]` | `["a","c","b","d"]` | `c` is declared before `b`. |
| `[["c","a","b"],["d"],["b","a"],["a"]]` | `["d","a","b","c"]` | `c` waits for the later of its two dependencies. |

## Constraints

- The source gives no size limits. Assume up to about $10^5$ declarations, and assume that one chain of dependencies can be that long.
- The error result is a list with one string. It is not a bare string.
- The order must match exactly. Any other legal order fails the tests.

## Variants

All four variants come from the source. The function names, the option names and the option values are this bank's choice.

1. **No waves:** One report from October 2026 used a different rule, and the wave rule failed several tests. At every step, output the buildable component whose declaration comes first. A component that has just become buildable competes at once. The source calls this the minority version. Write `build_order_without_waves(declarations)`. For the fourth source example the result changes to `["torso","leg","head","hair"]`.
2. **Another tie-break:** Some older versions break ties by the first appearance of a name anywhere in the input, or by the smallest ID. Write `build_order_with_rules(declarations, tie_rule, release_rule, allow_undeclared)` with the tie rules `"first_seen"` and `"name"`.
3. **Ties by own declaration, with undeclared names allowed:** A name that appears only as a dependency is now a legal component that depends on nothing. Ties go to the component whose own declaration comes first. Names without a declaration are ordered by their first appearance. Use the tie rule `"row"` with `allow_undeclared=True`.
4. **Numbered courses:** Courses have the integer IDs `0` to `num_courses - 1`, and a pair `[a, b]` means that `b` must come before `a`. At each step, take the smallest ID that is available. Write `course_order(num_courses, prerequisites)`.

For variants 2 and 3, `release_rule="wave"` keeps the waves of the base problem, and `release_rule="immediate"` uses the rule of variant 1.

## Follow-ups

1. **From the source:** Switch from names to numbered courses, as in variant 4. What changes in the code, and what stays the same?
2. **From the source tags:** What are the time and space costs of each version?
3. **From the source advice:** A test fails because of the order. How do you find out which rule the tests expect?
4. **Added for this bank:** How would you tell the user which names are missing, or which components form the cycle?
5. **Added for this bank:** Declarations now arrive one at a time while the system runs. How do you reject one that closes a cycle?
6. **Added for this bank:** Several machines can build at the same time. How soon can everything be finished?

## Assumptions

The source leaves these points open, except where a line says otherwise. Each choice is mine, and the tests check it.

- **Wave rule or immediate rule:** The base problem uses waves, because the fourth source example only fits that rule.
- **Same component declared twice:** The rows are merged. The first row sets its position, and its dependencies are the union of all its rows.
- **Repeated dependency:** The same name listed twice counts once.
- **Self-dependency:** It is a cycle of length one, so the answer is `["Error"]`.
- **Error scope:** One missing name or one cycle anywhere makes the whole answer `["Error"]`. No partial order is returned.
- **Component named `Error`:** It is legal. `[["Error"]]` returns `["Error"]`, which looks the same as a failure, so mention this to the interviewer.
- **Names:** They are compared exactly, so `Head` and `head` differ. The empty string is a legal name.
- **Malformed input:** An empty declaration, a declaration that is not a list or a tuple, and a name that is not a string raise `ValueError`. An unknown rule name also raises `ValueError`.
- **Tie rule `"name"`:** Names are compared as plain strings, so `"10"` comes before `"9"`.
- **Undeclared names under the tie rule `"row"`:** They come after every declared component that is buildable at the same time. The source says only to fall back to first appearance for such names.
- **First appearance:** Scan the input in reading order, one row after another. A name takes the position where it first occurs.
- **Course version:** The result is `[]` when no order exists, and also when `num_courses` is 0. A repeated pair counts once. A negative count, an ID outside the range, a boolean and a pair of the wrong length raise `ValueError`.
- **Input safety:** The functions do not change their input.
