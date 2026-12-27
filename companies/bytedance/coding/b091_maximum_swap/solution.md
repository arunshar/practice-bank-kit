# b091 solution: Maximum swap

Only the title of this question was available. The statement is the standard form, and the examples, variants and follow-ups are mine.

**Clarifying questions:**

1. May I leave the number unchanged? I assume yes, because the task says at most one swap.
2. Can the number be negative? I assume no for the base problem. Variant 4 handles negative numbers.
3. How large can the number be? I assume it fits in 64 bits. A much longer number should arrive as a string.
4. Must the two digits be next to each other? I assume no.

**Brute force:** Try every pair of positions, build the swapped number, and keep the largest one. A number with $n$ digits has $n(n-1)/2$ pairs, and each new number takes $O(n)$ time to build and compare. The total is $O(n^3)$ time and $O(n)$ extra space. This is fast enough for 19 digits, and the tests use it as the oracle.

**Optimal approach:** Digits further left are worth more. The swap should therefore improve the leftmost position that can be improved.

Position $i$ can be improved when a larger digit exists somewhere to its right. This gives two choices:

- **Which position receives the larger digit:** Take the leftmost position that has a larger digit to its right.
- **Which digit moves there:** Take the largest digit to its right. If that digit appears several times, take the copy furthest right. The smaller digit then lands in the place that is worth the least.

One scan from right to left finds both. The scan remembers the position of the largest digit seen so far. It handles the digit at position $i$ like this:

- If the digit is larger than the remembered one, remember position $i$.
- If the digit is smaller, record the pair $(i, \text{remembered position})$ as the best swap. A later record replaces it, because the later position is further left.
- If the digit is equal, do nothing. The remembered copy stays the one furthest right.

This is the trace for `98368`:

| position | digit | remembered largest | best swap |
|---|---|---|---|
| 4 | 8 | 8 at position 4 | none |
| 3 | 6 | 8 at position 4 | (3, 4) |
| 2 | 3 | 8 at position 4 | (2, 4) |
| 1 | 8 | 8 at position 4 | (2, 4) |
| 0 | 9 | 9 at position 0 | (2, 4) |

Swapping positions 2 and 4 gives `98863`.

**Why it is optimal:** First, the answer is correct. Let $i$ be the leftmost position with a larger digit to its right, and let $x$ be the largest digit to its right.

- A swap that touches a position before $i$ cannot help. No digit to the right of that position is larger. The swap either exchanges equal digits and changes nothing, or it lowers the first digit that changes.
- A swap that leaves positions up to $i$ alone gives a smaller number than one that raises position $i$.
- Among swaps that raise position $i$, the digit $x$ gives the largest value there.
- Suppose $x$ appears at positions $p < q$. Using $q$ keeps $x$ at position $p$. Using $p$ puts a smaller digit there. The copy at $q$ is strictly better.

The best pair is therefore unique whenever a swap helps. If no such $i$ exists, no swap makes the number larger.

Second, every correct deterministic algorithm must read every digit in some case. Take the number with $n$ ones, whose answer is the number itself. Suppose the algorithm skips one digit. Change that digit to 2, and the correct answer now starts with 2. The algorithm sees the same digits as before and gives the same answer, so it is wrong in one of the two cases. The $O(n)$ scan matches this bound.

**Complexity:** Here $n$ is the number of digits. For `maximum_k_swaps`, $S$ is the largest number of arrangements kept at one time, and $S \le n^k$.

| Function | Time | Extra space |
|---|---|---|
| `find_best_swap` | $O(n)$ | $O(1)$ |
| `maximum_swap_numeral` | $O(n)$ | $O(n)$ for the new string |
| `maximum_swap`, `minimum_swap`, `maximum_swap_signed`, `maximum_swap_exactly_one` | $O(n)$ digit steps | $O(n)$ |
| `maximum_swap_arithmetic` | $O(n)$ arithmetic steps | $O(1)$ integers |
| `maximum_k_swaps` | $O(S n^3)$ | $O(S n)$ |
| `MaximumSwapStream.append` | $O(1)$ for each digit | $O(1)$ |

The rows for integer input count digit steps and assume that the number fits in a machine word. Converting a very long Python integer to text costs more than linear time, so variant 1 works on strings. All functions use loops, so Python's recursion limit does not matter.

**Variants:** These variants are mine. The source shows none.

1. **Very long numbers:** The scan already works on characters. The digit characters compare in the same order as their values, so no conversion to an integer is needed. The code checks for the ten ASCII digits itself, because `str.isdigit` also accepts digits from other scripts.

2. **Report the swap:** The scan returns the pair before any swap is made. The pair is unique when a swap helps, so no extra tie rule is needed.

3. **Smallest number:** The first position needs its own rule, because 0 may not go there. Look for the smallest nonzero digit that is below the first digit, and take its rightmost copy. If one exists, swap it to the front. Otherwise run the mirrored scan on positions 1 and later, where 0 is allowed. For `2020` no nonzero digit is below 2, so the scan swaps positions 2 and 3 and returns `2002`.

4. **Negative numbers:** A negative number is larger when its magnitude is smaller. The answer for $-m$ is therefore minus the answer of variant 3 for $m$.

5. **At most k swaps:** Fix the digits from left to right. At position $i$ the target is the largest digit from $i$ to the end.
   - If position $i$ already holds the target, move on without a swap.
   - Otherwise spend one swap to bring the target there. Several copies of the target may exist, and the best copy is not known yet, so keep one arrangement for each copy.
   - Drop every arrangement that cannot reach the target at position $i$ when another one can. Its number is smaller already.
   - Two routes can reach the same arrangement with different numbers of swaps left. Keep the larger number of swaps left.

   It is safe to bring the target to position $i$ first. A set of swaps is a permutation, and a permutation splits into cycles. A cycle of length $c$ needs $c - 1$ swaps, and the first of them can put the right digit into position $i$. The rest of the cycle is then one shorter. It is also safe to skip a position that already holds the target. If a plan brings another copy of the same digit there, sending that copy straight to the place where the old digit would go gives the same number and needs no more swaps.

   If $k \ge n - 1$, sorting the digits in falling order is reachable, because each swap can fix one position for good. The number of kept arrangements can grow quickly with many repeated digits. I do not claim a polynomial bound for this method.

**Follow-ups:** These follow-ups are mine.

1. **No strings:** Read digits from the right with division by 10, and keep the place value of each digit. Remember the largest digit $L$ and its place value $P_L$. When a smaller digit $d$ appears at place value $P$, the swap adds $(L - d)(P - P_L)$ to the number. Keep the last such gain, because it belongs to the leftmost position. The function is `maximum_swap_arithmetic`.

2. **Digits from left to right:** While the digits never rise, no swap helps. For each value $x$, store the first position in this opening run whose digit is below $x$. This takes ten entries. The run ends when a digit is larger than the one before it. After that, keep only the largest later digit and its rightmost position. The best swap brings that digit to the first position in the run whose digit is below it. Such a position exists, because the last digit of the run is below the digit that ended it. Each new digit costs constant time. The class is `MaximumSwapStream`.

3. **Exactly one swap:** If a swap helps, the answer is the same. If no swap helps and two digits are equal, swap those two and keep the number. Otherwise the digits strictly fall, and any swap lowers the first position that it touches. Swap the last two digits, because that touches the latest possible position. For example, `8653` becomes `8635`. The function is `maximum_swap_exactly_one`.

4. **Repeating the best swap:** The copy that is best for one swap can be wrong for two. Take `1022` with $k = 2$. The best single swap uses the last 2 and gives `2021`, and the best next swap gives `2201`. Using the other 2 first gives `2012`, and then swapping positions 1 and 3 gives `2210`. The first choice was better after one swap and worse after two.

5. **Tests:** I would test one digit, 0, equal digits, rising digits, falling digits, zeros, and a repeated largest digit. I would add a swap between the first and last positions. I would also compare the scan with the brute force on every small number and on random longer ones.

**Pitfalls:**

- Taking the leftmost copy of the largest digit. For `1993` that gives `9193`, and the correct answer is `9913`.
- Updating the remembered position on an equal digit during the right-to-left scan. This causes the same error.
- Swapping the first digit with the largest digit overall. For `98368` the first digit is already the largest, and the useful swap is further right.
- Stopping the scan at the first swap that helps. The scan moves left, so a later find is better.
- Forgetting that a number with falling digits needs no swap.
- Letting 0 move to the front in the smallest-number variant.

**How to say it in the interview:**

1. "I will confirm that the number is non-negative and that I may leave it unchanged."
2. "The brute force tries every pair of positions. That is $O(n^3)$ for $n$ digits, and I will use it to check my answer."
3. "Digits on the left are worth more. I want the leftmost digit that has a larger digit to its right, and I want to swap it with the largest digit there."
4. "If that largest digit repeats, I take the copy furthest right, so the small digit lands in the cheapest place. `1993` shows this, because the answer is `9913`."
5. "One scan from the right does this. I remember the largest digit so far, and I record a swap whenever I see a smaller digit. The last record is the answer."
6. "The scan takes $O(n)$ time. I will trace `98368`, and then test one digit, falling digits and repeated digits."
