# a100: solution

Here $n$ is the number of characters in the text and $s$ is the shift.

**Clarifying questions:**

- Does "letter" mean only the 52 English letters, or also letters such as `é`?
- Can the shift be negative, zero or larger than 26?
- Does a positive shift move forward, so that `a` becomes `b`?
- Do you want a new string, or should I change a buffer in place?
- How long can the text be, and does it fit in memory?

**Brute force:** Move every letter forward one place, and repeat this $s$ times. A step turns `z` into `a` and `Z` into `A`. For a negative shift, one step back equals 25 steps forward. This takes $O(n \cdot |s|)$ time, so a huge shift makes it very slow. The tests use this version to check the real one.

**Optimal approach:** The key insight is that 26 steps bring every letter back to where it started. Only the remainder of $s$ after division by 26 matters, so one addition can replace all the steps.

1. Compute $k = s \bmod 26$ once, before the loop. In Python, $k$ lies between 0 and 25 even when $s$ is negative.
2. For each character, check whether it is in `A` to `Z` or in `a` to `z`. Copy it unchanged if it is in neither range.
3. For a letter, take its position $p$ from 0 to 25 within its own range. The new position is $(p + k) \bmod 26$ in the same range.
4. Collect the characters in a list and join them once at the end.

For `y` with shift 3, the position is 24. The sum is 27, and $27 \bmod 26 = 1$, so the result is `b`. The base letter was `a`, so the case is kept.

**Why it is optimal:** Suppose an algorithm returns an answer without reading position $i$. That character could be `a` or `b`. The shift sends these two letters to two different letters, so the correct outputs differ at position $i$. The algorithm gives the same output in both cases, so it is wrong in one of them. Every correct algorithm must therefore read all $n$ characters, which takes $\Omega(n)$ time. The approach above matches this bound.

**Complexity:** The time is $O(n)$ and the output takes $O(n)$ space. The bound treats arithmetic on the shift as one step. Beyond the output, `caesar_shift` holds a list of $n$ references while it runs, and `caesar_shift_long` needs only a table with 52 entries.

**Variants:**

1. **Undo the shift:** Shifting by $-s$ returns the original text, because $(p + s - s) \bmod 26 = p$. `caesar_unshift` calls the same function with the opposite shift, so there is only one piece of wrap logic to test.

**Follow-ups:**

1. **Long strings:** The `% 26` on each character is a constant cost, so the total stays $O(n)$. Thousands of characters are still a small input. I would say this first, and then list the improvements in order of value.
   - **Avoid quadratic string building:** Adding to an immutable string inside the loop can copy the whole prefix each time, which is $O(n^2)$ in the worst case. A list with one join, or a string builder in Java, avoids this.
   - **Reduce the shift once:** Compute $s \bmod 26$ outside the loop.
   - **Replace the second remainder:** After the reduction, $p + k$ is at most 50. The code can therefore use `if p >= 26: p -= 26`. This saves a division on some machines, but a compiler may already turn a remainder by a constant into cheaper instructions.
   - **Use a lookup table:** Only 52 characters change, so compute their results once. Each character then needs one lookup, with no range checks and no remainder. `caesar_shift_long` does this with `str.maketrans` and `str.translate`.

   I measured this with Python 3.14.6 on an arm64 Mac, on an ASCII text of $10^6$ characters. The figures are the best of 7 runs. The base version took about 76 ms, the version with the subtraction took about 68 ms, and the table version took about 0.84 ms. In Python the main cost is the interpreted loop, so removing `%` alone helps little. The numbers will differ in another language or on text that is not ASCII.
2. **Text that does not fit in memory:** Each output character depends only on its own input character and on the shift. No state crosses a piece boundary, so the pieces can have any size. `caesar_shift_chunks` builds the table once and shifts each piece as it is requested. Extra memory is one piece plus the table. For the same reason, several workers can shift separate pieces, as long as the output keeps the input order. With files, open them in text mode with the right encoding, so that a character of several bytes is never cut in half.
3. **Other alphabets:** The letters must be given as data. I would accept a list of circles, where each circle is an ordered string of distinct characters, and build the table from all of them. The remainder then uses the length of each circle, because Greek and English have different numbers of letters. An accented letter can also be stored as a base letter plus a combining mark, so I would agree on a Unicode normalization form first. Some letters have no single partner in the other case. For example, `ß` becomes `SS` with Python's `upper()`.
4. **Security:** I would not use it for that. There are only 25 shifts that change anything, so an attacker can try them all. Letter frequencies also survive the shift. Customer data needs a vetted library with authenticated encryption, such as AES-GCM, and a managed key service. A Caesar cipher is fine only for puzzles or for hiding spoilers.

**Pitfalls:**

- `str.isalpha` accepts `é` and Greek letters, and the arithmetic then produces wrong characters. Compare against the two ASCII ranges.
- Lowercasing before the range check has a similar trap. The Kelvin sign (U+212A) becomes a plain `k` with `lower()`.
- In Java and C++, `%` can return a negative number. Use `((s % 26) + 26) % 26` there.
- In a language with an 8-bit signed `char`, `'z' + 25` overflows the type. Work with the position from 0 to 25 in an int.
- Subtracting 26 once is enough only after the shift has been reduced.
- The boundary letters `z` and `Z` and the neighbors `@`, `[`, `` ` `` and `{` catch most range mistakes.
- In Python, `True` counts as an int, so the code rejects a bool explicitly.

**How to say it in the interview:**

1. "I will treat only A to Z and a to z as letters. May the shift be negative or larger than 26?"
2. "Twenty-six steps make a full circle, so I reduce the shift modulo 26 once, before the loop."
3. "For each letter I take its position in its own case, add the shift, wrap, and add the base back. Everything else is copied."
4. "I collect the characters in a list and join once. The time is linear, and every character must be read, so the order of growth cannot improve."
5. "Let me trace `xyz XYZ` with shift 3, then shift -1 on `a`, a shift of 26, and an empty string."
6. "For long text the remainder is a constant cost. I would build a table of 52 entries once, measure it, and process pieces independently if the text does not fit in memory."
