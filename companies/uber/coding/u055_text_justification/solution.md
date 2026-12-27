# u055 solution: Text justification

**Clarifying questions:**

- Is the last line left-justified, and does it still need padding to the full width?
- Which gaps receive the extra spaces when they do not divide evenly?
- Is every word promised to fit in the width? If not, should I cut the word or raise an error?
- Can the list be empty, and can it hold empty words?
- Should I return a list of lines, or read the input text and print the result?
- Does the width count characters or columns on the screen? The two differ for Chinese text.

**Brute force:** For each line, join the first word, then the first two words, and so on, and measure each text. Keep the longest text that fits. Then add spaces one at a time to the gaps from left to right until the line is full. Each word causes at most two joins of $O(W)$ characters, where $W$ is the width and $n$ is the number of words. Packing therefore costs $O(nW)$. Rebuilding or re-measuring a line after each added space costs $O(W^2)$ per line. The test file uses a slow method of this kind as its check.

**Optimal approach:** Split the work into two steps that do not affect each other.

1. **Choose the words of the line:** Keep `letters`, the total length of the words on the line. A line of $k$ words has $k - 1$ gaps, so adding one more word needs at least $k$ spaces. The next word fits when `letters + len(word) + k <= width`. No text is built in this step.
2. **Place the spaces:** The line has `width - letters` spaces to share among $k - 1$ gaps. Let `each, extra = divmod(width - letters, k - 1)`. Every gap gets `each` spaces, and the first `extra` gaps get one more.

The key insight is that `letters` holds only the letters and leaves the spaces out. The same number then answers both questions: whether the next word fits, and how many spaces must be shared.

Two kinds of line skip step 2. The last line is joined with single spaces and padded on the right. A line with one word is only padded on the right, which also avoids a division by zero.

Here is the trace for example 1, with width 16.

| Line | `letters` | Test for the next word | Spaces and gaps | `each`, `extra` | Result |
|---|---|---|---|---|---|
| This, is, an | 8 | `8 + 7 + 3 = 18`, so "example" does not fit | 8 in 2 gaps | 4, 0 | `This    is    an` |
| example, of, text | 13 | `13 + 14 + 3 = 30`, so "justification." does not fit | 3 in 2 gaps | 1, 1 | `example  of text` |
| justification. | 14 | there are no more words | last line | not used | `justification.` and 2 spaces |

The wrapper `format_text` reads the width from the first line, splits the rest into words and joins the result with newlines. It adds no new idea, so write it last.

**Why it is optimal:** Suppose the answer has $L$ lines. The function must write $L \cdot W$ characters, so any solution that builds this output needs $\Omega(LW)$ time. Every letter of the input appears in the output, so reading the input costs no more than that. The method above takes $O(LW)$ time and meets the bound.

The output size is also close to the input size. Let $N \ge 1$ be the total number of letters. A line followed by the first word of the next line does not fit in $W$ characters. So $W$ is at most the single-spaced length of a line plus the length of the next line's first word. Add this up over the first $L - 1$ lines. The letters count at most twice and the gaps number fewer than $n$, so $(L - 1)W < 2N + n \le 3N$. The running time is therefore $O(N + W)$.

**Complexity:** The time is $O(LW)$, which is also $O(N + W)$. The output takes $L \cdot W$ characters. Beyond the output, the function holds one line at a time, which is $O(W)$ space.

**Variants:**

1. **Words longer than the width:** `justify_breaking` cuts each word at positions $0, W, 2W, \dots$ and then calls `justify`. A full piece cannot share its line, because another word would need at least two more characters. A step of $W$ in `range` never creates an empty piece, even when the word length is a multiple of $W$. The time stays $O(N + W)$. If the interviewer wants a hyphen, each piece before the last holds $W - 1$ letters and the hyphen, so the width must be at least 2.
2. **A page with alignments and a border:** `layout_page` uses the same packing step for every paragraph and changes only the padding step. This is the benefit of keeping the two steps apart. Centering computes the left padding as `spare // 2`, so an odd space goes on the right. Python's `str.center` is not safe here, because the side it picks for the odd space depends on the width. The time is linear in the size of the page.
3. **Words that arrive one at a time:** `justify_stream` holds one unfinished line. It can release that line only when it sees a word that does not fit, because only then is it certain that the line is not the last one. When the words end, the held line is the last line and is left-justified. The memory is $O(W)$, and each line is released after reading one word beyond it.
4. **Even-looking line breaks:** `balanced_lines` uses dynamic programming over suffixes. Let `best[i]` be the smallest cost of laying out the words from position $i$ to the end. Try every first line `words[i:j]` that fits, and take the smallest value of its cost plus `best[j]`. This is correct because the cost after position $j$ does not depend on the earlier breaks. A line of $k$ words needs at least $2k - 1$ characters, so $k \le (W + 1)/2$. The time is $O(nW)$ in the worst case plus the output, and the tables use $O(n)$ space. The code fills the table from the end with a loop, so it does not depend on Python's recursion limit.

**Follow-ups:**

1. **Fewest lines:** Yes. Compare the greedy layout with any other valid layout. I claim that greedy line $i$ never starts earlier in the text than line $i$ of the other layout. Both first lines start at the first word. Suppose the claim holds for line $i$. The other layout's line $i$ starts at the same word or earlier, so it cannot reach past the greedy end. Greedy line $i + 1$ therefore starts at the same word or later. The greedy layout runs out of words no later than the other one, so it uses no more lines. It does not give the most even look, and variant 4 shows a case where the squared cost differs.
2. **Testing without a second solution:** I would check properties of the output on random input. Each line has exactly the given width. Splitting the lines on spaces gives back the original words. Every line starts with a word, and a normal line with several words also ends with one. The first word of each line would not have fit on the line before it. In a normal line, the gaps never grow from left to right, and the widest and narrowest gaps differ by at most one. The last line has single spaces and then padding. For a valid input, these checks fix the whole answer, so together they work as a complete checker.
3. **Other scripts:** `len` counts code points, and a screen shows columns. Many Chinese characters take two columns, a combining accent takes none, and one emoji can use several code points. I would pass in a function `measure(word)` and use it in both steps in place of `len`. The padding must then be computed as `width - used`, because `ljust` also counts code points. The standard library has `unicodedata.east_asian_width` for the wide characters. Up to Python 3.14, it has no function that splits text into the units a reader sees, so emoji sequences need another library. Check the `unicodedata` page of a newer version before you repeat this.
4. **Many widths for one text:** Build prefix sums once, where `P[j]` is the number of letters in the first `j` words, and set `Q[j] = P[j] + j`. A line from word `i` can end before word `j` when `Q[j] - Q[i] <= width + 1`. Since `Q` increases, a binary search finds the end of each line. Counting the lines then takes $O(L \log n)$ time per width after $O(n)$ preparation, given the word lengths. Only the lines on the screen need real text.
5. **Time in the phone screen:** I would aim to finish this problem in about 20 minutes, because the second problem needs a similar share. I would write packing and padding as two short steps, since the padding rules are the part most likely to be changed. Then I would run four cases aloud: an exact fit, a single word in the middle, a last line with several words, and an uneven split. One reported candidate finished both problems early and was still rejected, and the report gives no reason. With minutes left, I would state the complexity, name the inputs that I reject, and ask the interviewer which extension they want to discuss. Long words and streaming input are two good offers.

**Pitfalls:**

- The fit test needs one space for each word already on the line. Counting $k - 1$ spaces lets a line grow one character too wide.
- An exact fit is allowed, so the test uses `<=`.
- A line with one word has no gaps, and the division would fail without a separate case.
- The last line needs padding on the right. Forgetting it gives a line that is too short.
- The last line is found by position. Checking whether a line is short does not work, because a full line can also be the last one.
- Gaps on the left get the extra spaces. Giving them all to the first gap is wrong when `extra` is 2 or more, and example 5 catches this.
- Stripping the output lines, or comparing them after a strip, hides missing padding at the end of a line.
- `int()` accepts text such as `1_6`, so `format_text` checks the digits itself.
- Building the line with repeated `+=` can copy the text again and again. `join` avoids that.

**How to say it in the interview:**

1. "I will confirm the rules first: pack as many words as fit, give extra spaces to the left gaps, and left-justify the last line and single-word lines."
2. "I split this into two steps. One step chooses the words for a line, and the other step places the spaces."
3. "I track only the number of letters. The next word fits if letters, its length and one space for each word on the line stay within the width."
4. "The spaces left are the width minus the letters. A divmod by the number of gaps gives the base size and the count of gaps with one extra space."
5. "I will trace a line with an uneven split, a single word in the middle, and an exact fit."
6. "The time is linear in the output size. That is the best possible, because every output character must be written."
