# a025 solution: Word Search II

**Clarifying questions:**

1. Are steps limited to up, down, left and right? The source says yes.
2. May two different words share cells? I assume yes, because the reuse rule is about one word.
3. In what order should I return the words, and can the list hold duplicates? I return each word once, in the order of first appearance.
4. How large are the board, the list and the longest word? The answer decides how much pruning matters.
5. May I mark cells on the board during the search, if I restore them? Some callers share the board, so I ask.

**Brute force:** Run the one-word search of entry a013 once per word. Let $RC$ be the number of cells, $W$ the number of words, and $L$ the smaller of the longest word length and $RC$. A search has $RC$ starts, at most 4 first steps, and at most 3 choices for each later step, because it never steps straight back. The time is $O(W \cdot RC \cdot 3^{L})$. A thousand words that start with `INTER` repeat the same first five steps a thousand times.

**Optimal approach:** Search for all the words at the same time.

1. Put the words in a trie. A trie is a tree in which each node stands for one prefix, so words with the same start share nodes.
2. Start a depth-first search at every cell. Hold the current cell and the current trie node together.
3. Step to a neighbor only when it is unused and the trie node has a child for its letter. If no word starts with the current letters, the search stops there.
4. When the node ends a word, record the word and clear the mark. A second walk then cannot report it again.
5. Mark a cell when the search enters it, and unmark it when the search leaves.

The key insight is that the board walk depends only on the prefix, so all words with that prefix can share one walk.

The code adds two cheap cuts. It skips a word when the board has too few copies of some letter. It also deletes a trie node when no unfound word remains below it, so later searches do not enter that branch again. The deletion is safe because every word below the node was already recorded.

This is the short recursive version for a whiteboard. It assumes valid input, and it changes the board during the search and then restores it. I ran it against `solution.py` on random small boards.

```python
def find_words_short(board, words):          # board is a list of lists
    root = {}
    for word in words:
        node = root
        for letter in word:
            node = node.setdefault(letter, {})
        node[None] = word                    # None marks the end of a word
    found = set()

    def visit(r, c, parent):
        letter = board[r][c]
        if letter is None or letter not in parent:   # None marks a used cell
            return
        node = parent[letter]
        if None in node:
            found.add(node.pop(None))
        board[r][c] = None
        for a, b in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
            if 0 <= a < len(board) and 0 <= b < len(board[0]):
                visit(a, b, node)
        board[r][c] = letter
        if not node:
            del parent[letter]

    for r in range(len(board)):
        for c in range(len(board[0])):
            visit(r, c, root)
    return [w for w in dict.fromkeys(words) if w in found]
```

The test `letter is None` makes the rule about used cells easy to see, but this code is also correct without it. The search removes the end marker of a node before it steps to a neighbor. `parent` therefore never holds the key `None`, and a used cell never matches. The test becomes necessary if you leave the end marker in the node.

**Why it is optimal:** I can defend two separate claims.

- **Reading the input is needed:** Take a board of all `A` and the single word `B`. Any algorithm that skips a cell gives the wrong answer when that cell holds `B`. The word list needs a similar full read, because one changed letter in a found word can make it missing. Building the trie therefore costs no more than reading the words, up to constant factors.
- **The exponential part is hard to avoid in general:** Take a grid that holds `A` on some cells and `B` on the others, with $k$ cells of `A`. The word of $k$ letters `A` exists exactly when a walk visits every `A` cell once. That is the Hamiltonian path problem on grid graphs, which is known to be NP-complete. A polynomial algorithm for all inputs would therefore show that P equals NP.

I do not claim that $3^{L}$ is the best possible base. The trie search is the standard answer, and its real work is far below the bound on ordinary word lists.

**Complexity:** Let $S$ be the total number of characters in the word list.

- **Trie:** Building it takes $O(S)$ time and space.
- **Search:** The time is $O(RC \cdot 3^{L})$ in the worst case, and it no longer has the factor $W$. The source quotes the looser bound $O(RC \cdot 4^{L})$, which is also correct.
- **Extra space:** The total is $O(S + L)$ without the output, and the $L$ covers the path and its used cells. `solution.py` also keeps one letter count per distinct character on the board. The path lists that it stores for found words add at most $O(S)$.

**Variants:**

1. **Unchanged public problem:** `find_words` is the direct answer. The public version accepts any order, so the fixed order here is also valid there.
2. **Shared 30-minute slot:** Write the short recursive version and state its cost. Leave the letter count out unless time remains. Entry a051 covers the other task in the slot.
3. **Follow-up to one-word search:** `word_exists` calls the same search with a list of one word. In the intern loop you would first write the direct search on an index into the word. Then you replace the index with a trie node, and the marking and restoring code stays the same.
4. **Show the walk:** `find_word_paths` copies the current path when a word is first recorded. All copies together cost at most $O(S)$.

**Follow-ups:**

1. **Diagonal steps:** Only the neighbor function changes, from 4 cells to 8. The branching limit rises from 3 to 7 after the first step, so the worst case becomes $O(RC \cdot 7^{L})$. Long words with common prefixes get noticeably slower.
2. **Cell reuse allowed:** The future of a walk now depends only on the current cell and trie node, because no used set exists. There are at most $RC \cdot N$ such pairs for $N$ trie nodes, so I visit each pair once. The time becomes $O(RC \cdot N)$, which is polynomial. The same memo is wrong in the original problem, because there the used cells also matter.
3. **Bad input for your code:** A board of nearly all `A` with the word `AAAAAAAAAB` is slow when the only `B` cannot be reached from an `A`. The letter counts pass, and the search tries every walk of nine `A` cells. On a 12 by 12 board this single word took about 0.7 seconds in one run on my laptop. The whole test suite, with its list of 20,000 random words, took about 0.2 seconds. One cure for a single word is to search it backward from its rarer end, as entry a013 does. For many words, I could put each word into a forward trie or a reversed trie, based on which end is rarer on the board.
4. **One dictionary, many boards:** Build the trie once and keep it read-only. The search then cannot clear marks or delete nodes, so it keeps a found set for each board. Pruning can use a separate count of unfound words below each node, stored per board. Workers can share the read-only trie. If memory is tight, merging nodes with equal endings gives a smaller graph that still answers prefix questions.
5. **Proof of your tests:** I trace four cases. `["AB"]` with `ABA` checks the reuse rule. `["AB","CD"]` with `AD` checks diagonals. `["AA","AA"]` with `AA` checks that many walks report one word. `["CARTS"]` with `CAR` and `CARTS` checks that the search continues after a shorter word is found.

**Pitfalls:**

- Returning as soon as a word is found loses longer words that share the prefix, such as `CARTS` after `CAR`.
- Forgetting to unmark a cell on one exit path blocks later walks.
- Deleting a trie node that still has children loses unfound words.
- Collecting results in a list without clearing the mark gives duplicates. `solution.py` stores results by word, so there the clearing only avoids repeated work.
- A fixed array of 26 children fails on characters outside `a` to `z`. The source does not state an alphabet, so the code uses a dictionary.
- Recursion goes one level deeper per letter. Python's default limit is 1000, so `solution.py` keeps its own stack, and a test covers a word of 3000 letters.

**How to say it in the interview:**

1. "I will confirm the rules first. Steps go in four directions, no cell repeats inside one word, and each word is returned once."
2. "The simple solution searches the board once per word. It repeats the same walk for every shared prefix."
3. "I will put the words in a trie and walk the board and the trie together. When no word has the current prefix, I stop."
4. "I mark a cell when I enter it and restore it when I leave. When I reach the end of a word, I record it and clear the mark, and I keep going for longer words."
5. "Building the trie is linear in the total word length. The search is $RC$ times $3^{L}$ in the worst case, and pruning removes most of that on real words."
6. "I will trace a word that needs a reused cell, a diagonal-only word, and a word that is a prefix of another word."
