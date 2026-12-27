# p007: Unit conversion

**Metadata:** kind coding | topic graph traversal, topological order and union-find | role SWE | level senior | round technical phone screen | reported Sep 2026 and Jul 2026 | mentions 2 | difficulty untagged

**Source:** Two reported Apple interviews (Jul 2026 and Sep 2026). The July candidate interviewed with the CloudKit team and only said that the real question was similar to a known problem, so Form 1 below is a reconstruction and its exact interview wording is not confirmed. The September report describes the question in more detail and supports Form 2.

## Problem

Both forms use facts of the shape "one unit of A equals `factor` units of B".

**Form 1 (integer table):** There are `n` kinds of unit, numbered 0 to `n - 1`, and unit 0 is the base. You get `n - 1` triples `[source, target, factor]`. Each triple says that 1 `source` equals `factor` units of `target`. The triples form a tree rooted at unit 0, and following them from source to target reaches every unit. Return a list `ans` in which `ans[i]` is the number of units of kind `i` that equal one unit of kind 0. Report each value modulo $10^9 + 7$.

**Form 2 (named units and queries):** You get `N` facts `unitA unitB factor`, where 1 `unitA` equals `factor` units of `unitB`. You then get `Q` queries `source target`. For each query, report the number `x` for which 1 `source` equals `x` units of `target`.

- The units may split into several systems with no link between them, such as lengths and temperatures. There is no single base unit.
- The answer is -1 when the two units cannot be converted into each other.
- The answer is also -1 when either unit appears in no fact, even if the query names the same unit twice.
- The answer is 1 when a query names the same unit twice and that unit appears in some fact.
- The facts never contradict each other.

The input text for Form 2 holds `N`, then `N` fact lines, then `Q`, then `Q` query lines. The output has one line per query.

## Examples

**Form 1, from the source:**

```
n = 4
conversions = [[0,1,2],[1,2,3],[1,3,5]]
answer = [1,2,6,10]
```

**Form 2, from the source:**

```
4
m cm 100
km m 1000
celsius fahrenheit 1.8
fahrenheit rankine 1
5
km cm
cm km
celsius rankine
m celsius
meter meter
```

```
100000
0.00001
1.8
-1
-1
```

The last answer is -1 because `meter` appears in no fact. The fact uses the name `m`.

**Form 1, written for this bank:** `n = 3` with `[[0,1,1000000000],[1,2,1000000000]]` gives `[1, 1000000000, 49]`, because $10^{18}$ leaves remainder 49.

**Form 2, written for this bank:** The facts `a b 2`, `c d 5` and `d b 4` give 0.5 for the query `a d`, because 2 `b` equal half of a `d`.

## Constraints

- **Form 1:** $1 \le n \le 10^5$, there are exactly $n - 1$ triples, and every factor is an integer with $1 \le factor \le 10^9$.
- **Form 2:** $0 \le N \le 10^4$ and $1 \le Q \le 10^4$. Every factor is a positive floating-point number, and unit names use only English letters.

## Variants

1. **Several systems (from the source):** Form 2 was described as a change to an earlier question that had one conversion tree. The earlier version let the candidate pick one root unit, and the new version does not.
2. **Ratio queries on the integer tree (from general knowledge):** Form 1 carries the title of LeetCode 3535, which is usually stated with queries. Given the Form 1 input and queries `[source, target]`, the exact answer is a fraction $p/q$ with 1 `source` equal to $p/q$ units of `target`. Return the integer $r$ in $[0, 10^9 + 7)$ with $r \cdot q \equiv p \pmod{10^9 + 7}$. The source page shows no such queries. For the first example, the query `[1, 0]` gives 500000004, which stands for one half.

A commenter compared the September question to LeetCode 399, and its page carries the tag Evaluate Division.

## Follow-ups

The source shows no follow-ups. These are practice follow-ups written for this bank.

1. Facts and queries arrive mixed together. Answer each query from the facts seen so far.
2. A new fact may contradict the earlier ones. Detect it and reject it.
3. Real temperature scales also have an offset, as in F = 1.8 C + 32. How would you support them?
4. A chain of facts is very long and its total factor does not fit in a float. What happens to your answers?
5. The caller needs exact answers and not floats. What changes?

## Assumptions

1. **Direction in Form 1:** Every triple points away from unit 0. A triple that points toward unit 0 leaves a unit unreachable, so the code raises `ValueError`.
2. **Bad input in Form 1:** A label outside 0 to `n - 1`, a negative label, a factor outside 1 to $10^9$, or a wrong number of triples raises `ValueError`.
3. **Return value for "no answer":** The functions return -1.0. A real factor is always positive, so -1.0 cannot be confused with a real answer.
4. **Repeated facts:** The same pair may appear more than once and in both directions. A fact may link a unit to itself with factor 1, and that makes the unit known.
5. **Consistency:** The batch function trusts the promise that facts agree. The class for follow-up 2 checks it. Two values agree when their relative gap is at most $10^{-9}$, and a rejected fact changes nothing.
6. **Names:** Names are case-sensitive and hold ASCII letters only. Any other name raises `ValueError`, in facts and in queries.
7. **Bad factors in Form 2:** Zero, negative, infinite and NaN factors raise `ValueError`. So does a factor that is too large for a float.
8. **Output format:** The source shows the format only through its example. This bank prints at most 10 significant digits, with no exponent and no trailing zeros. A longer number is rounded, so 123456789012 prints as 123456789000.
9. **Range:** An answer above the float range is infinity and prints as `inf`. An answer below it is 0. Every answer in the normal float range must be right to about nine digits, even if the products between the two units do not fit.
10. **Empty cases:** `n = 1` with no triples gives `[1]`. The code also accepts `Q = 0` and returns nothing.
11. **Whitespace:** The text reader splits on any whitespace. Missing or extra fields raise `ValueError`.
12. **Temperatures:** The factors in the example describe the size of a degree. They convert temperature differences and ignore the offset between scales.
