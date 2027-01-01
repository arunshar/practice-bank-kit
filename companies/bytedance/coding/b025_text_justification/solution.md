# b025 solution: newspaper page layout with a border

**Clarifying questions:**

- Does the flag `left` mean that the text sits on the left, or that the spaces go on the left?
- Does the width include the two border characters?
- Is there a blank row between paragraphs, and can two paragraphs share a line?
- Can a word be longer than the width? If it can, should I cut the word or raise an error?
- Can a paragraph be empty, and what should the page look like with no paragraphs?

**Brute force:** For each line, join the first word, then the first two words, and so on, and measure each text. Keep the longest text that fits. Then add spaces one at a time on the padded side until the line is full. Let $n$ be the number of words, $W$ the width and $R$ the number of text rows. Each word causes at most two joins of $O(W)$ characters, so packing costs $O(nW)$. Adding one space at a time copies the line each time, which costs up to $O(W^2)$ per row. The total is $O(nW + RW^2)$, plus $O(P)$ for $P$ paragraphs. The test file uses a slow method of this kind as its check.

**Optimal approach:** Split the work into two steps that do not affect each other, and put the border around the result.

1. **Choose the words of the line:** Keep `letters`, the total length of the words on the line. A line of $k$ words has $k - 1$ gaps, so adding one more word needs at least $k$ spaces. The next word fits when `letters + len(word) + k <= width`. No text is built in this step. The source suggests a helper `pack_words(words, width)` for it, and `_pack` in `solution.py` plays that role.
2. **Pad the line:** Join the words with single spaces. Use `ljust(width)` for a left paragraph and `rjust(width)` for a right paragraph.
3. **Add the border:** Write `*` before and after each line, and put a row of $W + 2$ stars at the top and the bottom.

The key insight is that the flag has no effect on which words share a line. It changes only the padding, so one packing step serves every paragraph and every variant.

Here is the trace for example 1, with width 9.

| Paragraph | `letters` | Test for the next word | Flag | Row |
|---|---|---|---|---|
| 1: maps, help | 8 | `8 + 2 + 2 = 12`, so "us" does not fit | left | `*maps help*` |
| 1: us | 2 | there are no more words | left | `*us       *` |
| 2: find, the | 7 | `7 + 3 + 2 = 12`, so "way" does not fit | right | `* find the*` |
| 2: way, home | 7 | there are no more words | right | `* way home*` |

**Why it is optimal:** The page has $R + 2$ rows of $W + 2$ characters, and any solution that returns it must write them all. It must also read every letter and look at each of the $P$ paragraphs. Every letter appears on the page. The method does $O((R + 2)(W + 2) + P)$ work, which matches these bounds.

**Complexity:** The time is $O(RW + W + P)$. The output takes $(R + 2)(W + 2)$ characters. Beyond the output, the function holds the lines of one paragraph at a time.

**Variants:**

1. **Flush on both sides:** `justify` uses the same packing step. The line has `width - letters` spaces to share among $k - 1$ gaps. Let `each, extra = divmod(width - letters, k - 1)`. Every gap gets `each` spaces, and the first `extra` gaps get one more. The last line is joined with single spaces and padded on the right. A line with one word is only padded on the right, which also avoids a division by zero. For `["maps", "help", "us", "find", "the", "way", "home"]` with width 15, the first line has 10 letters. It shares 5 spaces over 2 gaps, which gives `maps   help  us`. Let $L$ be the number of lines and $N$ the number of letters, with $N \ge 1$. A line followed by the first word of the next line does not fit in $W$ characters. Add this up over the first $L - 1$ lines. The letters count at most twice and the gaps number fewer than $n$, so $(L - 1)W < 2N + n \le 3N$. The time is $O(LW)$, which is also $O(N + W)$.
2. **Words longer than the width:** `justify_breaking` cuts each word at positions $0, W, 2W, \dots$ and then calls `justify`. A full piece cannot share its line, because another word would need at least two more characters. A step of $W$ in `range` never creates an empty piece, even when the word length is a multiple of $W$. The time stays $O(N + W)$. If the interviewer wants a hyphen, each piece before the last holds $W - 1$ letters and the hyphen, so the width must be at least 2.
3. **More alignments on the page:** `layout_page` keeps the packing step and adds two padding rules. Centering computes the left padding as `spare // 2`, so an odd space goes on the right. Python's `str.center` is not safe here, because the side it picks for the odd space depends on the width. A justified paragraph calls `justify`.
4. **Words that arrive one at a time:** `justify_stream` holds one unfinished line. It can release that line only when it sees a word that does not fit, because only then is it certain that the line is not the last one. When the words end, the held line is the last line and is left-justified. The memory is $O(W)$, and each line is released after reading one word beyond it.
5. **Even-looking line breaks:** `balanced_lines` uses dynamic programming over suffixes. Let `best[i]` be the smallest cost of laying out the words from position $i$ to the end. Try every first line `words[i:j]` that fits, and take the smallest value of its cost plus `best[j]`. This is correct because the cost after position $j$ does not depend on the earlier breaks. A line of $k$ words needs at least $2k - 1$ characters, so $k \le (W + 1)/2$. The time is $O(nW)$ in the worst case plus the output, and the tables use $O(n)$ space. The code fills the table from the end with a loop, so it does not depend on Python's recursion limit.

**Follow-ups:**

1. **Fewest lines:** Yes, within one paragraph. Compare the greedy layout with any other valid layout. I claim that greedy line $i$ never starts earlier in the text than line $i$ of the other layout. Both first lines start at the first word. Suppose the claim holds for line $i$. The other layout's line $i$ starts at the same word or earlier, so it cannot reach past the greedy end. Greedy line $i + 1$ therefore starts at the same word or later. The greedy layout runs out of words no later than the other one, so it uses no more lines. It does not give the most even look, and variant 5 shows a case where the squared cost differs.
2. **Testing without a second solution:** I would check properties of the output on random input. For the page, the first and last rows hold $W + 2$ stars, and every other row is a line of $W$ characters between two stars. Each line holds one or more words of a single paragraph, with single spaces between them. Its padding is all on the right for a left paragraph and all on the left for a right paragraph. The lines together hold every word in order. No line can take the first word of the next line of the same paragraph. For the lines of variant 1, each line has exactly the given width. Splitting the lines on spaces gives back the original words. Every line starts with a word, and a normal line with several words also ends with one. The first word of each line would not have fit on the line before it. In a normal line, the gaps never grow from left to right, and the widest and narrowest gaps differ by at most one. The last line has single spaces and then padding. For a valid input, these checks fix the whole answer, so together they work as a complete checker.
3. **Other scripts:** `len` counts code points, and a screen shows columns. Many Chinese characters take two columns, a combining accent takes none, and one emoji can use several code points. I would pass in a function `measure(word)` and use it in both steps in place of `len`. The padding must then be computed as `width - used`, because `ljust` also counts code points. The standard library has `unicodedata.east_asian_width` for the wide characters. Up to Python 3.14, it has no function that splits text into the units a reader sees, so emoji sequences need another library. Check the `unicodedata` page of a newer version before you repeat this.
4. **Many widths for one text:** Build prefix sums once, where `P[j]` is the number of letters in the first `j` words, and set `Q[j] = P[j] + j`. A line from word `i` can end before word `j` when `Q[j] - Q[i] <= width + 1`. Since `Q` increases, a binary search finds the end of each line. Counting the lines then takes $O(L \log n)$ time per width after $O(n)$ preparation, given the word lengths. Only the lines on the screen need real text.
5. **Time in the assessment:** This was question 4 of 4, so about 15 to 20 minutes remain at best. I would read the whole statement first and list its rules. I would write packing and padding as two short pieces and test the packing alone. Before submitting, I would run four cases: a line that fits exactly, a word of the full width, an empty paragraph, and flags that change between paragraphs. The other three problems need time too, so I would leave extra variants out.

**Pitfalls:**

- The fit test needs one space for each word already on the line. Counting $k - 1$ spaces lets a line grow one character too wide.
- An exact fit is allowed, so the test uses `<=`.
- The flag is easy to read backwards. A right paragraph has its spaces on the left.
- Each paragraph needs its own packing run. Joining all the words first lets two paragraphs share a line.
- The border adds 2 to every row. A top row of only `width` stars is wrong.
- In variant 1, a line with one word has no gaps, and the division would fail without a separate case.
- In variant 1, the last line is found by position. Checking whether a line is short does not work, because a full line can also be the last one.
- Building a line with repeated `+=` can copy the text again and again. `join` avoids that.

**How to say it in the interview:**

1. "I will confirm the rules first: pack as many words as fit, start each paragraph on a new line, and let the flag name the side where the text sits."
2. "I split this into two steps. One step chooses the words for a line, and the flag only affects the padding step."
3. "I track only the number of letters. The next word fits if letters, its length and one space for each word on the line stay within the width."
4. "Each line is padded with `ljust` or `rjust`, and then I add a star on both sides and a star row at the top and bottom."
5. "I will trace an exact fit, a word of the full width, and flags that change between paragraphs."
6. "The time is linear in the size of the page, plus the number of paragraphs. That matches the cost of writing the output."

**Notes on the source:** The report tags the whole assessment with simulation, sliding window, greedy and string processing. Its summary calls the third problem a relay between charging stations, while the problem text describes drones. That difference does not affect this question.
