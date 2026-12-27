# Solution to u046: Word search along straight lines in eight directions

Let the grid have $R$ rows and $C$ columns, and let the word have $L$ characters.

**Clarifying questions:**

- Do you want a boolean or the list of start cells? I write a helper that supports both.
- Can the word read backward or upward? Yes, all eight directions count.
- May the line wrap around an edge or skip a cell? I assume no for the base problem.
- Is matching case-sensitive, and can the word be empty or longer than the grid?
- When a palindrome reads from both ends, do I list both start cells? I assume yes.

**Brute force:** From every cell that holds the first character, try each of the eight directions. Walk up to $L$ steps, and stop at a border or at the first mismatch. The time is $O(8 \cdot R \cdot C \cdot L)$ and the extra space is $O(1)$. This is the solution that the source expects, and it is usually the right one to write first.

```python
def exists(grid, word):
    rows, cols = len(grid), len(grid[0])
    steps = [(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b]

    def reads(r, c, dr, dc):
        for ch in word:
            if not (0 <= r < rows and 0 <= c < cols) or grid[r][c] != ch:
                return False
            r, c = r + dr, c + dc
        return True

    return any(
        reads(r, c, dr, dc)
        for r in range(rows) for c in range(cols) for dr, dc in steps
    )
```

**Optimal approach:** Once the start and the direction are fixed, the path has no choices left. The problem is therefore plain substring search on the lines of the grid.

1. Split the grid into its maximal lines for each of the eight directions. A line begins at a cell whose previous cell is off the grid. In one direction, every cell lies on exactly one line, so the lines hold $R \cdot C$ cells in total.
2. Run Knuth-Morris-Pratt (KMP) on each line. KMP keeps the length of the longest word prefix that ends at the current cell. After a mismatch it falls back to a shorter prefix, so it never reads a cell again.
3. A match that ends at position $i$ of a line starts at position $i - L + 1$. After a match, fall back one step, so that overlapping matches are found.

The helper yields starts one by one. The boolean version stops at the first one, and the list version removes repeats and sorts.

**Why it is optimal:** The method takes $O(R \cdot C + L)$ time, which is linear in the size of the input. For $L = 1$ and an absent character, any correct method must read every cell, because an unread cell could hold that character. For a longer word, any correct "no" must read at least one cell in each block of $L$ side-by-side cells, because an unread block could spell the word. That argument gives only $R \cdot \lfloor C / L \rfloor$ reads. I therefore claim worst-case linear time, and I do not claim that every single input needs $R \cdot C$ reads.

**Complexity:**

| Function | Time | Extra space |
|---|---|---|
| Brute force above | $O(8RCL)$ | $O(1)$ |
| `word_on_line` | $O(8RC + L)$ | $O(\max(R, C) + L)$ |
| `find_starts` with $S$ starts | $O(8RC + L + S \log S)$ | $O(\max(R, C) + L + S)$ |
| `word_on_line_with_gaps`, no limit | $O(8RC)$ | $O(\max(R, C))$ |
| `word_on_line_with_gaps`, with a limit | $O(8RCL)$ | $O(\max(R, C) + L)$ |
| `word_on_path` | $O(RC \cdot 4 \cdot 3^{L-2})$ for $L \ge 2$ | $O(L)$ |
| `find_words`, longest word $L$, total length $W$ | $O(8RCL + W)$ | $O(W)$ |

The gap functions that list starts also pay the sort and the list. The input checks add $O(RC)$ time to every function.

On a laptop, a $200 \times 200$ grid of `A` with the word of 199 `A`s and one `B` took between 1 and 2 seconds with a direct search. The KMP version took less than 0.1 seconds.

**Variants:**

1. **Turns allowed:** `word_on_path` needs depth-first search with backtracking, because each step now has several choices. The search marks a cell as used, tries the four neighbors, and frees the cell when it steps back. My version keeps an explicit stack, so a word of 3,000 characters does not hit Python's recursion limit. The source gives $O(R \cdot C \cdot 4^L)$, and the bound in the table is a little tighter because a path cannot step straight back.
2. **Extra letters, any gap:** Now the word must be a subsequence of the rest of the line. Read each line from its far end and match the word backward, taking each character as soon as it appears. This places the characters after the first one as far away as possible. Once they are all placed, every earlier cell that holds the first character is a start. One pass per line gives all starts.
3. **Extra letters, limited gap:** Greedy matching fails here. In `abb.c` with the word `abc` and a limit of 1, the first `b` is too far from `c`, but the second one works. Read the line from its far end and store, for each $j$, the closest position from which the suffix `word[j:]` can be read. The closest position leaves the smallest gap, so no other position is needed.

The source quotes $O(R \cdot C \cdot \max(R, C))$ for the gap variant. That is the cost of a separate two-pointer scan from every start cell. Scanning each whole line once removes the last factor.

**Follow-ups:**

1. **Turns:** The straight line has one path per start and direction, so it needs no visited set and no undo step. With turns, the number of paths can grow exponentially with $L$. A letter count check and starting from the rarer end of the word both cut the search in practice. Entry u047 covers this.
2. **Extra letters:** Use variant 2 when gaps are free and variant 3 when they are limited. I would first ask which one is meant, because `u_b_e_r` fits both readings.
3. **Many words:** Put the words in a trie, which stores shared prefixes once. From each cell and direction, walk down the trie until no word continues. `find_words` does this in $O(8RCL + W)$ time. An Aho-Corasick automaton (a trie with KMP-style fallback links) run on the lines removes the factor $L$ from the walk, and each reported match adds to the cost.
4. **Repeated letters:** A grid full of `A` with a word such as `AAAB` is slow for direct search, because nearly every walk goes almost to its end. KMP keeps the work per cell constant on average over the line.
5. **Large grid:** Reading upward gives the same answer as reading the reversed word downward. So I search for the word and for its reverse in four directions: right, down, down-right and down-left. Each column and each diagonal that is still open keeps one KMP state per pattern, and each new row advances those states. The memory is $O(C + L)$, and it does not depend on the number of rows.

**The source example that looks wrong:** The source says that `FGK` is found by starting at `F` and going down. The column under `F` reads `F`, `J`, so that is not true. The path `F`, `G`, `K` goes right and then down, which is a turn. The code printed on the same page also returns false when I trace it by hand. The answer is `False`, and the test says so. The author may have meant `BFJ` or `CGK`, but the source does not say.

**Pitfalls:**

- A negative index in Python reads from the other end of the list, so a missing lower bound check creates wrap-around matches.
- A depth-first search that picks a new direction at each step solves the variant with turns, which is a different problem.
- A one-character word matches in all eight directions, so the list of starts needs repeats removed.
- After a KMP match, setting the state to zero loses overlapping matches such as `ABA` in `ABABA`.
- With gaps, two equal characters of the word need two different cells.

**How to say it in the interview:**

1. "I will confirm the rules first: eight directions, no turns, no wrap-around, and a boolean result."
2. "A start and a direction fix the whole path, so I need no backtracking. I try eight directions from each cell in $O(R \cdot C \cdot L)$."
3. I write the direction list and the small `reads` helper, and I check the bounds before I read a cell.
4. "I will test a diagonal, a backward word, a single character, a word that needs a turn, and a word that would wrap around."
5. "If repeated letters make this slow, each line is a string, so KMP on all lines gives $O(R \cdot C + L)$."
6. "With turns I would switch to depth-first search with backtracking. With skipped letters I would match the word as a subsequence of each line."
