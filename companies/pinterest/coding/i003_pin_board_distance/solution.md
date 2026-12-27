# i003: Pin and board graph distance (solution)

**Clarifying questions:**

1. Are the queried nodes pins, boards or both? I assume pins for parts 1 and 2, and boards for part 3.
2. Does distance count pin-to-pin hops or moves between boards? I assume pin hops, so two pins on one board are at distance 1.
3. What should I return when there is no path? I assume `-1`.
4. Is the distance between two boards that share a pin 0? I assume yes.
5. What happens with an unknown name, an empty board or a repeated pin? I raise an error for an unknown name, return `-1` for an empty board and count a repeated pin once.
6. How large can one board be, and how many queries will run on the same data?

**Brute force:** Build the pin graph explicitly by linking every pair of pins on each board, and then run a breadth-first search (BFS). Let board $b$ hold $s_b$ pins. The links take $O(\sum_b s_b^2)$ time and memory. One board with 100,000 pins already creates about 5 billion pairs. For part 3, a separate search from every pin of the first board multiplies the search time by the size of that board.

**Optimal approach:** Keep two maps, board to pins and pin to boards, and never build the pairs.

1. Put the start pin in a queue with distance 0.
2. Pop a pin and look at each of its boards. Skip a board that was opened before.
3. Open the board, and give every unseen pin on it the current distance plus 1.
4. Stop when a target pin receives its distance. Return `-1` when the queue runs out.

The key insight is that each board needs to be opened only once. BFS pops pins in order of distance, so the first pin that opens a board has the smallest distance $d$ of all pins on it. Every other pin on the board is then at most $d+1$ away. A later pin on the same board has distance at least $d$, so it could offer only $d+1$ or more.

Part 3 uses the same search. Every pin of the first board starts at distance 0, and the search stops at the first pin of the second board. This multi-source BFS acts like one extra start node linked to all source pins. If the boards share a pin, the answer is 0 before the search starts.

**Why it is optimal:** Let $N$ be the total number of (board, pin) memberships. The search is correct because BFS assigns distances in nondecreasing order when every hop costs 1. For a single query on raw input, any correct algorithm must read all $N$ memberships in the worst case. Take an input with no path where the two pins sit in separate groups, and suppose that one membership is unread. That entry could have named a pin of the other group and created a path, so the algorithm could not tell the two inputs apart. The $O(N)$ expected time therefore matches this $\Omega(N)$ bound.

**Complexity:** Let $B$ be the number of entries. Building the maps takes $O(N + B)$ expected time and memory with hash tables. The search reads each board's pin set once and each pin's board set once, so it takes $O(N)$ time. The queue and distances take memory proportional to the number of pins.

| Function | Time | Extra memory |
|---|---|---|
| `are_connected`, `pin_distance`, `board_distance` | $O(N + B)$ | $O(N + B)$ |
| `shortest_path_score` | $O(N + B)$ | $O(N + B)$ |
| `weighted_board_distance` with $E$ links and $P$ pins | $O(N + B + (P + E)\log(P + E))$ | $O(N + B + E)$ |
| `mixed_cost_distance` with $E$ links | $O(E)$ | $O(E)$ |

**Variants:**

- **Score-based phone screen:** The source says that its sample outputs are inconsistent, so I agree on the unit and on the "no path" value before I code. A shortest chain of $h \ge 1$ hops uses $h$ boards, so it makes $h - 1$ board moves. The code computes hops once and converts at the end. In board moves, "same pin" and "same board" both score 0, so I say this aloud.
- **Stored hop weights:** BFS no longer works, because a route with more hops may cost less. I use Dijkstra's algorithm and start every pin of the first board at cost 0. I return the first target pin that is popped from the heap. The cost is final at the pop, but it may still drop after the push.

**Follow-ups:**

1. **Different weights:** Use multi-source Dijkstra as above, provided that no weight is negative. If the weight belongs to a board and not to a pin pair, keep the board as a node. Entering the board costs its weight and leaving it costs 0, which avoids storing the pairs.
2. **Mixed 0 and 1 costs:** Take the links `s -> t` with cost 1, `s -> a` with cost 0 and `a -> t` with cost 0. Ordinary BFS sees `t` first from `s` and fixes its distance at 1. The true distance is 0 through `a`. BFS assumes that every link adds the same amount, and this example breaks that assumption. The fix is 0-1 BFS with a double-ended queue. A node reached by a cost 0 link goes to the front, and a node reached by a cost 1 link goes to the back. The queue stays sorted by cost, so no heap is needed. A node may enter the queue again with a lower cost, and it is final only when it is popped.
   Such links appear when board nodes join the graph, for example with cost 1 to enter a board and cost 0 to leave it. The links must be one-way. If both directions cost 0, all pins of a connected group collapse to distance 0. The multi-source search over pins avoids this risk, so I prefer it for part 3.
3. **Very large boards:** The two maps need $O(N)$ memory, while the pair graph needs $O(\sum_b s_b^2)$. The opened-board set also matters. Without it, a board of $s$ pins is scanned $s$ times, so the time becomes quadratic again even though the memory stays small.
4. **Many queries:** Build the maps once and reuse them. For connectivity, label the connected components once in $O(N)$ time and answer each query by comparing two labels. For distances, run one search per query, and search from both ends when the graph is large. The two-sided search often visits far fewer pins, but its worst case is still $O(N)$. A table of all pairs is reasonable only for a small number of pins.
5. **Return the chain:** Store the parent pin and the board used when a pin first receives its distance. Walk back from the target and reverse the list.
6. **New saves between queries:** Add the pin and the board to both maps in $O(1)$ expected time. A union-find structure keeps connectivity current when data is only added. Removing a save can split a group, and plain union-find cannot undo a merge, so I would relabel the affected group or rebuild in batches. Cached distances must be cleared or given a short lifetime.

**Pitfalls:**

- Counting board steps as hops doubles the answer, because each hop passes through one board.
- Skipping the opened-board check gives right answers but quadratic time on one large board.
- Testing only one pin from the source board gives a wrong answer for part 3.
- Returning `-1` for the same pin or for boards that share a pin is a common slip. Check the 0 case first.
- Storing pins and boards in one dictionary merges a pin and a board that have the same name.
- A recursive depth-first search answers connectivity but fails on long chains, because Python's default recursion limit is 1000. It also does not give shortest distances.
- Stopping Dijkstra when a target is pushed can return a cost that is too high.

- Setting "not reached" to infinity can hide a real route when the weights are huge, because the sum itself becomes infinity. The code limits each weight and checks whether the pin was reached.

**Time plan:** The source suggests that you practice both forms of BFS until you can write them in about 10 minutes. Check the three source distances by hand first.

**How to say it in the interview:**

1. "I will confirm the unit first. Two pins on one board are 1 hop apart, the same pin is 0, and no path gives -1."
2. "Linking every pair of pins on a board is quadratic in the board size. I will keep pin to boards and board to pins, and find neighbors when I need them."
3. "Every hop costs 1, so BFS gives the shortest distance. I open each board once, because the first pin that reaches it is already the closest one."
4. "For two boards, I start from all pins of the first board at distance 0 and stop at the first pin of the second board."
5. "I will trace pond to picasso. Decor gives hotel at 1, travel gives lake at 2, and doodle gives picasso at 3."
6. "The cost is linear in the number of saves. With stored weights I switch to Dijkstra, and with only 0 and 1 costs I use a double-ended queue."
