# j010: BitFont bitmap renderer, solution

**Clarifying questions:**

- Is there any space between letters? The usual answer is no, so the grids touch.
- Do all grids share one height, and may their widths differ? The usual answer to both is yes.
- What should happen when the font lacks a letter of the text, or when the text holds a line break?
- Which form of Part 2 do you want, one line or a phrase that wraps at a width?
- In a compressed row, does the first run always mean off? It does, and a length of 0 is legal.
- How do I tell a raw font from a compressed one: by the face name or by another key?

**Brute force:** Make a blank canvas and copy every grid into it one cell at a time. This takes $O(H \cdot W)$ time for a picture with $H$ rows and $W$ columns, so it is already linear in the output. The slow part of a naive version is the wrapping. If you measure every possible prefix from the start for each line, a line with $k$ characters costs $O(k^2)$. The tests use the canvas and the prefix search as their independent check.

**Optimal approach:** Keep the data as `0` and `1` for as long as possible, and convert to symbols once at the end.

1. Part 1 checks the cells and the row lengths of a grid, and then translates each row with a two-entry table.
2. In Part 2, check each grid on its own first. Row $r$ of the word is row $r$ of the first grid, then row $r$ of the second grid, and so on. One string join per output row does this. Then call `render_character` on the joined grid.
3. In Part 3, the runs take turns. The run at position $i$ is off when $i$ is even and on when $i$ is odd. Write that pixel as many times as the length says. Then reuse Part 2 on the decoded grids.

The position rule handles a run of length 0 without a special case. In `"05"`, position 0 writes nothing and position 1 writes five on pixels.

For the phrase printer, keep one number, which is the width of the open line without a gap after its last grid. The next grid fits when `used + gap + width <= max_width`. If it does not fit, close the line and start a new one with `used = width`. The layout step returns plain strings, and the drawing step draws each string with the code of Part 2.

**Why it is optimal:** Any correct renderer must produce all output cells, which is $\Omega(H \cdot W)$ work when the output is a list of full rows. The code matches this, apart from the cost of reading the text and the grids. The greedy line break also gives the fewest lines. By induction, the greedy version has placed at least as many characters after each line as any other valid layout. Its next line starts at the same place or later, and any stretch of characters that fits on a line still fits after you remove characters from its front.

**Complexity:** Let $n$ be the text length, $F$ the number of cells in the grids that the text uses, and $P$ the number of cells in the picture. Each grid has at least one column here, so $P$ also covers the joins. For a compressed font, $F$ counts the encoded characters plus the decoded cells. In `read_word`, $F$ covers the whole font, and $W$ is the width of the picture.

| Function | Time | Extra space beyond the output |
|---|---|---|
| `render_character`, `encode_rle` | linear in the cells of the grid | $O(w)$ for row width $w$ |
| `decode_rle` | linear in the input plus the output | $O(w)$ |
| `render_word`, `render_word_rle`, `render_text` | $O(n + F + P)$ | $O(F + P)$ |
| `render_phrase`, `render_phrase_by_words` | $O(n + F + P)$ | $O(n + F + P)$ |
| `read_word` | $O(W \cdot F + P)$ worst case | $O(F + P)$ |

These functions hold the joined `0` and `1` rows for a moment before they convert them, so their extra space includes $P$.

**Variants:**

1. **Phrase printer:** This is the layout step above. Test a line that is exactly `max_width` wide and the same line with one column less. Most mistakes sit there.
2. **Letter spacing:** The gap stands only between two grids on the same line. It enters the width test for every grid except the first one on a line.
3. **Write a compressed font:** Group each row into runs of equal cells and write one code per run. Two details matter. A row that starts with an on pixel needs a leading `0`, because the first run is always off. A run longer than 35 cells is written as `z`, then `0`, then the rest. The empty run in the middle gives the turn back to the same pixel, so 36 off cells become `z01`.
4. **Breaks between words:** Treat a word as one wide block. It fits when `used + space + width <= max_width`. A word that does not fit goes to the character breaker, which returns one piece for a normal word and several for a long one.
5. **Picture back to text:** A greedy scan can pick the wrong character. With `i` as `1` and `r` as `100`, the picture `#..#` starts with a cell that matches `i`, but only `"ri"` explains the whole row. Let $ways(p)$ be the number of texts that explain the columns from $p$ to the end. Fill it from right to left, and add $ways$ of the next start for each grid that matches at $p$. Cap the count at 2, because the caller only needs to know zero, one or many. When $ways(0) = 1$, the stored choices on the path give the answer. The loop is iterative, so a long picture does not reach Python's recursion limit.

**Follow-ups:**

1. **One entry point:** `render_text` decides which kind of font it has and calls one of the two renderers. I keep the known face names in two sets, and any other face raises `ValueError`. An `encoding` key is a better signal, because a new face then needs no code change. My version lets that key win when it is present.
2. **Different heights:** I take the height from the first grid and add rows of `0` under a shorter one. Each added row is as wide as that grid, so the columns stay aligned. Indexing a missing row would raise an `IndexError`. A taller grid would lose its lower rows, so I raise an error there. I mention this guard even when the input promises equal heights.
3. **Missing letter or line break:** I raise `ValueError` and name the character. A replacement box is a fair alternative for a user interface. A line break is not special in my version, so it also needs a grid. In a phrase printer I would ask whether it should force a new line.
4. **Loading the font from a file:** I would write a separate parser that returns the same dictionary, so the renderer does not change. It would check for duplicate characters, unequal widths and heights, and unknown cells. Each error would name the line number.
5. **When compression saves space:** Every run of 1 to 35 cells costs one character. A row of 72 off cells needs only 5 characters, `z0z02`. The worst case is a row that starts with an on pixel and changes at every cell. It needs one character more than it has cells. Letters repeat rows often, so a count for equal neighboring rows would help next.
6. **A text that does not fit in memory:** I would make the phrase printer a generator. It reads characters, holds only the open line, and yields the rows of each finished line. The memory is then the font plus one line. A single unwrapped line is harder, because the first output row needs the whole text. That case needs a second pass over the text for each row.
7. **The repository form:** I run the existing tests before I change anything, and I write the failing test for the issue first. I then make the smallest fix and run the whole suite. With about 30 minutes for code, I finish and test one part before I start the next one, and I say which parts are open.

**Pitfalls:**

- Do not skip a run of length 0. If you skip its turn, every later run in that row has the wrong pixel.
- Do not use `<` in the width test. A grid that fills the line exactly still fits.
- Do not add a gap after the last grid of a line. That mistake wraps a line that fits exactly.
- Reset the width to the width of the new grid when a line closes. A reset to 0 loses that grid.
- A grid wider than the line needs an explicit error. Without one, some versions loop forever or draw past the limit.
- Do not pad a shorter grid with the width of another grid. The rows would then have different lengths.
- Check each grid before you join. Two grids with uneven rows can add up to joined rows of equal length, and the error then stays hidden.
- Do not print the rows inside the function. Return them, so that the tests and the next part can use them.
- `str.isdigit` accepts digits such as `²` and `٣`, so compare with a fixed set of codes.
- In tests, compare with an expected block of text through `splitlines()`. A wrong column then shows up in one row.

**How to say it in the interview:**

1. "I will first confirm that the glyphs touch, that they share one height, and what a missing letter should do."
2. "Part 1 maps each cell and rejects anything other than 0 and 1."
3. "For a word, I join the same row of every glyph while the data is still 0 and 1. Then I call Part 1 on the result."
4. "For a compressed row, the position of a run tells me its pixel. A run of 0 writes nothing, and the next position is already the other pixel."
5. "After decoding, Part 3 is Part 2 again, so I reuse the join."
6. "If you want the wrapping form, I separate layout from drawing and test the line that fits exactly."
7. "I will keep the expected picture as a block of text in the test and compare it row by row."
