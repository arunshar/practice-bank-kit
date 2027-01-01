# u109: Ratio queries from known division equations

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** SWE | **Level:** not stated | **Round:** phone screen | **Reported:** Feb 2026 (last asked 2026-02-15) | **Mentions:** 1 (single report) | **Difficulty:** medium

**Source:** a reported Uber interview (Feb 2026). The answer is reused from the amazon bank (a046) and adjusted to what this page asks.

## Problem

You are given facts about named quantities whose actual sizes are hidden. Each fact is an equation that says what you get when you divide one quantity by another, such as `a / b = 2.0`.

You then receive queries. Each query names two quantities `x` and `y` and asks for `x / y`. Return the ratio when the equations determine it. Return `-1.0` when they do not.

The equations arrive as a list of name pairs and a matching list of values, so `equations[i] = [a, b]` and `values[i] = v` together mean `a / b = v`. Return one answer per query, in query order.

```python
def evaluate_queries(equations, values, queries) -> list[float]: ...
```

The source shows the three inputs and no function name, so this name is mine.

## Examples

The first row comes from the source. The other rows are mine.

| equations | values | queries | Result |
|---|---|---|---|
| [a, b], [b, c] | 2.0, 4.0 | [a, c], [c, a], [a, e] | 8.0, 0.125, -1.0 |
| [apple, pear], [pear, plum] | 4.0, 0.5 | [apple, plum], [plum, pear], [pear, apple], [apple, apple], [kiwi, kiwi], [apple, kiwi] | 2.0, 2.0, 0.25, 1.0, -1.0, -1.0 |
| [a, b], [c, d] | 2.0, 5.0 | [b, a], [d, c], [a, d] | 0.5, 0.2, -1.0 |
| [p, q], [q, r], [p, r] | 2.0, 3.0, 6.0 | [r, p], [p, r] | 0.1666..., 6.0 |

In the first row, `e` appears in no equation. In the second row, `kiwi` appears in no equation, so even `kiwi / kiwi` is `-1.0`. In the third row, no fact connects `a` with `d`.

## Constraints

These limits come from the source:

- There are 1 to 20 equations, and `values` has the same length.
- There are 1 to 20 queries.
- Names are non-empty strings.

These rules are mine:

- Names are case sensitive.
- Every value is a finite number greater than zero.
- An answer counts as correct when it is within a relative error of $10^{-9}$.
- For practice, also aim for 100,000 equations, where one long line of facts can link all of them.

## Variants

The source's notes ask for a second version that suits many queries. Variant 1 is my form of that task. The others are mine.

1. **Many queries, and equations keep arriving:** `GrowingEquationService()` mixes `add_equation(a, b, value)` with `query(x, y)`. A query must not walk through all equations.
2. **Fixed equations, any query mix:** `FixedEquationService(equations, values)` may do work once, when it is created. After that, the time for `query(x, y)` must not grow with the number of equations.
3. **Repeated queries:** `RepeatQueryService(equations, values, max_saved)` answers `query(x, y)` one call at a time. A pair that was asked recently must not be worked out from the equations again. The service may keep at most `max_saved` answers.
4. **Conflicting equations:** `first_contradiction(equations, values)` returns the index of the first equation that conflicts with the ones before it, or `None`.

## Follow-ups

The source lists no follow-up besides the version for many queries. These are mine.

1. The query function is called millions of times per day. How would you change the design?
2. What changes when equations are added, corrected or removed while queries are running?
3. What goes wrong with floating-point numbers on long chains?
4. What would you do if the equations could contradict each other?

## Assumptions

- **Consistency:** The equations never contradict each other in the base problem. The source does not say this, so confirm it. When they do conflict, `evaluate_queries`, `RepeatQueryService` and `FixedEquationService` do not promise which ratio they return.
- **Same name twice:** `x / x` is `1.0` when `x` appears in some equation, and `-1.0` when it does not. The source states the second half of this rule.
- **Empty lists:** The code accepts no equations and no queries, although the source's limits start at 1.
- **Zero and negative values:** They raise `ValueError`. A zero ratio has no inverse, and a negative ratio could be confused with the `-1.0` answer. NaN, infinity, booleans and non-numbers also raise `ValueError`.
- **Malformed input:** An empty or non-string name, a pair that is not a list or tuple of two names, or lists of different lengths raise `ValueError`.
- **Repeated facts:** The same equation may appear twice, in either direction, as long as the values agree.
- **Number range:** Every ratio between two linked names fits in a normal double, and so does its inverse. Code that meets a ratio outside that range raises `OverflowError` instead of returning zero or infinity.
- **Conflict rule in variants 1 and 4:** An equation conflicts when its value and the ratio already implied differ by more than a relative $10^{-9}$, as `math.isclose` measures it. A smaller difference is accepted as rounding, and the earlier ratio stays. `a / a = v` conflicts unless `v` is 1 within that tolerance. In variant 1, a conflict raises `ValueError`.
- **Result of `add_equation`:** It returns `True` when the equation adds information, and `False` when the earlier equations already implied it.
- **Failed additions in variant 1:** A rejected equation raises an error and changes nothing. Names that appear only in a rejected equation stay unknown.
- **Saved answers in variant 3:** `(x, y)` and `(y, x)` are two different pairs. When the store is full, the pair that was asked least recently is dropped. `max_saved` must be an integer of at least 1. A query with an unknown name and a query for `x / x` are never saved or counted. The property `computed_count` tells how many queries were worked out from the equations.
