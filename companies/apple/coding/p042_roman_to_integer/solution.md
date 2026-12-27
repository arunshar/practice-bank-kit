# p042 solution: Roman numeral to integer

The report gives only the problem number and two keywords. This solution covers the standard problem and the variants written for this bank.

**Clarifying questions:**

- Is the input promised to be a standard numeral? I assume yes for the base problem, and Variant 1 checks it.
- What is the range? The standard problem uses 1 to 3999.
- Can the letters be lowercase, or can there be spaces? I accept only the seven capital letters and raise `ValueError` for the rest.
- What should happen with an empty string? I raise `ValueError`, because the range starts at 1.

**Brute force:** Write the standard numeral for 1, 2, 3 and so on until one matches the input. If $R$ is the largest allowed value, this builds up to $R$ short strings. The time is $O(R)$ with $R = 3999$, and the extra space is $O(1)$. It is correct because each value has exactly one standard numeral. It does far more work than needed, and it requires the opposite conversion first.

**Optimal approach:** Read the symbols from left to right and compare each one with the symbol directly after it.

- If the next symbol is larger, subtract the current value.
- Otherwise, add the current value. The last symbol has no next symbol, so it is added.

The key insight is that the sign of a symbol depends only on its right neighbor. There is no need to treat `IV`, `IX` and the other four pairs as special cases, because $5 - 1$ and $-1 + 5$ are the same sum.

For `MCMXCIV`, the signed values are $1000 - 100 + 1000 - 10 + 100 - 1 + 5 = 1994$.

**Why it is optimal:** Let $n$ be the length of the string. Under the literal rule in the Assumptions, every nonempty string of the seven symbols has a value. In that setting, a correct algorithm must read all $n$ symbols in the worst case. Take the input made of $n$ copies of `I`, with value $n$, and suppose that an algorithm skips one position. Change that position to `V`. If it is the first position, the value becomes $n + 4$. If it is a later position, the `I` before it is now subtracted and the value becomes $n + 2$. The algorithm sees the same symbols in both cases and gives the same answer, so it is wrong for one of them. The scan reads each symbol a constant number of times, so $O(n)$ matches this bound. With the limit of 15 symbols, the cost is formally constant.

**Complexity:** The time is $O(n)$. The code builds a list of values for clarity, so its extra space is $O(n)$. Variant 3 gives the same answer with $O(1)$ extra space.

**Variants:**

1. **Reject bad numerals:** `parse_strict_roman` computes the value, writes the standard numeral for that value and compares the two strings. Every value from 1 to 3999 has one standard spelling, so the strings match exactly when the input is standard. This avoids a list of separate rules about repeats and allowed pairs. The scan takes $O(n)$ time, and the rebuilt numeral has at most 15 symbols. A regular expression also works: `M{0,3}(CM|CD|D?C{0,3})(XC|XL|L?X{0,3})(IX|IV|V?I{0,3})` with `re.fullmatch`. That pattern also matches the empty string, so the empty case needs its own check.
2. **Other direction:** `int_to_roman` uses 13 building blocks, which are the seven symbols and the six subtractive pairs. It goes from the largest block to the smallest and takes each block as many times as it fits. With the pairs in the list, no symbol is needed more than three times in a row. The number of blocks and the output length are both bounded, so the time and space are $O(1)$ for this range.
3. **Symbols arrive one at a time:** `roman_stream_to_int` cannot look ahead, so it holds back the latest value. When the next value arrives, the sign of the held value is known. At the end of the stream, the held value is added. The time is $O(n)$ and the extra space is $O(1)$.

**Follow-ups:**

1. **Cost and improvement:** The scan takes $O(n)$ time, and the argument above shows that every symbol must be read under the literal rule. The memory can drop to $O(1)$. I can compare characters directly by index, or keep only the previous value as in Variant 3.
2. **Why neighbors are enough:** A standard numeral writes one decimal digit after another, from thousands to ones. Symbols for a later digit are never larger than symbols for an earlier digit. So a smaller symbol can come before a larger one only inside a single digit, and this happens only in the digits 4 and 9. Those digits are the six pairs, and the two symbols of a pair are adjacent.
3. **Badly formed numerals:** The base function raises `ValueError` for an unknown symbol, and it applies the rule literally to a strange order. It returns 4 for `IIII` and 99 for `IC`. That is acceptable only because the input is promised to be standard. For user input I would use the strict version, so that a typing mistake does not become a wrong number.
4. **Values above 3999:** I first ask which notation is wanted, because there are several. One common notation draws a bar over a symbol to multiply it by 1000. I would split the input into tokens, where a token is a letter with or without a bar, and give each token its value. The same scan then works on the token values. The opposite conversion needs more blocks in its table. Simply repeating `M` also works with the base function, but the string grows in proportion to the value.
5. **Testing:** The valid range has only 3999 values, so I test all of them. The expected strings come from four small digit tables that do not share code with the solution. I add each single symbol, the six pairs, the two ends of the range, the longest numeral and bad characters. For the strict version, I also try every string of up to five symbols and check that only the standard ones pass.

**Pitfalls:**

- The comparison must be strict. Using `<=` subtracts equal neighbors and turns `III` into $-1 - 1 + 1 = -1$.
- The loop must not read past the last symbol, and the last symbol must still be added.
- In Python, index `-1` reads the last symbol without an error. A version that looks at the previous symbol must handle the first position explicitly.
- Replacing the pairs one after another in the string works, but it scans the string several times.
- A dictionary lookup with a default of 0 hides bad input. It would read `XA` as 10.
- Calling `str.upper()` changes the contract. Ask before accepting lowercase letters.

**How to say it in the interview:**

1. "I will assume that the input is a standard numeral from 1 to 3999 in capital letters. I will raise an error for an empty string or an unknown letter."
2. "A symbol is subtracted only when the one right after it is larger. So one scan that looks at the right neighbor decides every sign."
3. "I will trace `MCMXCIV`. The signed values are 1000, minus 100, 1000, minus 10, 100, minus 1 and 5, and the sum is 1994."
4. Write the value table and the loop. Say aloud that the last symbol has no right neighbor and is added.
5. "This takes linear time. I can reduce the extra space to constant by keeping only the previous value."
6. "For tests I would run `III`, `IV`, `MCMXCIV`, a single symbol and a bad letter. If the input can be malformed, I convert the value back to a numeral and compare the strings."
