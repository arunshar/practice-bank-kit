# s016: Solution

**Clarifying questions:**

- Do $(x, y)$ and $(y, x)$ count separately? The task says ordered pairs, so they do.
- Must $x$ and $y$ be positive? Yes. Negative values would add more solutions.
- Is the right side $1/N$ or $1/N!$? The summary shows $1/N$. This changes the algorithm, so confirm it.
- Is there one value of $N$ or many test cases? One value needs only trial division, and many values justify a sieve.

**Brute force:** Both $1/x$ and $1/y$ are positive, so each one is less than $1/N$. This gives $x > N$ and $y > N$. Solving for $y$ gives $y = Nx/(x - N)$. The loop tries every $x$ from $N + 1$ to $N^2 + N$ and counts the values where the division is exact. That costs $O(N^2)$ time and $O(1)$ space, which is about $10^{12}$ steps at the limit.

A better scan uses symmetry. In any solution the smaller number is at most $2N$, so it is enough to try $x$ from $N + 1$ to $2N$. This costs $O(N)$ time. If $k$ values of $x$ work, the ordered count is $2k - 1$. This version is fast enough for one value with $N \le 10^6$, but it fails with many test cases or a larger $N$.

**Optimal approach:** Clear the fractions to get $N(x + y) = xy$. Add $N^2$ to both sides and rearrange:

$$(x - N)(y - N) = N^2.$$

Let $d = x - N$. Then $d$ is a positive divisor of $N^2$, and $y = N + N^2/d$. Every positive divisor $d$ gives one valid pair, and different divisors give different values of $x$. The answer is therefore the number of divisors of $N^2$.

We do not need to factor $N^2$ itself. If $N = \prod p_i^{e_i}$, then $N^2 = \prod p_i^{2e_i}$. A divisor picks a power from 0 to $2e_i$ for each prime, so

$$\text{answer} = \prod_i (2e_i + 1).$$

Trial division finds the exponents. It tests 2 and the odd numbers while $p^2 \le N$, and it divides each prime out as it goes. If a number above 1 is left at the end, it is a single prime with exponent 1.

Here is a check with $N = 12 = 2^2 \cdot 3$. The formula gives $(2 \cdot 2 + 1)(2 \cdot 1 + 1) = 15$.

**Why it is optimal:** Trial division needs at most about 500 candidate divisors when $N \le 10^6$, so there is nothing left to gain in practice. It is not the fastest known method for huge $N$, because Pollard's rho finds factors faster. The problem does have real number theory inside it. The count is 3 exactly when $N$ is prime, so any correct algorithm also decides whether $N$ is prime.

**Complexity:** One value takes $O(\sqrt N)$ time and $O(1)$ extra space for the count, apart from the short list of prime factors. That list has at most 7 entries when $N \le 10^6$, because the product of the first 8 primes is 9,699,690.

**Variants:**

1. **Unordered pairs:** Swapping $x$ and $y$ matches the solutions in twos, except for $(2N, 2N)$. The ordered count $c$ is odd, and the unordered count is $(c + 1)/2$.
2. **List the pairs:** Build all $D$ divisors of $N^2$ from the prime powers and sort them. Return $(N + d, N + N^2/d)$ for each divisor. This takes $O(\sqrt N + D \log D)$ time. An exhaustive run of this code found that the largest $D$ for $N \le 10^6$ is 3,645, at $N = 720720$.
3. **Many values:** Let $M$ be the largest value. A sieve stores the smallest prime factor of every number up to $M$ in $O(M \log \log M)$ time and $O(M)$ space. Each value then needs $O(\log M)$ divisions.
4. **Factorial right side:** The number $n!$ is far too large to build and factor. By Legendre's formula, the exponent of a prime $p$ in $n!$ is $\lfloor n/p \rfloor + \lfloor n/p^2 \rfloor + \dots$. Sieve the primes up to $n$, compute each exponent $e$, and multiply the factors $2e + 1$ modulo the given number. The sieve takes $O(n \log \log n)$ time and dominates the work. For $4! = 2^3 \cdot 3$ the count is $7 \cdot 3 = 21$.

**Follow-ups:**

1. **Finite count and largest x:** The value $x - N$ divides $N^2$, so $x$ is at most $N^2 + N$. The pair $(N^2 + N, N + 1)$ reaches this limit.
2. **Count of exactly 3:** The product of the factors $2e_i + 1$ must be 3. Each factor is at least 3, so there is one prime and its exponent is 1. The count is 3 exactly when $N$ is prime.
3. **Larger N:** Trial division needs up to about $5 \cdot 10^5$ candidates for $N = 10^{12}$, or fewer with a prepared list of primes. For $N = 10^{18}$ it could need about $5 \cdot 10^8$ candidates, so I would use a Miller-Rabin primality test with Pollard's rho.
4. **Integer sizes:** At $N = 10^6$ the square $N^2 = 10^{12}$ does not fit in 32 bits. The formula avoids the square. The scan and the pair listing need a 64-bit type. In the factorial variant, reduce modulo the given number after every multiplication.
5. **The equation 1/x - 1/y = 1/N:** The same step gives $(N - x)(N + y) = N^2$ with $0 < x < N$. Now $d = N - x$ must be a divisor of $N^2$ that is smaller than $N$. If $c$ is the original count, the answer is $(c - 1)/2$. A brute-force check agreed for $N$ from 1 to 59.

**Pitfalls:**

- Counting the divisors of $N$ is wrong. The count needs the divisors of $N^2$. For $N = 2$ the two counts are 2 and 3.
- Using $e + 1$ in place of $2e + 1$ is the same mistake inside the formula.
- The loop condition must be $p^2 \le N$. With a strict comparison, $N = 9$ would be treated as a prime and give 3, but the right answer is 5.
- The prime that remains after the loop is easy to forget. Without it, every prime $N$ would give 1.
- Floating-point tests such as `1/x + 1/y == 1/N` are unreliable. Use integer arithmetic.
- Multiplying the unordered count by 2 counts $(2N, 2N)$ twice.

**How to say it in the interview:**

1. "I will confirm that the pairs are ordered, that both numbers are positive, and that the right side is $1/N$ with no factorial."
2. "Both numbers must be larger than $N$. I could scan $x$ and test whether $y$ is an integer, and that is my baseline."
3. "Clearing the fractions gives $(x - N)(y - N) = N^2$, so each solution matches one divisor of $N^2$."
4. "I factor $N$ by trial division and multiply $2e + 1$ over its prime exponents. That takes $O(\sqrt N)$ time."
5. "I will check $N = 2$ by hand. The exponent is 1, so the answer is 3, and the pairs are (3, 6), (4, 4) and (6, 3)."
6. "If there are many queries, I would build a table of smallest prime factors once and answer each query in $O(\log N)$ time."
