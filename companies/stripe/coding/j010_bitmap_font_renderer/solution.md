# j010: BitFont bitmap renderer, solution

The source holds only a short summary, so this answer solves the version that question.md defines. The structure below should carry over to other glyph formats, because only the checks and the examples depend on the format.

**Clarifying questions:**

- What does a glyph look like in the input? It could be rows of text, numbers whose bits are cells, or a file.
- Do all glyphs share one height, and do they share one width?
- Is there a gap between characters, and does it count at the end of a line?
- Does the wrap width count characters or columns of cells? May a line break inside a word?
- What should happen with a character that has no glyph, or with a glyph wider than a line?
- Is a rectangular result with padding fine, or should short lines stay short?

**Brute force:** Make a blank canvas and copy every glyph into it one cell at a time. This takes $O(H \cdot W)$ time for an output with $H$ rows and $W$ columns, so it is already linear in the output. The slow part of a naive version is wrapping. If you measure every possible prefix from the start for each line, a line with $k$ characters costs $O(k^2)$. A naive decoder also compares each position with all $G$ glyphs. The tests use the canvas and the prefix search as their independent check.

**Optimal approach:** The output is built row by row, but the glyphs sit side by side. So row $r$ of the output is row $r$ of the first glyph, then a gap, then row $r$ of the second glyph, and so on. One string join per output row does this.

For wrapping, keep one number, which is the width of the open line without a gap after its last glyph. The next glyph fits when `used + gap + width <= max_width`. If it does not fit, close the line and start a new one with `used = width`. The layout step returns plain strings, and the drawing step draws each string with the code from Part 1. This split keeps both parts easy to test.

**Why it is optimal:** Any correct renderer must produce all output cells, which is $\Omega(H \cdot W)$ work when the output is a list of full rows. The code matches this, apart from the cost of checking the font and reading the text. The greedy line break also gives the fewest lines. By induction, the greedy version has placed at least as many characters after each line as any other valid layout. Its next line starts at the same place or later, and any stretch of characters that fits on a line still fits after you remove characters from its front.

**Complexity:** Let $n$ be the text length, $F$ the number of cells in the font, and $H \cdot W$ the output size.

| Function | Time | Extra space beyond the output |
|---|---|---|
| `render` | $O(F + n + H \cdot W)$ | $O(n + g)$ |
| `render_wrapped` | $O(F + n + H \cdot W)$ | $O(n + H \cdot W)$ |
| `decode` | $O(F + H \cdot W)$ on average, with hashing | $O(F)$ |
| `compress`, `decompress` | linear in the input plus the output | $O(H \cdot W + H)$ for `compress`, $O(W)$ for `decompress` |
| `render_word_wrapped` | $O(F + n + H \cdot W)$ | $O(n + H \cdot W)$ |
| `decode_mixed` | $O(W \cdot (F + G \cdot g \cdot h))$ worst case | $O(F + H \cdot W)$ |

Here $G$ is the number of glyphs, $g$ is the gap and $h$ is the glyph height. The `decompress` bound holds because a count can never pass 1,000,000 before the code stops. These bounds treat a glyph as having at least one row and one column, which the checks enforce.

**Variants:**

1. **Decoder:** Build the reverse lookup table, from the shape of a glyph to its characters. With one glyph width $w$, character $i$ starts at column $i(w + g)$. Cut out that slice, look it up, and check that the gap after it is blank. A bitmap of $m$ characters has $m(w+g) - g$ columns, so the width plus one gap must be a multiple of $w+g$. The decoder must read every cell. One text has only one drawing, so changing a cell of a valid bitmap must change the right answer to another text or to an error.
2. **Compressed bitmap:** Walk along each row and write a run when the next cell differs or the row ends. The cells are never digits, so a count and its cell cannot be confused. The `/` ends each row and does not merely separate rows. This keeps `[]` and `[""]` apart. The decompressor checks the size before it builds a run, so `999999999999#/` fails at once.
3. **Message in, message out:** These two functions only connect the earlier pieces. A replacement character loses information, because the decoder returns the replacement and not the original character.
4. **Breaks between words:** Treat a word as one wide block. It fits when `used + gap + space + gap + width <= max_width`. The formula has two gaps, because the space is a glyph with a gap on each side. A word that does not fit goes to the character breaker from Part 2, which returns one piece for a normal word and several for a long one.
5. **Decoder for mixed widths:** A greedy scan can pick the wrong glyph. With `i` as `#` and `r` as `#..`, the bitmap `#...#` starts with a cell that matches `i`, but only `"ri"` explains the whole line. Let $ways(p)$ be the number of texts that explain the columns from $p$ to the end. Fill it from right to left, and add $ways$ of the next start for each glyph that matches at $p$ and has a blank gap after it. Cap the count at 2, because the caller only needs to know zero, one or many. When $ways(0) = 1$, each start on the path has one valid glyph, so the stored choices give the answer. The loop is iterative, so a long line does not reach Python's recursion limit.

**Follow-ups:**

1. **Loading the font from a file:** I would write a separate `parse_font` function that returns the same mapping, so the renderer does not change. It would check for duplicate characters, missing rows, unequal widths and heights, and unknown cells. Each error would name the line number. An editor may strip trailing spaces, so I would use a visible character such as `.` for an empty cell.
2. **Decoding a wrapped bitmap:** With one glyph height $h$, the lines start every $h$ + `line_gap` rows, so I would cut the bitmap into lines first. With one glyph width $w$, a full line holds $\lfloor (W + g) / (w + g) \rfloor$ characters, and the columns after them must be blank. The last line is the hard part. If the font has a blank glyph for the space, padding looks the same as trailing spaces. The original text length would have to be stored, or the decoder would have to drop trailing spaces and say so.
3. **When compression saves space:** A run of $k$ cells costs one character plus the number of digits in $k$. Runs of 3 or more cells save space, runs of 2 break even, and single cells double in size. So the worst case is $2W + 1$ characters for a row with $W$ cells, when the cells alternate. The best case is a row of one run, which needs only the digits of $W$ and two more characters. Letters repeat rows often, so an extra count for equal neighboring rows would help next.
4. **A text that does not fit in memory:** I would make the wrapped renderer a generator. It reads characters, holds only the open line, and yields the rows of each finished line. The memory is then one line of text plus one row. A single unwrapped line is harder, because the first output row needs the whole text. That case needs a second pass over the text for each row, or one temporary file per row.
5. **Speed:** I would store each glyph row as an integer whose bits are the cells. Placing a glyph becomes a shift and an OR, and comparing a row becomes one integer comparison. I would also cache the checked font, because the current code checks it on every call. I would measure first, since string joins are already fast in Python.
6. **First tests:** I would start with one character, two characters with a gap, and empty text. Then I would test a line that fits exactly and the same line with one column less. A missing glyph and a glyph wider than the line come next. Finally, I would check that decoding a rendered text returns the text.

**Pitfalls:**

- Do not add the gap after the last glyph of a line. That mistake wraps a line that fits exactly.
- Remember to reset the width to the width of the new glyph when a line closes. A reset to 0 loses that glyph.
- A glyph wider than the line needs an explicit error. Without one, some versions loop forever or draw past the limit.
- Do not build rows with `[[]] * height`, because every row is then the same list object.
- Do not print the rows inside the function. Return them, so that the tests and the next part can use them.
- A decoder that ignores the gap columns accepts damaged input.
- `str.isdigit` accepts digits such as `²` and `٣`, so compare with `0` to `9`.

**How to say it in the interview:**

1. "I will first agree on the glyph format, the gap, the unit of the wrap width and the missing-character rule."
2. "Each output row joins the same row of every glyph. I will write Part 1 that way and run a two-letter example."
3. "For wrapping, I separate layout from drawing. Layout returns the lines as strings, and drawing reuses Part 1."
4. "I will test the exact fit and one column less, because the gap makes an off-by-one mistake likely."
5. "For the decoder, I turn the font into a table from shape to character, cut the bitmap into slices and check the gaps."
6. "For compression, I write runs per row with an end mark. Then a round-trip test covers the encoder and the decoder together."
