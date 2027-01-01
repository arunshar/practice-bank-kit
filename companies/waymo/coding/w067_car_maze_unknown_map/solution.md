# w067: Solution

**Clarifying questions:**

- Is any path fine, or do you want the shortest one?
- May I continue from any position that I have seen, or does the car have to drive there?
- Can roads be one-way? If so, a real car may not be able to drive back.
- Is the maze finite? If not, how many steps may I use before I give up?
- Do I return the positions, the directions, or only whether a path exists?
- Can there be several goals, and can the start be a goal?

**Brute force:** Try every route that repeats no position, and go back after each failure. This is correct and it stops, because a route without repeats has a limited length. It explores the same position once for each route that leads there, so it can take exponential time in the number of positions.

**Optimal approach:** Remember every position that was seen, and never put it on the list twice. A position that leads to the goal does so no matter how the car got there, so one visit is enough.

1. Put the start on a stack, and store that it has no parent.
2. Take the newest position from the stack. If it is a goal, follow the parents back to the start and reverse the list.
3. Otherwise ask for its neighbors. For each neighbor that was not seen before, store the present position as its parent and put it on the stack.
4. When the stack is empty, every reachable position was visited, so return `None`.

This is depth-first search with an explicit stack. The rule about unknown positions holds by itself, because only the start and returned neighbors ever enter the stack.

**Why it is optimal:** Take a maze without a goal. Before a program may answer `None`, it must ask for the neighbors of every reachable position. Otherwise an unvisited position could hide a new road to a goal, and the answer would be wrong. So at least $V$ visits are needed for $V$ reachable positions, and this search makes exactly $V$. It also reads each reported neighbor once.

**Complexity:** Let $V$ be the number of reachable positions and $E$ the number of neighbors that all calls return together.

| Function | Time | Extra space |
|---|---|---|
| `find_path`, `find_shortest_path` | $O(V + E)$ expected | $O(V)$ |
| `find_path_within` | as above, with $V$ at most `max_visits` and $E$ counted for the visited positions | $O(V + E)$ |
| `drive_to_goal` | $O(V + E)$ expected, with at most $2(V - 1)$ moves | $O(V)$ on a grid |

The times count the calls as constant work and use expected constant time for each lookup. In the limited version, revealed positions that were never visited also take space.

**Variants:**

1. **The car must really drive:** The stack version jumps from one branch to another, and a real car cannot do that. Keep the trail from the start to the car, and for each cell of the trail the neighbors that are still untried. Drive to an unseen neighbor when there is one. Otherwise remove the last cell from the trail and drive back one cell. The trail never contains a dead end that the car has left, so it is the answer when the car reaches a goal.
   - Each cell except the start is entered once for the first time, and it is left backward at most once. This gives at most $2(V - 1)$ moves. Without a goal the count is exactly $2(V - 1)$, and the car ends on its start.
   - After each move, the code compares the position of the car with the position that it expects. A wrong belief about the position would make every later answer wrong.
2. **Shortest path:** Take the oldest waiting position and not the newest. This is breadth-first search. Positions then leave the queue in order of distance, so the first goal that leaves the queue is a nearest one. In the code, only one argument differs.
3. **A map that may never end:** Count the visits and stop at the limit. Use the breadth-first order here as well. Depth-first search can follow one endless road and miss a goal next to the start. Breadth-first search reaches a goal at distance $d$ after it has visited at most the positions within distance $d$. On an open grid that is $2d^2 + 2d + 1$ positions, or 61 for $d = 5$.

**Follow-ups:**

1. *Shortest path.* I use breadth-first search, because every step costs the same. Depth-first search finds some path, and that path can be much longer. The source adds that depth-first search needs less memory. With a stored set of seen positions, both use $O(V)$ space in the worst case, so I would not rely on that point here.
2. *Limit on the steps.* The source suggests a cap such as four times the number of known positions. A correct version stays below this cap, because it visits each known position once and drives at most $2(V - 1)$ moves. The cap therefore catches a program that runs in circles. It does not stop a correct search on an endless map, because the number of known positions keeps growing too. For that case I use a fixed limit, and I keep "no path exists" apart from "I gave up".
3. *Calls to move.* At most $2(V - 1)$, as shown above. The order in which the car tries the neighbors has a large effect in practice, but it does not change this bound. Driving the shortest path is a different task, because the car first has to learn the map.
4. *Roads with lengths.* I use Dijkstra's algorithm, which always continues from the position with the smallest known distance. It works with the same three methods if `neighbors` also returns the lengths, and the lengths must not be negative.
5. *Known goal coordinates.* On a grid, I use A* with the Manhattan distance as the estimate for the shortest path. For a driving car, I try the neighbors that are closer to the goal first. Neither change improves the worst case, where the goal cannot be reached.
6. *A road closes.* I treat a failed move as new information. I remove the road from the known map, and I plan again from the present cell. The trail is then no longer a safe way back, so I search for a way through all known roads.
7. *Tests.* I write a fake maze from a picture. It raises an error for a question about a position that was not revealed, and it counts visits and moves. I compare the results with a slow method on random mazes. Fixed cases are a loop, a dead end, a closed goal, a start that is a goal, and a long corridor.

**Preparation notes from the source:**

- Practice depth-first search with an explicit stack and parents until you can write it without thinking about the path.
- Prepare a small wrapper class for the maze interface, so that you can start quickly on the real prompt.
- Have a short answer ready for the choice between the two searches.

**Pitfalls:**

- The source names one common failure. A search without a set of seen positions never ends when two positions are neighbors of each other.
- In the breadth-first version, changing the parent of a position that is already waiting can make the path longer. Store the parent only the first time.
- A list of all driven cells is not the path, because it contains the dead ends twice.
- Returning `None` after the limit was reached claims something that the program does not know.
- A recursive version fails on a long corridor, because Python's default recursion limit is 1000.
- Checking the goal only when a position is revealed misses a start that is already a goal.

**How to say it in the interview:**

1. "I want to confirm two things. Is any path fine, and may I continue from every position that I have seen?"
2. "This is a graph that I discover step by step. I keep a set of seen positions, so a loop cannot trap me."
3. "I use a stack and store the parent of each position when I first see it. At the goal I follow the parents back."
4. "Every reachable position is visited once, so the time is linear in positions and roads."
5. "If you want the shortest path, I replace the stack with a queue and change nothing else."
6. "If the car has to drive back out of dead ends, I keep the trail and drive at most two moves per cell."
