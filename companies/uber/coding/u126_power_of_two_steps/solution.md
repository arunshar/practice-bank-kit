# u126: Fewest power-of-two steps to bring a number to zero

**Clarifying questions:**

- Is 1 a valid power of two? It is, because $i = 0$ is allowed.
- May I use the same power twice, and may the number go above `n` or below 0? I assume yes to both.
- How large can `n` be, and how does it arrive? It is below $2^{60}$, and it arrives as a decimal string.
- Do you want only the count, or the moves too? The count is the base problem.

**Brute force:** Run a breadth-first search from `n` over the integers, where each edge adds or subtracts one power of two. Keep the values between $-2n$ and $2n$. The search visits $O(n)$ values and tries $O(\log n)$ powers from each one, so it takes $O(n \log n)$ time and $O(n)$ space. That is hopeless near $2^{60}$, but it is a good test oracle for small values.

**Optimal approach:** Parse the string once into an exact integer. Then read the binary form from the low end and look at the lowest two bits.

- When the lowest bit is 0, shift right. This is free, because every remaining power can be halved too.
- When the lowest two bits are 01, the 1 stands alone, so subtract 1.
- When the lowest two bits are 11, add 1. The carry turns the whole run of 1s into 0s and leaves a single 1 above it.

A run of 1s such as 0111 costs two operations with a carry, and it costs one operation per bit without a carry. A carry can also join the next run. For 27, which is 11011, adding 1 gives 11100, adding 4 gives 100000, and one subtraction finishes. That makes 3 operations, although 27 has four 1 bits.

**Example trace:** The source example 39 is 100111 in binary.

| Value in the loop | Low bits | Action | Operations so far | Real move |
|---|---|---|---|---|
| 39 | 11 | add 1 | 1 | +1 |
| 40, 20, 10 | 0 | shift three times | 1 | none |
| 5 | 01 | subtract 1 | 2 | -8 |
| 4, 2 | 0 | shift twice | 2 | none |
| 1 | 01 | subtract 1 | 3 | -32 |

**Why it is optimal:** Let $f(n)$ be the smallest count. The order of the operations does not matter, so $f(n)$ is the smallest number of signed powers of two that sum to $n$.

1. **Even numbers:** $f(2m) = f(m)$. Doubling every term of a sum for $m$ gives a sum for $2m$, so $f(2m) \le f(m)$. For the other direction, take a shortest sum for $2m$. The number of $\pm 1$ terms in it is even, so pair them. Each pair adds up to 2, -2 or 0, so at most one term replaces it. Every term is now even, and halving them all gives a sum for $m$ that is no longer.
2. **Odd numbers:** A sum for an odd $n$ must contain a $\pm 1$ term. Therefore $f(n) = 1 + \min(f(n-1), f(n+1))$.
3. **Neighbors:** One extra $\pm 1$ moves between neighbors, so $f(k)$ and $f(k+1)$ differ by at most 1. Facts 1 and 2 also give $f(4k+2) = f(2k+1) = 1 + \min(f(k), f(k+1))$. That value is at least $f(k)$ and at least $f(k+1)$.
4. **The case 01:** For $n = 4k+1$ the choices lead to $4k$ and $4k+2$. Since $f(4k) = f(k) \le f(4k+2)$, subtracting is safe.
5. **The case 11:** For $n = 4k+3$ the choices lead to $4k+2$ and $4k+4$. Since $f(4k+4) = f(k+1) \le f(4k+2)$, adding is safe.

The signed digits that this method produces are called the non-adjacent form of $n$, because no two neighboring digits are both nonzero.

**Complexity:** The loop handles each bit position a constant number of times, so it takes $O(\log n)$ steps and $O(1)$ extra space for machine-size integers. Below $2^{60}$ the string has at most 19 digits, so parsing is cheap. For Python integers with $b$ bits, each step may copy the whole number, so the loop takes $O(b^2)$ bit work.

**Variants:**

1. **Show the moves:** `operation_list` runs the same loop and tracks the real value of the current bit. It records each step as `+place` or `-place`, and it returns $O(\log n)$ entries.
2. **Any integer:** Flipping the sign of every move turns a sequence for $n$ into one for $-n$, so the absolute value is enough. The function counts the bits where $n$ and $3n$ differ. This works because $2n = 3n - n$, and subtracting the bits of $n$ from the bits of $3n$ place by place gives exactly the non-adjacent form of $n$, shifted by one. The cost is $O(b)$ bit work for $b$ bits, so it suits very long numbers.
3. **Many queries:** `min_operations_table` uses the facts above as a recurrence. An even $i$ copies entry $i/2$. An odd $i$ takes 1 plus entry $(i-1)/4$ or $(i+1)/4$, whichever is an integer. The table takes $O(\text{limit})$ time and space.
4. **Halving costs a step:** The same rule works with one exception. For 3, subtracting gives 3, 2, 1 in two steps, and adding gives 3, 4, 2, 1 in three steps. Let $g(n)$ be the answer here. For $n = 4k+3$ with $k \ge 1$, adding reaches $k+1$ after three steps. Subtracting reaches $2k+1$ after two steps and then needs two more steps to reach $k$ or $k+1$. One can show by induction that $g(k)$ and $g(k+1)$ differ by at most 1, so adding is never worse. The case $4k+1$ works the same way in favor of subtracting. The loop takes $O(\log n)$ steps.

**Follow-ups:**

1. **Can you prove that the choice is safe?** I can, and the five steps above are the proof. In the interview I would state the fact for even numbers, then the fact for odd numbers, and then compare the two choices.
2. **What is the largest answer for $b$ bits?** It is $\lfloor b/2 \rfloor + 1$. The non-adjacent form has at most $b+1$ digits and no two neighbors are nonzero, so at most $\lceil (b+1)/2 \rceil$ digits count. The number 5 reaches the limit for 3 bits, and the tests confirm the value for every length from 1 to 12. A number below $2^{60}$ has at most 60 bits, so its answer is at most 31. The tests include a 60-bit number that needs 31.
3. **What if only subtraction is allowed?** The answer becomes the number of 1 bits. Two equal powers can merge into one larger power, so a shortest sum uses distinct powers, and the binary form is the only such sum.
4. **What if adding costs `a` and subtracting costs `s`, both positive?** The low-two-bits rule can fail, because a carry may now cost more than it saves. I would scan the bits from the low end with a carry of 0 or 1 as the state, and keep the cheapest cost for each carry. At each position the bit plus the carry is 0, 1 or 2. A total of 1 either pays `s` and carries 0, or pays `a` and carries 1. A final carry pays `s`. Repeating a power never helps. Two subtractions of $p$ become one subtraction of $2p$, two additions of $p$ become one addition of $2p$, and an addition of $p$ cancels a subtraction of $p$. So one signed digit per position is enough, and the scan takes $O(\log n)$ time.
5. **How would you test it?** I would run the breadth-first search on a few thousand values and compare every answer. The test file does this for every value up to 4096.
6. **Which integer type?** A signed 64-bit integer is enough, which is `long` in Java and `long long` in C++. Adding 1 to a value below $2^{60}$ gives at most $2^{60}$. Even $3n$ for variant 2 stays below $2^{62}$. A 32-bit integer is too small, and so is a `double`, which holds every integer exactly only up to $2^{53}$.

**Pitfalls:**

- Counting the 1 bits is wrong. It gives 3 for 7, but the answer is 2.
- Adding an exception for 3 is not needed here. The sequences 3, 4, 0 and 3, 2, 0 both take 2 operations. The exception belongs to variant 4.
- Counting the shifts as operations solves a different problem.
- Python's `int` also accepts spaces, signs, underscores and digits from other scripts, and `str.isdigit` accepts non-ASCII digits. The code checks the characters first.
- Python reads `n & 1 == 0` as `(n & 1) == 0`. C and Java apply `==` first, so write the parentheses there.
- For 3, both choices give 2 operations, so a test on 3 alone does not show that the rule for 11 is right. Use 7 or 27.

**How to say it in the interview:**

1. "The order of the moves does not matter, so I want the fewest signed powers of two that sum to n."
2. "The input is a decimal string below $2^{60}$, so I parse it into a 64-bit or big integer first."
3. "Even numbers are free to halve, so only the lowest 1 bit matters at each step."
4. "A lone 1 costs one subtraction. A run of 1s costs one addition, which carries the run into a single higher 1."
5. "I will trace 39: add 1, subtract 8, subtract 32. That is three moves, although 39 has four 1 bits."
6. "The loop handles each bit a constant number of times, so it is O(log n) time and O(1) space."
7. "I would check it against a breadth-first search on small values."

The source also advises you to say that you know the public problem LC 2571 when that helps.
