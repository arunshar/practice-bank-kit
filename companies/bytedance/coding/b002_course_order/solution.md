# b002: Solution

**Clarifying questions:**

- Does `[a, b]` mean that `b` comes first? Both directions appear in the reports, so I would confirm this before I write any code.
- Is any valid order fine, or do you want the smallest one?
- Can the input hold self-loops, repeated pairs or labels outside the range?
- Do you want only an empty list for a cycle, or also the cycle itself?
- How large are the inputs, and could a prerequisite chain be very long?

**Brute force:** Try every arrangement of the $n$ courses and check each one against all $m$ pairs. This costs $O(n! \cdot (n + m))$ time and $O(n)$ extra space. A better simple method scans all the pairs again before each pick to find a course with no unfinished prerequisite. It costs $O(n \cdot (n + m))$ time.

**Optimal approach:** Use Kahn's algorithm. Draw an arrow from each prerequisite to the course that needs it, and count the arrows into each course. This count is the indegree.

1. Put every course with indegree 0 into a queue, because nothing blocks it.
2. Remove a course from the queue and add it to the order.
3. Lower the indegree of each course that needed it. A course joins the queue when its count reaches 0.
4. When the queue is empty, compare the length of the order with $n$. The order is valid when the lengths match. A shorter order means that a cycle exists.

The key insight is that the indegree counts unfinished prerequisites, so a course enters the queue exactly when it can be taken. A course on a cycle waits for another course on the same cycle, so none of them ever reaches 0.

The converse also holds. Suppose that some courses are never removed. Each of them still has a prerequisite that was never removed. Walk from a stuck course to a stuck prerequisite again and again. The number of courses is finite, so the walk must repeat a course, and that repeat is a cycle.

**Dry run:** Take 3 courses and `[[1,0],[2,1]]`. The indegrees are `[0,1,1]`, so the queue starts as `[0]`. Removing 0 lowers course 1 to 0. Removing 1 lowers course 2 to 0. The order is `[0,1,2]` with length 3, so the plan is feasible. For `[[1,0],[0,1]]` with 2 courses, the indegrees are `[1,1]`. The queue starts empty, the order has length 0, and the answer is `False`.

**Why it is optimal:** The order form has to write $n$ labels, so it needs $\Omega(n)$ time. Any correct method also has to read every pair in the worst case. Suppose that it skips one pair of an input without a cycle. Replacing that pair with `[a, a]` creates a cycle, but the method would give the same answer, and that answer is now wrong. Together the order form needs $\Omega(n + m)$ time, and Kahn's algorithm matches it. The feasibility form has only the $\Omega(m)$ bound, because courses without pairs cannot affect the answer. A hash map that stores only the named courses would give $O(m)$ expected time.

**Complexity:** Building the graph takes $O(n + m)$ time. Each course is removed at most once and each arrow is followed at most once. The total is $O(n + m)$ time and $O(n + m)$ space.

**Variants:**

- **Smallest order:** Replace the queue with a min-heap of ready vertices. In any order that starts with the current prefix, the next vertex must be one of the ready vertices. Removing a ready vertex from an acyclic graph leaves an acyclic graph, so each ready choice can be completed. The smallest ready vertex is therefore the best next value, and induction on the position covers the whole order. The time is $O(m + n \log n)$, because each vertex is pushed and popped at most once. The space is $O(n + m)$. I do not claim that the $\log n$ factor is necessary, because the labels are small integers.
- **Custom edge format:** Keep the parser separate from the graph code. The parser maps each name to the next free integer and rejects malformed lines with the line number. The same Kahn code then does the check. I would ask for the exact format, and only the parser would change.
- **DFS order:** Follow arrows from each course to its prerequisites. White means unseen, gray means on the current path, and black means finished. A course finishes only after all its prerequisites finish, so the finishing sequence is already a valid order. An arrow into a gray course closes a cycle. The time and space are $O(n + m)$.
- **Reversed graph:** With arrows from course to prerequisite, indegree 0 means that no remaining course needs this one. Kahn's algorithm then produces the last course first, so the result must be reversed at the end. Feasibility does not change, because reversing every arrow keeps every cycle. Reversing the output of a min-heap run does not give the smallest order in general, so that variant should use the forward graph. For 3 vertices where 2 comes before 0, the reversed run gives `[2,1,0]`, but the smallest order is `[1,2,0]`.
- **USDS pairings and new-grad opener:** These reports use the same base problem beside other topics. The changed feasibility form is not described, so practice restating the graph and the direction before you code.

**Follow-ups:**

1. **Both algorithms:** I choose Kahn's algorithm when the order is needed, because it is a simple loop and the length check finds cycles. I choose DFS when the cycle itself must be shown, because the gray path holds it. Both take $O(n + m)$ time. A heap in Kahn's algorithm also gives the smallest order.
2. **Valid order after the yes or no answer:** The Kahn code already removes the courses in a valid order. I store each removed course and return the list when its length is $n$.
3. **Print the cycle:** When DFS meets a gray course, the cycle is the part of the path from that course to the end. The path reads as "needs", so I reverse it to read as "comes before". The courses left over by Kahn's algorithm are not enough, because they also include courses that only depend on a cycle.
4. **Duplicate dependencies:** A pair listed twice raises the indegree by two and stores two arrows. Removing the prerequisite lowers the count twice, so the result stays correct. For `[[1,0],[1,0]]`, the indegree of course 1 goes 2, 1, 0, and course 1 enters the queue once. The code breaks if only one side removes duplicates, such as sets for the arrows with a plain counter for the indegree.
5. **Word ladder:** Treat each word as a vertex and join words that differ in one position. The edges have equal cost, so breadth-first search reaches the end word by a shortest route. I store the parent of each word and walk back to build the sequence. To find neighbors, I group the words by pattern, such as `c_t`. Each group is read once and then deleted. For $N$ words of length $L$, building and looking up the patterns takes $O(N L^2)$ expected time and $O(N L^2)$ space. This method needs no fixed alphabet. The change from the course problem is that a queue here orders words by distance, while in Kahn's algorithm it holds ready courses in any sequence.

**Pitfalls:**

- Building the arrows in the wrong direction still gives the right feasibility answer, so a yes or no test does not reveal the mistake. Test the order with one pair.
- A visited set with only two states marks a diamond as a cycle. DFS needs three states.
- Recursive DFS fails on a long chain, because Python's default recursion limit is 1000. The code here uses explicit stacks, and a test runs a chain of 50,000 courses.
- A label of -1 silently reads the last entry of a Python list, so the code checks labels first.
- `find_order` returns `[]` both for a cycle and for zero courses. Call `can_finish` when that difference matters.
- `list.pop(0)` costs $O(n)$ per call, so use `deque.popleft()`.

**How to say it in the interview:**

1. "I will treat each course as a vertex. A pair `[a, b]` gives an arrow from b to a. Is that the direction you mean?"
2. "All courses can be finished exactly when this graph has no cycle, because courses on a cycle wait for each other."
3. "I will keep a count of unfinished prerequisites for each course, and a queue of the courses whose count is zero."
4. "I remove a course, add it to the order, and lower the counts of the courses that needed it. If I remove all n, the order is valid. Otherwise there is a cycle."
5. "Each course and each arrow is handled once, so the time and space are O(n + m)." Then trace a chain of three courses and a cycle of two.
6. "If you want the smallest order, I replace the queue with a min-heap. If you want the cycle itself, I use DFS with three colors."
