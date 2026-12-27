# m029 solution: Letter order of an unknown alphabet

The source is a short summary that names the approach: build a precedence graph from neighboring words, then sort it topologically. It has no examples, so there is no source example to dispute. The details below follow the standard form of the problem.

**Clarifying questions:**

- Is any valid order fine when several exist? I assume yes.
- What do I return when the list contradicts itself? I return `""`.
- Can a longer word come before its own prefix? I treat that as a contradiction.
- Must the result include letters that no comparison mentions? I include every letter that appears.
- Is the alphabet limited to a to z? I do not assume it, so I use dictionaries.
- Can the list hold repeated or empty words? I allow both.

**Brute force:** Let $U$ be the number of different letters and $C$ the total number of characters. Try all $U!$ orders and check the list under each one. The check takes $O(C)$ time, so the total is $O(U! \cdot C)$. This fails quickly, because $10!$ is already about 3.6 million.

**Optimal approach:** Turn the list into "comes before" rules, and then find an order that obeys all the rules.

1. Make one graph node for every letter in the words.
2. Compare each word with the next one. At the first position where they differ, with letters `a` and `b`, add the edge `a -> b`. Stop there, because later positions do not affect the comparison.
3. If no position differs and the first word is longer, return `""`.
4. Count the incoming edges of each letter. Put every letter with a count of zero in a queue.
5. Take a letter from the queue, add it to the result, and lower the count of each letter after it. A letter whose count reaches zero joins the queue.
6. If the result holds every letter, return it. Otherwise return `""`.

The key insight is that neighboring words carry all the information. Dictionary order is transitive, so a list is sorted exactly when each neighboring pair is sorted. A pair with a first difference is sorted exactly when its edge is obeyed. An order is therefore valid exactly when it obeys every edge and no pair breaks the prefix rule.

Steps 4 to 6 are Kahn's algorithm. A letter is output only after all its predecessors, so a full result obeys every edge. If letters are left over, each one still has a predecessor that is also left over. Walking back through those predecessors must repeat a letter, because the set is finite. That repeat is a cycle, so no order can work.

**Example trace:** For `["ba", "bc", "ac"]`, the first pair gives `a -> c` and the second gives `b -> a`. Only `b` starts with a count of zero. Removing `b` frees `a`, and removing `a` frees `c`. The result is `"bac"`.

**Why it is optimal:** Every correct method must read all $C$ characters in the worst case. Take the one-word list whose letters are all different. If a method skips one character, that character could be changed to a new letter, and the method would return the same string for both inputs. The string cannot be right for both, because their letter sets differ. The method above takes $O(C + n)$ time, which is $O(C)$ when no word is empty, so it matches this bound up to a constant factor.

**Complexity:** Let $n$ be the number of words and $E$ the number of different edges. Each neighboring pair adds at most one edge, so $E \le \min(n - 1, U(U - 1))$ when the list is not empty. Dictionary and set operations count as expected constant time.

| Function | Time | Extra memory |
|---|---|---|
| `letter_order` | $O(C + n)$ | $O(U + E + n)$ |
| `smallest_letter_order` | $O(C + n + U \log U)$ | $O(U + E + n)$ |
| `has_unique_order` | $O(C + n)$ | $O(U + E + n)$ |
| `is_sorted_by` | $O(C + n + \lvert\text{order}\rvert)$ | $O(\lvert\text{order}\rvert + n)$ |

The separate $n$ in the time covers empty words. The $n$ in the memory comes from the slice `words[1:]`, which copies references. An index loop would remove it. Comparing neighbors costs $O(C)$ in total, because each word takes part in at most two comparisons.

**Variants:**

- **Smallest order:** Replace the queue with a min-heap, and output the smallest ready letter each time. Any valid order must start with a ready letter, so the smallest ready letter is the best first choice. The same argument applies to the letters that remain.
- **Exactly one order:** Find one valid order, and check that each neighboring pair in it has a direct edge. If a pair `a, b` has no edge, the two can swap, so a second order exists. If every pair has an edge, those edges fix the whole order.
- **Check a known alphabet:** Store the position of each letter, and compare neighboring words by position at the first difference. The prefix rule still applies. No graph is needed.

**Follow-ups:**

1. **Use of all the information:** Suppose I also compared words that are not neighbors. Any order that sorts all neighboring pairs sorts the distant pairs too, by transitivity. Those extra comparisons could not rule out any more orders.
2. **Showing the cause of a contradiction:** For a prefix problem, report the two words. For a cycle, store with each edge the pair of words that created it. Start at any leftover letter and keep stepping to a leftover predecessor until a letter repeats. The edges between the two visits form a cycle, and their word pairs are the evidence to show.
3. **Words that arrive one at a time:** Keep the previous word and the graph. Each new word gives at most one edge `a -> b`. If the edge is new, search from `b`, and report a contradiction if the search reaches `a`. A search costs $O(U + E)$, and it runs only for a new edge. A contradiction never goes away, because later words only add rules.
4. **A list too large for one machine:** Split the list into consecutive chunks, and give each chunk the first word of the next chunk. This covers the pairs that cross a boundary. Each worker returns its letters, its set of edges and a flag for a prefix problem. One machine merges the sets and runs the sort. A worker returns at most $U(U - 1)$ edges, which is small for a normal alphabet.
5. **An alphabet of 100,000 letters:** A recursive depth-first search can exceed Python's default recursion limit of 1000 on a long chain. Kahn's algorithm uses a loop, so it avoids this. A $U \times U$ matrix would need $10^{10}$ cells, so I store only the edges that exist. Fixed arrays of size 26 would also fail.

**Pitfalls:**

- Forgetting the prefix rule makes `["note", "not"]` look valid.
- Adding rules after the first difference creates false edges. The list `["ad", "bc"]` says nothing about d and c.
- Counting a repeated edge twice, while storing it once in a set, leaves a letter blocked. The code counts from the finished sets to avoid this.
- Creating nodes only from edges loses letters, so `["dog"]` would return `""`.
- Returning a partial order hides a cycle. Compare the result length with the number of letters.
- The result `""` has two meanings when the list has no letters. In production I would raise an error or return `None` for a contradiction.

**How to say it in the interview:**

1. "I will confirm three rules first: any valid order is fine, a contradiction returns an empty string, and a longer word before its own prefix is a contradiction."
2. "Two neighboring words tell me one fact, which is the order of the letters at their first difference. Neighbors are enough because dictionary order is transitive."
3. "Each fact is a directed edge, so I need a topological order of the letters. I add every letter as a node, even if it has no edges."
4. "I will use Kahn's algorithm. I output letters with no remaining predecessors, and if some letters are never output, there is a cycle."
5. "The time is linear in the total number of characters, and I have to read them all anyway."
6. "I will test a normal list, a prefix contradiction, a cycle, a single word and a repeated edge."
