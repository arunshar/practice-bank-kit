# g051 solution: belief-state BFS over sets of cells

## Clarifying questions

**Exit as a start:** Can I start on `E`? I assume no, because that walker has already escaped.

**Stopping at the exit:** Once a walker reaches `E`, does it stay out of play for the rest of the string? The prompt says yes.

**Output choice:** Is any shortest string accepted, or must it be the smallest in dictionary order? The prompt accepts any shortest string.

**Edge moves:** Does a move off the grid behave like a move into a wall? The prompt says yes.

**Size:** How many open cells can there be? At most 20 here, which tells me an exponential state space of $2^{20}$ is allowed.

**No floor cells:** What should I print when there is no `.` at all? I will print the empty string.

## Brute force

Try every command string in order of length, first length 1, then length 2, and so on. For each string, simulate every start and check that all of them touch `E`.

With answer length $L$ and $n$ starts, this costs $O(4^L \cdot n \cdot L)$ time. The answer can be dozens of moves long, so this is hopeless beyond tiny mazes.

A second weak approach is to track one cell and plan a path for it, or to push greedily in one direction. That was the trap in the reported interview. A path that works for one start can leave another start stuck forever.

## Optimal approach

**Key insight:** Since you never learn anything while moving, the only thing that matters after a prefix of commands is the set of cells where you might still be. This set is called the belief state.

Every command maps the whole set to a new set. Each cell moves one step, a blocked cell stays put, and a cell that lands on `E` leaves the set because that start has escaped.

The start state is the set of all `.` cells. The goal state is the empty set, which means every start has escaped.

All commands cost one step, so a plain BFS over belief states finds a shortest command string. If BFS runs out of states without reaching the empty set, the answer is `-1`.

**Representation:** Give each `.` cell a bit index, so a belief state is an integer bitmask with at most 20 bits. The `parent` dictionary stores each mask's previous mask and command, so we can rebuild the string at the end.

**Fast transitions:** The image of a set under a move is the OR of the images of its single cells. I precompute, for each move and each 8-bit chunk of the mask, a table of 256 ORed images. One transition then costs about $\lceil n/8 \rceil$ table reads, which is 3 reads for 20 cells.

**Why walls help:** Two different cells can land on the same cell after a move. For example, a cell against the left wall and the cell to its right both end up against the wall after `L`. The set never grows, and pushing into walls is how it shrinks.

## Why it is optimal

BFS explores belief states in order of distance from the start state, and every edge has weight one. The first time it reaches the empty set, no shorter string can exist, because any shorter string would correspond to a shorter path in the same graph.

The belief-state graph is the exact model of the problem. Two command prefixes that give the same belief set behave the same on every continuation, so merging them in `visited` loses nothing.

Finding a shortest synchronizing or homing string for a general automaton is NP-hard, so no polynomial algorithm is expected for the shortest answer. The exponential state space is therefore reasonable, and the small cell limit is the intended escape hatch.

## Complexity

Let $n$ be the number of `.` cells, with $n \le 20$.

**Time:** At most $2^n$ belief states, with 4 moves each, and each move costs $O(n/8)$ with the chunk tables. That gives $O(4 \cdot 2^n \cdot n/8)$ in the worst case, about 12.6 million table reads for $n = 20$ ($4 \cdot 2^{20} \cdot 3$). In practice the reachable states are far fewer, because sets only shrink.

**Space:** $O(2^n)$ for the `parent` dictionary in the worst case, plus $O(4 \cdot \lceil n/8 \rceil \cdot 256)$ for the tables.

## Variants

**Variant A (known subset of starts):** Start the BFS from the mask of the given cells. Nothing else changes. The code exposes this as `shortest_escape_sequence(grid, starts=...)`.

**Variant B (several exits):** Treat every `E` as an absorbing cell, so any cell that lands on any exit drops out. The code already handles any number of exits.

**Variant C (synchronize without an exit):** Turn `E` into floor and stop BFS at the first set of size one. This is the classic synchronizing word problem. It is impossible when the floor cells form more than one connected component, because a walker can never leave its component. The code exposes this as `shortest_synchronizing_sequence`.

**Variant D (decision only):** An answer exists exactly when every `.` cell is connected to `E`. A single BFS or flood fill from `E` checks this in $O(HW)$ time. The code exposes this as `is_escapable`.

## Follow-ups

**1. The right state:** A single cell is wrong because you do not know where you are. The right state is the set of cells you could be in, since that set fully determines what any later command will do.

**2. Why walls help:** A wall is the only thing that makes two positions merge. Without walls, every move just shifts the set, and it never shrinks except by escaping. Pushing in one direction several times packs many positions into one row or column.

**3. Search size and speed:** The bound is $2^{20}$, about one million states. Store states as integers, use a dictionary or a `bytearray` of size $2^n$ for `visited`, and use the 8-bit chunk tables so a transition is a few lookups. Avoid frozensets in the hot loop, because hashing them is slow.

**4. Much larger mazes:** Give up on the shortest answer and use a greedy method that is always valid. Pick any position still in the set, compute a shortest single-walker path from it to `E`, and apply that path to the whole set. That position escapes, and every other position stays inside its connected component, so it can still reach `E` later. Each round removes at least one position, so there are at most $n$ rounds. The total length is at most $n$ times the maze diameter, and the work is $O(n \cdot HW)$ per round. The code exposes this as `greedy_escape_sequence`. A stronger heuristic picks the position whose path removes the most positions from the set.

**5. Deciding existence fast:** Yes. Flood fill from `E`. If every `.` cell is reached, the greedy method above builds a valid string, so an answer exists. If some `.` cell is not reached, that start can never touch `E`, so the answer is `-1`.

**6. Testing:** Write `simulate` and check every start against the returned string, which proves validity. For tiny mazes, compare the length against exhaustive search over all strings up to a small length, which proves optimality. For medium mazes, compare against an independent BFS written with frozensets. The test file does all three with fixed random seeds.

## Pitfalls

**Wrong state:** Tracking one position, or greedily pushing one way, gives strings that fail for some starts.

**Forgetting absorption:** If escaped positions stay in the set and keep moving, they can wander off `E`, and the search looks for the wrong goal.

**Off-grid moves:** A move past the edge must leave the position unchanged, and it must not raise an index error. Python negative indices are a common silent bug here.

**Empty start set:** With no `.` cells, return the empty string at once. BFS that checks the goal only on new states would miss this.

**Goal check timing:** Check the goal when a state is generated, or when it is popped, but be consistent so the length stays minimal.

**Disconnected starts:** Without the flood fill check, BFS still returns `-1` correctly, but it may explore many states first. Run the $O(HW)$ check first in production code.

**Example size:** The worked example has 26 non-wall cells, which is above the stated limit of 20. The record still treats it as valid, and the code solves it in milliseconds, so I kept it unchanged.

## How to say it in the interview

1. "I cannot see my position, so my state is the set of cells I might be in. I start with all floor cells and I want to reach the empty set."

2. "Each command maps that set to a new set. Blocked cells stay, cells that hit the exit drop out, and walls let cells merge, so the set never grows."

3. "All commands cost one, so BFS over these sets gives a shortest string. I store each set as a bitmask, which is at most $2^{20}$ states."

4. "I keep a parent map from each mask to the previous mask and command, and I rebuild the string when I first see the empty mask. If BFS ends without it, I return -1."

5. "Existence alone is a flood fill from the exit. For large mazes, I would switch to a greedy method that rescues one position at a time, which is always valid but not always shortest."

6. "To test, I simulate every start against the output, and I compare lengths with exhaustive search on tiny random mazes."
