# o034: Endpoint of a network with single links, solution

I wrote this answer from scratch.

**Clarifying questions:** An online assessment has no interviewer, so settle these points from the prompt and write your choice in a comment.

1. What is the answer when the start has no outgoing link? I return the start itself.
2. Which node is "last" in a loop? It is the node whose link leads back to a visited node.
3. Is id 1 valid? The stated limit excludes it, but the example uses it, so I accept it.
4. Can the start be an id that appears in neither list? I treat it as a node with no outgoing link.
5. Is the input guaranteed to be valid? I still reject bad input, because the checks are short.

**Brute force:** At each step, scan `from_ids` for the current node, and keep the visited nodes in a list. With $n$ links, the walk visits at most $n + 1$ nodes. Each step costs $O(n)$ for the scan and $O(n)$ for the list search, so the total is $O(n^2)$ time and $O(n)$ space. With ids below 5000 this is about 25 million basic steps for the scans, which may be slow in Python.

**Optimal approach:** Put the links in a dictionary from source to target, so each step is one lookup. Keep a set of visited nodes, and put the start in it before the first step.

The key insight is to look one step ahead. Read the next node before you move. If there is no next node, or the next node is already visited, the node where you stand is the answer. Both stop rules therefore share one `return current`.

```python
links = dict(zip(from_ids, to_ids))
current = start_node_id
visited = {current}
while True:
    following = links.get(current)
    if following is None or following in visited:
        return current
    visited.add(following)
    current = following
```

The full code in `solution.py` also validates the input. The plain `dict(zip(...))` would silently keep the last link when a source appears twice.

Here is the trace of `compute(10, [10, 20, 30, 40], [20, 30, 40, 20])`:

| current | next node | already visited? | action |
|---|---|---|---|
| 10 | 20 | no | move |
| 20 | 30 | no | move |
| 30 | 40 | no | move |
| 40 | 20 | yes | return 40 |

The loop starts at 20, but the answer is 40.

**Why it is optimal:** The loop ends, because each move adds a new node to `visited` and there are at most $n + 1$ nodes to reach. For the time bound, take a network that is one path through all $n$ links, listed in an unknown order. Suppose that an algorithm skips the target of one link. We can change that target to an unused id, and the true endpoint changes while the algorithm sees the same data. It is then wrong on one of the two inputs. So a correct algorithm must read all $n$ targets in this case, and $O(n)$ time matches that bound.

**Complexity:** Time is $O(n)$ on average, because dictionary and set operations take $O(1)$ average time. Space is $O(n)$ for the dictionary and the set.

**Variants:**

1. **The loop itself (`find_loop`):** Store the walk as a list, and store each node's index in it. When the walk returns to a node at index $i$, the loop is the slice from $i$ to the end. The last item of the slice is the answer of `compute`. Time and space are $O(n)$.
2. **Every start at once (`compute_all`):** Calling `compute` for each start can take $O(n^2)$ time on a long path. Two facts avoid this cost. A node outside a loop has the same endpoint as the node it links to. A node inside a loop ends at the loop node just before it. So walk from each unsolved node until the walk reaches an end, a solved node, or a node of the same walk, and then fill in the answers for that walk. Each node joins a walk once, so the total is $O(n)$ time and space. Nodes of one loop have different answers, so one answer per connected group would be wrong.
3. **Very little memory (`compute_with_lookup`):** Use Brent's cycle detection. Let the walk have $t$ nodes before the loop and $L$ nodes in the loop.
   - **Phase 1:** A marker stays still while a runner moves, and the marker jumps to the runner after 1, 2, 4, 8 and more steps. If the runner finds no next node, it stands on the answer. If it meets the marker, the steps since the last jump equal $L$.
   - **Phase 2:** Place one pointer $L - 1$ steps after the start and another at the start. Move both one step at a time until the front pointer links to the back pointer. The back pointer is then at the first loop node, and the front pointer is at step $t + L - 1$, which is the answer.
   - **Cost:** The code stores a fixed number of ids. With $N = t + L$ visited nodes, it makes at most $4N$ calls to `next_node`. Phase 1 uses at most $2N + L - 2$ calls when $N > 1$, and phase 2 uses $N + t$ calls. The visited set needs only $N$ calls, so this version trades extra calls for memory.

**Follow-ups:**

1. **Small id range:** A list of 5000 entries can replace the dictionary, and a list of 5000 booleans can replace the set. Both give $O(1)$ worst-case access. This choice needs a range check first, because a negative id would read from the end of a Python list. I keep the dictionary because it also works when the id range grows.
2. **Several outgoing links:** The walk is no longer unique, so the question needs a new definition. One natural choice is the set of all reachable nodes with no outgoing link. A breadth-first or depth-first search finds that set in $O(V + E)$ time. A visited node then no longer proves that there is a loop, because two paths can meet. Loop detection needs to know which nodes are on the current path.
3. **Links added over time:** While there are no loops, use a union-find structure in which each group stores its end node. A new link from `u` to `v` starts at the end node of the group of `u`, because `u` had no outgoing link. If `v` is in another group, merge the groups and keep the end node of the group of `v`. If `v` is in the same group, the link closes a loop. The endpoint then depends on where each start enters the loop, so mark the group and compute its answers with the method of Variant 2. Each group can close only one loop, because after that it has no end node left. A loop-free group that later links to a node in such a group takes that node's answer for all its members. If links can also be removed, a link-cut tree is the usual tool.
4. **First tests:** I would write a plain path, a path into a loop, a loop that contains the start, a two-node loop, and a start with no outgoing link. I would also add a loop that the walk does not reach. The path into a loop is the most useful one, because it separates the right answer from the first loop node.

**Pitfalls:**

- Returning the first repeated node is the most likely mistake. That node is where the loop starts, and the question asks for the node just before the repeat.
- Forgetting to mark the start as visited gives the wrong answer when the loop contains the start.
- `links[current]` raises `KeyError` at the end of a path. Use `links.get(current)`.
- Testing `if not following` treats id 0 as a missing link. The ids here start at 1, but `is None` is the safe test.
- Using a list position as a node id fails, because the ids have gaps and the links are not sorted.
- The meeting point in Variant 3 is only some node in the loop, so it is not the answer yet.

**How to say it in the interview:**

1. "Each node has at most one outgoing link, so the walk from the start is fixed. It either ends or repeats a node."
2. "I store the links in a dictionary because the ids have gaps, and I keep a set of visited nodes that includes the start."
3. "I look one step ahead. If the next node is missing or already visited, I return the current node, so one line covers both cases."
4. "I trace a small loop by hand: 10 to 20 to 30 to 40 and back to 20. The answer is 40, and 20 would be the common mistake."
5. "Time and space are linear in the number of links. I test a path, a path into a loop, a pure loop, and a start with no link."
6. "If memory is tight, I can use Brent's cycle detection and store only a fixed number of ids."
