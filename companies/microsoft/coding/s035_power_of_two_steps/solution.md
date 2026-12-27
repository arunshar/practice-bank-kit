# s035: solution

**Clarifying questions:**

- Is 1 a valid power of two? I assume yes, because $2^0 = 1$.
- May I use the same power twice, and may the number go above `n` or below 0? I assume yes to both.
- How large can `n` be? The public version stops at $10^5$, but the method below works for any size.
- Do you want only the count, or the moves too? The count is the base problem.

**Brute force:** Run a breadth-first search from `n` over the integers, where each edge adds or subtracts one power of two. Keep the values between $-2n$ and $2n$. The search visits $O(n)$ values and tries $O(\log n)$ powers from each one, so it takes $O(n \log n)$ time and $O(n)$ space. This is fast enough for $10^5$, and it is also a good test oracle.

**Optimal approach:** Read the binary form from the low end and look at the lowest two bits.

- When the lowest bit is 0, shift right. Halving the number costs nothing, because every remaining power can be halved too.
- When the lowest two bits are 01, the 1 stands alone, so subtract 1.
- When the lowest two bits are 11, add 1. The carry turns the whole run of 1s into 0s and leaves a single 1 above it.

The key insight is that a run of 1s such as 0111 costs two operations with a carry, and it costs one operation per bit without a carry. A carry can also join the next run. For 27, which is 11011, adding 1 gives 11100, adding 4 gives 100000, and one subtraction finishes. That makes 3 operations, although 27 has four 1 bits.

**Why it is optimal:** Let $f(n)$ be the smallest count. The order of the operations does not matter, so $f(n)$ is the smallest number of signed powers of two that sum to $n$.

1. **Even numbers:** $f(2m) = f(m)$. Doubling every term of a sum for $m$ gives a sum for $2m$, so $f(2m) \le f(m)$. For the other direction, take a shortest sum for $2m$. The number of $\pm 1$ terms in it is even, so pair them. Each pair adds up to 2, -2 or 0, so at most one term replaces it. Every term is now even, and halving them all gives a sum for $m$ that is no longer.
2. **Odd numbers:** A sum for an odd $n$ must contain a $\pm 1$ term. Therefore $f(n) = 1 + \min(f(n-1), f(n+1))$.
3. **Neighbors:** One extra $\pm 1$ moves between neighbors, so $f(k)$ and $f(k+1)$ differ by at most 1. Facts 1 and 2 also give $f(4k+2) = f(2k+1) = 1 + \min(f(k), f(k+1))$. That value is at least $f(k)$ and at least $f(k+1)$.
4. **The case 01:** For $n = 4k+1$ the choices lead to $4k$ and $4k+2$. Since $f(4k) = f(k) \le f(4k+2)$, subtracting is safe.
5. **The case 11:** For $n = 4k+3$ the choices lead to $4k+2$ and $4k+4$. Since $f(4k+4) = f(k+1) \le f(4k+2)$, adding is safe.

The signed digits that this method produces are called the non-adjacent form of $n$, because no two neighboring digits are both nonzero.

**Complexity:** The loop handles each bit position a constant number of times, so it takes $O(\log n)$ steps and $O(1)$ extra space for machine-size integers. For Python integers with $b$ bits, each step may copy the whole number, so the loop takes $O(b^2)$ bit work.

**Variants:**

1. **Show the moves:** `operation_list` runs the same loop and tracks the real value of the current bit. It records each step as `+place` or `-place`. It returns $O(\log n)$ entries.
2. **Any integer:** Flipping the sign of every move turns a sequence for $n$ into one for $-n$, so the absolute value is enough. The function counts the bits where $n$ and $3n$ differ. This works because $2n = 3n - n$, and subtracting the bits of $n$ from the bits of $3n$ place by place gives exactly the non-adjacent form of $n$, shifted by one. The cost is $O(b)$ bit work for $b$ bits, so it suits very long numbers.
3. **Many queries:** `min_operations_table` uses the facts above as a recurrence. An even $i$ copies entry $i/2$. An odd $i$ takes 1 plus entry $(i-1)/4$ or $(i+1)/4$, whichever is an integer. The table takes $O(\text{limit})$ time and space.

**Follow-ups:**

1. **Can you prove that the choice is safe?** Yes. The five steps above are the proof. In the interview I would state the fact for even numbers, then the fact for odd numbers, and then compare the two choices.
2. **What is the largest answer for $b$ bits?** It is $\lfloor b/2 \rfloor + 1$. The non-adjacent form has at most $b+1$ digits and no two neighbors are nonzero, so at most $\lceil (b+1)/2 \rceil$ digits count. The number 5 reaches the limit for 3 bits, and the tests confirm the value for every length from 1 to 12. Any $n$ up to $10^5$ has at most 17 bits, so its answer is at most 9.
3. **What if only subtraction is allowed?** The answer becomes the number of 1 bits. Two equal powers can merge into one larger power, so a shortest sum uses distinct powers, and the binary form is the only such sum.
4. **What if adding costs `a` and subtracting costs `s`, both positive?** The low-two-bits rule can fail, because a carry may now cost more than it saves. I would scan the bits from the low end with a carry of 0 or 1 as the state, and keep the cheapest cost for each carry. At each position the bit plus the carry is 0, 1 or 2. A total of 1 either pays `s` and carries 0, or pays `a` and carries 1. A final carry pays `s`. Repeating a power never helps. Two subtractions of $p$ become one subtraction of $2p$, two additions of $p$ become one addition of $2p$, and an addition of $p$ cancels a subtraction of $p$. So one signed digit per position is enough, and the scan takes $O(\log n)$ time.
5. **How would you test it?** I would run the breadth-first search on a few thousand values and compare every answer. The test file does this for every value up to 4096.

**Pitfalls:**

- Counting the 1 bits is wrong. It gives 3 for 7, but the answer is 2.
- Subtracting the nearest power of two each time needs its own proof. The low-end scan has a short proof, so it is easier to defend.
- Python reads `n & 1 == 0` as `(n & 1) == 0`. C and Java apply `==` first, so write the parentheses there.
- In C++ or Java, adding 1 to the largest signed integer overflows. Use a wider or unsigned type.
- For 3, both choices give 2 operations, so a test on 3 alone does not show that the rule for 11 is right. Use 7 or 27.

**How to say it in the interview:**

1. "The order of the moves does not matter, so I want the fewest signed powers of two that sum to n."
2. "Even numbers are free to halve, so only the lowest 1 bit matters at each step."
3. "A lone 1 costs one subtraction. A run of 1s costs one addition, which carries the run into a single higher 1."
4. "I will trace 27: add 1, add 4, subtract 32. That is three moves, although 27 has four 1 bits."
5. "The loop runs once per bit, so it is O(log n) time and O(1) space."
6. "I would check it against a breadth-first search on small values, and then move on, because the second question of the assessment needs most of the 90 minutes."

**Practice target:** The source suggests writing the low-end scan in 15 minutes and tracing it by hand on a number with a long run of 1s.
