# w075: Solution

**Clarifying questions:**

- Is the input ascending with repeats allowed? I assume that it is non-decreasing.
- Can `a` be zero? I assume yes, and then the function is a straight line.
- Should repeated results be kept? I assume yes, so the output has exactly $n$ values.
- Are the values integers, and how large can they get? This decides whether overflow matters.
- May I return a new list? I assume yes, and I leave the input unchanged.

**Brute force:** Compute $f(x)$ for each element and sort the results. This takes $O(n \log n)$ time in general, and the source asks for $O(n)$. The source advises you to write this version first, because interviewers give credit for a baseline that you then improve. It is two short lines, and it is also the reference in the tests.

**Optimal approach:** The graph of $f$ is a parabola, so the results have a simple shape when they are read from left to right.

- When $a > 0$, the results fall and then rise. The largest remaining result is therefore at one of the two ends.
- When $a < 0$, the results rise and then fall. The smallest remaining result is therefore at one of the two ends.
- When $a = 0$, the results only rise or only fall. Both statements above are then true, so either rule works. The source treats this case on its own: the results are already in order when $b \ge 0$, and they are reversed otherwise. That is also correct.

Put one pointer at each end. When $a \ge 0$, take the larger end value and write it at the back of the output. When $a < 0$, take the smaller end value and write it at the front. Move the pointer that supplied the value, and repeat until the output is full.

The first example has the results `[9, 3, 15, 33]` before sorting, with $a = 1$. The steps are as follows.

| ends compared | value taken | output so far |
|---|---|---|
| 9 and 33 | 33 | `[_, _, _, 33]` |
| 9 and 15 | 15 | `[_, _, 15, 33]` |
| 9 and 3 | 9 | `[_, 9, 15, 33]` |
| 3 and 3 | 3 | `[3, 9, 15, 33]` |

The turning point $-b/(2a)$ is never computed, so there is no division and no rounding.

**Why it is optimal:** Suppose that $f$ is not constant, so $a$ and $b$ are not both zero. Take an input whose neighbors are at least 4 apart. Suppose that an algorithm skips some element $x_i$. At least three integers fit at that position without breaking the order. A nonconstant $f$ takes any one value at most twice, so two of those three integers give different results. The correct outputs then differ, but the algorithm cannot tell the inputs apart. It must therefore read all $n$ elements, which gives a lower bound of $\Omega(n)$. When $f$ is constant, writing $n$ output values already takes $\Omega(n)$ time. The two-pointer method takes $O(n)$ time, so it matches the bound.

**Complexity:** The time is $O(n)$, with one evaluation and one comparison per output value. The order check adds $n - 1$ comparisons. The code stores the results in a temporary list, so it uses $O(n)$ space besides the output. That list can be removed by evaluating $f$ only at the two pointers, and the extra space is then $O(1)$. Keep the two end values in variables, and evaluate $f$ again only for the pointer that moved. These counts treat one arithmetic operation as constant time.

**Variants:**

1. **First k results:** The rule depends on the sign of $a$.
   - When $a \le 0$, the smallest results are at the ends. Run the same loop from the front and stop after $k$ values. This takes $O(k)$ time.
   - When $a > 0$, the smallest results are next to the turning point. Binary search finds the first $x$ with $2ax \ge -b$, and two pointers then walk outward from that split. This takes $O(\log n + k)$ time.
   - The comparison $2ax \ge -b$ uses only integers. A float turning point can be wrong for large values, and one test uses numbers near $10^{17}$ to catch that mistake.
   - This function cannot check the order of the whole input, because that check would read every element.

**Follow-ups:**

1. **Baseline first:** Apply the formula to every element and sort. This costs $O(n \log n)$ comparisons in the worst case. It ignores that the input is already sorted, and that is the fact the faster method uses.
2. **Proof:** Take $a \ge 0$. Then $f$ is convex, so for any $x$ between the end values $l$ and $r$ we have $f(x) \le \max(f(l), f(r))$. The larger end value is therefore a maximum of all remaining results, and it belongs in the last free slot. Removing it leaves a shorter ascending range, so induction finishes the proof. When $a < 0$, $f$ is concave, and the same argument holds with the minimum and the first free slot. When the two end results are equal, both are correct choices.
3. **Overflow:** The result can be far larger than the input. If $|x|$, $|a|$, $|b|$ and $|c|$ are all at most $M$, then $|f(x)| \le M^3 + M^2 + M$. For $M = 10^6$ this is about $10^{18}$, which fits in a signed 64-bit integer. For full 32-bit inputs it can reach about $10^{28}$, which does not fit. I would ask for the limits, widen before multiplying, and use a 128-bit type when it is needed.
4. **Real numbers:** Rounding can break the exact fall-and-rise shape near the turning point, where neighboring results differ only in the last digit. I made two separate checks with different random $b$ and $c$. Each one used 2000 random lists of 12 points within $10^{-8}$ of the turning point, with $a = 0.7$. The output was out of order in 992 lists of the first check and in 827 lists of the second. Exact fractions remove the problem. A final insertion-sort pass also repairs the order, and it is cheap when the errors are few and local. NaN inputs should be rejected, because comparisons with NaN do not give a usable order.
5. **Higher degree:** A polynomial of degree $d \ge 1$ has at most $d - 1$ turning points, so the results form at most $d$ monotone runs. Evaluate every element, cut the list where the direction changes, reverse the falling runs, and merge. A cubic has at most three runs. Merging $d$ runs with a heap takes $O(n \log d)$ time, plus $O(nd)$ to evaluate the polynomial.
6. **Data on disk:** Read the file in blocks from both ends, and keep one block per end in memory. When $a \le 0$, this produces the output in ascending order. When $a > 0$, it produces descending order. To get ascending order directly, find the turning point with a binary search over file offsets and read outward from it. This needs fixed-width records or an index. The memory use is a constant number of blocks.

**Preparation notes from the source:**

- Practice the two ends idea on LeetCode 977 (Squares of a Sorted Array), and then extend it to any `a` and `b`.
- Draw the three cases of the sign of `a`, and mark the end that gives the next output value.
- The source names one common mistake, which is to evaluate the function again and again inside the loop.

**Pitfalls:**

- When $a < 0$, the pointers meet at the top of the curve, so the largest result is written last. The source asks you to watch this case.
- Do not fill from the front when $a > 0$. The two ends hold the largest results in that case, so the output must be filled from the back.
- The loop must also place the last element, when both pointers meet. Loop over output slots to avoid this off-by-one error.
- Dividing by $2a$ fails when $a = 0$, and it can round when the numbers are large.
- Test $a > 0$, $a < 0$ and $a = 0$, and use a positive and a negative $b$ for each. The sign of $b$ decides the direction when $a = 0$.
- Python's built-in sort detects runs that are already ordered. In my check with 100,000 distinct inputs, $b = c = 0$ and $a = \pm 1$, it used about 200,000 comparisons, which is close to linear. This depends on the library, so it does not replace the requested algorithm. It is a good remark after the main solution.
- The tests check the answers, and they count reads for the variant. They do not measure the running time of the base function.

**How to say it in the interview:**

1. "I could apply the function and sort, which is $O(n \log n)$. The input is already sorted, so I want to use that order."
2. "The function is a parabola. If `a` is positive, the largest remaining result is at one of the two ends. If `a` is negative, the smallest one is."
3. "I will use two pointers. For `a` at least zero I fill the output from the back, and for negative `a` I fill it from the front."
4. "A straight line fits either rule, so `a = 0` needs no separate branch."
5. "Each step places one value, so the time is $O(n)$. Any algorithm must read or write $n$ values, so this is the best possible order of growth."
6. "I will dry run the example, then test a negative `a`, a zero `a` with both signs of `b`, repeats, and an empty list."
