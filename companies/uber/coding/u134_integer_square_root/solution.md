# u134: Solution

**Clarifying questions:**

- Is `x` always an integer that is at least 0? The source says yes.
- Do I round down, also when the root is close to the next integer? The source says yes.
- Which operations are allowed? I use only comparison, addition, subtraction, multiplication and integer division.
- How large can `x` be? With $x \le 2^{31} - 1$, the answer is at most 46,340.

**Brute force:** Count up from 0 while the next square is at most `x`. This takes $O(\sqrt{x})$ steps, which is 46,340 steps for the largest input. That is fast enough in practice, so present it as the baseline and then improve it.

**Optimal approach:** The test $m^2 \le x$ is true for every $m$ up to the answer and false for every larger $m$. Binary search finds the last $m$ that passes.

I keep two numbers with one invariant: $\text{low}^2 \le x < \text{high}^2$.

1. Start with `low = 0` and `high = x + 1`. Both parts hold, because $(x+1)^2 > x$.
2. While the gap is larger than 1, test the middle. If its square is at most $x$, move `low` there. Otherwise move `high` there. Each move keeps the invariant.
3. When `high` is `low + 1`, the invariant says that `low` is the answer.

The code tests `middle <= x // middle`. For whole numbers this is the same as `middle * middle <= x`. The middle is at least 1, because the gap is at least 2, so the division never fails.

For $x = 8$ the search goes as follows:

| low | high | middle | $\text{middle}^2 \le 8$ |
|---|---|---|---|
| 0 | 9 | 4 | no |
| 0 | 4 | 2 | yes |
| 2 | 4 | 3 | no |
| 2 | 3 | stop | the answer is 2 |

**Why it is optimal:** For inputs from 0 to $2^{31} - 1$ there are 46,341 possible answers. A method that learns only through yes or no tests must separate them all, so some input needs at least $\lceil \log_2 46341 \rceil = 16$ tests. My search uses 31 tests for the largest input, which is within a factor of two. Starting with `high = 46341` brings it down to 16, but that start fits only this input range. Newton's method in follow-up 2 is not a yes or no method, so this bound does not apply to it.

**Complexity:** The search takes $O(\log x)$ steps and $O(1)$ extra space for machine integers. Each step does one division. For a very large Python integer with $b$ bits, there are about $b$ steps, and each one divides numbers of up to $b$ bits. The space is then $O(b)$ bits.

**Variants:**

1. **Perfect square:** Compute the root $r$ and check $r \cdot r = x$. The cost is one search plus one multiplication.
2. **Decimal places:** Cutting $\sqrt{x}$ after $p$ digits means computing $\lfloor 10^p \sqrt{x} \rfloor = \lfloor \sqrt{x \cdot 100^p} \rfloor$. So I multiply $x$ by 100 once per digit, take the integer root, and put the point into the text. Zeros on the left are needed when the root is below 1, which happens only for $x = 0$. The $p$ multiplications and the search take $O(\log x + p)$ steps on numbers with at most about $31 + 6.65p$ bits. No float is used, so every digit is exact.

**Follow-ups:**

1. **32-bit integers:** There are two dangers.
   - The product `middle * middle` can pass $2^{31} - 1$. Compare `middle <= x / middle`, or compute the product with 64 bits.
   - The start `high = x + 1` overflows for the largest input. Use `high = 46341`, which is above every possible root. A plain `(low + high) / 2` is then safe too, because the sum stays below $2^{17}$.

   I compiled this C++ version and ran it on every square in the range, on the number just below each square, and on $2^{31} - 1$:

   ```cpp
   int integerSquareRoot(int x) {
       // Every root is at most 46340, so low * low <= x < high * high holds here.
       int low = 0, high = 46341;
       while (high - low > 1) {
           int middle = low + (high - low) / 2;
           if (middle <= x / middle) low = middle;
           else high = middle;
       }
       return low;
   }
   ```

2. **Newton's method:** If a guess $r$ is above $\sqrt{x}$, then $x/r$ is below it, so their average is a better guess. Start at $r = x$ and repeat $r \leftarrow \lfloor (r + \lfloor x/r \rfloor)/2 \rfloor$ while $r^2 > x$. For $x = 8$ the guesses are 8, 4, 3, 2.
   - **It never goes too low:** Let $s$ be the answer. The average of $r$ and $x/r$ is at least $\sqrt{x}$, so after rounding down it is at least $s$.
   - **It always moves down:** If $r^2 > x$, then $\lfloor x/r \rfloor \le r - 1$, so the next guess is at most $r - 1$.
   - **It stops at the answer:** The guesses fall but never pass $s$. The loop ends when $r^2 \le x$, and together with $r \ge s$ this means $r = s$.
   - **Zero:** The loop in my code divides by the guess in its test, so $x = 0$ needs its own return.
3. **Step counts for $x = 2^{31} - 1$:** I counted 31 passes for the binary search and 19 for Newton's method. Far above the root, Newton only halves the guess, so it needs about $\frac{1}{2} \log_2 x$ steps to get close. Near the root, the number of correct digits about doubles in each step. A start at a power of two just above the root removes the slow part.
4. **A float root:** In the source range it was right in my run, which checked both sides of every square. For larger integers it fails. The first wrong result is at $x = (2^{26} + 1)^2 - 1 = 4503599761588224$, because the float root rounds up to $2^{26} + 1$. A safe version corrects the float guess with integer checks.
5. **A cube root:** Use the same search with the test $m^3 \le x$, written as `middle <= x // (middle * middle)`. In 32 bits, start with `high = 1291`, because $1290^3 = 2146689000$ fits below $2^{31}$ and $1291^3$ does not.

**Pitfalls:**

- Starting with `high = x` breaks the invariant for $x = 1$, because $1 \cdot 1$ is not above 1. The loop then returns 0.
- A search that sets `low = middle` while `low < high` can run forever when the gap is 1. The stop rule here is a gap of 1.
- Dividing by a middle of 0 crashes. It cannot happen here, but it can happen in versions that allow a smaller gap.
- Waiting for two equal Newton guesses can run forever. For $x = 3$ the unguarded update alternates between 1 and 2.
- Starting Newton below the answer makes the loop stop at once with a result that is too small. Start at $x$ or at another number that is at least the root.

**How to say it in the interview:**

1. "I need the largest integer whose square is at most x. Counting up works in $\sqrt{x}$ steps, and that is my baseline."
2. "The test is true and then false as the number grows, so I can binary search."
3. "My invariant is that low squared is at most x and high squared is above x. I stop when they are neighbors and return low."
4. "I compare the middle with x divided by the middle, so that nothing overflows in 32 bits."
5. "I will check 0, 1, 8 and the largest input. That last one should give 46,340."
6. "Newton's method is the alternative. It starts at x, averages the guess with x over the guess, and stops when the square is at most x. Zero needs a guard."
