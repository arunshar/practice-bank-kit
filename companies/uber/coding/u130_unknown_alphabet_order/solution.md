# u130: Letter order of an unknown alphabet (solution)

**Clarifying questions:**

1. What should I return when no order exists? The statement says the empty string.
2. Is any valid order accepted, or do you want a specific one? The statement accepts any.
3. Must a letter without constraints appear in the answer? Yes, anywhere in the string.
4. Can the list hold equal words, or a longer word before its own prefix? I allow the first, and I report failure for the second.
5. Is the alphabet limited to `a` to `z`? The statement says yes, but my code does not rely on it.

**Brute force:** Try every permutation of the $V$ distinct letters, and check whether the list is sorted under it. One check costs $O(C + N)$ for $N$ words with $C$ characters in total. The full cost is $O(V! \cdot (C + N))$, which is too slow beyond about ten letters. The test file uses this method as its reference.

**Optimal approach:** Turn the evidence into a directed graph, and then order the graph.

1. Create one node for every letter of every word, before adding any edge.
2. Compare each pair of neighboring words. At the first position where they differ, add an edge from the earlier word's letter to the later word's letter. Raise the indegree (the number of incoming edges) only when the edge is new.
3. If the two words do not differ and the first one is longer, report failure.
4. Run Kahn's algorithm. Put every letter with indegree 0 in a queue. Take a letter out, append it to the answer, and lower the indegree of its followers. A follower that reaches 0 joins the queue.
5. If the answer is missing a letter, the graph has a cycle, so report failure.

The key insight is that dictionary order is decided at the first difference. Each neighboring pair therefore gives at most one fact of the form "u comes before v". A set of such facts is a graph, and listing its nodes so that every edge points forward is a topological sort.

Here is the trace for example 1, `["mq", "md", "qd", "qk", "dm", "kk"]`. The new edges are q to d, m to q, and d to k, and the last two pairs only repeat known edges. The starting indegrees are m 0, q 1, d 1 and k 1.

| Step | Queue before | Letter taken | Indegree change | Queue after |
|---|---|---|---|---|
| 1 | m | m | q becomes 0 | q |
| 2 | q | q | d becomes 0 | d |
| 3 | d | d | k becomes 0 | k |
| 4 | k | k | none | empty |

The answer is `"mqdk"`.

**Why it is optimal:** The method is correct for two reasons, and its time matches a lower bound.

- **Neighbors are enough:** An order that respects every edge, on a list without a prefix conflict, puts each word at or before the next one. Dictionary order is transitive, so the whole list is sorted. In the other direction, any order that sorts the list must respect every edge.
- **Nothing valid is rejected:** Suppose Kahn's algorithm stops early. Every remaining letter still has a remaining letter before it. Walking backward through finitely many letters must repeat one, and the repeat is a cycle. No order can satisfy a cycle.
- **The time matches a lower bound:** Take the one-word input that holds $C$ copies of `a`, with $C \ge 2$. Suppose a correct algorithm answers `"a"` without reading some position. Change that position to `b`. The algorithm sees the same data and gives the same answer, which now lacks `b`. A correct algorithm must therefore read all $C$ characters of this input, so the worst case needs $\Omega(C)$ time.

**Complexity:** Let $E$ be the number of distinct edges. Each neighboring pair adds at most one edge, so $E \le N - 1$ for $N \ge 1$. Building the graph takes $O(C + N)$ time, and Kahn's algorithm takes $O(V + E)$, which is no larger. The source forbids empty words, so $N \le C$ and the total is $O(C)$ expected time, because the code uses hash tables. The extra space is $O(V + E)$. With 26 letters, $V \le 26$ and $E \le 26 \cdot 25 = 650$, so the space does not grow with the input. With 100 words, $E$ is at most 99.

**Variants:**

1. **Check a known order:** `is_alien_sorted` maps each letter to its rank and turns each word into a list of ranks. Python compares two lists at the first difference and puts a strict prefix first, which is exactly the rule of the language. Only neighboring words need a comparison. In another language, I would write a loop over the two words and then compare the lengths. The time is $O(C + N + L)$ for an order of $L$ letters, and with $L = 26$ and no empty words this is $O(C)$. The extra space is $O(L)$ for the ranks plus two words.
2. **A second method:** `alien_order_alternative` uses a depth-first search on the same graph. Each letter is new, active (on the current path) or done. An edge to an active letter closes a cycle, so the search returns `""`. A letter is written down when all of its followers are done, and the reversed list is the answer. The time and space are the same as before. I prefer the queue, because its cycle check is a comparison of two lengths. The code keeps its own stack, although 26 letters would never reach Python's recursion limit.
3. **Smallest order:** Replace the queue with a min-heap, and take the smallest ready letter each time. Only ready letters can come next, so the smallest one gives the best possible next position, and in an acyclic graph every ready letter can be extended to a full order. The time is $O(C + N + V \log V)$.
4. **Number of answers:** If exactly one letter is ready at every step, each choice is forced and the order is unique. If two letters are ready at the same moment, either one can come next, so at least two orders exist. A cycle or a prefix conflict means that there is none.
5. **Explain the failure:** After Kahn's algorithm stops, keep the letters whose indegree is still positive. Store one remaining predecessor for each, walk backward until a letter repeats, cut off the part before the repeat, and reverse the rest. This adds $O(V + E)$ time. Some remaining letters are only behind the cycle, so returning all of them would be wrong.
6. **Separate failure value:** `find_order` returns `None` on failure, so `""` has only one meaning there. `alien_order` maps `None` to `""`.

**Follow-ups:**

1. **A letter without constraints:** It must appear in the answer, and its place does not matter. In my code it is a node with indegree 0, so it enters the queue at the start. This works because I create all nodes before any edge. Code that creates nodes only while it adds edges loses such a letter.
2. **Why neighbors and the first difference are enough:** Dictionary order compares words at the first difference and ignores the rest. In `["ad", "bc"]`, the only fact is a < b, and adding d < c would invent a constraint. Pairs that are farther apart add nothing new, because sortedness of neighbors implies sortedness of the whole list.
3. **A stream of words:** Keep the previous word, the letters, and the distinct edges. The code already does this, so it accepts a generator. The memory is $O(V + E)$ plus the two words being compared, and $E \le V(V-1)$ no matter how long the stream is.
4. **Many machines:** Split the sorted list into consecutive chunks, and give each chunk the first word of the next chunk as an overlap. Each machine returns its letters, its distinct edges and a prefix-conflict flag. One machine merges the sets and runs a single topological sort. The merge is small because the result size depends on the alphabet. Without the overlap word, the constraint at each boundary would be lost.
5. **Appended words:** Each new word adds at most one edge u to v. If the edge is new, search from v and see whether u can be reached. If it can, this word closes a cycle and is the first bad one. One search costs $O(V + E)$, and repeated edges need no search. A prefix conflict is found directly when the word arrives.
6. **Dirty data:** Count how many pairs support each edge, and use `find_conflict` to show the contradictions. Finding the fewest edges to remove is the minimum feedback arc set problem, which is NP-hard on general directed graphs. In practice I would drop the least supported edge on each cycle until none is left, and I would tell the user that this is a heuristic.

**Pitfalls:**

- Letters are lost when nodes are created only while adding edges.
- If a repeated edge raises the indegree twice, and the follower list lowers it only once, the letter never becomes ready. A valid input then looks like a cycle.
- Code that keeps comparing after the first difference adds false edges.
- The prefix check is easy to forget because `zip` ends quietly at the shorter word. Test for a strictly longer first word, so that equal words stay valid.
- In the depth-first version, one "seen" set is not enough. Meeting a finished letter again is normal, and only an active letter proves a cycle.
- The depth-first list must be reversed. Without the reversal, every edge points backward.
- Python sets of strings can iterate in a different order in each run. The code keeps follower lists, so the same input gives the same answer every time.

**How to say it in the interview:** The round lasts 60 minutes, and the known-order check can come first as a warm-up. Aim to finish the check in about ten minutes, which is my own target.

1. "For the warm-up, I map each letter to its rank and compare neighboring words. A word that is a strict prefix of its neighbor has to stand before it."
2. "For the main problem, each pair of neighboring words tells me at most one fact, at the first position where they differ."
3. "I model each letter as a node and each fact as an edge. I create all nodes first, so letters without constraints stay in the answer."
4. "There are two ways to fail. One is a longer word before its own prefix, which gives no edge, so I check it while comparing. The other is a cycle."
5. "I run a topological sort with a queue of letters that have no remaining predecessor. If the output is shorter than the letter set, there is a cycle. A depth-first search with three states also works."
6. "The time is linear in the total number of characters, and the graph has at most 26 nodes. Let me trace a small example with one repeated edge and one isolated letter."
