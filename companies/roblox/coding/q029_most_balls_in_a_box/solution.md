# q029 solution: Most balls in one box by digit sum

The source gave only a one-line summary, and it tags the question with hashmap and math. The code follows the standard form of the problem.

**Clarifying questions:**

1. Are both ends of the range included? I assume yes.
2. Do you want the ball count or the box number? The summary asks for the count.
3. How large can `high` be? The standard limit is 100000, which allows a visit to every ball.
4. Can `low` be 0, or can `low` be greater than `high`? I accept 0 and reject a reversed range.

**Brute force:** For each ball, split its number into digits, add them, and raise the count of that box. Return the largest count. Let $n$ be `high - low + 1`, and let $D$ be the number of digits of `high`. This takes $O(nD)$ time. With $n = 100000$ it is about 500000 digit steps, so this version is good enough for the standard limits.

A slower first idea scans the whole range once for every possible box. It repeats the same digit sums and gains nothing.

**Optimal approach:** Consecutive balls have closely related digit sums, so the code does not need to split every number.

- Adding 1 to a number that does not end in 9 raises its digit sum by 1.
- If the number ends in $t$ nines, those nines become zeros and the digit before them rises by 1. The digit sum changes by $1 - 9t$.
- The number of trailing nines of $x$ equals the number of trailing zeros of $x + 1$.

The code computes the digit sum of `low` once and then updates it from ball to ball. A map holds one count per box, and the answer is its largest value.

This is a trace for the range 8 to 11:

| ball | box | why | count in that box |
|---|---|---|---|
| 8 | 8 | direct digit sum | 1 |
| 9 | 9 | $8 + 1$ | 1 |
| 10 | 1 | $9 + 1 - 9$ | 1 |
| 11 | 2 | $1 + 1$ | 1 |

**Why the update is cheap:** The loop over trailing zeros runs once for each power of ten that divides the next ball number. Among $n$ consecutive numbers, at most $n/10^k + 1$ are multiples of $10^k$. The sum over $k = 1, \dots, D$ is at most $n/9 + D$. The whole scan therefore takes $O(n + D)$ steps.

**Why it is optimal:** The scan is the best possible only among methods that visit each ball, because such a method needs at least $n$ steps and the scan uses $O(n + D)$. It is not the best method overall. Variant 3 counts whole blocks of balls together and is much faster on a wide range. I do not claim a lower bound for variant 3.

**Complexity:** Here $b$ is the base, and one integer operation counts as one step.

| Function | Time | Extra space |
|---|---|---|
| `count_balls` | $O(n + D)$ | $O(\min(n, D))$ |
| `fullest_box` | $O(n + D)$ | $O(\min(n, D))$ |
| `count_balls_in_base` | $O(n + D_b)$, with $D_b$ digits in base $b$ | $O(\min(n, bD_b))$ |
| `count_balls_wide_range` | $O(D^2)$ | $O(D^2)$ |

The map operations use hashing, so the times of the first three rows are expected values. All functions use loops, so Python's recursion limit does not matter.

**Variants:** These variants are mine. The source shows none.

1. **Name the box:** Build the same counts, and then choose by largest count and smallest box number. The key `(-count, box)` states both rules. The insertion order of the map is not enough. For the range 8 to 21, box 8 enters the map first, but box 2 is the smallest tied box.
2. **Another number base:** Replace 10 by $b$ and 9 by $b - 1$ in the update rule. The proof of the running time still works, because $\sum_k n/b^k \le n/(b-1)$.
3. **A huge range:** Let $F(N)$ hold, for each digit sum, how many numbers from 0 to $N - 1$ have it. The box counts for the range are $F(\text{high} + 1) - F(\text{low})$, taken box by box. The largest difference is the answer.
   - First build a table. Entry `rows[k][s]` counts the strings of $k$ free digits with sum $s$. Adding one free digit spreads each entry over ten new sums.
   - Then compute $F(N)$. Every number below $N$ first differs from $N$ at one position, and its digit there is smaller. Fix that position and that smaller digit. The digits to the left match $N$, and the $k$ digits to the right are free. Add `rows[k]`, shifted by the sum of the fixed digits.
   - Each number below $N$ is counted once, because its first differing position is unique.
   - Take the maximum only after the subtraction. The difference of the two maxima is a different number and is wrong in general.
   - The range 1 to $10^{18}$ took about one millisecond in one local run. Its answer is 32458256583753952.

**Follow-ups:** These follow-ups are mine. The source shows none.

1. **How many boxes can be in use?** A number with $D$ digits has a digit sum of at most $9D$, so there are at most $9D + 1$ boxes. For balls 1 to 100000, the box numbers run from 1 to 45. An array of 46 counters is enough, and it can replace the map.
2. **How would you answer many ranges?** Precompute, for each ball number $x$ up to 100000, the counts of all 46 boxes over balls 0 to $x$. One query subtracts two rows and takes the largest of 46 values. The table holds about 4.6 million counters. If memory matters, use the method of variant 3 for each query. It needs only the small digit table, and that table can be shared by all queries.
3. **How would you split the work?** Cut the range into parts. Each worker returns its count per box, and the counts are added box by box. The maximum comes last, because the fullest box of one part may not be the fullest box overall. A worker must compute the digit sum of its own first ball directly.
4. **What can overflow?** The answer is at most $n$, so it fits whenever $n$ fits. The loop variable is the real risk. If `high` is the largest 32-bit value, the condition `ball <= high` holds for every 32-bit value, and the step past `high` overflows. Use 64-bit integers for both. Python integers do not overflow.
5. **Which cases would you test?** I would test one ball, a range below 10, and a range that crosses 9 to 10, 99 to 100 and 999 to 1000. I would also test a range that starts on a number ending in 9 and the full range 1 to 100000. A comparison with the brute force on small ranges covers the rest.

**Pitfalls:**

- Leaving out `high` by using `range(low, high)`. The range 1 to 10 then gives 1.
- Starting the running digit sum at 0 or at `low`. It must start at the digit sum of `low`.
- Subtracting 9 only once when a number ends in several nines. The step from 99 to 100 needs two subtractions.
- Returning the box number in place of the count.
- Reducing the digit sum again to one digit. That is a different problem, and it puts ball 99 in box 9.
- Using a fixed array of 46 counters after the limit on `high` has grown.
- Skipping the check for negative input. In Python, `-1 // 10` is `-1`, so a digit loop on a negative number never ends.
- Turning huge integers into text. Python refuses to convert integers above 4300 digits by default, so the code uses division.

**How to say it in the interview:**

1. "I will confirm that both ends are included, that you want the count, and that the limit is about 100000."
2. "The direct solution computes each digit sum and counts balls per box. It costs $n$ times the number of digits, and that already fits the limits."
3. "I write that version first and check it on 1 to 10, where balls 1 and 10 share box 1 and the answer is 2."
4. "I can remove the digit factor. The next ball adds 1 to the digit sum, and each trailing 9 that turns into 0 takes away 9."
5. "There are at most 46 boxes for this limit, so the memory is tiny."
6. "If the range were huge, I would count numbers below a limit by digit sum, one digit position at a time. Then I would subtract two such counts and take the maximum."
