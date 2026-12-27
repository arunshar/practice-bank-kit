# w031: solution

**Clarifying questions:**

- Must the robot be on `E` after the last command, or is it enough to pass over it? I assume that the last position counts and that `E` is a normal cell.
- Do you want a shortest string, or any string that works? I solve the shortest one first and then give a method for large mazes.
- Does a blocked command still count as used? The rules say that the robot stays in place and the next command follows.
- Can the robot start on `E`? I assume not, and I accept a list of starts so that both cases work.
- How many open cells can there be? This decides whether an exact search is realistic.

**Brute force:** Try every string of length 0, 1, 2 and so on, and simulate it from each start. With $n$ open cells and a shortest answer of length $L$, this takes $O(4^L \cdot L \cdot n)$ time. It repeats a lot of work, because many strings lead to the same situation.

**Optimal approach:** Stop thinking about one robot with an unknown place. Track the set of all cells where the robot could be now.

1. Before any command, the set holds every start cell.
2. A command moves each cell in the set by the same rule. Two cells can land on the same cell, because walls hold one robot back while another catches up. The set can therefore shrink, and it never grows.
3. The string works exactly when the final set is $\{E\}$.

The key insight is that this set is fully known, although the robot's cell is not. The problem becomes a shortest path in a graph. Each node is a set of cells, each node has four outgoing edges, and the target is $\{E\}$. BFS solves it. A parent map stores the previous set and the command, so the string can be read backward from the target.

For `.E.` the sets are $\{0, 2\}$, then `L` gives $\{0, 1\}$, then `L` gives $\{0\}$, and `R` gives $\{1\}$, which is the exit.

**Why it is optimal:** Applying a string to the start set gives exactly the set of final cells over all starts. So a string works if and only if it labels a path from the start set to $\{E\}$. BFS visits nodes in order of distance, so the first path that it finds to $\{E\}$ has the fewest commands. This proves that the answer is shortest. It does not prove that the running time is the best possible.

For finite machines in general, a string that sends every state to one state is called a synchronizing word, and finding a shortest one is NP-hard. I do not claim that this hardness result covers grid mazes.

**Complexity:** Let $n$ be the number of open cells. There are at most $2^n - 1$ nonempty sets. Each one creates four new sets in $O(n)$ time, so the search takes $O(2^n \cdot n)$ time and space. This is a worst-case bound, and real mazes often reach far fewer sets. In a scratch run, 75 random mazes with 24 open cells in 5 x 5, 6 x 6 and 8 x 8 grids reached between 331 and 87,009 sets. The shape of the maze therefore matters as much as its size.

**Variants:**

- **Variant 1, large maze:** `universal_sequence_for_large_maze` merges two possible positions at a time.
  1. Pick two cells $a$ and $b$ from the current set.
  2. Run BFS over pairs of cells until both robots stand on one cell. There are at most $n(n-1)/2$ unordered pairs of different cells.
  3. Apply that string to the whole set. The set loses at least one cell, because $a$ and $b$ merged and merged robots stay together.
  4. When one cell is left, walk it to `E` by a normal BFS.

  With $k$ starts there are at most $k - 1$ merges. A shortest merge visits each unordered pair at most once, so it has at most $n(n-1)/2$ commands. The final walk has at most $n - 1$. The total length is at most $(k-1) \cdot n(n-1)/2 + (n-1)$, which is $O(n^3)$ and below $n^3$. The pair searches take $O(n^3)$ time in total. Moving the whole set through every command takes $O(n^4)$ in the worst case. The result is valid but need not be shortest. On four random mazes with 33 open cells it used 17 to 22 commands, and the shortest answers have 13 to 15.
- **Variant 2, known starts:** Only the first set changes. With one known start, the search is a plain shortest path.
- **Variant 3, stop at the exit:** Every command now maps `E` to `E`. Nothing else changes. The shortest answer is never longer than in the base problem. A string that works in the base problem brings each robot to `E` at some moment, and with this rule the robot then stays there.

**Follow-ups:**

1. **Does a string exist for every valid maze?** Yes, so the assumption in the statement is not needed. Take two possible cells $p \ne q$. Let the trail be a shortest path from $p$ to $q$, written as commands. Issue the first command of the trail. The robot from $p$ moves along the trail. If the robot from $q$ also moves, its step joins the end of the trail, so the trail keeps its length. If it is blocked, the trail gets one command shorter.

   Suppose that the second robot is never blocked again. Then the same trail repeats, and each full round shifts that robot by the same offset, which is the difference between the two positions. The offset is not zero, because the robots stand on different cells. A finite maze cannot allow this forever, so the trail must shrink at some point. After finitely many steps the robots meet. Repeat this for the other cells, and then walk the single remaining cell to `E`.
2. **How would you make the shortest search faster?** I see three options.
   - Store a set as the bits of one integer. A command becomes two masks and one shift, so its cost depends on machine words and not on separate cells.
   - Skip a set when a set already kept is a subset of it. Any string that finishes the larger set also finishes the smaller one, and BFS found the smaller one no later, so the shortest length is safe. The direction matters, because skipping a smaller set in favor of a larger one can lose the answer. In a scratch run on 25 random mazes with 20 open cells, this cut the sets by a factor of about 1.5 to 6.4. A plain scan for subsets still made the whole run about four times slower.
   - Use A* search. The largest distance from any cell in the set to `E` is a lower bound on the commands still needed, because one command reduces a cell's distance by at most 1.
3. **Can you bound the length for the large maze?** The bound is the one in Variant 1. It follows from at most $k - 1$ merges and from the fact that a shortest merge never repeats a pair.
4. **What about many robots that hear the same commands?** The same code solves it. The set of possible cells of one robot becomes the set of actual cells of all robots. This assumes that robots can share a cell. If they block each other, the order of moves matters and robots cannot merge, so it is a different problem.
5. **What if the robot reports whether it was blocked?** The plan can now branch. After each command, the report splits the set into the cells that were blocked and the cells that moved. A plan must handle both parts, so its length is the longer of the two branches plus one. The fixed string is still a valid plan, so the best plan is never longer in the worst case. The puzzle of finding one odd coin among twelve has the same form, because each weighing splits the set of possible answers.
6. **What if a command can fail silently?** If any command can fail, then all of them can. A robot that never moves ends where it began. No fixed string can then guarantee the exit unless `E` is the only start. The goal must change to a high probability of success. I would track a probability for each cell in place of a set, or ask for a sensor.
7. **How would you test it?** Do not compare strings, because ties are common. Simulate the returned string from every start with separate code, and compare only the length with a brute force on small mazes. For the large-maze method, check that the string works, that it is within the length bound, and that it is not shorter than the shortest answer.

**Pitfalls:**

- Do not stop when some robot reaches `E`, or when each robot has visited it once. The whole set must equal $\{E\}$ at the same moment.
- Do not find a path for each start and join the paths. Later commands move the robots that have already arrived. This idea works only when the robot stops at the exit, and even then you must replay each path on all robots.
- Keep blocked robots in the set. If you drop them, you lose real positions.
- A negative row or column reads the far side of a Python list without an error. The code looks up neighbors in a dictionary of open cells, so this cannot happen.
- Use `frozenset` for the visited sets, because a normal `set` cannot be a dictionary key.
- Build the transition table once. A bounds check for each cell in each set is slower and easier to get wrong.

**What the round grades:** The source says that the change of view to a set of positions carries the grade, and that the BFS code comes second. State that view in the first five minutes.

**How to say it in the interview:**

1. "I will confirm two rules first. The robot must be on the exit after the last command, and it can pass over the exit before that."
2. "I do not know the robot's cell, but I know the set of cells where it could be. Each command maps that set to a new set, and I want the set that holds only the exit."
3. "That is a shortest path over sets, so BFS gives a shortest string. Let me trace `.E.` to check it."
4. "I will write the move of one cell as a table first. The search over frozen sets is then a short loop with a parent map."
5. "The number of sets can be exponential. For a large maze I merge two positions at a time with BFS over pairs. The string then has length $O(n^3)$, and I give up the shortest answer."
6. "I will test by simulating the string from every start, and I will compare lengths with brute force on tiny mazes."
