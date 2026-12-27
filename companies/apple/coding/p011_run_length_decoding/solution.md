# p011 solution: Run-length string decoding with tests

**Clarifying questions:**

- Can a number have several digits? The source tells you to ask this. The bank assumes yes.
- Does a letter with no number mean one copy, even in the middle of the string? The question page says yes, but its example shows only the last letter. The source still advises you to confirm the rule.
- Can a number be 0, and may it have leading zeros? The bank accepts both, and 0 adds nothing.
- Which characters can appear? The bank allows the 52 ASCII letters, and case matters.
- Is the input always valid? If not, should the function raise an error? The bank raises `ValueError`.
- How long can the decoded text be? The answer decides whether one returned string is safe.

**Brute force:** Read each letter, read its number, and add one copy at a time to a result string with `result += letter`. A string cannot change in place, so each addition may copy the whole result. That costs $O(n + L^2)$ time in the worst case, where $n$ is the encoded length and $L$ is the decoded length. CPython can often extend the string without a copy, but the language does not promise it.

**Optimal approach:** The string is a list of segments, and each segment is one letter followed by zero or more digits. One index moves from left to right.

1. Read the letter at the index and move one step. Anything else here is an error.
2. While the current character is a digit, set `count = count * 10 + digit` and move one step.
3. If the index did not move in step 2, there was no number, so set `count = 1`.
4. Append `letter * count` to a list. After the last segment, join the list once.

The key insight is that a letter ends the previous number, so the scan never has to go back. Step 3 compares positions because `count == 0` has two possible meanings. It could be a missing number or a real 0, and those two cases give different output.

Here is a trace of `"a12b"`:

| Segment | Digits read | Count | List after the segment |
|---|---|---|---|
| `a12` | 1, then 2 | 1, then 12 | `["aaaaaaaaaaaa"]` |
| `b` | none | 1 | `["aaaaaaaaaaaa", "b"]` |

**Why it is optimal:** The function must write $L$ output characters, so it needs $\Omega(L)$ time. It must also read all $n$ input characters in the worst case. Take an input of $n$ letters with no numbers, and suppose that a method skips one position. Changing that letter changes the correct answer, but the method would return the same result. So it needs $\Omega(n)$ time, and the two bounds together give $\Omega(n + L)$. The scan matches this bound. This argument assumes that the output is a plain string with one character written per step.

**Complexity:** Time is $O(n + L)$, because the index only moves forward and the join copies $L$ characters. Space is $O(n + L)$, because the list can hold up to $n$ parts and the text has $L$ characters. The $n$ term matters for input such as `"a0a0a0"`, where $L$ is 0. The size check stops a number as soon as it passes 1,000,000, so the arithmetic on `count` stays constant time per digit.

**Variants:**

- **JSON input and output:** `decode_json` parses the object, checks that `s` is a string, decodes it, and serializes the result. The parsing stays outside `decode_run_length`, so the core function is easy to test. The cost is $O(m + L)$, where $m$ is the length of the JSON text.
- **Encoder:** `encode_run_length` closes a run when the next letter differs or when the text ends. It takes $O(L)$ time. Decoding an encoded text gives the text back. The other direction may differ, because `"a1"` and `"a2a3"` come back as `"a"` and `"a5"`.
- **Input in chunks:** `decode_stream` keeps the open letter and its count between chunks. It can emit a run only after the next letter arrives or the input ends, because more digits could still follow. It uses `None` for a missing number, so 0 keeps its own meaning. Its memory is one piece, the current chunk and the current count. A number with very many digits grows the count and makes its arithmetic slower, so a production version should cap the digits.

**Follow-ups:**

1. **Write and run test cases:** Name the category first, then write one small case for it. Start with the given example and the empty string. Then test a letter with no number at the start, in the middle and at the end. Add `"a12b"` for several digits, `"a0b2"` for zero, `"a2a3"` for repeated letters, and `"3a"` for an error. A round trip with the encoder on random text is a strong final check, because it needs no expected values written by hand.
2. **Malformed input:** Raise an error that names the position. Silent repair hides corrupt data, which is a real risk for a storage team. Python makes one mistake easy here, because `str.isdigit` accepts the superscript character `²` and `int` then fails on it. Compare against `"0"` to `"9"` instead.
3. **Tiny input with a huge output:** Thirteen characters can ask for almost $10^{12}$ copies. Check the total before building each run and refuse anything above an agreed limit. If large output is legitimate, use the streaming version so that memory stays bounded.
4. **Text that contains digits:** The current format cannot tell a digit in the text from a number. One fix puts the length and a separator before each character, so `3:a` means `aaa` and `2:7` means `77`. The parser reads digits up to the colon and then takes exactly one character, whatever it is. A second fix keeps the format and puts an escape character before each literal digit and before each literal escape character.
5. **When the format saves space:** A run of $k$ letters costs 1 character when $k = 1$, and it costs 1 plus the number of digits in $k$ when $k \ge 2$. That cost is never more than $k$, so the encoder here never makes the text longer. It saves nothing for runs of 1 or 2, and it starts to save at 3. Ordinary prose has few long runs, so it gains little. Data with long runs, such as simple bitmaps, gains a lot.

**Pitfalls:**

- Reading one digit only turns `"a12b"` into an error or a wrong text.
- Using `count = count or 1` turns a real 0 into one copy.
- Flushing a segment only when the next letter arrives loses the last segment. The index version avoids this, and the streaming version needs a final flush.
- Checking the size after building the run is too late, because the memory is already used.
- Describing tests is not enough in this round, because the source says to write them and run them.

**Source examples:** Both source examples are correct under these rules.

**How to say it in the interview:**

1. "I will confirm the rules first. Can counts have several digits, can they be zero, and does a letter with no count mean one copy?"
2. "The string is a list of segments, and each one is a letter and then optional digits. I will scan it once with an index."
3. "I check whether any digit was read, because a missing count means one and a zero count means none."
4. "I collect the runs in a list and join once. Time and space are linear in the input plus the output."
5. "Now I will write tests for the example, the empty string, a last letter without a count, several digits, zero, and one bad input. Then I will run them."
6. "If you want to go further, I would add a size limit or decode in chunks. I can also write the encoder and test the round trip."
