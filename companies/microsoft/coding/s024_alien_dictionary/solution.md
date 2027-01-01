# s024: Alien dictionary: recover a character order from sorted words (solution)

**Clarifying questions:**

1. What should I return when no order exists? The source says the empty string.
2. Is any valid order accepted, or do you want a specific one? The source accepts any.
3. Must a letter without constraints appear in the answer? I assume yes, because the output is the whole character order.
4. Can the list hold equal words, empty words, or a longer word before its own prefix? I allow the first two, and the source calls the last one invalid.
5. Is the alphabet limited to 26 letters? I do not rely on that.

**Brute force:** Try every permutation of the $V$ distinct letters, and check whether the list is sorted under it. One check costs $O(C + N)$ for $N$ words with $C$ characters in total. The full cost is $O(V! \cdot (C + N))$, which is too slow beyond about ten letters. The test file uses this method as its reference.

**Optimal approach:** Turn the evidence into a directed graph, and then order the graph.

1. Create one node for every letter of every word, before adding any edge.
2. Compare each pair of neighboring words. At the first position where they differ, add an edge from the earlier word's letter to the later word's letter. Raise the indegree (the number of incoming edges) only when the edge is new.
3. If the two words do not differ and the first one is longer, report failure.
4. Run Kahn's algorithm. Put every letter with indegree 0 in a queue. Take a letter out, append it to the answer, and lower the indegree of its followers. A follower that reaches 0 joins the queue.
5. If the answer is missing a letter, the graph has a cycle, so report failure.

The key insight is that dictionary order is decided at the first difference. Each neighboring pair therefore gives at most one fact of the form "u comes before v". A set of such facts is a graph, and listing its nodes so that every edge points forward is a topological sort.

Here is the trace for example 2, `["mq", "md", "qd", "qk", "dm", "kk"]`. The new edges are q to d, m to q, and d to k, and the last two pairs only repeat known edges. The starting indegrees are m 0, q 1, d 1 and k 1.

| Step | Queue before | Letter taken | Indegree change | Queue after |
|---|---|---|---|---|
| 1 | m | m | q becomes 0 | q |
| 2 | q | q | d becomes 0 | d |
| 3 | d | d | k becomes 0 | k |
| 4 | k | k | none | empty |

The answer is `"mqdk"`.

**Why it is optimal:** The method is correct for three reasons.

- **Neighbors are enough:** An order that respects every edge, on a list without a prefix conflict, puts each word at or before the next one. Dictionary order is transitive, so the whole list is sorted. In the other direction, any order that sorts the list must respect every edge.
- **Nothing valid is rejected:** Suppose Kahn's algorithm stops early. Every remaining letter still has a remaining letter before it. Walking backward through finitely many letters must repeat one, and the repeat is a cycle. No order can satisfy a cycle.
- **The time is a lower bound:** Take the one-word input that holds $C$ copies of `a`. Suppose a correct algorithm answers `"a"` without reading some position. Change that position to `b`. The algorithm sees the same data and gives the same answer, which now lacks `b`. A correct algorithm must therefore read all $C$ characters of this input, so the worst case needs $\Omega(C)$ time.

**Complexity:** Let $E$ be the number of distinct edges. Each neighboring pair adds at most one edge, so $E \le N - 1$ for $N \ge 1$. Building the graph takes $O(C + N)$ time, and Kahn's algorithm takes $O(V + E)$, which is no larger. The total is $O(C + N)$ expected time, because the code uses hash tables. The extra space is $O(V + E)$, and the two words being compared are also in memory. The source states the same cost as $O(N + E)$ time and $O(C + E)$ space, but there $N$ is the number of characters and $C$ is the number of distinct characters.

**Variants:**

- **Answer checker:** Turn each word into the list of its letters' positions in `order`. The words are sorted exactly when each of these lists is at most the next one, and Python's list comparison already puts a prefix first. Then confirm that `order` holds the same letters as the words, with no repeat. The time is $O(C + N + L)$ for an order of $L$ letters. The checker shares no code with the solver, so a bug in the graph step cannot hide itself.
- **Smallest order:** Replace the queue with a min-heap, and take the smallest ready letter each time. Only ready letters can come next, so the smallest one gives the best possible next position, and in an acyclic graph every ready letter can be extended to a full order. The time is $O(C + N + V \log V)$.
- **Number of answers:** If exactly one letter is ready at every step, each choice is forced and the order is unique. If two letters are ready at the same moment, either one can come next, so at least two orders exist. A cycle or a prefix conflict means that there is none.
- **Explain the failure:** After Kahn's algorithm stops, keep the letters whose indegree is still positive. Store one remaining predecessor for each, walk backward until a letter repeats, cut off the part before the repeat, and reverse the rest. This adds $O(V + E)$ time. Some remaining letters are only behind the cycle, so returning all of them would be wrong.
- **Check a known alphabet:** Map each letter to its rank, and check that every edge goes from a lower rank to a higher one. No topological sort is needed. The time is $O(C + N + L)$ for an order of $L$ letters.
- **Separate failure value:** `find_order` returns `None` on failure, so `""` has only one meaning there. `alien_order` maps `None` to `""`.

**Follow-ups:**

1. **Why neighbors and the first difference are enough:** Dictionary order compares words at the first difference and ignores the rest. In `["ad", "bc"]`, the only fact is a < b, and adding d < c would invent a constraint. Pairs that are farther apart add nothing new, because sortedness of neighbors implies sortedness of the whole list.
2. **Testing with several valid answers:** I would not compare against one fixed string. A checker confirms that the answer holds the right letters and that every neighboring pair is sorted under it. I would run it on a letter without constraints, a repeated constraint, a list with several valid orders, a cycle and the prefix case `["abc", "ab"]`. The two failure cases must return exactly `""`. For random small lists, a search over all permutations tells me whether any order exists.
3. **A stream of words:** Keep the previous word, the letters, and the distinct edges. The code already does this, so it accepts a generator. The memory is $O(V + E)$ plus the two words being compared, and $E \le V(V-1)$ no matter how long the stream is.
4. **Many machines:** Split the sorted list into consecutive chunks, and give each chunk the first word of the next chunk as an overlap. Each machine returns its letters, its distinct edges and a prefix-conflict flag. One machine merges the sets and runs a single topological sort. The merge is small because the result size depends on the alphabet. Without the overlap word, the constraint at each boundary would be lost.
5. **Appended words:** Each new word adds at most one edge u to v. If the edge is new, search from v and see whether u can be reached. If it can, this word closes a cycle and is the first bad one. One search costs $O(V + E)$, and repeated edges need no search. A prefix conflict is found directly when the word arrives.
6. **Depth-first search:** It works in the same time. Mark letters as unvisited, active or done, and report a cycle when an edge reaches an active letter. The reversed finishing order is the answer. I prefer the queue because its cycle check is a length comparison and it uses no recursion. Recursive code in Python can hit the default limit of 1000 on a long chain of letters.
7. **Dirty data:** Count how many pairs support each edge, and use `find_conflict` to show the contradictions. Finding the fewest edges to remove is the minimum feedback arc set problem, which is NP-hard on general directed graphs. In practice I would drop the least supported edge on each cycle until none is left, and I would tell the user that this is a heuristic.

**Pitfalls:**

- Letters are lost when nodes are created only while adding edges. Create all nodes first.
- Suppose the followers are kept in a set, but the indegree is raised for every repeated edge. An edge that appears twice then raises the indegree twice and lowers it only once. The letter never becomes ready, and a valid input looks like a cycle.
- Code that keeps comparing after the first difference adds false edges.
- The prefix check is easy to forget because `zip` ends quietly at the shorter word. Test for a strictly longer first word, so that equal words stay valid.
- Python sets of strings can iterate in a different order in each run. The code keeps follower lists, so the same input gives the same answer every time.
- The code should not assume an array of 26 slots unless the interviewer confirms the alphabet.
- The graph is only half of the answer. Write the queue loop early, and leave polish for the end.
- A test that expects one fixed string rejects other correct answers. Use the checker.

**How to say it in the interview:** The report describes live coding in HackerRank during a phone screen, so say each step before you type it.

1. "The list is sorted, so each pair of neighboring words tells me at most one fact, at the first position where they differ. I will confirm that any valid order is fine and that a contradiction returns the empty string."
2. "I model each letter as a node and each fact as an edge. I create all nodes first, so letters without constraints stay in the answer."
3. "There are two ways to fail. One is a longer word before its own prefix, which gives no edge, so I check it while comparing. The other is a cycle."
4. "I run a topological sort with a queue of letters that have no remaining predecessor. If the output is shorter than the letter set, there is a cycle."
5. "Let me trace a small example by hand. I will write down the indegrees and the queue after each step, with one repeated edge and one isolated letter."
6. "The time is linear in the total number of characters, and any correct method has to read all of them in the worst case. If you want the smallest order, I replace the queue with a heap."
