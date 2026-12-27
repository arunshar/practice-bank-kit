# b093 solution: Word search with reusable cells

**Clarifying questions:**

1. Can one cell serve two letters in a row, or must I move for each letter? I assume that I must move.
2. Do corner neighbors count? I assume that only the four side neighbors count.
3. Do you want a yes or no answer, a count, or the trace itself? I assume yes or no.
4. Can I go straight back to the cell I just left? I assume that I can.
5. How large are the board and the word, and can the word be longer than the number of cells?
6. What should an empty word return? I assume `True`.

**Brute force:** Start a depth-first search at each cell that holds the first letter, and try the four neighbors for each later letter. For a word of $L$ letters this takes $O(m n \cdot 4^{L-1})$ time in the worst case. A board full of `A` with the word `AAA...AB` shows the problem, because the search tries every trace before it answers no. A recursive version also reaches depth $L$, and Python's default recursion limit is 1000.

**Optimal approach:** The key insight is that the past does not matter once cells can be reused. Suppose that two different traces have matched the first $i$ letters and both end at the same cell. The moves that are legal from there are the same for both, so I need to remember only the cell.

I therefore keep one set, called the frontier. It holds each cell where a trace of the first $i$ letters can end.

1. The first frontier is every cell that holds the first letter.
2. For each next letter, the new frontier is every neighbor of a frontier cell that holds that letter.
3. If the frontier becomes empty, the answer is `False`.
4. If it is not empty after the last letter, the answer is `True`.

This is a breadth-first search over states (letter index, cell). It is also a dynamic program that keeps only its latest row.

Here is the hand trace for `DODO` on the example board. The frontier is {(0,2)}, then {(0,1)}, then {(0,2)}, then {(0,1)}. It is not empty at the end, so the answer is `True`. For `ODD`, the frontier is {(0,1)}, then {(0,2)}, then empty, so the answer is `False`.

**Why it is correct:** I use induction on $i$. The claim holds for the first letter by construction. A trace of $i+1$ letters is a trace of $i$ letters plus one move to a neighbor with the right letter. The update adds exactly those end cells, so the claim holds for each prefix.

**Why it is optimal:** I can prove a lower bound of $\Omega(mn + L)$ character reads in the worst case.

- **Board reads:** Take a board of at least two cells, all `B`, and the word `ABAB...` of any length. The answer is `False`. If an algorithm skips some cell, that cell could hold `A`, and the trace could go back and forth between it and a neighbor. So the algorithm must read all $mn$ cells.
- **Word reads:** Take a board of at least two cells, all `A`, and a word of $L$ letters `A`. The answer is `True`. If an algorithm skips some letter, that letter could be `B`. So it must read all $L$ letters.

The frontier method takes $O(L \cdot m n)$ time, so there is a gap between it and this simple bound. I do not have a proof that the product is needed. The method does handle each state (letter index, cell) at most once, and the bit version lowers the practical cost of each step.

**Complexity:** Each letter handles at most $mn$ frontier cells with at most 4 neighbors each. The time is $O(L \cdot m n)$ and the extra space is $O(mn)$, which does not grow with $L$. The loop reads the word through an iterator, because the slice `word[1:]` would copy the word and use $O(L)$ extra space. The bounds treat a set operation as constant time on average. When few cells hold each letter, the frontier is small, and most of the time goes to reading the board and building the neighbor table.

**Variants:**

1. **Move rules:** Only the neighbor table changes. Corner moves add four steps, and staying adds the step $(0, 0)$. The time bound does not change.
2. **Bit version:** Store the frontier in one integer with one bit per cell. A move is a shift by 1 or by the row stride, and an AND with the mask of the next letter keeps the matching cells. Each row has one extra gutter bit, which no letter mask contains. A move off the right edge lands in the gutter and is cleared, so rows do not wrap. With machine words of $w$ bits, each letter of the word costs $O(\lceil m(n+1)/w \rceil)$ word operations. The setup is not free. Each cell creates a new integer, so the masks take $O(mn \cdot \lceil m(n+1)/w \rceil)$ word operations to build. They also need one board-sized integer for each different letter. This is a good trade for a small alphabet and a long word.
3. **Return a trace:** Work backward first. Let `can_finish[i]` hold the cells with letter $i$ from which the rest of the word can be traced. Then walk forward and take the smallest neighbor in `can_finish[i]` at each step. Each chosen cell can be finished, so the walk never has to undo a choice. The smallest choice at the earliest position gives the smallest list. Time and space are $O(L \cdot m n)$.
4. **Count the traces:** Replace the set with a map from each cell to the number of traces that end there. Add the counts of the neighbors. The number of additions is $O(L \cdot m n)$, but the integers can grow to $O(L + \log(mn))$ bits.
5. **Many words:** Put the words in a trie, which stores each shared prefix once. Compute one frontier for each trie node from the frontier of its parent. With $T$ trie nodes, the time is $O(T \cdot m n)$ plus the time to read the words. An empty frontier removes the whole subtree.
6. **The usual rule:** Use backtracking with a set of used cells. The worst case is exponential in $L$. A quick letter count rejects a word that needs more copies of a letter than the board has.

**Follow-ups:**

1. **Slow depth-first search:** Many traces reach the same cell at the same letter index, and plain search repeats all the work after that point. The smallest fix is to remember failed pairs (cell, letter index). There are $L \cdot mn$ such pairs, so the time becomes $O(L \cdot mn)$. The frontier version has the same time bound, needs only $O(mn)$ space, and uses no recursion.
2. **Return the trace:** I keep the backward sets and walk forward, as in variant 3. I agree on a tie rule first, because a test needs one exact answer. If any trace is fine, I can store one parent for each state and walk back from the end.
3. **Count and size:** I add counts instead of merging them into a set. On a $2 \times 2$ board full of `A`, each cell has two neighbors, so there are $4 \cdot 2^{L-1}$ traces. In a language with fixed-width integers, I would ask for the answer modulo a prime. Python integers stay exact.
4. **Thousands of words:** I use the trie, as in variant 5. The cost depends on the number of different prefixes. The saving is large when words share prefixes and small when they do not. Words that do not share a prefix can also run in parallel, because the board is only read.
5. **Each cell once:** The past now matters. Two traces that end at the same cell can have used different cells, so they have different futures, and one frontier entry can no longer stand for both. Efficient code for the general case is unlikely. Mark a chosen set of $k$ cells with `A`, mark the rest with `B`, and search for a word of $k$ letters `A`. The answer is yes exactly when those cells have a Hamiltonian path, and that problem is known to be NP-complete on grid graphs.
6. **No immediate return:** The state needs one more fact, which is the previous cell. I keep a frontier of pairs (previous cell, current cell). There are at most $4mn$ pairs, and each one has at most three next moves, so the time is still $O(L \cdot mn)$. I have not included code for this one.
7. **Letters that arrive one at a time:** The frontier is the full state, so I update it for each letter and drop the letter. For a pattern of $p$ letters repeated $k$ times, one pass of the pattern is a fixed Boolean matrix between cells. Repeated squaring takes $O(\log k)$ matrix products of size $mn \times mn$. This helps only when the board is small and $k$ is very large.
8. **A very large board:** I start with the bit version, which handles many cells in one machine operation. The cells of one step do not depend on each other, so I can also split the board into blocks and update them in parallel. Each block needs the border cells of its neighbor blocks after each letter. If the last letter is rarer than the first, I trace the reversed word. The moves work in both directions, so the answer is the same.

**Pitfalls:**

- A visited set that holds only cells is wrong here, because a cell can appear at several letter indices. The key must include the index.
- The usual early exit for a word longer than the board is wrong here. So is the check on letter counts. `COCOCOCOCOC` breaks both.
- The new frontier must be a new set. If you add to the old set while you read it, cells from two different letter indices mix.
- "Reusable" does not say whether the finger may stay in place. `ODD` gives different answers under the two rules, so ask.
- A flat cell id or a bit shift can wrap from the end of one row to the start of the next. The tests use the rows `AXB` and `CXD` with the word `BC` to catch this.
- In Python, a row or column index of -1 reads from the other end and raises no error. Check both bounds.
- Recursion with one level per letter fails near 1000 letters under Python's default limit. The code here uses loops everywhere.

**How to say it in the interview:**

1. "I will confirm the rules first. I must move for each letter, only side neighbors count, cells can be reused, and you want yes or no."
2. "Plain search from each cell is exponential, because it repeats the same cell at the same letter index many times."
3. "Since cells can be reused, the future depends only on the current cell and the letter index. So I keep the set of cells where the prefix can end."
4. "I start with every cell that holds the first letter. For each next letter, I take the neighbors that match it. An empty set means no."
5. "I will trace `DODO` and `ODD` by hand. Then I check a word longer than the board, an empty word and a single cell."
6. "The time is $O(L \cdot mn)$ and the space is $O(mn)$. I can return a trace with a backward pass, count traces with a map, or share prefixes with a trie. If each cell could be used only once, I would need backtracking."
