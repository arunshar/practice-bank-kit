# w058: Solution

**Clarifying questions:**

1. What should an empty list return? The source says `0`.
2. Are all items numbers, or can some be `None`, text or NaN?
3. Should the result be a float even for integer input?
4. Do the values fit in memory, or do they arrive as a stream?
5. How large can the values be, and how much precision matters?

**Brute force:** Add the values in a loop, count them, and divide. This costs $O(n)$ time and $O(1)$ extra space. The direct method already has the best time complexity.

**Optimal approach:** Return `0` for an empty list. Otherwise return `sum(table) / len(table)`. The key point is the empty check, because dividing by a length of zero raises `ZeroDivisionError`. In Python 3 the `/` operator returns a float, so `[1, 2, 3]` gives `2.0`.

**Why it is optimal:** The mean is $\bar{x} = \frac{1}{n}\sum_{i=1}^{n} x_i$. Suppose a method never reads $x_j$ for some input. Changing $x_j$ by $d \neq 0$ changes the true mean by $d/n$. The method sees the same data, so it returns the same answer and is wrong on one of the two inputs. A correct method must therefore read all $n$ values, which takes $\Omega(n)$ time in exact arithmetic.

**Complexity:** The method takes $O(n)$ time and $O(1)$ extra space.

**Variants:**

- **Text form:** Split the line, parse each token, and reuse `average`. The parser accepts only ASCII digits, because `float()` also accepts digits from other scripts. Integers stay as `int`, so they are not rounded on input.
- **Extreme floats:** `precise_average` adds the values as `Fraction` objects and rounds once at the end. It is exact, but it is much slower, and the cost of each addition grows with the size of the numbers. `math.fsum` is a faster choice for an accurate float sum, but it raises `OverflowError` when a partial sum overflows.
- **One value at a time:** Keep a count $n$ and a mean $m$. For a new value $x$, increase $n$ and then set $m \leftarrow m + (x/n - m/n)$. This uses $O(1)$ space, and it never forms a large total.
- **Partial results:** Weight each batch mean by its count. A plain average of batch means can be wrong when the batch sizes differ.

**Follow-ups:**

1. **Huge values:** The mean of two copies of `1e308` is `1e308`, but their float sum is infinity. The base function then returns `inf`. Integers whose mean does not fit in a float, such as two copies of `10**400`, raise `OverflowError` at the division. For two copies of `1e308`, I would update the mean one value at a time or use exact arithmetic. For a mean beyond the float range, I would keep the result as an exact fraction.
2. **Rounding:** Float addition is not associative. In `[1e16, 1.0, -1e16]`, plain left to right addition loses the `1.0`. CPython 3.12 and later use a compensated float `sum`, which reduces this error. Older versions do not. I would use `math.fsum` when accuracy matters.
3. **Stream:** I would keep only the count and the running mean, or the count and the sum. Two numbers are enough.
4. **Many machines:** Each machine sends its sum and count, or its mean and count. The coordinator combines them. Either pair merges in any grouping, although float results can differ in the last digits.
5. **Missing entries:** I would ask for the rule first. Dropping them and treating them as zero give different answers. I would also report how many entries were dropped.
6. **Poor summary:** A single outlier can move the mean far, and skewed data such as trip durations has a long tail. I would report the median, some percentiles and the count next to the mean.

**Pitfalls:**

- Forgetting the empty list raises `ZeroDivisionError`.
- Using `//` rounds the result down, so `[1, 2]` would give `1`.
- Returning `0.0` for an empty list compares equal to `0`, but it prints differently.
- `if not table` suits a list. It is ambiguous for a NumPy array with several items, where `table.size == 0` is the right check.
- A generator has no `len`, so it needs the running version.
- A plain average of averages ignores the batch sizes.

**How to say it in the interview:**

1. "I take a list of numbers and return their mean, with `0` for an empty list."
2. "I will check the empty case first, so that I never divide by zero."
3. "Then I divide the sum by the length, which gives a float in Python 3."
4. "This reads each value once, so it takes linear time and constant extra space."
5. "I will test `[1, 2, 3]`, the empty list, one item, and negative values that cancel."
6. "For very large values or a stream, I would switch to a running mean."
