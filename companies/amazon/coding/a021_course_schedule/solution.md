# a021 solution: Course Schedule with ordering and cycle follow-ups

**Clarifying questions:**

- Does `[a, b]` mean that b comes before a? I would restate it with a pair: "For [1, 0], I take 0 first."
- Are the labels exactly 0 to `num_courses - 1`, and should I check them?
- Can pairs repeat, and can a course list itself as a prerequisite?
- How large are the inputs, and can one chain be very long?
- Do you want only yes or no, or will you also want the order or the cycle?
- If no order exists, should I return `None`, an empty list or an error?

**Brute force:** Try every order of the $V$ courses and check all $E$ pairs against it. The time is $O(V! \cdot (V + E))$ and the extra space is $O(V)$. A better simple method scans all courses again and again, and each time takes any course whose prerequisites are done. That method can need $V$ scans, so its time is $O(V \cdot (V + E))$.

**Optimal approach:** The key insight is that a course is ready when its number of unfinished prerequisites is zero, and that number changes only when one of its prerequisites is finished. So I keep a counter per course and never rescan. This is Kahn's algorithm for topological sorting.

1. Build `unlocks[b]`, the list of courses that need b. Set `unmet[a]` to the number of pairs in which a is the waiting course.
2. Put every course with `unmet` equal to zero in a queue.
3. Take a course from the queue and add it to `order`. Lower `unmet` by one for each course that it unlocks, and queue any course that reaches zero.
4. When the queue is empty, all courses can be finished exactly when `order` holds all $V$ courses.

**Trace of the five-course example:** The pairs are [1, 0], [2, 1], [3, 2], [1, 3] and [4, 3]. The counters start at 0, 2, 1, 1, 1, so the queue holds only course 0.

| Step | Taken | Counters after (courses 0 to 4) | Queue after |
|---|---|---|---|
| 1 | 0 | 0, 1, 1, 1, 1 | empty |

Only one of five courses came out, so the answer is `False`. Course 1 still waits for course 3.

**Why it is correct:**

- **The order is valid:** A course enters the queue only when its counter is zero, which means that all its prerequisites were already taken.
- **Too few courses means a cycle:** Every course left over still has a prerequisite that is also left over. Follow such prerequisites from any left-over course. The number of courses is finite, so some course repeats, and the part between the two visits is a cycle.
- **A cycle means too few courses:** Look at the first course of a cycle that would be taken. Its prerequisite on the same cycle was not taken yet, so its counter was above zero. This is a contradiction, so no course on a cycle is taken.

**Why it is optimal:** Suppose that an algorithm answers `True` without reading some pair. Replace that pair with `[a, a]`. The algorithm sees the same input and still answers `True`, but the right answer is now `False`. So a correct algorithm must read all $E$ pairs before it can answer `True`, which gives $\Omega(E)$. An algorithm that returns an order must also write $V$ labels, so that version needs $\Omega(V + E)$. The algorithm matches the bound for the order. For the yes-or-no question alone, courses that appear in no pair could be skipped with a hash map, but the arrays are simpler.

**Complexity:** The time is $O(V + E)$. Each course enters the queue at most once, and each pair is handled once in the build and at most once in the loop. The space is $O(V + E)$ for the lists, the counters and the queue.

**Variants:**

1. **Name the order:** See follow-up 1. If the interviewer describes recipes and supplies instead, the counters work the same way. The supplies are the starting queue, and the full entry is a076.
2. **Undescribed variant:** The candidate said that the method did not change. So I would map the new story to courses and pairs, say which way each edge points, and then ask whether the goal is a yes or no, an order or a cycle.
3. **Smallest order (`smallest_order`):** Replace the queue with a min-heap. At each position, the only courses that can come next are the ready ones, and taking the smallest one is safe because any ready course can still lead to a full order. So each position gets the smallest possible label. Each course is pushed and popped once, so the time is $O(V \log V + E)$ and the space is $O(V + E)$.
4. **Every course on a cycle (`courses_on_cycles`):** A strongly connected component is a largest group of courses that can all reach each other. A course is on a cycle exactly when its component has at least two courses or when it needs itself. The code finds the components with two graph searches (Kosaraju's algorithm). The time is $O(V + E)$, plus $O(V \log V)$ to sort the output.

**Follow-ups:**

1. **Return one valid order (`course_order`):** The order in which courses leave the queue is already an answer, so I append each one to a list. If the list has fewer than $V$ courses, I return `None`. I would build this version first, because `can_finish` then needs one line. The cost does not change.
2. **Print one cycle (`find_cycle`):** I run a depth-first search with three colors. White means not visited, gray means on the current path, and black means finished. An edge into a gray course returns to the current path, so it closes a cycle. The cycle is the part of the path from that gray course to the end. A black course needs no second search, because everything after it was explored without finding a cycle. The time and space are $O(V + E)$.
   - **Why the search cannot miss a cycle:** Take the course on a cycle that turns gray first, and call it c. The search explores everything that c can reach through white courses before c turns black. All other courses on the cycle are white at that moment. So the search either finds some cycle earlier or reaches the course just before c and sees the edge back to gray c.
   - **A trap:** The courses left over from Kahn's algorithm are not the cycle. In the five-course example, course 4 is left over, but it only waits for the cycle.
   - **A second method:** Start at any left-over course and keep stepping to a left-over prerequisite until a course repeats. The repeated part is a cycle, and reversing it gives the prerequisite order. This reuses the counters and avoids a second search. Entry a002 implements it.

**Pitfalls:**

- **Edge direction:** The pair is `[course, prerequisite]`, so the edge goes from the second value to the first. Swapping them still gives the right yes or no, because reversing every edge keeps every cycle. It gives a wrong order, so a test of `can_finish` alone will not catch the mistake.
- **Two colors in the search:** With only "seen" and "not seen", the diamond example looks like a cycle, because course 3 is reached twice.
- **The whole path as the cycle:** The path can start before the cycle. In the five-course example the path is 0, 1, 2, 3, and course 0 must be cut off.
- **Recursion depth:** Python's default recursion limit is 1000, so a recursive search fails on a long chain. The code uses an explicit stack, and the tests use 50,000 courses.
- **Repeated pairs:** A repeated pair must appear in both the list and the counter, or in neither. If the list is a set but the counter is not, the counter never reaches zero.
- **Negative labels:** Python reads index -1 as the last item, so a bad label gives a wrong answer without an error. The code checks labels first.
- **Empty result:** `if not order` treats zero courses as a failure. Compare the length with `num_courses`, and test for `None` with `is None`.

**How to say it in the interview:**

1. "I will restate the pair first. [1, 0] means that I take 0 and then 1. Each course is a node, and the edge goes from the prerequisite to the course."
2. "Everything can be finished exactly when this graph has no cycle. Trying all orders is factorial, so I will count unfinished prerequisites."
3. "Courses with a count of zero go in a queue. Taking one lowers the count of the courses it unlocks. I will collect the order now, because it costs nothing extra."
4. "If I collect fewer than all the courses, the rest are stuck behind a cycle. The time and space are both O(V + E)."
5. "I will trace the diamond, then two courses that need each other, then a course that needs itself."
6. "To print a cycle, I use a depth-first search with three colors. An edge to a gray course closes the cycle, and I cut the path at that course."

One candidate ran out of time before coding the cycle, so I would keep the first part under about 12 minutes. In the L5 loop, behavioral questions took half of each one-hour round, which leaves about 30 minutes for code. Another had an interviewer who worked in Java, so I would explain Python details such as `for ... else` and `deque` as I write them.
