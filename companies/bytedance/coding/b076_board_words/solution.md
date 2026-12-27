# b076: Solution

The source gave only a short summary with no example, so nothing in it conflicts with this solution.

**Clarifying questions:**

- Do cells touch only at sides, or at corners too? I use sides and keep diagonals as an option.
- Can one word use a cell twice? I assume that it cannot, and that different words may share cells.
- Which order do you want, and can the list hold duplicates? I follow the list order and report each word once.
- How long is the longest word, and how large are the board and the list?
- May I write on the board during the search? My code works on a copy.

**Brute force:** Search the board once for each word. Start a depth-first search (DFS) at every cell whose letter matches the first letter, and backtrack on a mismatch. With $W$ words of length at most $L$ on an $R \times C$ board, the time is $O(W \cdot RC \cdot 3^L)$. The base is $3$ because the cell that the trace just left is already used.

**Optimal approach:** Search for all words at the same time. Put the word list into a trie, which is a tree with one node for each distinct prefix. Then run one backtracking DFS from every cell and move through the board and the trie together.

The key insight is that the search only needs to know whether some word starts with the letters so far. The current trie node answers that in $O(1)$ expected time, because the next letter is either one of its children or not. Words with a common prefix share the work for that prefix.

1. Insert every word into the trie. Store the full word at its last node.
2. From each cell, step to the trie child for its letter. Stop when there is no such child.
3. Mark the cell as used by writing `None` over its letter. This needs no separate visited set, and `None` never matches a trie edge.
4. If the node holds a word, record it and clear it, so it is reported once. Keep going, because a longer word may continue from here.
5. Try each neighbour, and then put the letter back.
6. On the way back, delete a trie node that has no children. Its own word was already taken in step 4. Finished prefixes then cost nothing, and the search ends when the root has no children.

This is the short recursive form for a whiteboard. Its recursion depth is the length of the longest traced prefix, so it fails near Python's default limit of 1000. It also writes on the caller's board during the search and expects valid input. The code in `solution.py` uses an explicit stack and a copy.

```python
def find_words_recursive(board, words):
    root = {}
    for word in words:
        node = root
        for ch in word:
            node = node.setdefault(ch, {})
        node[None] = word                     # None marks the end of a word

    found = []

    def dfs(r, c, parent):
        ch = board[r][c]
        if ch is None or ch not in parent:    # used cell, or no word has this prefix
            return
        node = parent[ch]
        if None in node:
            found.append(node.pop(None))
        board[r][c] = None
        for r2, c2 in ((r - 1, c), (r, c + 1), (r + 1, c), (r, c - 1)):
            if 0 <= r2 < len(board) and 0 <= c2 < len(board[0]):
                dfs(r2, c2, node)
        board[r][c] = ch
        if not node:
            del parent[ch]

    for r in range(len(board)):
        for c in range(len(board[0])):
            dfs(r, c, root)
    return found
```

This form needs a board made of lists, and it returns the words in the order in which it finds them.

**Why it is optimal:** The claim has three parts, and I would state them separately.

- **It never repeats work across words:** From one start, the DFS enters a path at most once. It enters the path only if a word that is still missing has that prefix. Compare this with separate searches that use the same cell order and stop at the first trace. The separate search for that missing word enters the same path too. So the trie search enters no path that the separate searches avoid, and it enters a shared path once in total.
- **An exponential worst case is expected:** Take any connected set of $n$ grid cells, write `a` on them and `b` on the other cells of the bounding box. The word made of $n$ letters `a` can be traced exactly when those cells have a Hamiltonian path, which visits each cell once. That problem is NP-complete on grid graphs. So no algorithm is polynomial in the word length and the board size unless P = NP.
- **What I do not claim:** This does not prove that $3^L$ is the best possible base. The method is the standard practical answer, and it is linear in the board size when $L$ is a constant.

**Complexity:** Let $S$ be the total number of letters in the list.

| function | time | extra space |
|---|---|---|
| `find_words`, `find_word_paths` | $O(S + RC \cdot 3^L)$ | $O(S + RC)$ |
| the same with `diagonal=True` | $O(S + RC \cdot 7^L)$ | $O(S + RC)$ |
| `find_words_with_reuse` | $O(S \cdot RC)$ | $O(S \cdot RC)$ in the worst case |
| `words_worth_searching` | $O(S + RC)$ | $O(S + RC)$ |

The first step from a start cell has 4 or 8 choices, and that changes only the constant. Dictionary lookups make these expected times. On a board with varied letters the trie stops most paths after a few steps, so the usual cost is far below the bound.

**Variants:**

1. **Diagonal moves:** Only the list of neighbour offsets changes, from four to eight. The base of the bound grows from $3$ to $7$.
2. **Return the traces:** The stack already holds the cells of the current trace. Copy it when a word is found. Each word is copied once, so all copies together cost $O(S)$.
3. **Cells can be used again:** The history of a trace no longer matters. For each prefix, keep the set of cells where it can end. The set for the next letter is every neighbour of that set that holds the letter. Each trie node costs $O(RC)$, so the exponential part is gone. This is dynamic programming over pairs of trie node and cell.

**Follow-ups:**

1. **Why a trie:** Ten thousand words that start with `inter` need that prefix traced ten thousand times with separate searches, and once with the trie. The trie also tells the search to stop as soon as no word fits. For one single word the trie gives no benefit, and a plain DFS is simpler.
2. **Cheap filter:** Count the characters on the board. Drop a word that needs more copies of a character than the board has. This also drops every word that is longer than the number of cells. The filter costs linear time and never drops a traceable word in the base problem, because a trace uses a separate cell for each letter. It is wrong for the reuse variant. For a single word, I can also search from the end whose letter is rarer on the board, because a trace can be read backwards.
3. **Many boards:** The base search deletes trie nodes, so its trie works for one board only. I would build one trie that never changes, and store in each node the number of words below it. Each query keeps its own count of words found below each node, and it skips a node when the two counts are equal. The trie is built once, and several threads can read it safely.
4. **Huge dictionary:** I would stream the words through the filter and insert only the survivors, so the trie stays small. If the full dictionary must stay in memory, I would merge chains of single children into one edge, or also merge equal suffixes into a DAWG (a trie with shared endings).
5. **Long words:** A recursive DFS goes one level deeper for each letter, so it can hit Python's limit near 1000. The code here keeps its own stack, and a test traces a word of 1500 letters. The exponential bound remains, and boards with many repeated letters are the slow case.
6. **Parallel search:** Start cells are independent, so each worker takes a share of them with its own copy of the board. The workers read one shared trie and merge their result sets at the end. They lose some pruning, because one worker does not see at once what another has found. Start cells can have very different costs, so I would hand them out from a queue. In Python I would use processes, because threads on a standard build do not run this code in parallel.
7. **Tiles with several letters:** The DFS step walks the trie through every letter of the tile and stops if any letter is missing. A word counts only when it ends at the end of a tile. The pruning step must then remove the whole chain of nodes that the tile added.

**Pitfalls:**

- Python accepts negative indices. Without the check `0 <= r`, the search silently wraps from the first row to the last row.
- Stopping when a word is found loses longer words such as `trees` after `tree`.
- Restoring the letter must happen on every way out of a cell, or later traces see a used cell.
- A trie node may be deleted only when it has no children left. Deleting it as soon as its own word is found loses every longer word below it.
- A trie with an array of 26 children fails on capital letters and accents. A dictionary works for any character.
- Writing marks on the caller's board is a side effect. Say so, or work on a copy.

**How to say it in the interview:**

1. "I will check the rules first: moves go through sides only, a word uses a cell once, and each word is reported once."
2. "The direct solution runs a DFS for every word. It repeats the same prefix again and again, so its cost grows with the number of words."
3. "I will put the words in a trie and walk the board and the trie together. A missing child tells me that no word fits, so I stop."
4. "I mark a cell in place, try its neighbours, and restore it. When I find a word, I clear it from the trie and remove empty nodes on the way back."
5. "The time is the size of the list plus $RC \cdot 3^L$. The exponential part is a worst case, and long words make this problem NP-hard."
6. "I will test a word that is a prefix of another word, a word that needs a cell twice, and a one-cell board. Then I can add diagonals or return the traces."
