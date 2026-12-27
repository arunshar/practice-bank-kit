# a046: Evaluate division queries under heavy volume

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** Software Engineer | **Level:** L6 | **Round:** phone screen | **Reported:** Sep 2026 | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Amazon interview (Sep 2026). The full page was available, but it is short. The candidate matched the task to a public problem, LeetCode 399. The page gives the task, one follow-up and some preparation notes. It shows no examples and no size limits. The round opened with two Leadership Principle questions, one about work beyond your scope and one about a tight timeline. About 35 minutes were left for coding.

## Problem

You are given facts about named quantities whose actual sizes are hidden. Each fact is an equation that says what you get when you divide one quantity by another, such as `a / b = 2.0`.

You then receive queries. Each query names two quantities `x` and `y` and asks for `x / y`. Return the ratio when the equations determine it. Return `-1.0` when they do not.

The equations arrive as a list of name pairs and a matching list of values, so `equations[i] = [a, b]` and `values[i] = v` together mean `a / b = v`. Return one answer per query, in query order.

```python
def evaluate_queries(equations, values, queries) -> list[float]: ...
```

Before you write code, tell the interviewer which method you chose and why it fits this problem.

## Examples

The source shows no examples. All of these were written for this bank.

| equations | values | queries | Result |
|---|---|---|---|
| [apple, pear], [pear, plum] | 4.0, 0.5 | [apple, plum], [plum, pear], [pear, apple], [apple, apple], [kiwi, kiwi], [apple, kiwi] | 2.0, 2.0, 0.25, 1.0, -1.0, -1.0 |
| [a, b], [c, d] | 2.0, 5.0 | [b, a], [d, c], [a, d] | 0.5, 0.2, -1.0 |
| [p, q], [q, r], [p, r] | 2.0, 3.0, 6.0 | [r, p], [p, r] | 0.1666..., 6.0 |
| none | none | [x, x] | -1.0 |

In the first row, `kiwi` appears in no equation, so even `kiwi / kiwi` is `-1.0`. In the second row, no fact connects `a` with `d`.

## Constraints

The source states no limits. This bank assumes these:

- There can be up to 100,000 equations, and one long line of facts can link all of them.
- Names are non-empty strings, and they are case sensitive.
- Every value is a finite number greater than zero.
- An answer counts as correct when it is within a relative error of $10^{-9}$.

## Variants

The source lists no variants. The first two classes turn its follow-up into code, and the last two items were added for this bank.

1. **Repeated queries:** `RepeatQueryService(equations, values, max_saved)` answers `query(x, y)` one call at a time. A pair that was asked recently must not be worked out from the equations again. The service may keep at most `max_saved` answers.
2. **Fixed equations, any query mix:** `FixedEquationService(equations, values)` may do work once, when it is created. After that, the time for `query(x, y)` must not grow with the number of equations.
3. **New equations keep arriving:** `GrowingEquationService()` mixes `add_equation(a, b, value)` with `query(x, y)`.
4. **Conflicting equations:** `first_contradiction(equations, values)` returns the index of the first equation that conflicts with the ones before it, or `None`.

## Follow-ups

1. **From the source:** The query function is called millions of times per day. How would you change the design? The report says that no other follow-up was asked in the time left.
2. **Added for this bank:** What changes when equations are added, corrected or removed while queries are running?
3. **Added for this bank:** What goes wrong with floating-point numbers on long chains?
4. **Added for this bank:** What would you do if the equations could contradict each other?

## Assumptions

- **Consistency:** The equations never contradict each other in the base problem. The source leaves this open, so confirm it. When they do conflict, `evaluate_queries`, `RepeatQueryService` and `FixedEquationService` do not promise which ratio they return.
- **Same name twice:** `x / x` is `1.0` when `x` appears in some equation, and `-1.0` when it does not.
- **Zero and negative values:** They raise `ValueError`. A zero ratio has no inverse, and a negative ratio could be confused with the `-1.0` answer. NaN, infinity, booleans and non-numbers also raise `ValueError`.
- **Malformed input:** An empty or non-string name, a pair that is not a list or tuple of two names, or lists of different lengths raise `ValueError`.
- **Repeated facts:** The same equation may appear twice, in either direction, as long as the values agree.
- **Number range:** Every ratio between two linked names fits in a normal double, and so does its inverse. Code that meets a ratio outside that range raises `OverflowError` instead of returning zero or infinity.
- **Saved answers in variant 1:** `(x, y)` and `(y, x)` are two different pairs. When the store is full, the pair that was asked least recently is dropped. `max_saved` must be an integer of at least 1. A query with an unknown name and a query for `x / x` are never saved or counted.
- **Conflict rule in variants 3 and 4:** An equation conflicts when its value and the ratio already implied differ by more than a relative $10^{-9}$, as `math.isclose` measures it. A smaller difference is accepted as rounding, and the earlier ratio stays. `a / a = v` conflicts unless `v` is 1 within that tolerance.
- **Failed additions in variant 3:** A rejected equation raises an error and changes nothing. Names that appear only in a rejected equation stay unknown.
