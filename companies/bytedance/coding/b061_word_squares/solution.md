# b061: Build every word square, solution

The interview version had a change that the candidate could not recall. Learn the base method well, and then practice saying which part of it each variant changes.

**Clarifying questions:**

1. Can one word fill several rows? The standard form says yes. This is the first rule that an interviewer is likely to change.
2. Must the rows and columns spell the same words, or may they differ? This decides between the base search and variant 2.
3. Do all words have the same length, and can the list repeat a word?
4. Do you want every square, the first few, or only the count? The count has a faster method.
5. How long are the words and how many are there? The output can grow exponentially with the length.
6. Does the output order matter? I return dictionary order.

**Brute force:** Try every ordered choice of $L$ words out of $N$, and compare each row with its column. There are $N^L$ choices, and one check reads up to $L^2$ letters, so the time is $O(N^L L^2)$. The tests use this method on small inputs as the reference answer.

**Optimal approach:** Fill the rows from top to bottom.

The key insight is that the rows above already spell the start of the next row. Suppose that rows $0$ to $k-1$ are placed. Column $k$ holds one letter from each of them, and row $k$ must equal column $k$. The first $k$ letters of row $k$ are therefore known, and only words with that prefix are worth trying.

Two steps make this fast:

- **Find the words by prefix:** Sort the distinct words and build a prefix tree. Words with a common prefix sit next to each other in the sorted list. Each tree node stores only the start and end of its slice.
- **Look ahead:** Keep one tree node for each column that is still open. Placing a word moves each later column down by one letter. If some column has no matching child, no word can ever fill that row, so reject the word now.

The columns to the left of the new row need no check. The new word starts with the letters that those rows already put in its column.

Here is a trace with the sorted words `are`, `ate`, `cat`, `ten`.

| Row | Known prefix | Word tried | Later columns | Result |
|---|---|---|---|---|
| 1 | none | `are` | `r`, `e` | No word starts with `r`, so reject it. |
| 1 | none | `ate` | `t`, `e` | No word starts with `e`, so reject it. |
| 1 | none | `cat` | `a`, `t` | Both prefixes exist, so keep it. |
| 2 | `a` | `are` | `te` | The prefix exists, so keep it. |
| 3 | `te` | `ten` | none | This completes `cat, are, ten`. |
| 2 | `a` | `ate` | `te` | The prefix exists, so keep it. |
| 3 | `te` | `ten` | none | This completes `cat, ate, ten`. |
| 1 | none | `ten` | `e`, `n` | No word starts with `e`, so reject it. |

**Why it is optimal:**

- **The answer is correct:** Take any word square. Its row $k$ starts with the $k$ letters that the earlier rows put in column $k$, so the search tries that word. Every later column is a word, so its prefix exists and the look-ahead does not reject it. The search therefore reaches every square. In the other direction, take a finished grid and two positions $r < c$. The letter in row $c$, column $r$ was forced to equal the letter in row $r$, column $c$. The grid is symmetric, so it is a word square. The rows are distinct sequences of distinct words, so no square appears twice.
- **The output sets a lower bound:** A function that returns $S$ squares as lists of $L$ rows must write $S L$ items.
- **The search meets this bound on one family:** Let the list hold all $\sigma^L$ words over an alphabet of $\sigma \ge 2$ letters. The cells on and above the diagonal are free and the rest are forced, so $S = \sigma^{L(L+1)/2}$. No word is ever rejected. The number of partial squares grows by a factor of $\sigma^{L-k}$ when $k$ rows become $k+1$ rows, and this factor is at least 2. All levels together therefore hold at most $2S$ partial squares. Each one costs $O(L)$, so the search takes $O(S L)$ time in total.
- **What I do not claim:** On other inputs the search can enter dead ends that the look-ahead does not see. I have no proof that the method is the best possible for every input.

**Complexity:** Let $N$ be the number of distinct words, $L$ their length, and $T$ the number of words that the search tries. At most $N^k$ words are tried for row $k$ in total, so $T \le N + N^2 + \dots + N^L$. For $N \ge 2$ this is at most $2N^L$.

| Function | Time | Extra space without the output |
|---|---|---|
| `word_squares` | $O(N L \log N + T L)$ | $O(N L + L^2)$ |
| `word_squares_no_reuse` | the same form, where a used-up word is skipped in $O(1)$ expected time | $O(N L + L^2)$ |
| `word_rectangles` | sorting and trees, plus $O(d \log d)$ per partial grid, plus $O(WH)$ per result | both trees, plus $O(WHd)$ |
| `word_squares_mixed_lengths` | the sum over the lengths | the largest tree and stack, plus the groups |
| `count_word_squares` | $O(N L \log N + T' L)$ with $T' \le T$ | $O(N L + M L)$ |
| `is_word_square` | $O(\text{number of letters})$ | $O(1)$ |

In the table, $W$ and $H$ are the width and height of the rectangle, and $d$ is the largest number of children of a tree node. $M$ is the largest number of states in one layer of the count.

Every function is iterative. A recursive version goes one level deeper per row, so it is safe for normal words. It would fail near Python's default limit of 1000 for longer ones. The tests include a word of 1,200 letters.

**Variants:**

1. **No reuse:** Keep a counter of the copies that are left. Skip a word with no copies, take one copy when you place it, and give it back when you undo the row. The tree still holds distinct words, so equal copies do not create equal squares.
2. **Different words across and down:** The grid is no longer symmetric, so a row does not know its prefix from the rows above. Use one tree for the rows and one for the columns. Fill one cell at a time, and try only the letters that are children in both trees. This finds a conflict at the first bad letter. Passing the same list twice gives the double word square.
3. **Mixed lengths:** All rows of a square have $L$ letters, so words of different lengths never share a square. Group the words by length and solve each group.
4. **Fixed first row:** Start the search with one choice for row 1. The rest of the code does not change.
5. **First few squares:** Write the search as a generator and stop after `limit` results. With a limit of 1 this also answers whether any square exists. The first result can still take exponential time when there are many dead ends.
6. **Count only:** The ways to finish depend only on the prefixes of the open columns. The finished part on the left does not matter. Go row by row with a dictionary from these prefixes to the number of partial squares that produce them. Each state comes from at least one partial square, so this never tries more words than the full search. On an input with 17 words of 8 letters, it counts 147,345 squares without listing them.
7. **Check a square:** For each letter at row `r`, column `c`, the cell at row `c`, column `r` must exist and hold the same letter. Checking every existing cell also covers the missing ones, because a cell whose mirror is missing fails its own check.

**Follow-ups:**

1. **Output size:** It can be exponential in $L$ even for a short list. Take `aaa...a` and every word that differs from it in one place. This list has $L(\sigma-1)+1$ words. Any choice of diagonal letters with `a` everywhere else is a valid square, so there are at least $\sigma^L$ squares. No method that lists them all can run in polynomial time in the input size. I would therefore ask whether the caller needs the list or only the count.
2. **Look-ahead:** It is not needed for correctness. Without it, a bad column is found later, when its row comes up and no word fits. It helps when the late columns are hard to fill. For example, let the words be all 4-letter strings over 8 letters, each followed by `z`. No word starts with `z`, so the look-ahead rejects every first row. The plain search would complete four rows in $8^{10}$ ways before it failed each time.
3. **Tree or hash map:** A hash map from each prefix to its words is quicker to write, and I would accept it on a whiteboard. It stores $N(L+1)$ word references when the empty prefix is included. It also builds and hashes a prefix string for each lookup, which costs up to $L$ steps. The tree moves each column by one letter in $O(1)$ expected time, and that makes the look-ahead cheap. Binary search on the sorted list is a third choice, and it needs no index at all.
4. **Large output:** Yield squares one at a time and write them to a file or a stream. The search itself needs only $O(NL + L^2)$ memory, because it keeps a single partial square.
5. **Many cores:** The squares with different first rows are independent, so each first row is a separate task. The tree is read-only, so workers can share it or build a copy. Task sizes can differ a lot. I would split by the first two rows and let idle workers take the next task. Sorting the results by task keeps the dictionary order.
6. **Diagonal word:** Keep one more tree node for the diagonal. When row $k$ is placed, move this node by letter $k$ of the new word, and reject the word if there is no child. After the last row, the node is a full word because all words have length $L$. The count needs this node in its state too.

**Pitfalls:**

- The known prefix of row $k$ has exactly $k$ letters. An error of one here gives wrong squares or a much slower search.
- With no reuse, give the copy back when you undo a row. A plain set of used words is wrong when the list repeats a word.
- The base code needs the repeated input words removed. Otherwise the same square appears several times.
- Do not hard-code 26 children per node, because the question does not state the alphabet.
- Do not use the symmetric method when rows and columns may differ. It misses every square that is not symmetric.
- When rows differ in length, check that the mirror cell exists before you read it.
- Yield a copy of the current rows. If you store the working list itself, later steps change the saved answer.

**How to say it in the interview:**

1. "Let me confirm the rules first. Can a word repeat, must rows and columns match, and do you want all squares or only a count?"
2. "Brute force tries $N^L$ choices of rows. Most of them already fail after two rows, so I want to build the square row by row."
3. "After $k$ rows, column $k$ gives me the first $k$ letters of the next row. I only need words with that prefix, so I will build a prefix tree."
4. "I also keep a tree node for every open column. If a new word leaves a column with a prefix that no word has, I reject it at once."
5. "The output can be exponential, so the search is too. On the list of all words, the work is proportional to the output size."
6. "I will test a normal case, one word that fills every row, and a case with no answer. If you change the reuse rule I add a counter, and if rows and columns may differ I use two trees."
