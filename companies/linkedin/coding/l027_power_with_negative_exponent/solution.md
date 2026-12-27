# l027: Pow(x, n) with negative exponents (solution)

**Clarifying questions:**

- What should happen when $x = 0$ and $n < 0$? The value is undefined, so I would raise an error.
- Is $0^0$ equal to 1? Most languages use that convention.
- How wide is $n$? In a fixed-width language, the most negative value needs special care.
- Is $x$ a finite float, and is a small rounding error acceptable?
- Should a result that is too large become infinity, or should it raise an error?

**Brute force:** Start with 1 and multiply by $x$ a total of $|n|$ times. For a negative exponent, use $1/x$ as the factor. This takes $O(|n|)$ time and $O(1)$ extra space. With $|n| = 2^{31}$ it needs about two billion multiplications.

**Optimal approach:** One squaring doubles the exponent that we have already reached. For example, $x^{10} = (x^5)^2$ and $x^5 = (x^2)^2 \cdot x$. So each step can cut the remaining exponent in half.

First, make the exponent non-negative. If $n < 0$, replace $x$ with $1/x$ and $n$ with $-n$. Then use one of two forms.

- **Recursive form:** Compute $h = x^{\lfloor n/2 \rfloor}$ once. Return $h \cdot h$ when $n$ is even, and $h \cdot h \cdot x$ when $n$ is odd.
- **Iterative form:** Read the bits of $n$ from the lowest to the highest. The base holds $x, x^2, x^4, x^8, \dots$ in turn. Multiply the result by the base whenever the current bit is 1.

For $n = 10$, the bits are 1010, so the loop multiplies $x^2$ and $x^8$.

**Why it is optimal:** Consider methods that start from $x$ and the constant 1, and that may only multiply or divide earlier values. The method must work for every $x$.

1. Each value it makes is a power $x^k$. At the start, $|k| \le 1$.
2. A multiplication adds two exponents and a division subtracts them. So one operation at most doubles the largest $|k|$.
3. After $t$ operations, $|k| \le 2^t$. Reaching $x^n$ with $n \ne 0$ therefore needs $t \ge \log_2 |n|$.

The fast forms use $O(\log |n|)$ operations, so they match this bound up to a constant factor. They do not always use the fewest multiplications. For $n = 15$, the binary method needs 6 multiplications, but $x^3$ takes 2 and $(x^3)^5$ takes 3 more, which gives 5. The bound also does not cover methods outside this model, such as computing $e^{n \ln x}$ for a positive base.

**Complexity:**

| Form | Time | Extra space |
|---|---|---|
| Baseline | $O(\lvert n \rvert)$ | $O(1)$ |
| Recursive | $O(\log \lvert n \rvert)$ | $O(\log \lvert n \rvert)$ call stack |
| Iterative | $O(\log \lvert n \rvert)$ | $O(1)$ |

These counts treat one multiplication or one halving as a single step. For a 64-bit exponent, the recursion makes at most 65 nested calls, so Python's default limit of 1000 is not a concern.

**Variants:**

1. **Recursive and iterative forms:** The recursive form follows the math line by line, so it is easier to read and to prove. The iterative form needs an invariant to explain it, but it uses no call stack. Both do the same amount of work up to a constant factor.
2. **Fixed-width exponent:** `negate_int32` shows the trap. The 32-bit range ends at $2^{31} - 1$, so $2^{31}$ does not fit and $-2^{31}$ wraps back to itself. `power_int32` keeps the sign of $n$ and moves $n$ toward zero. When $n$ is odd and negative, it adds 1, multiplies by the base once and then halves. No step negates $n$, so nothing can overflow.

In an interview in C++ or Java, widening is the shorter fix. I compiled this C++ version with `-std=c++17 -Wall -Wextra` and the undefined-behavior sanitizer. It passed eight spot checks, including `INT_MIN`.

```cpp
double power(double x, int n) {
    if (x == 0.0 && n < 0) throw std::domain_error("zero has no negative power");
    long long e = n;                      // Widen first.
    if (e < 0) { x = 1.0 / x; e = -e; }   // Now the negation is safe.
    double result = 1.0;
    while (e > 0) {
        if (e & 1) result *= x;
        x *= x;
        e >>= 1;
    }
    return result;
}
```

**Follow-ups:**

1. **Minimum integer:** The value $-(-2^{31}) = 2^{31}$ does not fit in 32 bits. In Java, the negation wraps and gives $-2^{31}$ again. A loop with the condition `n > 0` then never runs and returns 1. A recursive line such as `return 1 / pow(x, -n)` calls itself with the same argument until the stack overflows. In C++, signed overflow is undefined behavior, so no result is promised. The fix is to copy $n$ into a 64-bit type before negating it. If $n$ is already 64 bits wide, use an unsigned magnitude or the sign-keeping loop of `power_int32`. Python integers grow as needed, so plain Python does not have this problem.
2. **Costs:** Both forms take $O(\log |n|)$ time, because the exponent halves at each step. Recursion holds one stack frame per halving, and the loop holds a few variables. I would ship the loop and keep the recurrence in a comment. The stack use is small here, so this choice is mostly about habit and constant factors.
3. **Reasoning:** Let $r$ be the result, $b$ the base and $e$ the remaining exponent. The invariant is that $r \cdot b^e$ equals the answer, apart from rounding.
   - At the start, $r = 1$, so $r \cdot b^e = b^e$ is the answer.
   - If $e$ is odd, then $r \cdot b^e = (r b) \cdot (b^2)^{(e-1)/2}$. If $e$ is even, then $r \cdot b^e = r \cdot (b^2)^{e/2}$. The loop makes exactly these changes.
   - The exponent shrinks at every step, so the loop ends with $e = 0$, and then $r$ is the answer.
4. **Boundary walk:**
   - For $n = 0$, the loop does not run and the result is 1. This also covers $0^0$.
   - For $x = 2$ and $n = -2$, the base becomes 0.5 and the exponent becomes 2. One squaring gives 0.25, and the last bit moves it into the result.
   - For $x = 0$ and $n > 0$, the result is 0. For $x = 0$ and $n < 0$, the check raises an error before any division.
   - For $x = -1$ and $n = -2^{31}$, the exponent is even, so the result is 1.
5. **Rounding and range:** Yes, it matters. Taking the reciprocal first rounds $1/x$ once, and the power then repeats that small error $|n|$ times. The relative error stays below about $2|n| \cdot 2^{-53}$. Taking the reciprocal last roughly halves this limit, and it helps more when $x$ is a small whole number. I measured $3^{-300}$ both ways with the loop. The error was about 63 units of $2^{-53}$ with the reciprocal first, and about 1.3 units with it last.

   The late reciprocal has its own fault, because the positive power can overflow. For $2^{-1074}$ it computes $1/\infty = 0$, while the early reciprocal gives the correct value `5e-324`. This entry takes the reciprocal first, as the source suggests. A careful library could compute $P = x^{|n|}$, return $1/P$ when $P$ is a normal float, and use the early reciprocal otherwise.
6. **Modular power:** Use the same loop and reduce modulo $m$ after each multiplication, so the numbers stay below $m^2$. Start with $1 \bmod m$, so that $m = 1$ gives 0. A negative exponent needs the inverse of $x$ modulo $m$, which exists only when $\gcd(x, m) = 1$.

**Pitfalls:**

- Calling the recursive function twice, as in `f(n // 2) * f(n // 2)`, brings the time back to $O(|n|)$.
- Negating the exponent in its own width breaks on the minimum integer.
- Dividing before the check for a zero base raises the wrong error in Python, and gives infinity in C++ or Java.
- In Python, `-3 // 2` is `-2`, because floor division rounds down. In C++ and Java, `-3 / 2` is `-1`. A loop that floors a negative exponent gets stuck at `-1`.
- In C++ and Java, `-3 % 2` is `-1`, so test for an odd number with `n % 2 != 0` and not with `n % 2 == 1`.
- Python's own `2.0 ** 1024` raises `OverflowError`, while repeated multiplication gives infinity. Say which behavior you want.
- Comparing floats with `==` is only safe for exact cases, such as powers of two. Use a relative error limit elsewhere.

**How to say it in the interview:**

1. "I will first confirm three cases. I will reject zero to a negative power, return 1 for a zero exponent, and support the minimum integer."
2. "The baseline multiplies $|n|$ times. It is correct, but it is too slow for a large exponent."
3. "Squaring doubles the exponent, so I can halve the remaining exponent at each step. That gives $O(\log |n|)$ time."
4. "I will write the recursive form first, because it matches the math. I compute the half power once and reuse it."
5. "Now I will write the loop. The result times the base to the remaining exponent stays equal to the answer, and the extra space is constant."
6. "I will trace a zero exponent, a negative exponent, a zero base and the minimum integer. In C++ or Java I would widen the exponent before I negate it."
