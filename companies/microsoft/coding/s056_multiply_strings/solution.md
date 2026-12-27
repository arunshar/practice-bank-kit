# s056: Multiply two large integers given as strings (solution)

**Clarifying questions:**

1. Can the numbers be negative, or start with `+`? Here the base function takes digits only, and a variant handles `-`.
2. Can the inputs have leading zeros? Here they can, and the result never has them.
3. Can an input be empty or hold other characters? Here that raises `ValueError`.
4. How long can the inputs be? Hundreds of digits suit the simple method. Tens of thousands call for a better one.
5. May I convert one digit, or a small group of digits, to a number? I assume yes, because only big integers are banned.

**Brute force:** Add `a` to a running total `b` times, using column addition on strings. The value of `b` can be close to $10^n$, so this takes $O(10^n (m + n))$ time, where $m$ and $n$ are the two lengths. A better simple version multiplies the total by ten for each digit of `b` and then adds `a` up to nine times. It takes $O(n(m + n))$ time, but it builds many temporary strings. The tests use that version as the reference.

**Optimal approach:** Use the method taught in school, but add each small product straight into one shared array. No partial rows are stored.

The key insight has two parts:

- An $m$-digit number times an $n$-digit number has at most $m + n$ digits, because $10^m \cdot 10^n = 10^{m+n}$ is larger than the product. The array size is therefore known at the start.
- Digit `a[i]` has place value $10^{m-1-i}$, and `b[j]` has place value $10^{n-1-j}$. Their product has place value $10^{(m+n-1)-(i+j+1)}$, so it belongs in cell `i + j + 1` of an array whose cell 0 is the highest place.

The steps are:

1. Check both inputs, and make an array of $m + n$ zeros.
2. Go through `a` from right to left. For each digit, go through `b` from right to left.
3. Compute digit times digit, plus the cell, plus the carry. Keep the last digit in the cell, and carry the rest.
4. After each row, write the last carry into cell `i`. Earlier rows only wrote to cells `i + 1` and higher, so that cell is still zero.
5. Join the cells, remove the zeros at the front, and return `"0"` when nothing is left.

A short trace of `"12" * "34"`:

| Step | Cells after the step |
|---|---|
| start | `0 0 0 0` |
| row for digit 2 ($2 \cdot 34 = 68$) | `0 0 6 8` |
| row for digit 1 ($1 \cdot 34 = 34$, one place left) | `0 4 0 8` |

The result is `"408"`.

**Why it is optimal:** The simple method is the expected answer for a 45-minute round, but it is not the fastest known method.

- Every correct method needs $\Omega(m + n)$ time. If both numbers are nonzero, then changing any digit of one number changes the product, so the method must read every digit.
- The simple method does $mn$ digit products. Karatsuba's method does fewer, and it is shown under Variants.
- The best known bound for two $n$-digit numbers is $O(n \log n)$, by Harvey and van der Hoeven. Nobody has proved a matching lower bound for general algorithms. That method is of theoretical interest only, because its gains need enormous inputs.
- The $O(m + n)$ working space matches the size of the output.

**Complexity:** The time is $O(mn)$, and the space is $O(m + n)$. A row whose digit is zero is skipped, but the worst case stays the same.

**Variants:**

1. **Signed inputs (`multiply_signed`):** Remove one optional `-` from each number, multiply the rest, and add `-` when exactly one input had it. A product of zero never gets a sign, so `"-0"` times `"5"` is `"0"`. The cost does not change.
2. **Very long inputs (`multiply_large`):** This version uses two ideas.
   - It stores six decimal digits per array entry, so there are about 36 times fewer products.
   - It uses Karatsuba's method. Let $B$ be the base, which is $10^6$ here. Split each number at the same place $B^h$, so $x = x_1 B^h + x_0$ and $y = y_1 B^h + y_0$. The direct way needs four half-size products. Karatsuba needs three, because $x_1 y_0 + x_0 y_1 = (x_0 + x_1)(y_0 + y_1) - x_0 y_0 - x_1 y_1$.
   - The recurrence $T(n) = 3T(n/2) + O(n)$ gives $O(n^{\log_2 3})$, which is about $O(n^{1.585})$. The space is $O(n)$, and the recursion depth is $O(\log n)$, so the recursion limit is not a concern.
   - At 32 groups or fewer, the code uses the direct method, because the extra additions cost more than they save on short numbers.
   - When one number is at least twice as long as the other, the code cuts the long one into pieces as long as the short one. The time is then $O(m \cdot n^{0.585})$ for $m \ge n$.

**Follow-ups:**

1. **What are the time and space costs?** The time is $O(mn)$, because each digit of one number meets each digit of the other once. The space is $O(m + n)$ for the cells and the output. If both lengths are $n$, the time is $O(n^2)$.
2. **Can you do better for very long numbers?** Yes. Karatsuba's method takes about $O(n^{1.585})$ time. Toom-Cook methods split into more parts and lower the exponent further. For very long inputs, the digits can be treated as polynomial coefficients and multiplied with a fast Fourier transform or a number-theoretic transform. Real libraries switch between these methods by input length.
3. **How do I speed up the simple method without changing its growth rate?** Store several digits per array entry. Nine digits per entry cut the number of products by about 81 and still fit in 64 bits. The output step must then pad every group except the highest one with zeros.
4. **Can an intermediate value overflow?** Not in this version. With immediate carrying, the largest total for one digit is $9 \cdot 9 + 9 + 9 = 99$, so the carry is at most 9. For base $10^9$ the largest total is $(10^9 - 1)^2 + 2(10^9 - 1) = 10^{18} - 1$, which is below $2^{63}$. If carrying were delayed until the end, a cell could reach $81 \cdot \min(m, n)$, and a 32-bit integer would overflow only past about 26 million digits.
5. **How do I test it without big integers?** I compare it with the slow string-addition version on short random inputs. I also use products with a known pattern, such as $(10^n - 1)^2$, which is $n - 1$ nines, an 8, $n - 1$ zeros and a 1. Swapping the inputs must give the same answer. A check modulo 9 is cheap too, but it misses errors such as swapped digits.

**Pitfalls:**

- Forgetting to write the last carry of a row loses the top digit, as in `"9" * "9"`.
- Removing all leading zeros turns a zero product into an empty string. The code returns `"0"` in that case.
- Calling `int(a)` on the whole input breaks the rule. In recent Python versions it also raises `ValueError` past 4,300 digits by default.
- Mixing up cell `i + j` and cell `i + j + 1` shifts the answer by one place.
- `str.isdigit` accepts characters such as `"²"` and Arabic digits, so the check compares against the ten ASCII digits.
- Building each partial row as a string costs extra memory and makes the code longer.
- In C++ or Java, the signed division in a Karatsuba carry pass rounds toward zero, while Python rounds down. A port has to borrow by hand for negative cells.

**How to say it in the interview:**

1. "I will confirm the input first. I assume digits only, no signs, and possibly leading zeros. Zero should come back as a single `0`."
2. "Repeated addition is far too slow, because the value of `b` grows exponentially with its length."
3. "I will do school multiplication into one array of $m + n$ cells. Digit `i` times digit `j` goes to cell `i + j + 1`."
4. "I carry as I go. The largest total is 99, so nothing can overflow." Then write the two loops and trace `12 * 34`.
5. "The time is $O(mn)$ and the space is $O(m + n)$. I would test a zero input, all nines, and very different lengths."
6. "For very long numbers I would first pack nine digits per entry. After that I would use Karatsuba's method, which needs three half-size products instead of four."
