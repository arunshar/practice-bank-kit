# m019 solution: Compute x to the power n

**Clarifying questions:**

- Can `n` be negative or zero? The source says it can be negative, and I return 1 when `n` is 0.
- What should `x = 0` with a negative `n` do? The source does not say, so I raise `ValueError`.
- Is `n` a 32-bit integer? This matters in C++ and Java, because `-n` overflows for the smallest value.
- What should happen when the result does not fit in a float? I return infinity or zero.

**Brute force:** Multiply `x` into a running product $|n|$ times, and invert for a negative `n`. This takes $O(|n|)$ time and $O(1)$ memory. For $|n| = 2^{31}$ it needs about two billion multiplications.

**Optimal approach:** I use binary exponentiation, which is also called fast power or repeated squaring.

1. If `n` is negative, replace `x` with $1/x$ and `n` with $-n$.
2. Start with `result = 1`.
3. While the exponent is positive, multiply `result` by the base if the exponent is odd. Then square the base and halve the exponent, rounding down.
4. Return `result`.

The key insight is that one squaring doubles the exponent. The base takes the values $x, x^2, x^4, x^8, \dots$, and the binary digits of $n$ say which of them to multiply together. For example, $13 = 8 + 4 + 1$, so $x^{13} = x^8 \cdot x^4 \cdot x$.

The loop is correct because $\text{result} \cdot \text{base}^{\text{exponent}}$ never changes in exact arithmetic. An even exponent $e$ uses $b^e = (b^2)^{e/2}$. An odd exponent uses $b^e = b \cdot (b^2)^{(e-1)/2}$. The exponent ends at 0, so `result` is then the answer.

**Why it is optimal:** Suppose the program treats `x` as a symbol and may only multiply values that it already has. It starts with $x^1$. One multiplication adds two exponents, so it can at most double the largest exponent. After $k$ multiplications the largest exponent is at most $2^k$, so reaching $x^n$ needs $k \ge \log_2 n$. The loop makes at most $2(\lfloor \log_2 n \rfloor + 1)$ multiplications, so it matches this bound up to a constant factor.

This argument covers only programs that multiply. A formula such as $e^{n \ln x}$ uses other operations. It needs separate care for a negative `x`, and an error in $\ln x$ is multiplied by $n$.

**Complexity:**

| Function | Time | Extra memory |
|---|---|---|
| `power` | $O(\log \lvert n\rvert)$ | $O(1)$ |
| `power_recursive` | $O(\log \lvert n\rvert)$ | $O(\log \lvert n\rvert)$ for the call stack |
| `power_mod` | $O(\log \lvert n\rvert + \log p)$ | $O(1)$ |

The table counts one arithmetic operation as one step. The $\log p$ term pays for the inverse, and it applies only when `n` is negative.

**Variants:**

- **Modular power:** Use the same loop and reduce modulo $p$ after every multiplication. This is valid because $(ab) \bmod p = ((a \bmod p)(b \bmod p)) \bmod p$. The numbers stay below $p^2$.
- **Modular power with a negative exponent:** Find the inverse of `x` with the extended Euclid method, and then raise it to $-n$. The inverse exists exactly when $\gcd(x, p) = 1$. If $xy = 1 + kp$, then any common divisor of $x$ and $p$ divides 1. In the other direction, extended Euclid finds $y$ and $k$ whenever the gcd is 1.

**Follow-ups:**

1. **Iterative and recursive versions:** The recursive version computes `half = f(x, n // 2)` once, squares it, and multiplies by `x` when `n` is odd. Its depth is $\lfloor \log_2 n \rfloor + 2$ calls for a positive exponent, counting the call for 0. That is at most 33 calls for a 32-bit exponent. The two versions multiply in a different order, so their last digits can differ. For example, $1.9^6$ gives two neighboring results. I prefer the loop in production because it needs no call stack. The recursive form is easier to derive on a whiteboard.
2. **The smallest 32-bit integer:** The 32-bit range is $-2^{31}$ to $2^{31} - 1$, so $+2^{31}$ does not fit. In C++, `-n` on that value is undefined behavior. In Java it stays negative, so a loop with `while (n > 0)` never runs and returns 1. The fix is to widen first and negate second. Python integers have no fixed size, so the Python code needs no special case.

   ```cpp
   double power(double x, int n) {
       long long exponent = n;  // Widen first, because -n can overflow an int.
       if (exponent < 0) {
           x = 1.0 / x;
           exponent = -exponent;
       }
       double result = 1.0;
       while (exponent > 0) {
           if (exponent & 1) result *= x;
           x *= x;
           exponent >>= 1;
       }
       return result;
   }
   ```

   I compiled this function with `c++ -std=c++17 -Wall -Wextra` and checked it on the smallest exponent. It returns infinity for `x = 0.0` with a negative `n`, because C++ on common hardware follows the IEEE 754 rule for division by zero.
3. **Modular version:** Use `power_mod`. In C++, the product of two residues needs 64 bits when $p$ is below $2^{31}$, and it needs 128 bits when $p$ is close to $2^{63}$.
4. **Accuracy:** Each multiplication adds a relative rounding error of at most about $2^{-53}$, and each squaring doubles the error that is already there. The total is about $|n| \cdot 2^{-53}$ for a positive `n`. For a negative `n`, the rounding of $1/x$ is also raised to the power, so the bound is about twice as large. With $|n| = 2^{31}$ this is about $5 \cdot 10^{-7}$. If that is too much, I would use higher precision or the standard library function.
5. **Fewest multiplications:** The method does not give the fewest for every `n`. For $x^{15}$, the plain binary method needs 6 multiplications even without wasted steps. The chain $x^2, x^3, x^6, x^{12}, x^{15}$ needs only 5. Finding the shortest chain is a search problem of its own, and it rarely pays off for a single call.
6. **Other uses:** The loop needs only an associative multiplication and an identity element. It therefore works for square matrices, which gives the $n$-th Fibonacci number in $O(\log n)$ matrix products. It also works for composing a permutation with itself and for counting walks of length $n$ in a graph.

**Pitfalls:**

- Negating the smallest 32-bit integer before widening it is the bug that the source calls common.
- Calling the recursive function twice for the two halves brings the cost back to $O(n)$.
- Computing $x^{|n|}$ first and inverting last can lose a valid answer. For $2^{-1074}$, the positive power overflows to infinity, and the inverse is then 0. Inverting the base first gives the correct smallest positive float.
- Python's `//` and `>>` round toward negative infinity. A loop that halves a negative `n` with them reaches -1 and stays there.
- In `power_mod`, starting with `result = 1` is wrong for `p = 1` and `n = 0`, where the answer is 0.
- Taking the remainder only at the end makes the integers huge, and in C++ it overflows.
- In C++ and Java, `%` can return a negative number for a negative `x`, so add `p` to a negative remainder before you start.

**How to say it in the interview:**

1. "I will confirm three cases first: negative `n`, zero with a negative `n`, and the smallest 32-bit `n`."
2. "The direct method multiplies $|n|$ times, which is too slow for two billion."
3. "Squaring doubles the exponent, so I can build the answer from $x, x^2, x^4$ and so on, using the binary digits of `n`."
4. "For a negative exponent I invert the base and negate `n`, after I widen it to 64 bits."
5. "I will trace $3^5$. The result becomes 3, the base goes to 9 and then 81, and the final result is 243."
6. "This takes $O(\log |n|)$ time and constant memory. I can also write the recursive form, or the modular form with a remainder after each product."
