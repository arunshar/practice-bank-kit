# Solution h038: Consecutive numbers sum

**Clarifying questions:**

- Does the single number `n` count as a run? The statement says "one or more", so it does.
- Can the run contain 0 or negative numbers? It cannot, because every number must be positive.
- How large can `n` be? It goes up to $10^9$, so a method that is linear in $n$ is risky.
- Do I return the count or the runs? I return the count, and the same loop can list the runs.

**Brute force:** Try every start from 1 to $n$ and add numbers until the sum reaches or passes $n$. A run from start $s$ stops after at most about $\sqrt{2n}$ steps, so the time is $O(n\sqrt{n})$. A sliding window improves this to $O(n)$ time and $O(1)$ space. It still needs about $10^9$ steps at the top of the range. A reader of the report matched the question to LeetCode 829. That reader's own pointer solution passed 101 of 170 tests there and then ran out of time. The same reader doubted that most engineers can derive the math in 20 to 30 minutes, so practice the derivation below.

**Optimal approach:** Fix the length of the run and solve for its start.

A run with start $s$ and length $k$ has the sum

$$n = s + (s+1) + \dots + (s+k-1) = ks + \frac{k(k-1)}{2}.$$

So $ks = n - \frac{k(k-1)}{2}$. Call the right side `remaining`. Each length gives at most one start, and that start is `remaining / k`. The length works when two conditions hold.

1. `remaining` is divisible by $k$, so the start is an integer.
2. `remaining >= k`, so the start is at least 1.

The second condition is the same as $\frac{k(k+1)}{2} \le n$. The left side grows with $k$, so the loop can stop at the first length that fails it. The largest length is below $\sqrt{2n}$, which is 44,720 steps for $n = 10^9$.

The code keeps `remaining` up to date by subtracting the current length before it moves to the next one. Here is the trace for $n = 15$.

| `length` | `remaining` | Divisible | Run |
|---|---|---|---|
| 1 | 15 | yes | 15 |
| 2 | 14 | yes | 7+8 |
| 3 | 12 | yes | 4+5+6 |
| 4 | 9 | no | none |
| 5 | 5 | yes | 1+2+3+4+5 |
| 6 | 0 | not checked | The loop stops because 0 is below 6. |

**Why it is optimal:** The count is correct because each length gives at most one start, and the loop checks every length that can give a positive start. The loop does constant work per length, so no length is checked twice.

I do not claim that $O(\sqrt{n})$ is a lower bound. The answer equals the number of odd divisors of $n$ (follow-up 1 has the proof), so any faster factoring method gives a faster count. For $n \le 10^9$ the simple loop is already fast, and it is the version I would write in the interview.

**Complexity:** The time is $O(\sqrt{n})$ and the extra space is $O(1)$. Listing the runs adds space for the output only.

**Variants:**

1. **List the runs:** Run the same loop and save `(remaining / length, length)` when the division is exact. The lengths go up, so the list is already in the requested order.
2. **Any integers:** The answer is twice the number of odd divisors of $n$. Rewrite the sum as $2n = k(2s + k - 1)$. The two factors $k$ and $m = 2s + k - 1$ have opposite parity. In the other direction, any split $2n = k \cdot m$ with opposite parity gives an integer start $s = \frac{m - k + 1}{2}$. One factor must be an odd divisor $d$ of $n$, and the other is $\frac{2n}{d}$, which is even. Either one can be $k$, so each odd divisor gives two runs.

**Follow-ups:**

1. **Values with one run:** They are exactly the powers of 2, including 1. Use the split $2n = k \cdot m$ from variant 2. The start is positive exactly when $m > k$. The factors cannot be equal because their parity differs. So of the two runs that come from each odd divisor, exactly one is positive. The number of positive runs is therefore the number of odd divisors of $n$. The divisor 1 is there for every $n$, and it is the only odd divisor exactly when $n$ is a power of 2.
2. **Very large values:** Count the odd divisors from the prime factors. Remove all factors of 2, then divide by 3, 5, 7 and so on. If the odd part is $p_1^{e_1} \cdots p_r^{e_r}$, the answer is $(e_1+1)\cdots(e_r+1)$. The loop stops when the square of the factor passes what is left. This is quick when the prime factors are small, as in $2^{200} \cdot 3^5$, where the answer is 6. The worst case is still about $\sqrt{n}/2$ divisions, for example when $n$ is a large prime. For a hard value of that kind, I would use a real factoring method such as Pollard's rho, which I did not code here.
3. **All values up to a limit:** Loop over the length $k$ and mark every sum that it can make. The smallest sum is $\frac{k(k+1)}{2}$, and moving the run up by one adds $k$. Length $k$ makes at most $\frac{L}{k}$ marks for a limit $L$, so the total is $O(L \log L)$ time and $O(L)$ space. Separate calls cost $O(L\sqrt{L})$.
4. **Testing:** I start with the two given examples, then 1, a power of 2, an odd prime, and a triangular number such as 15 or 55, where the start is exactly 1. I compare all small values with the brute force. At the top of the range, I compare the loop with the odd divisor count, because the two methods share no logic.

**Pitfalls:**

- The loop condition must allow `remaining == length`. That case is a start of 1, and missing it loses 1+2+3+4+5 for 15.
- Letting the loop run while `remaining >= 0` accepts a start of 0, so 3 = 0+1+2 is counted by mistake.
- The offset is $\frac{k(k-1)}{2}$ and the stop rule uses $\frac{k(k+1)}{2}$. Mixing them up shifts every start by one.
- Division with `/` produces a float. Use `%` and `//` to stay exact for large values.
- In a language with 32-bit integers, `length * (length + 1)` fits for $n \le 10^9$, but it overflows for $n$ close to $2^{31}$. Subtracting from `remaining` avoids that product.

**Source check:** Both source examples match the code. The source also solves the problem by looping over the length, in $O(\sqrt{n})$ time.

**How to say it in the interview:**

1. "I count runs by start and length. The number itself counts as a run, and every number must be at least 1."
2. "The brute force tries every start. With `n` up to a billion, even a linear sliding window is slow, so I look for a smaller thing to loop over."
3. "I fix the length `k`. The run is `k` copies of the start plus 0 + 1 + ... + (k-1), so the start is `(n - k(k-1)/2) / k`. I only check that this is a whole number and at least 1."
4. "The smallest run of length `k` sums to `k(k+1)/2`. Once that passes `n` I stop, so there are at most about the square root of `2n` lengths."
5. "I trace 15. Lengths 1, 2, 3 and 5 work and length 4 does not, so the answer is 4."
6. "The time is $O(\sqrt{n})$ with constant space. As a check, the answer should equal the number of odd divisors, and 15 has 1, 3, 5 and 15."
