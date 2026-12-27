# u039: Smallest palindrome at or above a number, solution

**Clarifying questions:**

- If `n` is already a palindrome, do I return it or the next one? The statement says that I return it.
- Can the input have leading zeros, a sign or spaces? The limits rule them out, so I reject them.
- How long can the string be? The limit is 18 digits, but I would like a method that does not depend on it.
- May I convert parts of the string to integers? I can avoid all large conversions and work on one digit at a time.

**Brute force:** Start at $n$ and count up until a number equals its own reverse. Two neighboring palindromes with $L$ digits can be about $10^{\lfloor L/2 \rfloor}$ apart, and each check costs $O(L)$. The time is therefore $O(L \cdot 10^{L/2})$. For 18 digits that is up to about $10^9$ checks, which is too slow. The scan is still a good reference for small tests.

**Optimal approach:** The left half of a palindrome fixes the whole number. Here the left half means the first $\lceil L/2 \rceil$ digits, so it includes the middle digit when $L$ is odd.

1. Mirror the left half of $n$ onto the right side. This gives the only palindrome of length $L$ that shares the left half of $n$.
2. If the mirrored number is at least $n$, return it.
3. Otherwise, add 1 to the left half, carry to the left through any nines, and mirror again.

The result is correct for this reason. A palindrome of length $L$ with a smaller left half is below $n$. The palindrome with the same left half is the mirror from step 1. If that one is below $n$, the answer needs a larger left half, and the smallest larger left half is the old one plus 1. A longer palindrome is larger than any of these, so it is not needed.

Both strings in step 2 have the same length, so comparing them as strings gives the numeric order.

| `n` | Left half | Mirror | At least `n`? | Left half plus 1 | Answer |
|---|---|---|---|---|---|
| `123` | `12` | `121` | no | `13` | `131` |
| `12932` | `129` | `12921` | no | `130` | `13031` |
| `808` | `80` | `808` | yes | not needed | `808` |
| `1992` | `19` | `1991` | no | `20` | `2002` |

**The carry never leaves the left half in the base problem:** Suppose the left half is all nines. Its mirror is all nines, and no number with $L$ digits is larger. Step 2 then returns it, so step 3 never sees that case. The solution on the source page has a branch that returns 1, zeros and 1 for an all-nines input. That branch is unreachable there, because `999` is a palindrome and comes back unchanged. The branch does matter for the strictly larger variant, where `999` gives `1001`.

**Why it is optimal:** Take $n = 55\ldots5$ with $L$ digits, whose answer is $n$ itself. Suppose an algorithm answers without reading some digit. Changing that digit to 6 gives a number above $n$, so the old answer is now too small, but the algorithm would still return it. A correct algorithm must read all $L$ digits of this input, so the worst case is $\Omega(L)$. The method above matches this bound.

**Complexity:** The time is $O(L)$ for one mirror, one comparison, one increment and one more mirror. The extra space is $O(L)$ for the new strings.

**Variants:**

1. **Closest palindrome (LeetCode 564):** `closest_palindrome` finds the nearest palindrome strictly above and strictly below `n`, and then compares the two distances. It subtracts digit by digit, so it needs no large integer. The smaller palindrome wins a tie. A common alternative builds five candidates: the mirrors of the left half minus 1, plus 0 and plus 1, together with $10^{L-1} - 1$ and $10^L + 1$. The time is $O(L)$ in both cases.
2. **Strictly larger, or stay put:** `next_palindrome_within` calls `next_palindrome` and returns `n` when the result passes `limit`. The two numbers can differ in length, so it compares the lengths first and the digits second.
3. **Strictly larger:** `next_palindrome` accepts the mirror only when it is above `n`. If the left half is all nines at that point, then `n` is all nines too. The answer is then 1, $L-1$ zeros and 1.
4. **Strictly smaller:** `previous_palindrome` accepts the mirror only when it is below `n`. Otherwise it subtracts 1 from the left half and mirrors again. If that leaves a leading zero and $L > 1$, no palindrome with $L$ digits is left, so the answer is $L-1$ nines. The input `"0"` has no answer.

**Follow-ups:**

1. **Testing it:** I would start with one input for each branch: a palindrome (`808`), a mirror that is large enough (`1000`), a plain increment (`123`) and a carry (`12932`, `1992`). I would add odd and even lengths, single digits, all nines and `0`. Then I would compare the function with the counting scan for every number up to 20,000. That comparison finds most errors in the middle index.
2. **An answer with more digits than the input:** This cannot happen in the base problem, because the all-nines number of the same length is a palindrome that is at least `n`. In the strictly larger variant it happens only when `n` is all nines.
3. **Avoiding the integer conversion:** An 18-digit number fits in a signed 64-bit integer, so conversion works at this size. A longer input would overflow in Java or C++. Python integers do not overflow, but recent Python versions refuse by default to convert strings longer than 4300 digits. The string method has no such limit, and it also avoids repeated conversions.
4. **Listing every palindrome between two numbers:** I start with `smallest_palindrome_at_least(low)` and call `next_palindrome` until the value passes `high`. For $k$ results the cost is $O((k + 1) \cdot L)$.
5. **Counting them without listing them:** Let $F(x)$ be the number of palindromes from 0 to $x$, where $x$ has $L$ digits. There are 10 palindromes with one digit, counting 0. For each length $m \ge 2$ there are $9 \cdot 10^{\lceil m/2 \rceil - 1}$. I add up all the lengths below $L$. For length $L$ with $L \ge 2$, I add the left half of $x$ minus $10^{\lceil L/2 \rceil - 1}$, and I add 1 more if the mirror of $x$ is at most $x$. For $L = 1$ the count is $x + 1$. The answer for a range is $F(\text{high}) - F(\text{low} - 1)$, with $F(-1) = 0$. This follow-up is not in the code.
6. **Another base:** The argument does not use base 10. In base $b$ the carry happens at digit $b - 1$, and everything else stays the same. In binary, `next_palindrome` of `111` is `1001`.

**Pitfalls:**

- Starting the increment at index `L // 2` is wrong for even lengths. The last digit of the left half is at `(L - 1) // 2`.
- Mirroring must happen again after the increment, because the right side still holds the old digits.
- Comparing strings of different lengths gives a wrong order, because `"99" > "101"` is true for strings.
- Incrementing before testing the mirror skips valid answers. It turns `1000` into `1111`, but the answer is `1001`.
- Subtracting 1 in the closest variant can shorten the left half. The inputs `10`, `11`, `100` and `1001` test this.
- Python's `str.isdigit` accepts digits from other scripts, so the code checks against the ten ASCII digits.

**How to say it in the interview:**

1. "First I want to confirm that a palindromic input returns itself, and that there are no leading zeros."
2. "Counting up works, but for 18 digits it can take about a billion steps."
3. "The left half fixes a palindrome, so I mirror the left half and check whether the result is at least `n`."
4. "If it is too small, I add 1 to the left half, carry through the nines, and mirror again. No smaller palindrome can work, because it would have the same left half or a smaller one."
5. "In this version the carry never adds a digit, because an all-nines left half already mirrors to the largest number of that length."
6. "Let me trace `123`, `12932`, `1992` and `808`. The time and space are linear in the number of digits."
