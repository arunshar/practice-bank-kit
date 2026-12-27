# s094 solution: adding large numbers digit by digit

Only the title was available from the source, so confirm the rules with the interviewer before coding.

**Clarifying questions:**

- Do the numbers arrive as strings, as arrays of digits or as linked lists?
- Are they non-negative integers, or can they have a sign or a decimal point?
- Can an input be empty or have leading zeros?
- Should bad text raise an error, or may I assume valid input?
- May I use a big-integer type, or do you want the digit work?

**Brute force:** Start from the digits of `a` and add one, `b` times. When `b` has $m$ digits, the number of steps grows as $10^m$, so this works only for tiny numbers. The shortcut `str(int(a) + int(b))` breaks the rule against converting a whole input. The tests use that shortcut only to check answers.

**Optimal approach:** Add the numbers the way people do on paper. Put one index at the last character of each string and move both to the left. In each column, add the two digits and the carry. Write the ones digit of that sum, and carry the tens digit into the next column.

The key insight is that one column needs only its two digits and a carry of 0 or 1. The largest column sum is $9 + 9 + 1 = 19$, so the carry never goes above 1. The size of the whole number therefore does not matter.

Two details finish the solution.

- **Loop condition:** The loop runs while either string has digits left or the carry is not zero. This one condition covers inputs of different lengths and the extra top digit.
- **Building the result:** The digits come out from right to left. The code collects them in a list and reverses the list once at the end.

Here is the trace for `958 + 67`.

| Column | Digits | Carry in | Sum | Digit written | Carry out |
|---|---|---|---|---|---|
| ones | 8 and 7 | 0 | 15 | 5 | 1 |
| tens | 5 and 6 | 1 | 12 | 2 | 1 |
| hundreds | 9 and none | 1 | 10 | 0 | 1 |
| thousands | none and none | 1 | 1 | 1 | 0 |

The answer is `1025`. The last step removes leading zeros and keeps one `0` when nothing else is left.

**Why it is optimal:** Let the inputs have $n$ and $m$ digits. Suppose a correct algorithm finishes without reading one of the digits. Replace that digit with a different one. The input is still legal and its value has changed, so the correct sum has changed as well. The algorithm sees nothing new and returns the old sum, which is now wrong. A correct algorithm therefore reads every digit, and this takes $\Omega(n + m)$ time. The solution meets this bound.

**Complexity:** The time is $O(n + m)$, because checking the characters, adding the columns and joining the result each take one pass. The output has at most $\max(n, m) + 1$ digits before the zeros are removed. The digit list has the same size, and the rest of the work uses $O(1)$ extra space. The code has no recursion, so long inputs do not hit Python's recursion limit.

**Variants:**

1. **Signed numbers:** Split each input into a sign and a magnitude, which is the number without its sign. The signs decide which school method to run.
   - With equal signs, add the magnitudes and keep the common sign.
   - With different signs, subtract the smaller magnitude from the larger one. The result takes the sign of the larger one. In this order the last borrow is zero.
   - To compare two magnitudes, first remove the leading zeros. The longer one is larger. When the lengths match, the first different digit from the left decides.
   - The code stores zero as an empty list, so every spelling of zero prints as `0` without a sign.
2. **Subtraction:** Use $a - b = a + (-b)$. The code flips the parsed sign of `b` and runs the same addition.
3. **Blocks of digits:** The same helpers run in base $10^k$, so the number of column steps falls by a factor of about $k$. Reading and printing still take $O(n + m)$ time. With $k = 9$ the largest column sum is $2 \cdot 10^9 - 1$, which is below $2^{31}$. With $k = 18$ it is $2 \cdot 10^{18} - 1$, which is below $2^{63}$. Every block except the top one must be padded with zeros when it is printed.
4. **Many numbers:** Keep one running total for the positive inputs and one for the negative inputs, and subtract once at the end. Each input is added in place.
   - The time is linear in the total length $N$. An input with $n_i$ digits touches $n_i$ columns, and then a carry may run further. Each extra carry step turns a stored 9 into a 0, except for the last step. One input creates at most $n_i + 1$ new nines, so all the extra steps together are $O(N)$.
   - One shared total for both signs does not have this property. Take $10^L$ and then alternate $-1$ and $+1$. Every step changes about $L$ digits.

**Follow-ups:**

1. **Why not use Python's `int`:** In production Python I would use it, and I would say so. The exercise is about the digit work, so the task forbids it. There is also a practical trap. With default settings, recent Python versions raise `ValueError` when a decimal string longer than 4,300 digits is converted to `int` or back. `int` also accepts spaces, underscores and digits from other scripts, so it lets through text that this task calls invalid.
2. **Linked lists:** If the ones digit comes first, the same loop works with two node pointers in place of the two indices. If the most significant digit comes first, reverse both lists or push their digits onto two stacks. Then add from the ones digit and insert each new node at the front of the result.
3. **Digits from the most significant end:** I would first ask whether the two streams are aligned, which means padded to the same length. If they are, one pass is enough.
   - Hold back the last digit that is not 9, and count the nines after it. The held digit starts at 0.
   - A column sum below 9 cannot pass on a carry, so write the held digit and the nines. The new sum becomes the held digit.
   - A column sum of 10 or more adds one to the held digit and turns the counted nines into zeros. Write them, and hold the ones digit of the sum. That digit is at most 8, because two digits add up to at most 18.
   - A sum of exactly 9 only raises the count.
   - Skip zeros at the front of the output. At the end, write what is held, or one `0` if nothing was written.
   - The memory is one digit and one counter. If the numbers are files with random access, it is simpler to read blocks from the end.
4. **Another base or decimal fractions:** For base $B$, extend the digit table and replace 10 with $B$. The carry is still at most 1, because $2(B - 1) + 1 < 2B$. For fractions, pad the shorter fraction with zeros on the right, remove the points, add the integers and put the point back at the same place. The interviewer must say whether `1.50` prints as `1.5`.
5. **Multiplication:** The school method adds the product of digits $i$ and $j$, counted from the ones digit, into column $i + j$. It takes $O(nm)$ time. Karatsuba's method takes about $O(n^{1.585})$ for two $n$-digit numbers, and it helps only when the inputs are long.
6. **C++, C# or Java:** Convert a digit with `c - '0'`. Append to a `std::string` or a `StringBuilder` and reverse it once. In C# the class `System.Numerics.BigInteger` is the library answer, and `java.math.BigInteger` is the one in Java. In C++, keep the index in a signed type, because an unsigned `size_t` wraps around below zero and the test `i >= 0` never fails.

**Pitfalls:**

- Stopping the loop while a carry is still waiting, so `999 + 1` gives `000`.
- Stopping when the shorter number ends, so the high digits of the longer one are lost.
- Stripping every zero, so `0 + 0` gives an empty string.
- Building the answer with `digit + text` in a loop. Each step can copy the whole text, which can cost $O(n^2)$ time.
- Validating with `str.isdigit`, which accepts superscripts and digits from other scripts.
- In the signed variants, returning `-0`, or comparing lengths before the leading zeros are removed.

**How to say it in the interview:**

1. "I will confirm the input first: strings, non-negative integers, leading zeros, and no big-integer type."
2. "I will add from the right, one column at a time, with a carry. A column sum is at most 19, so the carry is 0 or 1."
3. "One loop condition covers everything. I continue while either number has digits or the carry is not zero."
4. "I collect the digits in a list and reverse it once, so the work stays linear."
5. "I will trace `958 + 67` for different lengths, `999 + 1` for the last carry, and `0 + 0` for zero."
6. "The time is linear, and it cannot be lower because every digit affects the sum. If you want negative numbers next, I would compare magnitudes and subtract the smaller from the larger."
