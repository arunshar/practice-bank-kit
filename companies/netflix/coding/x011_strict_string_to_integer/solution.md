# x011: solution

**Clarifying questions:**

- Is `"012"` an error, or is one extra zero fine? The candidate's account allows both readings, so this question matters most.
- Is `"-0"` valid, and does it return 0?
- What should `"-"` and the empty string do?
- Do I trim spaces, or do they count as special characters?
- Does an out-of-range value need its own exception type?
- May I use a wider integer type for the running total?

**Brute force:** Check the whole string against the rules first. Then build the full value in a big integer and compare it with the limits at the end. A string of $n$ digits makes a value with $O(n)$ digits, and each step multiplies that value by 10. The total cost is $O(n^2)$ digit operations and $O(n)$ space. A fixed 64-bit total does not repair this for long strings, because the 64-bit total itself can overflow.

**Optimal approach:** Read the string once from left to right, and keep a running total. Each new digit $d$ changes the total from $t$ to $10t + d$.

The key insight is to check the limit before the update. Split the largest legal magnitude into all digits but the last, and the last digit. For positive numbers, $2147483647$ splits into $214748364$ and $7$. For negative numbers, $2147483648$ splits into $214748364$ and $8$. The next digit $d$ causes overflow in exactly two cases:

- The magnitude so far is already greater than $214748364$.
- The magnitude equals $214748364$, and $d$ is greater than the last digit (7 or 8).

The code stores the total as zero or a negative number for both signs. The negative side of the range is one larger, so $-2^{31}$ fits without a special case. A positive result is negated once at the end, and that step is safe because its magnitude is at most $2^{31} - 1$.

The other rules fit into the same loop. A `-` is legal only at index 0. Any later `-` is simply a character that is not a digit. When a second digit arrives and the first digit was 0, the string has a bad leading zero. When the loop ends without a digit, the string is empty or is a lone `-`.

**Why it is optimal:** A correct parser must look at every character of a valid string, because changing one unread character to a letter would make the string invalid. The scan reads each character once, so it matches that bound on valid input. On invalid input it stops at the first problem.

**Complexity:** The scan takes $O(n)$ time and $O(1)$ extra space for a string of length $n$. The strict version does even better on long strings. After a nonzero first digit, the eleventh digit always overflows, and after a zero first digit the second digit is an error. So the scan reads at most 12 characters, counting the sign, before it returns or throws.

**Variants:**

1. **Three stages:** The same loop serves all three. Stage 1 needs the sign and the range check. Stage 2 adds the digit check, which also catches a misplaced `-`. Stage 3 adds the leading zero check. The final `parse_int` gives the right answer for every stage 1 and stage 2 input that has no extra leading zero.
2. **One spare zero:** `parse_int_spare_zero` changes one condition. When the first digit is 0, the second digit may be anything but another 0. The range check needs no change, because a leading zero leaves the total at 0.
3. **Other widths:** `parse_int_bits` computes the two split limits from the width. For width $b$ the scan stops after $O(b)$ characters.
4. **Input in pieces:** The scan needs only the total, the sign, the digit count and the position between characters. So `parse_int_chunks` feeds characters from each piece into the same loop, and it does not join the pieces. It also stops asking for pieces at the first problem.
5. **Lenient version:** `parse_int_lenient` uses the same limit check, but it returns the nearest limit where the strict version throws. It stops quietly at the first character that is not a digit. It takes $O(n)$ time, because spaces and leading zeros can fill the whole string.

**Follow-ups:**

1. **Only 32-bit integers:** No step leaves the range. The check compares the total with a constant, and the multiplication runs only after the check passes. The Python helper computes the limits with powers of two for any width. In Java or C++ I would write the pairs $(-214748364, 7)$ and $(-214748364, 8)$ as constants.
2. **The lowest value:** The total is kept at or below zero, so $-2^{31}$ is reached directly. A version that builds a positive total and negates it at the end cannot hold $2^{31}$ in 32 bits.
3. **A very long string:** The strict parser reads at most 12 characters, because an error must appear by then. A version that first searches the whole string for a second `-` reads all $10^5$ characters.
4. **Exception or error value:** The question asks for an exception. It suits callers that expect valid input, because nobody can ignore the failure by accident. When bad input is common, such as in a log reader, I would add a second function that returns an optional value. I would avoid a special number such as 0 or -1, because it is also a legal result.
5. **Testing:** I test both limits and the values just outside them. Then I test every string of up to five characters over a small alphabet and compare the result with a simple reference. I also run random values near the limits, and small widths where every value can be checked.
6. **Other bases:** The digit function would map letters to values, and the constant 10 would become the base. The limit split uses the same base. I would also ask whether a prefix such as `0x` is allowed, because it conflicts with the leading zero rule.

**Pitfalls:**

- The source's sample code has a bug in its negative branch. It tests `val < (INT_MIN + d) // 10`, and Python's `//` rounds down, while this test needs rounding up. I ran that branch on its own, and it accepts every value from -2147483649 down to -2147483657. In Java or C++, integer division rounds toward zero, so the same expression would be right there. The solution here compares with a split limit and needs no division in the loop.
- Python integers do not overflow, so a missing check stays hidden until you test the limits.
- `str.isdigit` returns true for digits from other scripts and for characters such as a superscript two. Compare with `'0'` and `'9'` directly.
- In Python, `OverflowError` is not a kind of `ValueError`. A caller that catches only `ValueError` would miss it, so `IntegerRangeError` extends `ValueError` here.
- A lone `-` passes every check inside the loop. It needs the digit count check at the end.
- A leading zero check that runs before the sign is removed misses `"-01"`.

**How to say it in the interview:**

1. "I will confirm the rules with examples first. Is `012` an error, is `-0` valid, and what should a lone minus sign do?"
2. "The simple way is to build a big integer and compare it at the end. That is slow for a long string, and it hides overflow."
3. "I will scan once, keep a running total, and check the limit before I add each digit."
4. "I keep the total negative, because the lowest 32-bit value has no positive counterpart."
5. "I will write stage 1 now, and then add the character check and the zero check to the same loop."
6. "I will test both limits, one step past each limit, the zero cases and a misplaced minus sign. The scan is linear time and constant space, and the strict rules stop it after at most 12 characters."
