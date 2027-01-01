# g139: Count the lines of a document at a fixed width

**Clarifying questions:**

- Does a newline at the very end open one more empty line? I assume yes, because the rule says that it always starts a new line.
- What is the answer for an empty text? I return 1.
- Can a word be longer than the width? If so, should I cut it or report an error?
- Do spaces at the start of a line count? I assume no, because whitespace only separates words.
- Do you want the count only, or the lines themselves?
- Does every character have the same width? The source says yes.

Below, $T$ is the number of characters in the text and $W$ is the width.

**Brute force:** Build each line as a string. For every word, join it to the current line, measure the result, and keep it if it fits. Each word can copy a line of up to $W$ characters, so $n$ words cost $O(T + nW)$ time. The lines also take $O(T)$ space. The tests use this version as the reference.

**Optimal approach:** The text of a line is not needed, only its length. I go through the characters once and keep three numbers:

- `lines` is the number of lines so far, with the current one. It starts at 1.
- `used` is the length of the current line.
- `word` is the length of the word that is being read.

When a word ends, there are three cases:

1. The line is empty, so the word goes there without a space.
2. The line has text, and `used + 1 + word <= width`. The word joins the line after one space.
3. Otherwise the word starts a new line.

A newline first ends the current word. Then it adds one line and sets `used` to 0. At the end of the text, the last word must still be placed.

This short version uses Python's own splitting. It is the one to write first:

```python
def count_lines(text, width):
    lines = 0
    for paragraph in text.split("\n"):
        lines += 1
        used = 0
        for word in paragraph.split():
            if used and used + 1 + len(word) <= width:
                used += 1 + len(word)
            else:
                lines += 1 if used else 0
                used = len(word)
    return lines
```

`solution.py` reads single characters, so it needs no lists. The same code then also handles a text that arrives in pieces.

Here is the trace for the example of the source, with width 10.

| Word or newline | `used` before | Test | `lines` | `used` after |
|---|---|---|---|---|
| `Hello` | 0 | the line is empty | 1 | 5 |
| `world` | 5 | 5 + 1 + 5 = 11 does not fit | 2 | 5 |
| newline | 5 | always a new line | 3 | 0 |
| `Foo` | 0 | the line is empty | 3 | 3 |
| `bar` | 3 | 3 + 1 + 3 = 7 fits | 3 | 7 |
| `baz` | 7 | 7 + 1 + 3 = 11 does not fit | 4 | 3 |
| `qux` | 3 | 3 + 1 + 3 = 7 fits | 4 | 7 |

**Why it is optimal:** Any correct program must read every character in the worst case. Take a text of $T$ newlines, whose answer is $T + 1$. Changing any one of them to a space lowers the answer by 1, so a program that skips a character can be wrong. The scan takes $O(T)$ time and matches this bound. Follow-up 1 shows that filling each line also gives the fewest lines.

**Complexity:**

| Function | Time | Extra space |
|---|---|---|
| `count_lines`, `LineCounter.feed` | $O(T)$ | $O(1)$ |
| `LineCounter.total` | $O(1)$ | $O(1)$ |
| Short version above | $O(T)$ | $O(T)$ for the split text |
| `render_lines` | $O(T)$ | $O(T)$ with the output |
| `least_ragged_lines` for $n$ words | $O(T + nW)$ | $O(T)$ with the output |

**Variants:**

1. **Return the lines:** Keep the list of words of the current line and join them when the line ends. Joining once per line keeps the time linear. An empty paragraph adds an empty string.
2. **Words that are too long:** A word of length $w > W$ starts on a new line. It fills $\lfloor (w-1)/W \rfloor$ lines completely, and its last part has $(w-1) \bmod W + 1$ characters. The next word may join that last part. Subtracting 1 first matters when $w$ is a multiple of $W$, because the last part then fills its line.
3. **Even lines:** The page says that filling each line, as in LC 68, is the expected answer. It advises naming this version (Knuth's way to wrap text) only when the interviewer asks for lines of similar length. Filling each line gives the fewest lines, but it can leave one line almost empty. This version uses dynamic programming for each paragraph. Let `best[i]` be the smallest sum for the words from position `i` to the end. Try every first line `words[i:j]` that fits, and add `best[j]` to its penalty. A line of $k$ words has at least $2k - 1$ characters, so at most $(W+1)/2$ words fit on a line from each start. For `aaa bb cc ddddd` and width 6, filling the lines leaves 0 and 4 unused characters on the first two lines, which costs 16. The even layout leaves 3 and 1, which costs 10.
4. **Text in pieces:** The three numbers are the whole state, so they can wait between two pieces. `total()` computes what would happen if the open word ended now, and it does not change the state.

**Follow-ups:**

1. **Fewest lines:** The greedy layout has the fewest lines. To see this, compare it with any other valid layout of one paragraph. I claim that greedy line $i$ never starts earlier in the text than line $i$ of the other layout.
   - Both first lines start at the first word.
   - Suppose the claim holds for line $i$. The other line starts at the same word or earlier, so it cannot reach past the end of the greedy line. The next greedy line therefore starts at the same word or later.
   - The greedy layout runs out of words no later than the other one. The paragraphs are independent, because a newline always starts a new line.
2. **Many widths:** Compute the word lengths of each paragraph once, and add them up into prefix sums. Let `Q[j]` be the number of letters in the first `j` words plus `j`. The words `i` to `j - 1` fit on one line exactly when `Q[j] - Q[i] <= width + 1`. `Q` only grows, so a binary search finds the end of each line. For $L$ lines and $n$ words, one width then costs $O(L \log n)$. This helps when lines hold many words.
3. **One edit:** Keep the line count of each paragraph, and wrap only the paragraph that changed. Inside a long paragraph, start at the line before the edit, because a shorter word may now fit there. Stop as soon as a line after the edit starts at the same word as in the old layout. A tree with sums over the paragraphs gives the new total in $O(\log p)$ time for $p$ paragraphs.
4. **Pages:** For $L$ lines and 50 lines per page, the number of pages is $\lceil L/50 \rceil$. In integer arithmetic this is `(lines + 49) // 50`. If a page must not end inside a paragraph, the pages have to be filled one paragraph at a time.
5. **Different widths:** Replace `len(word)` by a function that adds up the widths of the characters, and use the real width of a space in place of 1. The rest stays the same. Python's `len` counts code points. A combining accent is one code point without a width of its own, and many Chinese characters take two columns.

**Pitfalls:**

- The test needs the space between two words. Without it, `"ab cd"` seems to fit a width of 4.
- Whitespace at the start of a line takes no room, so it must not be counted.
- `text.split()` on the whole text loses the newlines.
- `str.splitlines` drops the empty last line, and it also breaks at other characters, such as a form feed.
- The last word is easy to lose, because no whitespace follows it.
- A newline adds a line even when the current line is empty.
- Fonts, letter spacing and hyphenation are not part of the task. The page says that every character counts as one unit, so do not spend time on them.

**How to say it in the interview:**

1. "I will confirm two cases first. A newline at the end opens an empty line, and an empty text has one line. Is that what you want?"
2. "I split at newlines. Each part gets at least one line, and the parts do not affect each other."
3. "Inside a part, I only track the length of the current line. A word needs one more space, unless the line is empty."
4. "If it does not fit, I add a line, and the word starts there."
5. "I will trace your example. I get `Hello`, `world`, `Foo bar` and `baz qux`, so the answer is 4."
6. "The time is linear in the text. To return the lines, I keep the words of the current line and join them when the line is full."

**Time plan:** Settle the edge cases first, and then write the short version. The page advises practicing a splitter that gives the words and treats `\n` as a token of its own. It also expects that the interviewer may ask for the lines themselves, so leave about ten minutes for `render_lines`.
