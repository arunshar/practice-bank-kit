# b078 solution: reverse word order and control the spacing

**Clarifying questions:**

- Which characters separate words? Is it only the space, or any whitespace?
- Should the first version collapse extra spaces and trim the ends?
- When I keep the spacing, does each gap stay in its place, or do the gaps reverse with the words? For `"a  bb ccc"` the two answers are `"ccc  bb a"` and `"ccc bb  a"`.
- Does the output count as extra space, and may I change the input as an array of characters?

**What the report says happened:** The candidate used two `reverse(begin, end)` passes in C++. The interviewer accepted this as passable and asked whether it matched the intent. My reading is that the two passes give mirrored gaps, so they do not keep each gap in its place when the gaps differ. Settle that meaning before you write code. The report's hints are to reverse the whole string and then each word, with `std::reverse` and a two-pointer scan.

**Brute force:** Scan from the left, and put each word in front of the answer so far. Each step copies the whole answer again. With $k$ words this takes $O(nk)$ time, which is $O(n^2)$ when the words are short. In Python the short form `" ".join([w for w in text.split(" ") if w][::-1])` is linear, but an interviewer may ask for the scan itself.

**Optimal approach:** Scan from the right end. Skip spaces, mark the end of a word, walk left to its start, and append the slice to the output. The last word is met first, so the words come out in the needed order. One join at the end adds the single spaces.

The key insight for the first follow-up is that gaps and words can come from two different scans. The gaps are needed from left to right, and the words are needed from right to left. A forward index copies spaces. When it reaches a word, a backward index supplies the next word from the right, and the forward index skips the old word. Both scans meet the same $k$ words, so the backward index cannot run out early.

Here is the trace for `"a  bb ccc"`.

| Forward index sees | Backward index supplies | Output so far |
|---|---|---|
| `a` | `ccc` | `"ccc"` |
| two spaces | nothing | `"ccc  "` |
| `bb` | `bb` | `"ccc  bb"` |
| one space | nothing | `"ccc  bb "` |
| `ccc` | `a` | `"ccc  bb a"` |

A second correct form of the first follow-up collects the words and the lengths of the space runs in two lists. It then joins the reversed words with the runs in their original order. It takes $O(n)$ time and $O(n)$ extra space, and it is easy to explain.

**Why two reversals work:** Cut the text into blocks $t_1 t_2 \ldots t_m$, where each block is a word or a run of spaces. Let $R(x)$ be the string $x$ written backward. Reversing the whole text gives $R(t_m) \ldots R(t_2) R(t_1)$. Reversing each word again turns $R(t_i)$ back into $t_i$. A run of spaces needs no second step, because $R(t_i) = t_i$ when all its characters are equal. The result is $t_m \ldots t_1$, so the words and the gaps are both in the opposite order.

**Why it is optimal:** Suppose a correct algorithm finishes without reading one character. Change that character to a different character that is not a space. The output holds exactly the non-space characters of the input, so the correct output has changed. The algorithm saw nothing new and still gives the old output, which is now wrong. A correct algorithm therefore reads all $n$ characters, which takes $\Omega(n)$ time. The scans meet this bound.

**Complexity:** `reverse_words` and `reverse_words_keep_gaps` take $O(n)$ time, because each index moves in one direction only. The method needs only a constant number of indices beyond the output. The Python code collects the output pieces in a list before the join, so its real memory use is $O(n)$, like the output itself. No function is recursive, so long inputs do not reach Python's recursion limit.

| Version | Time | Extra space |
|---|---|---|
| base rule, new string | $O(n)$ | output only (Python also holds a list of pieces) |
| fixed gaps, new string | $O(n)$ | output only (same note) |
| mirrored gaps, in place | $O(n)$ | $O(1)$ |
| base rule, in place | $O(n)$ | $O(1)$ |
| fixed gaps, saved lengths | $O(n)$ | $O(k)$ |
| fixed gaps, outer pairs | $O(nk)$ | $O(1)$ |

**Variants:**

1. **Mirrored gaps:** Reverse the whole array, and then reverse each word again. The first step puts words and gaps in the opposite order but spells every word backward. The second step repairs the letters. Each character moves at most twice, so the time is $O(n)$ and the extra space on an array is $O(1)$.
2. **Base rule in place:** Run the mirrored version first. Then move the words left with a write index, put one space between them, and pop the leftover tail one element at a time. The write index never passes the read index, so no unread character is lost. The time is $O(n)$ and the extra space is $O(1)$.

**Follow-ups:**

1. **Test your code:** Run these cases and say what each one checks: `""`, `"   "`, `"solo"`, `"   solo "`, `"one two"`, `"  hi   big world "` and `"a  bb ccc"`. The last one has two different gaps, so it separates the fixed rule from the mirrored rule. Then compare against a short `split`-based version on many random strings.
2. **Keep the spacing:** Use the two scans described above. State the chosen meaning aloud, because the classic trick of two reversals gives the mirrored meaning. The two meanings agree when the list of gap lengths reads the same in both directions.
3. **Less memory:** The answer depends on what counts as extra space.
   - **Read-only input and a separate output:** The two scans already need only $O(1)$ extra space beyond the output.
   - **In place, linear time:** `keep_gaps_in_place_linear` saves the $k + 1$ gap lengths. It mirrors the array and compacts the words with single spaces. It then moves the words right, starting with the last one, and writes the saved gaps between them. The time is $O(n)$ and the extra space is $O(k)$ integers. This is far below $n$ for long words, but $k$ can reach about $n/2$ when every word has one letter.
   - **In place, constant space:** `keep_gaps_in_place` swaps the outermost two words and moves inward. Equal lengths allow a direct swap. For different lengths, write the block as $A\,M\,B$. Reversing the whole block and then each of the three parts gives $B\,M\,A$, and the middle $M$ keeps its order. Each swap costs at most a constant times the length of the block, so the time is $O(nk)$. Many `a` words followed by equally many `bb` words reach quadratic time. I have not shown that constant space needs this much time, so I would present it as a trade-off.
4. **Defend the answer:** Give the table under **Complexity:**. For the mirrored version, use the block argument under **Why two reversals work:**. Each character is moved at most twice, once in each pass. For the outer pairs, each step puts two words in their final places and leaves every gap length unchanged.
5. **Other separators:** Replace the comparison with a function `is_separator(ch)`. In the version with two scans, copy the separator character itself, so a tab stays a tab in its place. If punctuation separates words, the interviewer must say whether it moves with a word. In `"Hi, you"` the comma is part of the word `Hi,` under the current rule.
6. **C++ and UTF-8:** A C++ string can change in place, so `std::reverse` on the whole string and on each word gives the mirrored version with $O(1)$ extra space. It works on bytes. The first reversal scrambles the bytes of a multi-byte character. The second one restores them, because all bytes of the character lie inside the same word. Every byte of a multi-byte UTF-8 character is 0x80 or higher, so it cannot be mistaken for the space byte 0x20. The file `solution.cpp` has the C++ versions, and `test_b078_cpp.py` compiles and tests them. The core is below.

```cpp
void mirror_gaps_in_place(std::string& s) {
    std::reverse(s.begin(), s.end());
    auto first = s.begin();
    while (first != s.end()) {
        if (*first == ' ') { ++first; continue; }
        auto last = std::find(first, s.end(), ' ');
        std::reverse(first, last);
        first = last;
    }
}
```
7. **A large file:** Open the file with two cursors. One reads blocks forward for the gaps, and the other reads blocks backward for the words. When a word is longer than a block, find its start first and then copy it forward block by block. The memory is a constant number of blocks. This needs a file that allows seeking. A stream that can be read only once is harder, because the first word of the output is the last word of the input. Only the leading spaces can be written before the stream ends, so the program must store what it has read, usually on disk.

**Pitfalls:**

- Giving the mirrored result when the interviewer wants each gap to stay in its place. Test with two gaps of different lengths, because `"ab  cd"` gives the same answer for both.
- Calling `text.split()` in Python. It splits on tabs, newlines and other whitespace, while this task separates on the space only.
- Calling `text.split(" ")` without a filter. Two spaces in a row create an empty word.
- Moving the left index by the old left length after a swap. The left slot now holds the word from the right, so the left index moves by the length of that word.
- Claiming $O(1)$ extra space for code that converts a Python string to a list. That conversion alone costs $O(n)$.
- Hiding a copy in a slice such as `chars[a:b] = chars[a:b][::-1]`. The copy can have length $n$.
- Cutting the tail with `del chars[m:]` and claiming $O(1)$ extra space. CPython copies the removed references to a temporary buffer first, so a list with many extra spaces costs $O(n)$.
- Losing the first word because the backward scan stops only at a space. It must also stop at index 0.

**How to say it in the interview:**

1. "I will treat only the space as a separator, collapse extra spaces and trim the ends. Is that the rule you want?"
2. "I scan from the right, cut out each word, and join the words with single spaces. The time is linear, and I must read every character anyway."
3. "For the spacing follow-up, I want to confirm the meaning on a small example with a gap of two and a gap of one. I read it as each gap staying in its place."
4. "I then use two scans. The forward one copies the gaps, and the backward one supplies the words. Beyond the output I keep only a few indices."
5. "If you want it in place on a character array, two rounds of reversal give mirrored gaps with constant space. For fixed gaps I can save the gap lengths and stay linear, or swap outer pairs with constant space and quadratic worst-case time."
6. "I will test an empty string, only spaces, one word with outer spaces, and words with different lengths."
