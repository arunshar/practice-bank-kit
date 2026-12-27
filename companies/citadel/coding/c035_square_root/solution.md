# Solution for c035: Square root without a library call, then an integer version

**Clarifying questions:**

1. Is the input a real number or an integer, and how large or small can it be?
2. How close must the answer be, and is the error absolute or relative?
3. What should negative numbers, NaN and infinity do?
4. Does the integer version round down, and must it be exact?
5. Which operations are allowed? Here arithmetic and splitting a float are allowed, and ready-made roots are not.

The second question matters most. The source tags this screen as having an unclear specification, so the interviewer may be waiting for it.

**Brute force:** For the integer version, count up while the next square is at most $n$. This takes $O(\sqrt{n})$ steps, which is about $2^{b/2}$ for a number with $b$ bits. For the real version, stepping up from 0 by the tolerance $t$ takes about $\sqrt{x}/t$ steps.

**Optimal approach:** Both versions use Newton's method. If a guess $g$ is above $\sqrt{x}$, then $x/g$ is below it. The root lies between the two, so their average is a better guess:

$$g' = \frac{1}{2}\left(g + \frac{x}{g}\right)$$

The key insight is that the relative error is roughly squared at each step, so the number of correct digits about doubles. A good first guess then leaves very little work.

1. **Real version:** A float is already stored as a fraction times a power of two. Write $x = m \cdot 2^{e}$ with $e$ even and $m$ in $[0.5, 2)$. Then $\sqrt{x} = \sqrt{m} \cdot 2^{e/2}$. Now only the small range of $m$ matters, and $(1 + m)/2$ is at most 6.1% too high there. In exact arithmetic, the error falls from 0.061 to 0.0017, $1.5 \cdot 10^{-6}$, $1.1 \cdot 10^{-12}$ and $6.4 \cdot 10^{-25}$. Four steps are therefore enough, and only rounding error remains.
2. **Integer version:** Start at the power of two $2^{\lceil b/2 \rceil}$, which is above the root and at most twice as large. Use floor division in the same update, and stop when the next guess is no longer smaller.

**Why the integer version is exact:** Let $s = \lfloor \sqrt{n} \rfloor$. The average of $g$ and $n/g$ is at least $\sqrt{n}$, so its floor is at least $s$, and no guess falls below $s$. If $g > s$, then $g^2 > n$, so $n/g < g$ and the next guess is at most $g - 1$. The guesses fall until they reach $s$. From $s$ the next guess is at least $s$, so the loop stops there.

**Why it is optimal:** The real version uses a fixed number of arithmetic operations, so only the constant can improve. For the integer version, the answer has about $b/2$ bits, and writing them down takes $\Omega(b)$ time. The simple loop here does not reach that bound, because it makes $O(\log b)$ full-size divisions. For very long numbers, a version that starts with few digits and doubles the working precision has a total cost within a constant factor of one full-size division. For a 64-bit integer, the simple loop needs only a handful of steps.

**Complexity:** $b$ is the bit length of the integer, $p$ is the number of decimal places, and $W$ is the width of the first interval.

| Function | Time | Space |
|---|---|---|
| `square_root` | $O(1)$, with four Newton steps | $O(1)$ |
| `square_root_within` | $O(\log(W / \text{tolerance}))$ steps, or fewer if the floats run out | $O(1)$ |
| `integer_square_root` | $O(\log b)$ divisions of $b$-bit numbers | $O(b)$ bits |
| `is_perfect_square` | the integer root plus one multiplication | $O(b)$ bits |
| `square_root_digits` | the integer root of a number with about $b + 6.6p$ bits, plus printing it | $O(b + p)$ |

**Measured on this code:** On 200,000 random floats of all sizes, `square_root` differed from `math.sqrt` by at most one unit in the last place, and it matched exactly on about 75% of them. The integer loop took at most 6 divisions on random 64-bit numbers, counting the last one that only confirms the answer, and at most 12 on random 10,000-bit numbers. These are sample results and not proven limits.

**Variants:**

- **The caller picks the tolerance:** `square_root_within` uses bisection. It keeps an interval that holds the root and tests the middle. The upper end is $x$ when $x > 1$ and 2 otherwise, because the root of a number below 1 is larger than the number. The comparison $m \le x/m$ uses a rounded quotient. It can put the lower end just above the root, but only when the root lies between two neighboring floats, and either of them is accepted. The loop stops when the interval is no wider than the tolerance. It also stops when no float lies strictly between the two ends. Without that second rule, a tolerance finer than the float spacing makes the loop run forever.
- **Cost of bisection:** Each step halves the interval, so it gains one bit. The root of 2 to within $10^{-12}$ took 42 passes. The worst inputs tried, near the ends of the float range with the finest tolerance, took fewer than 600.
- **When bisection wins:** It needs only comparisons, its error bound is the interval itself, and it works for any increasing function. It is a good first answer if you blank on Newton's method.

**Follow-ups:**

1. **Perfect square:** Compute $s = \lfloor \sqrt{n} \rfloor$ and check $s \cdot s = n$. A test with a float root can give a wrong answer for large numbers.
2. **Decimal digits:** Use $\lfloor \sqrt{n} \cdot 10^{p} \rfloor = \lfloor \sqrt{n \cdot 10^{2p}} \rfloor$. Scale the integer, take the exact integer root, and put the point in the string. Pad with zeros on the left first, so that a small root still has one digit before the point. No float is involved, so every digit is correct.
3. **Convergence:** Let $g = \sqrt{x}(1 + \varepsilon)$. Substituting gives $\varepsilon' = \varepsilon^2 / (2(1 + \varepsilon))$. This is never negative for a positive guess, so every guess after the first is at least the root. For $\varepsilon > 0$ it is below $\varepsilon / 2$, so the guesses converge. Once $\varepsilon$ is small, it is about $\varepsilon^2 / 2$, which is quadratic convergence. A poor first guess is slow at the start, because a guess far too high is only halved each time. That is the reason for scaling first.
4. **Float root of a large integer:** A double has 53 bits of precision. With the correctly rounded `math.sqrt`, the first wrong floor is at $n = 4503599761588224 = (2^{26} + 1)^2 - 1$. The float root rounds up to $2^{26} + 1$, which is one too large. The library also fails for integers above the float range. A float guess is fine if integer checks correct it by one afterward.
5. **C++ with 64 bits:** The product `mid * mid` can overflow and wrap around, so compare `mid <= n / mid` with `mid > 0`. The sum `g + n / g` is safe with the first guess used here, because $g$ is at most $2^{32}$. Starting from `g = n` is also safe except at the maximum value, where the sum wraps to 0. Unsigned types hide negative inputs, so check the sign before converting.
6. **A $k$-th root:** Newton's update becomes $g' = \lfloor ((k-1)g + \lfloor n / g^{k-1} \rfloor) / k \rfloor$, again from a start above the root. The same stopping rule works. Bisection on $g^k \le n$ is a simple alternative with $O(b/k)$ steps.
7. **Slightly negative variance:** The root function should still raise an error, because it cannot tell noise from a bug. The caller knows the scale of the data. It can set tiny negative values to 0 within a documented tolerance and raise an error for anything larger. It is also worth fixing the source, for example by using Welford's method for the variance.

**Pitfalls:**

- An absolute stop rule such as $|g^2 - x| < 10^{-9}$ fails at both ends. For $x = 10^{-20}$ it accepts $g = 10^{-5}$, although the root is $10^{-10}$. For very large $x$, no float may satisfy it, so the loop may never end.
- Bisection with the upper end set to $x$ fails for $x < 1$. For example, the root of 0.25 is 0.5.
- An odd exponent must be made even before it is halved. Otherwise the answer is wrong by a factor of $\sqrt{2}$.
- Squaring the middle can overflow or underflow for extreme floats. Comparing with a division avoids this.
- The integer loop must stop on "not smaller". A rule that waits for two equal guesses can run forever. For $n = 3$ the guesses alternate between 1 and 2.
- Zero needs its own case, because the Newton update divides by the guess.
- Python 3.11 and later refuse to turn an integer with more than 4,300 digits into a string by default. `square_root_digits` prints in pieces of 600 digits, so it also works for huge inputs.
- NaN fails every comparison, so a check such as `value < 0` lets it through.

**How to say it in the interview:**

1. "First I want to fix the contract. I will accept finite non-negative floats, aim for a relative error of $10^{-12}$, and raise an error for the rest."
2. "Bisection is the simple baseline. It gains one bit per step. Newton's method about doubles the correct digits per step, so I will use that."
3. "Newton needs a good start. I split the float into a fraction and an even power of two, so the first guess is within about 6% and four steps are enough."
4. "For the integer version I use the same update with floor division, starting above the root. The guesses fall until they reach the floor of the root, and I stop when the next one is not smaller."
5. "I will test zero, one, values below one, the smallest and largest floats, and each perfect square with its two neighbors."
6. "The integer version is exact for any size. With it I can also print as many correct decimal digits as you want by scaling the input by a power of 100."
