# h003: Solution

**Clarifying questions:**

- Does `width` count the borders and the margin, or only the text? The source example has 55 characters between the borders.
- Which marks count as punctuation, and are they separate tokens?
- When a mark does not fit, does its word move down with it, or may the line overflow?
- Is the one-word rule a preference or a hard rule, and does it cover the last line?
- What should happen to a word that is longer than the line?
- Does a rule separate articles only, or every printed line?

**Brute force:** Try every set of line breaks. An article with $n$ tokens has $2^{n-1}$ sets, and checking one costs $O(C)$ for $C$ characters. The total is $O(2^{n-1} \cdot C)$. The test file uses this method as its reference.

**Optimal approach:**

1. **Turn the punctuation rule into units:** Join each word with the punctuation tokens that follow it. A break inside such a unit is exactly a break that would put a mark at the start of a line. After this step the wrap loop needs no special case.
2. **Fill lines greedily:** Add a unit while `used + 1 + len(unit) <= width`. Otherwise store the line and start a new one. Store the last line after the loop. This is `wrap_words`, and it is the part to finish in the first 12 minutes.
3. **Handle lone words:** The greedy fill can leave one word alone, and the source suggests pulling that word up when it fits. Under a strict limit that advice does nothing, because the greedy loop would already have taken the word. The working move goes the other way, and it brings a word down from the line above.
4. **Decide exactly with dynamic programming:** Let `best[i]` be the pair (one-word lines, lines) for the best wrap of the units from `i` on. Try each end `j` of the first line that fits. The cost is `best[j]` plus one line, plus one lone word when the line has a single unit. Compare the pairs in order, and let a longer first line win a tie. This is `wrap_article`.
5. **Draw the border last:** Build the rule string once. Each row is `"|" + (" " + text).ljust(width) + "|"`.

With little time left, a short repair pass replaces step 4. It walks up from the last line and borrows one word when a line is alone:

```python
rows = [...]  # each line as a list of units
for i in range(len(rows) - 1, 0, -1):
    if len(rows[i]) == 1 and len(rows[i - 1]) > 2:
        if len(rows[i - 1][-1]) + 1 + len(rows[i][0]) <= width:
            rows[i].insert(0, rows[i - 1].pop())
```

This pass is not exact. On `a b c d ee ff` with width 6, the greedy lines are `a b c`, `d ee` and `ff`. The pass refuses to borrow from `d ee`, because that would leave `d` alone. The exact answer `a b`, `c d`, `ee ff` moves a word on two lines. Say this limit aloud if you choose the short version.

**Why it is optimal:** The greedy fill uses the fewest lines. After $k$ lines it has placed at least as many units as any valid wrap has. This holds for $k = 0$. If it holds after $k$ lines, the greedy line $k+1$ starts at the same unit or later, and it can reach every unit that the other wrap reaches. So the greedy fill finishes no later. The dynamic program is exact because the cost of a wrap is the cost of its first line plus the cost of the rest, and the rest does not depend on how the first line was chosen. When the greedy fill has no lone word, both functions return the same lines. For time, any solution must read all $C$ characters, so `wrap_words` at $O(C)$ is optimal up to a constant factor. We claim no lower bound for the version with rule 4.

**Complexity:** Let an article have $C$ characters and $n$ units, let $w$ be the line limit, and let $R$ be the number of printed rows.

- `wrap_words` takes $O(C)$ time and space.
- `wrap_article` takes $O(C + n \cdot \min(n, w))$ time, because a line of $w$ characters holds at most $(w+1)/2$ units. Its tables take $O(n)$ space.
- Drawing takes $O(R \cdot w)$ time, which is the size of the output.

**Variants:**

- **Overflowing punctuation:** `wrap_overflow` skips the width test when the token is punctuation. The line can then pass the limit, so a fixed table border no longer lines up. That is the reason our table uses the other policy.
- **Book titles:** One column is the base table with titles as articles. For several columns, wrap every cell first, take the tallest cell as the row height, and fill short cells with blanks.
- **Boxed sentence:** Part 1 is one row between two rules, and Part 2 adds the wrap. Write the drawing as its own function in Part 1, so Part 2 changes only the text lines.
- **Fixed-width justification:** `justify` packs words greedily and shares the spare spaces with `divmod(width - letters, gaps)`. The first `extra` gaps get one more space. The last line is only padded. This function is adapted from the earlier bank entry on text justification.

**Follow-ups:**

1. **Several columns:** Wrap the article once to the column width. With $L$ lines, use `divmod(L, n_columns)`, and give the first `extra` columns one more line each. Then print line $k$ of every column on row $k$, with blanks where a column has ended. The text reads down each column. The tallest column has $\lceil L / n \rceil$ lines, and no split of $L$ lines into $n$ columns can have a shorter tallest column. If the page also has a maximum height, fill the columns to that height and start a new page.
2. **Different widths in one outer box:** First ask whether a width controls only the wrapping or also the visible cell. If it controls only the wrapping, wrap each block to its own width and pad all of them to the widest one. If it also controls the cell, 15 and 16 fit side by side above 32, because the inner border takes one character. Check that all rows have the same total width. Build each rule from the border positions of the row above and the row below, so the corner marks line up on both sides.
3. **A word longer than the limit:** We raise an error, because a break would violate the rule against splitting. A product would more likely cut the word into pieces of the line width, or cut it once and add an ellipsis. Agree on this before coding.
4. **Unicode text:** `len` counts code points, and the terminal shows columns. Many Chinese characters take two columns, and a combining accent takes none. Replace `len` and `ljust` with a display-width function. `unicodedata.east_asian_width` and `unicodedata.combining` cover the common cases, and emoji sequences need a dedicated library. Chinese text also has no spaces between words, so breaks need other rules.
5. **Very large articles:** The greedy fill needs only the current line, so it can read tokens from a stream and print rows as it goes. It must hold a unit until it sees that the next token is not punctuation. The exact version of rule 4 looks at the whole article. For a stream, keep a few finished lines in a buffer and repair only those, and say that the result is approximate.
6. **Testing:** Check properties that any correct output has. The tokens joined back give the input, every row has the same length, no line after the first starts with punctuation, and no line passes the limit. Then test an exact fit, a limit one smaller, a mark that does not fit, one word, an empty article and an empty list.

**Pitfalls:**

- Forgetting to store the last line after the loop is the most common bug here.
- The space before a new word counts toward the width, but the first word on a line has no space.
- A separator belongs between articles, so it must not follow the last one.
- The table text limit is `width - 2`. Wrapping to `width` pushes the right border out.
- Moving only the mark to the previous line can pass the limit. Decide on the policy before you write the loop.
- Several marks in a row, such as `, .`, must all stay with the same word.
- The source warns that interviewers often change the punctuation rule midway. Keep the rule in one place, which is the step that builds the units.
- A word and its mark can each fit alone and still be too long together.

**How to say it in the interview:**

1. "I will confirm three things first: what the width counts, which marks are punctuation, and what happens when a mark does not fit."
2. "I will keep wrapping and drawing in separate functions, so the border cannot break the wrap logic."
3. "I join each mark to the word before it. After that, the rule about line starts holds without any extra check."
4. "I fill each line as far as possible. That is linear in the text, and it gives the fewest lines."
5. "For lone words, I choose the breaks from the end of the article backward, and I minimize the number of one-word lines. If time is short, I borrow one word from the line above and explain where that falls short."
6. "Now I add the border, run your example at width 55, and test an exact fit, a mark that does not fit, and an empty article."
