# b043 solution: signed addition on character arrays

**Clarifying questions:**

- Is the input a string or an array of characters, and which one should I return?
- Can the inputs have leading zeros, a plus sign or the text `-0`?
- Can I assume valid input, or should bad text raise an error?
- How long can the numbers get, and may I convert small blocks of digits to integers?

**Brute force:** Start from `a` and step up or down by one, `|b|` times, on the digit array. The number of steps grows as $10^m$ when `b` has $m$ digits, so this works only for tiny numbers. The shortcut `str(int(a) + int(b))` breaks the rule against converting a whole input. The tests use that shortcut only to check answers on short inputs.

**Optimal approach:** Split each input into a sign and a magnitude, which is the number without its sign. The key insight is that the sign decides which school method to run, and each method then works on two non-negative numbers.

- **Equal signs:** Add the magnitudes and keep the common sign.
- **Different signs:** Subtract the smaller magnitude from the larger one. The result takes the sign of the larger one.

The subtraction must be larger minus smaller. In that order the last borrow is zero, so the result is never negative inside the digit loop.

Two magnitudes are easy to compare after the leading zeros are gone. The longer one is larger. When the lengths match, the first different digit from the left decides.

The code stores each magnitude with the ones digit first, so column $i$ has index $i$ in both lists. Zero is the empty list. This choice removes special cases, because every spelling of zero becomes the same empty list and the formatter prints it as `0`.

Here is the borrow trace for `1000 + (-1)`. The signs differ and 1000 is larger, so the code computes $1000 - 1$ and keeps the plus sign.

| Column | Digits | Borrow in | Value | Digit written | Borrow out |
|---|---|---|---|---|---|
| ones | 0 and 1 | 0 | -1 | 9 | 1 |
| tens | 0 and none | 1 | -1 | 9 | 1 |
| hundreds | 0 and none | 1 | -1 | 9 | 1 |
| thousands | 1 and none | 1 | 0 | 0 | 0 |

The high zero is dropped, and the answer is `999`.

**Why it is optimal:** Let the inputs have $n$ and $m$ characters. Suppose a correct algorithm finishes without reading one of the digits. Replace that digit with a different digit. The input is still legal, and its value has changed, so the correct sum has changed as well. The algorithm sees nothing new and returns the old sum, which is now wrong. A correct algorithm therefore reads every digit, and this takes $\Omega(n + m)$ time. The solution meets this bound.

**Complexity:** The time is $O(n + m)$, because parsing, comparing, combining and formatting each scan the digits once. The space is $O(n + m)$ for the digit lists and the result. A version with two indices into the original arrays needs only $O(1)$ space beyond the output. I chose lists because the code is shorter and the same helpers serve every variant. No function is recursive, so long inputs do not hit Python's recursion limit.

**Variants:**

1. **Subtraction:** Use $a - b = a + (-b)$. The code flips the parsed sign of `b` and calls the same addition. Flipping the sign of zero is harmless, because the formatter prints zero without a sign.
2. **Blocks of digits:** The helpers take a `base`, so the same code runs in base $10^k$. The number of column steps falls by a factor of about $k$, while reading and printing still take $O(n + m)$ time. With $k = 9$ the largest column sum is $2 \cdot 10^9 - 1$, which is below $2^{31}$. With $k = 18$ it is $2 \cdot 10^{18} - 1$, which is below $2^{63}$. Every block except the top one must be padded with zeros when it is printed. An input with at most $k$ digits becomes a single block, which is the whole number in one machine integer. The base solution never does this, so confirm that blocks are allowed before you use them.
3. **Many numbers:** Keep one running total for the positive inputs and one for the negative inputs, and subtract once at the end. Each input is added in place.
   - The time is linear in the total length $N$. An input with $n_i$ digits touches $n_i$ columns, and then a carry may run further. Each extra carry step turns a stored 9 into a 0, except for the last step. One input creates at most $n_i + 1$ new nines, so all the extra steps together are $O(N)$.
   - One shared total for both signs does not have this property. Take $10^L$ and then alternate $-1$ and $+1$. Every step changes about $L$ digits.

**Follow-ups:**

1. **Why not use Python's `int`:** The task forbids it, because the exercise is about the digit work. There is also a practical reason. Since Python 3.11, the default settings raise `ValueError` when a decimal string longer than 4,300 digits is converted to `int` or back. `int` also accepts spaces, underscores and non-ASCII digits, so it would let through text that this task calls invalid.
2. **Plus sign and spaces:** I would change only the parser. It would strip outer spaces if the interviewer wants that, and then read one optional sign from `+` and `-`. The arithmetic would stay the same, because it sees only a sign flag and digits.
3. **Digits from the most significant end:** I would first ask whether the streams are aligned, which means padded to the same length. If they are, one pass is enough.
   - For equal signs, hold back the last digit that is not 9 and count the nines after it. A column sum below 9 confirms them, so write them out. A column sum of 10 or more adds one to the held digit and turns the counted nines into zeros. A sum of exactly 9 only raises the count.
   - For different signs, the first column whose digits differ shows which magnitude is larger. After that, hold back the last nonzero difference and count the zeros after it. A negative difference lowers the held digit by one and turns those zeros into nines.
   - Do not write zeros before the first nonzero digit, because `1000 - 999` produces three of them. If only zeros remain, write one `0`.
   - The memory is one digit, one counter and a few flags. If the numbers are files with random access, it is simpler to read blocks from the end.
4. **Decimal fractions:** Split each number at the point and pad the shorter fraction with zeros on the right. Remove the points, add the two integers with the same code, and put the point back at the same place. The interviewer must then say whether `1.50` prints as `1.5`.
5. **Multiplication:** The result is negative when exactly one input is negative and neither is zero. The school method adds each digit product into column $i + j$ and takes $O(nm)$ time. Karatsuba's method takes about $O(n^{1.585})$ for two $n$-digit numbers, and it helps only when the inputs are long.
6. **C++ or Java:** Convert a digit with `c - '0'`. Build the result from the ones digit and reverse it once at the end. In these languages `/` and `%` round toward zero, so `-1 / 10` is `0` and `-1 % 10` is `-1`. An explicit borrow, as in this code, avoids that trap.

**Pitfalls:**

- Returning `-0` for inputs such as `-5` and `5`, or for `-0` and `-0`.
- Comparing lengths before the leading zeros are removed. Then `0000005` looks larger than `12`.
- Comparing whole strings of different lengths as text. The text `"9"` sorts after `"10"`.
- Stopping the loop while a carry is still waiting, so `999 + 1` gives `000`.
- Leaving high zeros after a subtraction, so `1000 - 999` gives `0001`.
- Validating with `str.isdigit`, which accepts digits from other scripts and superscripts. The test `ch in "0123456789"` has its own trap, because it accepts `""` and `"12"` as substrings.
- Building the answer with `digit + text` in a loop. Each step can copy the whole text, which can cost $O(n^2)$ time.

The one reported piece of advice was to be careful with the minus signs. The first pitfall and the choice of larger minus smaller are where that care matters most.

**How to say it in the interview:**

1. "I will confirm the input rules first: leading zeros, `-0`, a plus sign and invalid text."
2. "I will split each number into a sign and a magnitude. Equal signs mean addition. Different signs mean larger minus smaller, with the sign of the larger one."
3. "I will write four small helpers: parse, compare, add and subtract. The main function then holds only the sign rule."
4. "I store the ones digit first, and zero is an empty list. That gives me one place to handle every form of zero."
5. "I will trace `1000 + (-1)` for the borrow chain, `-999 + (-1)` for the last carry, and `5 + (-5)` for zero."
6. "The time is linear in the input length, and it cannot be lower because every digit affects the sum. If you want fewer steps, I can use blocks of nine digits with the same helpers."
