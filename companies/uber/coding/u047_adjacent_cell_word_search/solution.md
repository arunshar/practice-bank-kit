# Solution u047: Word search through adjacent cells

**Clarifying questions:**

- How large are the board and the word? The search can take exponential time, so the limits matter. The two reports disagree, with at most 5 by 5 in one and 20 by 20 in the other.
- May a walk move diagonally or reuse a cell? In this problem it may do neither.
- Is matching case sensitive, and which characters can appear?
- Can the board or the word be empty? I raise `ValueError` for both.
- May I write marks into the board, or must it stay unchanged? I keep the marks in a separate set.
- Do you want only a yes or no answer, or also the walk?

**Brute force:** List every walk of $L$ distinct cells, spell each one, and compare it with the word. Let the board have $R$ rows and $C$ columns. There are $RC$ starting cells, at most 4 choices for the second cell, and at most 3 choices for each later cell. That gives at most $4RC \cdot 3^{L-2}$ walks for $L \ge 2$, and each comparison costs $O(L)$. The method explores all these walks even when the first letter is wrong.

**Optimal approach:** Use depth-first search with backtracking, and check each letter before you step onto a cell.

1. Start from each cell that holds the first letter.
2. Mark the current cell as used. Try its neighbors that are unused and hold the next letter.
3. Return `True` when the walk has $L$ cells.
4. When a cell has no neighbor left to try, remove its mark and step back.

The key insight is that a mark belongs to the current walk only. It means "this walk is standing on this cell". It does not mean "this cell was tried and is useless". A cell can fail in one walk and still be needed in another, so the code must undo each mark on the way back.

Two cheap checks cut the work, and neither changes the answer.

- **Letter counts:** A walk uses distinct cells. If the word needs more copies of a letter than the board holds, the answer is `False` without any search. This check also covers a word that is longer than the board.
- **Rarer end first:** A valid walk read backward is also valid. If the last letter is rarer on the board than the first, search for the reversed word, because fewer starting cells match.

**Trace of mark and unmark:** Take the board `["AAB","ACB"]` and the word `AACAB`. The neighbor order is up, left, right, down, and this trace searches the word forward, as `find_word_path` does.

| step | walk | event |
|---|---|---|
| 1 | `(0,0) (0,1) (1,1) (1,0)` | The walk spells `AACA`. |
| 2 | `(0,0) (0,1) (1,1)` | `(1,0)` has no unused `B` beside it, so remove its mark. |
| 3 | `(0,0) (0,1)` | `(1,1)` has no other unused `A`, so remove its mark. |
| 4 | `(0,0)` | `(0,1)` has no other `C`, so remove its mark. |
| 5 | `(0,0) (1,0) (1,1) (0,1) (0,2)` | The same cells are free again, and the walk spells `AACAB`. |

Without the unmarking, step 5 could not use `(1,0)`, `(1,1)` or `(0,1)`. The same rule protects the next starting cell. After a start fails completely, the set of marks is empty.

**Why it is optimal:** The search is correct because it tries every walk whose letters match a prefix of the word. It skips a step only when that step breaks a rule. I do not claim that $3^L$ is a tight lower bound. The general problem is NP-complete, so no polynomial-time algorithm exists unless P = NP.

- **It is in NP:** A given walk can be checked in $O(L)$ time.
- **It is NP-hard:** Finding a path that visits every vertex of a grid graph exactly once is a known NP-complete problem (Itai, Papadimitriou and Szwarcfiter, 1982). Put `A` on each vertex of the grid graph and `B` on every other cell. The word made of $n$ copies of `A`, where $n$ is the number of vertices, can be traced exactly when such a path exists.

A linear part is also needed. If the word is one letter and no cell holds it, an algorithm that skips a cell cannot rule out a match there. So it must read all $RC$ cells.

**Complexity:**

- **Time:** The worst case is $O(RC \cdot 3^{L})$. From one start there are at most $4 \cdot 3^{k-2}$ walks of $k$ cells, and the sum over $k \le L$ is $O(3^L)$. The letter check usually removes most branches.
- **Extra space:** The walk, its marks and the stack take $O(L)$. The letter counts take $O(D)$, where $D$ is the number of distinct characters on the board.

**Variants:**

- **Small limits:** With 25 cells and a word of 10 characters, there are at most $25 \cdot 4 \cdot 3^8 = 656{,}100$ complete walks. Plain backtracking is enough, and the two cheap checks are optional.
- **Large limits:** With 400 cells and a word of up to 400 characters, the worst-case bound is far too large to run. Boards with varied letters usually still finish quickly, because most steps fail the letter check. I would say this openly, add the two cheap checks, and ask whether a time limit is acceptable. A recursive version needs up to about 400 nested calls here, which fits under Python's default limit of 1000.
- **Return the walk:** `find_word_path` returns the current walk when it reaches length $L$. The code tries starts in row order and neighbors in the order up, left, right, down, which is increasing `(row, column)` order. So the first walk found is the smallest one. This function does not reverse the word, because reversal would change which walk is found first.

**Follow-ups:**

1. **Many words:** Running the single search once per word repeats the same prefix work. For `NOT`, `NOTE` and `NOTES`, it walks `N`, `O`, `T` three times. I put the words into a trie, which is a tree with one node per prefix, and run one search from each cell. A step is allowed only when the current trie node has a child for that letter. When the search reaches a node where a word ends, it records the word and clears the end mark, so each word is recorded once. When a node has no words left below it, the code deletes it, and later starts skip that prefix. Marking and unmarking stay exactly the same, because the reuse rule applies to one walk. With $S$ as the total length of the words and $M$ as the longest word that passes the letter-count check, the time is $O(RC + S + RC \cdot 3^{M})$. One search per word costs up to $O(RC \cdot \sum_w 3^{|w|})$. The trie takes $O(S)$ space.
2. **Diagonal steps:** I add the four corner neighbors to the neighbor function, and nothing else changes. Each later step then has up to 7 choices, so the bound becomes $O(RC \cdot 7^{L})$.
3. **Cell reuse allowed:** The history of the walk no longer matters, so the state is only (cell, position in the word). I keep the set of cells that can end a walk for the first $i$ letters, and build the next set from their neighbors. That takes $O(RC \cdot L)$ time and $O(RC)$ space. This contrast shows that the reuse rule makes the original problem hard.
4. **Bad input:** Boards with many equal letters are slow, for example a large board of `A` with a few other letters, and a word that starts with many `A`s and fails near its end. The letter counts and the reversal help on some of these inputs. They cannot remove the exponential worst case. A result cache keyed by (cell, index) would be wrong, because the answer also depends on which cells are used. In a product I would set limits on word length or on search time.
5. **Very long words:** Python's default recursion limit is 1000, so a recursive version fails on a long match. My version keeps its own stack of neighbor iterators, and a test traces a 1600-character word. A recursive C++ or Java version has the same weakness, because a very long walk can overflow the thread's stack.
6. **Shared board:** A common version writes a marker such as `#` into the board and restores the letter afterwards. That saves the set of marks, but another thread can then read a marker where a letter should be. The marker must also be a character that the input cannot contain. My version keeps the marks in a local set and only reads the board, so parallel searches do not affect each other.

**Pitfalls:**

- Forgetting to remove the mark on a failed branch gives false negatives, as Example 9 shows in `find_word_path`.
- Removing marks only on failure leaves the caller's board changed when you mark in place and return early on success.
- A row or column index of -1 silently reads the last row or column of a Python list. Check the bounds before you read the cell.
- Checking neighbors before checking for a complete word makes a one-letter word fail on a one-cell board.
- A shared set of "already visited" cells across starts is the flood-fill habit, and it is wrong here.
- In the many-word version, deleting a trie node that still has children loses words.

**How to say it in the interview:**

1. "I will confirm the rules first. Moves go up, down, left and right, no cell repeats in one walk, and the word is nonempty."
2. "I try each cell as a start. From a cell I step only to an unused neighbor that holds the next letter."
3. "I mark a cell when I step on it and unmark it when I step back, because a failed walk must not block a later one."
4. "The time is at most $RC \cdot 3^L$, since every step after the first has at most three new cells. The extra space is $L$."
5. "Before searching I compare letter counts, and I start from the rarer end of the word. These steps prune the search, but the worst case stays exponential."
6. "I will test one cell, repeated letters, a word that needs a cell twice, and a diagonal-only match. For many words I would share prefixes in a trie and keep the same marking rule."
