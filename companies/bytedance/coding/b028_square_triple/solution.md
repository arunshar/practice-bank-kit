# b028 solution: Does an array contain a Pythagorean triple

**Clarifying questions:**

1. Must the three elements come from different positions? I assume yes, so one zero cannot be used three times.
2. Are zero and negative values allowed? I assume yes. Squaring removes the sign, but zero needs care.
3. Do you want a yes or no, or the positions as well? I assume a yes or no first.
4. May I reorder the input? I assume no, so I sort a copy.
5. Is there a limit on the values? This matters, because a small limit allows a faster method.

**Brute force:** Try every set of three positions, and try each member as $c$. This takes $O(n^3)$ time and $O(1)$ extra space. It is easy to trust, so the tests use it as the oracle.

**Optimal approach:** Square every value and sort the squares. Fix each position in turn as $c$, and look for two earlier positions whose squares add up to the square at $c$. Two pointers find such a pair in linear time.

The first insight is that $c$ can be the last of the three positions in sorted order. Squares are never negative, so $a^2 + b^2 = c^2$ gives $c^2 \ge a^2$ and $c^2 \ge b^2$. If the last position ties with $c$, both hold the same square, so we can swap their roles and the equation still holds.

The second insight is that each pointer move removes only useless elements. Start `lo` at the first position and `hi` just before $c$.

- If the sum is too small, `squares[lo]` fails even with the largest partner left. Move `lo` right.
- If the sum is too large, `squares[hi]` fails even with the smallest partner left. Move `hi` left.
- If the sum matches, return `True`.

For `[0, 1, -2, 3, 4, 5]` the sorted squares are `[0, 1, 4, 9, 16, 25]`. The targets 4, 9 and 16 have no pair. The last target works like this:

| target | lo value | hi value | sum | decision |
|---|---|---|---|---|
| 25 | 0 | 16 | 16 | too small, move `lo` |
| 25 | 1 | 16 | 17 | too small, move `lo` |
| 25 | 4 | 16 | 20 | too small, move `lo` |
| 25 | 9 | 16 | 25 | match, return `True` |

All four source examples agree with the code.

**Why it is optimal:** I can prove only a linear lower bound for integers. Take an array of $n \ge 3$ elements that are all 7. It has no triple, because $49 + 49 \ne 49$. If an algorithm skips one element, that element could be a 0, and then $0^2 + 7^2 = 7^2$ makes the answer `True`. So every correct algorithm must read all $n$ elements of this array.

Quadratic time is the standard target, and there is good evidence for it when the inputs are real numbers. The 3SUM problem asks whether $x + y = z$ for some $x \in X$, $y \in Y$ and $z \in Z$. Pick a positive $K$ that is more than ten times the largest absolute value. Build one array with the square roots of $x + K$, $y + 3K$ and $z + 4K$. The three groups of squares lie near $K$, $3K$ and $4K$, so a match must use one element from each group. That match means exactly $x + y = z$. A method for real inputs that runs in $O(n^{2 - \varepsilon})$ time for some $\varepsilon > 0$ would therefore solve real 3SUM that fast, and 3SUM is widely conjectured not to allow it.

This argument does not carry over to integers, because those square roots are usually not integers. For integers I would say that quadratic is the best simple bound I know, and that I have no proof that it is necessary.

**Complexity:** Here $n$ is the length, $d$ is the number of distinct absolute values, and $M$ is the largest absolute value.

| Function | Time | Extra space |
|---|---|---|
| `has_square_triple` | $O(n^2)$, and the $O(n \log n)$ sort is smaller | $O(n)$ for the sorted copy |
| `find_square_triple` | $O(n^2)$ | $O(n)$ |
| `has_square_triple_by_value` | $O(n + d \log d + d^2)$ expected | $O(d)$ |
| `has_square_triple_bounded` | $O(n + M \log M)$ expected | $O(d + M)$ |

All the functions are loops, so Python's recursion limit does not matter.

**Variants:**

1. **Return the positions:** Sort the positions by absolute value and run the same search. Translate the three sorted positions back through that list at the end.

2. **Many repeated values:** Count each absolute value, and split the problem by whether the triple has a zero.

   - If a leg is zero, the other leg and $c$ have the same absolute value. The array needs one zero and two copies of a nonzero absolute value.
   - If $c$ is zero, both legs are zero, so the array needs three zeros.
   - If there is no zero, the three absolute values are all different. Each leg is smaller than $c$. Equal legs would need $c^2 = 2a^2$, which has no positive integer solution because $\sqrt{2}$ is irrational. One copy of each value is enough, so a set lookup over pairs of distinct values is safe here.

3. **Bounded values:** Handle zeros in the same way. Then list all positive triples with $c \le M$ and look up each one. Euclid's formula gives each primitive triple once as $(m^2 - n^2,\ 2mn,\ m^2 + n^2)$, where $m > n \ge 1$, $\gcd(m, n) = 1$, and one of $m$ and $n$ is even. Every other positive triple is a multiple of a primitive one.

   Both $m$ and $n$ are at most $\sqrt{M}$, so there are at most $M$ pairs, and each `gcd` takes $O(\log M)$ steps. A pair with hypotenuse $c$ has $\lfloor M / c \rfloor$ multiples. The total number of multiples is at most $\sum_m \sum_{n < m} M / m^2 \le \sum_m M / m = O(M \log M)$.

**Follow-ups:**

1. **Can the unbounded case be faster than $O(n^2)$?** I know of no simple method that is. After squaring, the task has the shape of 3SUM, and the usual 3SUM method is also quadratic. Published 3SUM algorithms save logarithmic factors, but they are too complex for an interview. A limit on the values changes the answer. With $|v| \le M$, the bounded variant runs in $O(n + M \log M)$, which wins when $M \log M$ is much smaller than $n^2$.

2. **Why can $c^2$ be the largest square?** It is the sum of two numbers that are not negative, so it is at least as large as each of them. A tie means that the other leg is zero. The tied elements have equal squares, so either one can play $c$, and we choose the later position.

3. **Why does a plain set fail?** A set forgets how many copies exist. With `[0]`, a set lookup finds $0 + 0 = 0$ and wrongly returns `True`. With `[0, 1]`, it finds $0 + 1 = 1$ and uses the 1 twice. Distinct positions or explicit counts fix both cases.

4. **What is the space cost?** Sorting a copy uses $O(n)$ extra space and protects the caller's data. In C++, heapsort can sort the input in place with $O(1)$ extra space, but the original order is lost. Python's built-in sort may use $O(n)$ temporary space even when it sorts in place.

5. **Which tests would you write?** I would test three zeros, two zeros, one zero, and opposite numbers with and without a zero. I would add duplicates, all-negative values, arrays with fewer than three elements, and a near miss such as `[20, 21, 28]`. Then I would compare random small arrays with the cubic brute force.

6. **What can overflow?** The square of a 32-bit value needs a 64-bit type. The sum of two squares can reach $2^{63}$ when both values are $-2^{31}$, and that is one more than a signed 64-bit integer can hold. Comparing `c2 - a2` with `b2` avoids the sum, because $c^2 \ge a^2$ keeps the difference in range.

**Pitfalls:**

- Sorting the raw values and then searching is wrong, because the order of negative values does not match the order of their squares.
- A set lookup without counts breaks on `[0]` and `[0, 1]`.
- The search for $a$ and $b$ must stop before position $c$. Including $c$ makes `[0, 0, 5]` return `True`, because $0 + 25 = 25$ uses the 5 twice.
- Keep `lo < hi` strict, because the rule asks for two positions. In this code `lo <= hi` happens to give the same answers. It would add only $2a^2 = c^2$, which holds only for zeros, and $c$ starts at the third position. Do not rely on that accident.
- A floating-point `sqrt` test can be wrong for large values. Compare exact integer squares.

**How to say it in the interview:**

1. "I need three different positions, and zeros and negative numbers are allowed. I will confirm that one zero alone gives false."
2. "The brute force tries all triples in cubic time. Squaring first removes the signs and turns this into a search for two numbers with a given sum."
3. "I sort the squares. The square of c is the largest one, so I fix c from the sorted list and search only the positions before it."
4. "Two pointers find the pair in linear time for each c, so the total is quadratic time with a linear-size copy."
5. "I will trace `[0, 1, -1]` and `[0]`, because they check ties and multiplicity."
6. "I do not expect a simple faster method without a limit on the values. With a limit M, I can list all triples up to M with Euclid's formula in about M log M time."
