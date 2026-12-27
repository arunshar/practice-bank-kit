# c045 solution: Count allocations with no process twice in a row

In this file, $k$ is `n_processes`, $n$ is `n_intervals` and $M = 10^9 + 7$.

The source gave only a cut-off summary. Its tags are math and dynamic programming, and it hints at a closed form from combinatorics. The rest of this file is my own work.

**Clarifying questions:**

- Are the processes distinct, and must every process run at least once? I assume that they are distinct and that some may stay unused.
- Can a slot stay empty? I assume that it cannot.
- How large can $n$ and $k$ be? This decides between a loop and fast exponentiation.
- What should zero slots return? I return 1, for the empty schedule.

**Brute force:** List all $k^n$ schedules and keep the ones with no equal neighbors. This takes $O(n \cdot k^n)$ time. It is useful only as a check on small inputs.

A first improvement is dynamic programming with one count per final process. A direct version takes $O(n k^2)$ time. Every process has the same count by symmetry, so one number is enough, and the time falls to $O(n)$.

**Optimal approach:** Fill the slots from left to right. The first slot has $k$ choices. Each later slot must avoid only the process on its left, so it has $k - 1$ choices. The number of choices does not depend on which process is on the left, so the choices multiply:

$$\text{count}(k, n) = k \, (k-1)^{n-1} \quad \text{for } n \ge 1.$$

Compute the power by repeated squaring modulo $M$. In Python, `pow(base, exponent, modulus)` does this.

For $k = 3$ and $n = 3$, the count is $3 \cdot 2 \cdot 2 = 12$, which matches the example.

**Why it is optimal:** The formula is exact because each valid schedule matches one sequence of choices, and each sequence of choices gives one valid schedule. The remaining cost is the power. Suppose a method starts from $x$ and constants, and builds the polynomial $x^m$ with additions, subtractions and multiplications. One multiplication can at most double the largest degree so far, and the other two operations cannot raise it. Such a method needs at least $\log_2 m$ multiplications. Repeated squaring uses at most about $2 \log_2 m$, so it is within a constant factor.

This bound covers only that kind of method. Because $M$ is prime, Fermat's little theorem gives $x^{M-1} \equiv 1 \pmod M$ when $M$ does not divide $x$. The exponent can then be reduced modulo $M - 1$, and the power needs at most about 60 multiplications for any $n$. This matters little here, because $n \le 10^{18}$ already needs at most about 120.

**Complexity:** The base problem takes $O(\log n)$ multiplications and $O(1)$ extra memory. The reserved and run-limit variants take $O(n)$ time.

**Variants:**

1. **Repeating cycle:** Let $C(n)$ be the count for a cycle of $n$ slots. Take a valid line of $n \ge 3$ slots. If its two ends differ, it is a valid cycle of $n$ slots. If its two ends match, merging them gives a valid cycle of $n - 1$ slots. So $C(n) + C(n-1) = k(k-1)^{n-1}$, with $C(2) = k(k-1)$. The solution is
   $$C(n) = (k-1)^n + (-1)^n (k-1) \quad \text{for } n \ge 2.$$
   The formula gives 0 at $n = 1$, but one slot has no neighboring pair, so the code returns $k$ there. The time is $O(\log n)$.
2. **Run limit:** Let $f(n)$ be the count and let $m$ be `max_run`. When $n \le m$, every schedule is valid and $f(n) = k^n$. When $n > m$, look at the final run, which has a length $r$ from 1 to $m$. Removing it leaves a valid schedule of $n - r$ slots, and the final run can belong to any of the other $k - 1$ processes. So $f(n) = (k-1) \sum_{r=1}^{m} f(n-r)$. A sliding sum over the last $m$ values gives $O(n)$ time and $O(\min(m, n))$ memory. With $m = 1$ this becomes the base problem.
3. **Reserved slots:** Symmetry now breaks only around the most recent reserved label $a$. Keep two numbers. The first counts prefixes that end with $a$. The second counts prefixes that end with one particular other label. For an open slot, the new values are $(k-1) \cdot \text{other}$ and $\text{last} + (k-2) \cdot \text{other}$. For a reserved slot, take the value for its label and make it the new $a$, with the other value set to 0. This takes $O(n)$ time and $O(1)$ extra memory, and $k$ can be huge.

**Follow-ups:**

1. **Large number of slots:** A loop needs $10^{18}$ steps and will not finish. Repeated squaring needs about 60 squarings and at most 60 more multiplications. Here is a version for a language with no built-in modular power. I compared it with Python's `pow` on 500 random pairs up to $10^{18}$ and on zero cases.
   ```python
   def power_mod(base: int, exponent: int, modulus: int) -> int:
       result = 1 % modulus
       base %= modulus
       while exponent > 0:
           if exponent & 1:
               result = result * base % modulus
           base = base * base % modulus
           exponent >>= 1
       return result
   ```
2. **Fixed-width arithmetic:** Three things can go wrong. A product of two unreduced values can overflow, so I reduce $k$ and $k - 1$ first. Two reduced values are below $2^{30}$, so their product fits in a signed 64-bit integer. A 32-bit `int` still overflows, so I use `long long` or `int64_t` before multiplying. In C++ and Java the `%` operator can return a negative value after a subtraction, so I add $M$ and reduce again. This matters for the cycle formula with odd $n$, and for $k = 0$.
3. **Every process runs:** Use inclusion and exclusion over the set of processes that may run. If only $j$ particular processes are allowed, there are $j(j-1)^{n-1}$ schedules. So the count is $\sum_{j=1}^{k} (-1)^{k-j} \binom{k}{j} \, j (j-1)^{n-1}$ for $k \ge 1$ and $n \ge 1$. This takes $O(k \log n)$ time after computing factorials modulo $M$, for $k < M$. The count is 0 when $k > n$, so check that first. I checked the formula by brute force for $k \le 4$ and $n \le 6$.
4. **Idle slots:** Keep $I$, the count that ends idle, and $B$, the count that ends busy. Start with $I = 1$ and $B = k$. For each new slot, set $I' = I + B$ and $B' = kI + (k-1)B$. The answer is $I + B$. This takes $O(n)$ time, or $O(\log n)$ time with powers of a $2 \times 2$ matrix. I checked the recurrence by brute force for $k \le 4$ and $n \le 6$. If idle slots could not be neighbors, idle would act like one more process, and the base formula would work with $k + 1$.
5. **Printing schedules:** Use backtracking. Fill one slot at a time and skip the label on the left. When $k \ge 2$, every partial schedule can be completed, so no branch is wasted. The output itself has $n \cdot k(k-1)^{n-1}$ labels, so the time cannot be lower than that. For large $n$ I would use an explicit stack, because Python's default recursion limit is 1000.
6. **Hidden tests:** I compare the formula with a brute force for all small $k$ and $n$. Then I test $n = 0$, $n = 1$, $k = 0$, $k = 1$ and $k = 2$. I also test $k$ equal to $M$ and $M + 1$, because reduction makes $k$ or $k - 1$ zero there. A run with the largest $n$ checks the time limit.

**Pitfalls:**

- Using the exponent $n$ in place of $n - 1$ is a common off-by-one error. The case $n = 1$ must give $k$.
- At $n = 0$ the exponent becomes $-1$, so this case needs its own branch. Python would try to compute a modular inverse and return a wrong number without an error for most $k$.
- With $k = 1$ and $n = 1$, the power is $0^0$, which must be 1. Python's `pow(0, 0, M)` returns 1, and the loop above does too.
- Computing `(k - 1) ** (n - 1) % M` builds a huge integer first. The three-argument `pow` avoids this.
- Applying the line formula to a cycle ignores the pair made by the last and first slots.
- The closed form for reserved gaps divides by $k$, which fails modulo $M$ when $M$ divides $k$. The two-number recurrence has no division.

**How to say it in the interview:**

1. "I will confirm the rules first. Processes are distinct, every slot is full, and some processes may never run."
2. "The first slot has $k$ choices. Every later slot only avoids its left neighbor, so it has $k - 1$ choices whatever came before."
3. "That gives $k(k-1)^{n-1}$. For three processes and three slots it is 12, and I can check that by hand."
4. "I will compute the power with repeated squaring modulo $10^9 + 7$, so the time is $O(\log n)$."
5. "I treat zero slots separately, and I check one process, one slot and zero processes."
6. "If the rule changes, for example to a cycle or a limit on run length, I go back to a recurrence on how the schedule ends."
