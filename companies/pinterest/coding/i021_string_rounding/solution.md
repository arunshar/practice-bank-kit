# i021: Solution

**Clarifying questions:**

- How should ties be settled, to the even neighbor or half up? The report expects this question.
- With half up, does `"-2.5"` go to `"-3"` or `"-2"`? I move it away from zero, which gives `"-3"`.
- Which forms are legal? I ask about a leading `+` or `-`, `".2"`, `"2."`, `"1e3"` and the empty string.
- Should `"1e300"` be written out in full, and is there a limit on the output size?
- Should `"2"` rounded to `"0.1"` print as `"2"` or `"2.0"`? I keep the fixed number of decimals.
- May I return `"-0"`? I return `"0"`.

Below, $n$ is the length of the input and $L$ is the length of the output.

**Brute force:** Parse the number and turn all its digits into one big integer. Divide by the right power of ten, compare twice the remainder with the divisor, and print the quotient. This is correct, but big integer conversion and division cost more than linear time in Python for long inputs. Conversion between `str` and `int` also stops at 4,300 digits by default. A simple schoolbook version costs $O(n^2)$ for $n$ digits. It also uses number arithmetic, which goes against the spirit of a string question. The tests use exact fractions in this way as the reference on short inputs.

**Optimal approach:** The key insight is that both parts are one operation. Store the number as a sign, a digit string and an exponent, so that it is worth $\pm\,\text{digits} \times 10^{e}$. Rounding to the place $10^{k}$ then means cutting the digit string at one position.

1. Parse the sign, the whole digits, the fraction digits and the exponent. Join the two digit runs and subtract the fraction length from the exponent. Remove leading zeros.
2. Turn `p` into $k$. The string `"100"` gives $k = 2$ and `"0.1"` gives $k = -1$. Part 1 is the case $k = 0$.
3. Compute $\text{cut} = \text{len(digits)} + e - k$. This is the number of leading digits that survive. If the cut lies past the last digit, pad with zeros.
4. Look at the first dropped digit. Below 5 means keep. Above 5 means add 1. A 5 followed by any nonzero digit also means add 1. A 5 followed only by zeros is a tie, so apply the tie rule.
5. Add 1 by walking from the right. Each `9` becomes `0` and the carry moves left. If every digit was `9`, put a `1` in front.
6. Put back $k$ zeros or insert the point, and add the minus sign only when the result is not zero.

A negative cut needs no comparison. The digits have no leading zeros, so the value is below $10^{\text{len}+e} \le 10^{k-1}$. That is at most a tenth of a unit, so the result is zero. A cut of exactly 0 can still round up, as in `"0.9"`, `"0.5"` with half up, or `"51"` to hundreds.

**Trace:** `round_to("1234.678", "0.1")` parses to digits `1234678` and $e = -3$, with $k = -1$. The cut is $7 - 3 + 1 = 5$, so `12346` survives and `78` is dropped. The digit 7 is above 5, so the kept digits become `12347`. One decimal gives `"1234.7"`.

**Why it is optimal:** The output has $L$ characters, so writing it takes at least $L$ steps. The input must also be read in full in the worst case. With half to even, `"2.5"` followed by many zeros gives `"2"`, but changing any one of those zeros to `1` gives `"3"`. An algorithm that skips one of them gives the same answer for both inputs, so it is wrong on one. With half up, a skipped character could be a letter, which makes the input invalid. So the worst case needs time on the order of $n + L$, and this method matches it.

**Complexity:** Each character is visited a constant number of times, so the time is $O(n + L)$ and the space is $O(n + L)$. The size check runs before any long padding is built, so `"1e999999999999"` fails fast.

**Variants:**

- **Round away the last digit:** The exponent $e$ from the parser is the place of the last written digit. Rounding to the place $e + 1$ is then the same core call. This is why `"1.26"` gives `"1.3"` and `"127"` gives `"130"`. The report gives only a one-line summary, so confirm this reading first.
- **Both tie rules:** Only one line depends on the mode. On an exact tie, half up adds 1 every time. Half to even adds 1 only when the last kept digit is odd. An empty kept string counts as zero, which is even.

**Follow-ups:**

1. **Signs, points and the empty string:** `"-.2"` gives `"0"`, `"+7.2"` gives `"7"` and `"2."` gives `"2"`. The empty string has no digits, so I raise `ValueError`. Returning `"0"` would hide a data error from the caller.
2. **Scientific notation:** The exponent only moves the point, so `"1e3"` is digits `1` with $e = 3$. No float is involved, so `"1e300"` is exact and prints 301 digits. For `"1e999999999999"`, writing the result would exhaust memory, so I set a digit limit and raise an error. The opposite case `"1e-999999999999"` is safe, because the cut is negative and the answer is `"0"`.
3. **Precision larger than the number:** `"50"` to `"100"` has a cut of 0 and an exact tie. It gives `"0"` with half to even and `"100"` with half up. `"12"` gives `"0"` because its first dropped digit is 1.
4. **Python's `round(2.675, 2)`:** The float nearest to 2.675 is slightly below it, so there is no tie and Python rounds down to 2.67. The string holds exactly 2.675. That is a real tie, and the even neighbor is 2.68.
5. **Rounding twice:** This is not safe. `"2.46"` rounds to `"2.5"` and then to `"3"` with half up, but the direct answer is `"2"`. Always round once from the original digits.
6. **Other modes:** Give the decision step the sign as well as the kept and dropped digits. Floor adds 1 to the size when the number is negative and some dropped digit is nonzero. Ceiling does the same for positive numbers. Truncation never adds 1. A negative cut must then also go through this step, because a tiny positive number has the ceiling 1.
7. **Streaming:** Assume plain digits, a known cut position and output that may be written in pieces. Hold back the last kept digit that is not 9 and a count of the 9s after it. When a new kept digit is not 9, the held digits are final and can be written. After the cut, keep the first dropped digit and one flag for any later nonzero digit. Skip leading zeros, and hold back a minus sign until some nonzero digit of the result is certain, because the result may be zero. This needs only a few counters. An exponent at the end of the stream breaks the method, because the cut position is not known until then.

**Pitfalls:**

- The carry must run through every 9 and may add a new first digit. The report warns about `"999.5"` turning into `"9910"` where `"1000"` is right.
- Looking at only one dropped digit gives a wrong answer for `"2.50001"` with half to even.
- `"-0"` appears if the sign is added before checking that the result is zero.
- `str.isdigit` accepts characters such as `"²"` and Arabic digits, so the code compares against the ten ASCII digits.
- Moving the point by adding zeros before checking the size can use all the memory on a short input.
- A final zero must stay for a fixed precision, so `"9.96"` to `"0.1"` is `"10.0"`.

**How to say it in the interview:**

1. "First I will list the edge cases, because they decide the design: signs, a missing whole or fraction part, exponents, empty input, ties and negative zero."
2. "Which tie rule do you want? I will take it as a parameter and use half to even by default, as Python does."
3. "I store the number as a sign, digits and an exponent. Then rounding to any power of ten is one cut in the digit string."
4. "I look at the first dropped digit, and on a 5 I check whether anything nonzero follows it. Only an exact tie uses the tie rule."
5. "Adding 1 is a loop from the right, and I will trace it on 9, 999 and 999.5."
6. "Part 2 reuses the same core with a different place. The total work is linear in the input plus the output, and I cap the output size for inputs such as 1e999999999999."
