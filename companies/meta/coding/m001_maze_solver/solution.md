# m001: Solution

**Clarifying questions:**

1. May I use the AI assistant in this part? The first part usually forbids it.
2. Does a gate force the next move, or does it only forbid the opposite move? Can I enter it from any side?
3. `E` is the exit and also falls in the range of door letters. Is there a door `E`?
4. Are keys reusable, and are they picked up automatically?
5. Does a bomb go off on entry, on exit or when I am next to it? Which shape and radius does it clear? Do the walls stay down? Do doors or other bombs react?
6. How large can the maze be, and how many bombs can it have?
7. Should I return the number of moves, the route, or both?

**Brute force:** Try every simple path from start to exit and keep the shortest. This is correct for the plain maze, but a maze with $n$ open cells can have a number of simple paths that is exponential in $n$. With keys it is also wrong, because the best route may visit a cell twice.

**Optimal approach:** Use breadth-first search (BFS) over states. A state holds everything that affects future moves.

The key insight is that each new rule changes either the moves or the state, and the search loop stays the same.

| Part | What changes | State |
| --- | --- | --- |
| 1 | The printer skips `S` and `E`. | none |
| 2 | A visited set is added, and a cell is marked when it is queued. | cell |
| 3 | The list of moves depends on the symbol of the cell being left. | cell |
| 4 | Entering a key adds a bit. A door checks its bit. | cell, keys held |
| 5 | Entering a bomb adds a bit. A wall checks the bits of the bombs that reach it. | cell, keys held, bombs used |

Part 2 deserves a precise diagnosis. Without a visited set, the search still returns when the exit is reachable, but it may queue the same cell a huge number of times. When the exit cannot be reached and the start has an open neighbor, the queue never empties, so the loop never ends.

Part 5 has a compact form. The code gives useful bombs bits in the same mask as the keys. It then stores a set of bits, `needs[cell]`, for every wall and door. A cell can be entered when it has no entry in `needs`, or when the mask shares at least one bit with `needs[cell]`. A door needs its key bit. A wall accepts the bit of any bomb that reaches it. This avoids copying the maze or storing a set of destroyed walls in every state.

Bits go only to keys that have a door in the maze and to bombs that clear at least one wall. The others cannot change any later move, so leaving them out is safe. Bombs that clear exactly the same walls share one bit, because a second one of them changes nothing.

**Why it is optimal:**

- **Correct answer:** Every move costs 1. BFS removes states from the queue in order of their distance from the start, so the first time it removes a state with the exit cell, that distance is the smallest one. Two walks that end in the same state have the same possible futures, so keeping only the first one loses nothing.
- **Lower bound for the plain maze:** Take a maze that is one snake-shaped corridor from start to exit, with about half of the cells on the corridor. If an algorithm skips one corridor cell between the ends, an adversary can make that cell a wall and change the answer to -1. So any correct algorithm reads $\Omega(RC)$ cells in the worst case, and BFS matches this bound.
- **Keys and bombs:** I do not claim a matching lower bound for these parts. The state count below is an upper bound.

**Complexity:** Let the maze have $R$ rows and $C$ columns, with $K$ useful keys. Let $B$ be the number of different wall sets that the bombs clear, which is at most the number of useful bombs.

| Function | Time | Space |
| --- | --- | --- |
| `render_path` with a path of length $L$ | $O(RC + L)$ | $O(RC)$ |
| `min_steps`, `min_steps_binary` | $O(RC)$ | $O(RC)$ |
| `min_steps_with_gates` | $O(RC)$ | $O(RC)$ |
| `min_steps_with_keys` | $O(RC \cdot 2^K)$ | $O(RC \cdot 2^K)$ |
| `min_steps_with_bombs`, `find_route` | $O(RC \cdot 2^{K+B})$ plus the area of every bomb's clipped bounding square, for both shapes | $O(RC \cdot 2^{K+B})$ |
| `min_energy` | $O(RC \log(RC))$ | $O(RC)$ |

The bomb bounds count a mask operation as constant time, which holds while the mask fits in a machine word. With 100 by 100 cells and 6 key bits there are at most $10^4 \cdot 64 = 640{,}000$ states. `E` is the exit, so at most 5 keys are useful here.

`get_neighbors` checks the whole call on its own, which costs $O(R)$. The gate search validates the maze once and then calls an unchecked inner helper, so it keeps the $O(RC)$ bound.

**Variants:**

1. **Maze of digits:** It is the same search with a different wall symbol and given coordinates. Check the coordinates first, because -1 is a legal index in Python and reads the last row.
2. **Softer gates:** Only the list of allowed moves changes. `S>#` over `#E#` shows the difference. The forced rule gives -1, and the softer rule gives 2.
3. **Blast shape:** Only `get_affected_area` changes. The square uses the larger of the row and column distances (Chebyshev distance). The plus sign needs the same row or the same column.
4. **Energy costs:** Moves no longer cost the same, so BFS order is wrong. Use Dijkstra's algorithm with a heap. It is correct because costs are not negative, so extending a route can never make it cheaper. If all costs were 0 or 1, a deque version (0-1 BFS) would run in $O(RC)$.
5. **Second maze:** The report gives no detail, so there is nothing to solve. Expect one of the parts above.

**Follow-ups:**

1. **Explain the AI's code:** Say what the state is, why it is enough, and why the first arrival is the shortest. Then walk through one line of each kind: the bounds check, the door check, the mask update and the visited check. Reports say that working code with a weak explanation is a common reason for rejection.
2. **When the bomb goes off:** I assume entry and permanent destruction, and I confirm it before I prompt. If it went off on exit, the new bit would be added when a move leaves the bomb cell, and the wall check of that same move would need its own rule. If being adjacent were enough, every cell next to a bomb would give the bit.
3. **Visiting a cell twice:** In `a.S.A.E` the route passes the start again with key `a`. The cell is the same, but the state is new, because a door that was closed is now open. A visited set of cells alone would return -1.
4. **A test that still fails:** Work the test out by hand first. If the expected value breaks the stated rules, show the interviewer the trace and ask whether the test is wrong. One candidate reported a starter test that was wrong on purpose and had to be commented out. Do not change correct code to satisfy a wrong test.
5. **Many bombs:** The mask makes the state space exponential in the number of different blasts, so about 20 bombs with different blasts can already be too many on a large maze. One safe reduction is dominance. More bits never hurt, so a state can be dropped when the same cell was reached in no more moves with a superset of its bits. That helps in practice, but it does not improve the worst-case bound that I can prove. A* with the Manhattan distance to the exit also helps, and it stays correct because each move changes that distance by at most 1.
6. **Walls that come back after one move:** Used bombs no longer matter, except for the bomb that you are standing on. The state goes back to cell and keys. The move out of a bomb cell may enter a neighboring wall that the blast reaches. The interviewer must then say what happens to a walker who stands where a wall returns.
7. **A 2000 by 2000 maze:** There are 4 million cells, so tuples in a set use a lot of memory. `min_steps` stores one byte per cell in a `bytearray` with a blocked border, which also removes the bounds checks. On my machine it crossed an open maze of that size in about 0.5 seconds of processor time. A search from both ends can reduce the visited area further.

**Pitfalls:**

- Marking a cell as visited when it leaves the queue lets the same cell enter the queue several times. Mark it when it is queued.
- The gate check must read the cell being left. Checking the cell being entered gives a different rule.
- `list.pop(0)` costs $O(n)$ per call. Use `collections.deque` or whole levels.
- Comparing letters with `isupper` or `islower` treats `S` and `E` as doors and accepts letters outside `a` to `f`.
- A visited set without the mask loses routes that turn back with a key.
- Changing the shared maze when a bomb goes off leaks that change into other branches of the search. Keep it in the state.
- Recursion fails on long corridors, because Python's default limit is 1000 calls. All the searches here are loops.
- The sample row `S.....#...E` in the source has 11 characters, although the maze was described as 8 by 10. I treat the row as an illustration and do not test it as data.

**Reported round notes:**

- Several reports mention seven hidden test cases and say that passing the first four was the bar. Reaching the keys part is called a strong result, and the bomb part is a stretch goal.
- The AI assistant has written straight into the shared editor since the middle of March 2026. The model list held Claude Opus 4.6, GPT-5.x and Sonnet, and most candidates chose Opus 4.6.
- In the level 6 round, the interviewer allowed AI at some points and forbade it at others. Ask again at each part.
- The advice for practice is to solve parts 1 to 4 by hand first. Then prepare the blast shapes and the bitmask state, so that part 5 needs no new idea.
- Keep talking while you work with the assistant.

**How to say it in the interview:**

1. "I will read the code and run the failing test before I change anything. The printer overwrites `S`, so I skip the start and the exit when I draw."
2. "The search has no memory of visited cells. If the exit cannot be reached and the start has an open neighbor, it runs forever. I add a visited set and mark cells when I queue them."
3. "Each move costs 1, so breadth-first search gives the fewest moves. For gates, I only change which moves leave the current cell."
4. "With keys, the position is not enough to know what I can do next. My state is the position plus a bitmask of keys, which gives at most $RC \cdot 2^K$ states."
5. "Before I start on bombs, I want to confirm the trigger, the shape, and whether walls stay down. If they do, each bomb adds at most one bit, and each wall knows which bombs open it."
6. "I will ask the assistant for one small function at a time, read each one aloud, and test it on a maze that I can solve by hand."
