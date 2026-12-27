# h045 solution: Run-length encoding and decoding

The source shows only the title, so every rule here is a choice listed in question.md. Confirm the format before you write code, because the real round may use another one.

**Clarifying questions:**

- Does the number come before or after the character? The bank puts it before.
- Is the number written for a run of length 1? The base format writes it.
- Can the text contain digits? The base format refuses them, and the third variant accepts them.
- Which characters can appear, and does case matter? The bank accepts every character except the ten ASCII digits, and case matters.
- Is the input to `decode` always valid? If not, should the function raise an error?
- How long can the decoded text be? The answer decides whether one returned string is safe.

**Brute force:** To encode, start at each run, count its copies, and add the piece to a result string with `+=`. To decode, add one copy at a time in the same way. A string cannot change in place, so each addition may copy the whole result. With $n$ characters of text, encoding costs up to $O(n^2)$. With $m$ encoded characters and $L$ decoded characters, decoding costs up to $O(m + L^2)$. CPython can often extend a string without a copy, but the language does not promise it.

**Optimal approach:** Both directions are one pass from left to right, and both collect pieces in a list that is joined once.

1. **Encode:** Keep the index where the current run started. A run ends at index `i` when `i` is the last index or when the next character differs. Write the length and the character, then start a new run at `i + 1`.
2. **Decode:** Read digits while there are any, with `count = count * 10 + digit`. The next character is the symbol of the run. Check the count and the total size, then add `symbol * count`.

The key insight for decoding is that the text has no digits. So the first character that is not a digit ends the number, and the scan never has to go back.

Here is a trace of `decode("12a1b")`:

| Segment | Digits read | Count | List after the segment |
|---|---|---|---|
| `12a` | 1, then 2 | 1, then 12 | `["aaaaaaaaaaaa"]` |
| `1b` | 1 | 1 | `["aaaaaaaaaaaa", "b"]` |

**Why it is optimal:** An encoder must read every character of the text. If it skipped one position, a change to an unused non-digit character there would change the correct answer but not its output. So encoding needs $\Omega(n)$ time. A decoder must write $L$ characters, which takes $\Omega(L)$ time when each step writes one character. It must also read the input. In `"1a1b1c..."`, a change to any symbol changes the answer, so it needs $\Omega(m)$ time in the worst case. The scans match both bounds.

**Complexity:** `encode` takes $O(n)$ time and $O(n)$ space for the output. Its output has at most $2n$ characters, because a run of $k$ characters costs one character plus the digits of $k$, and that is at most $2k$. `decode` takes $O(m + L)$ time and space. The count stops growing as soon as it passes 1,000,000, so each digit costs constant time.

**Variants:**

- **No number for a single character:** `encode_short` leaves out the 1, and `decode_short` reads a missing number as 1. The format is still clear, because a symbol that does not follow a digit can only be a run of one. The cost is the same.
- **Character before the number:** `decode_symbol_first` reads the symbol and then its optional number. A digit at index 0 has no symbol, so it is an error. The Apple bank asks for this format in p011, but there a count of 0 is legal and means no copies.
- **Text with digits:** `decode_any` reads the number up to the colon and then takes exactly one character, whatever it is. A colon in the text is safe for the same reason, so `":::"` becomes `"3::"`.
- **Input in chunks:** `encode_stream` keeps the open run between chunks and yields it when a different character arrives or the input ends. `decode_stream` keeps only the number that it has read so far. It splits a long run into pieces of at most 4,096 characters. Memory is one chunk plus one piece plus the count. A number with very many digits makes the count large and slow, so a production version should cap the digits.

**Follow-ups:**

1. **Test cases:** Cover the empty string, a single character, no repeats, one long run, and a run at the very end. A run of 9 and a run of 10 test the step to two digits. `"aabaa"` checks that separate runs of the same character stay separate. For bad input, use `"3"`, `"a"` and `"0a"`. Then add a random round trip, but keep the fixed expected values too. A round trip alone passes when both functions share the same mistake.
2. **Digits in the text:** The base format would become ambiguous. The string `"111a"` could mean 111 copies of `a`, or one `1` followed by one `a`. The two texts would share one encoded form, so no decoder could tell them apart. A separator after the number fixes this, and so does an escape character before each literal digit.
3. **Tiny input with a huge output:** Thirteen characters can ask for almost $10^{12}$ copies. Check the running total before you build each run, and refuse anything above an agreed limit. If large output is legitimate, use the streaming version so that memory stays bounded.
4. **When it saves space:** In the base format, a run of $k$ costs $1 + d$ characters, where $d$ is the number of digits in $k$. A run of 1 doubles in size, a run of 2 breaks even, and savings start at 3. So the worst case is twice the text. The two formats without a 1 are never longer than the text. The colon format costs one more character per run, so its worst case is three times the text. Ordinary prose has few long runs, while simple bitmaps have many.
5. **Joining two encoded halves:** Plain concatenation decodes correctly, but it may leave two neighboring segments with the same symbol. To get the form that `encode` would write, compare the last symbol of the left half with the first symbol of the right half. If they match, add the two counts and write one segment. Only that boundary can change, so the work grows with the two numbers there and not with the text, apart from the cost of copying the strings.

**Pitfalls:**

- The last run is lost when the code writes a run only after it sees a different character. The index version checks for the last index, and the streaming version needs a final write.
- Reading one digit only breaks on any run of 10 or more.
- A dictionary of character counts gives the wrong answer for `"aabaa"`, because it merges separate runs.
- `str.isdigit` accepts characters such as `²`, and `int` then fails on it. Compare against `"0"` to `"9"`.
- Checking the size after building the run is too late, because the memory is already used.
- A number at the end with no symbol, such as `"2a3"`, must be an error. A loop that only acts on symbols ignores it silently.

**How to say it in the interview:**

1. "I will confirm the format first. Does the count come before the character, do we write a count of 1, and can the text contain digits?"
2. "To encode, I scan once and close a run when the next character differs or the text ends."
3. "To decode, I read all the digits, then take one symbol. This is safe because the text has no digits."
4. "I collect the pieces in a list and join once. Encoding is linear in the text, and decoding is linear in the input plus the output."
5. "Now I will test the empty string, a run at the end, a run of ten, the same letter in two runs, and bad inputs. Then I will run a random round trip."
6. "If the text can hold digits, I would add a separator after the count. If it is too large for memory, I would process it in chunks."
