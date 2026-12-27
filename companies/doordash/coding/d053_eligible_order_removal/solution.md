# d053: solution

**Clarifying questions:**

1. What exactly does the rule look at? I assume one order and its two current neighbors.
2. If several orders qualify, which one goes first? I assume the one closest to the front.
3. Can a removal make a neighbor stop qualifying? I assume it can.
4. What happens to orders that never qualify? I assume they stay and are not returned.
5. Are the first and last orders neighbors? I assume the list is not circular.

**Brute force:** Scan from the front, remove the first qualifying order, and start the scan again. There are at most $n$ removals, and each scan makes at most $n$ rule calls. The time is $O(n^2)$ when removal and each rule call take constant time. The extra space is $O(n)$ for a copy of the list.

**Optimal approach:** Keep each order's left and right neighbor, so that removing an order takes constant time. Walk a cursor from the front. If the order under the cursor does not qualify, move right. If it qualifies, remove it and step back to its left neighbor. If it has no left neighbor, move to its right neighbor.

The key insight is that a removal changes the neighbors of two orders only. Every order further to the left sees the same three values as before, so it still does not qualify. The cursor therefore never needs to go back more than one step. This keeps the invariant "nothing in front of the cursor qualifies", so the output is the same as the brute force output.

**Why it is optimal:** A rule can be arbitrary, so an order that was never tested could qualify. When nothing qualifies, a correct algorithm must therefore test every order, which is $n$ calls. The cursor makes at most $2n$ calls, so it is within a factor of 2 of that bound.

**Complexity:** Each call either removes an order or moves the cursor right. Let $r$ be the number of removals. The cursor ends after the last of the $n - r$ orders that remain. Each removal moves it back at most one step, so there are at most $(n - r) + r = n$ right moves. The total is at most $n + r \le 2n$ calls, $O(n)$ time when one call takes constant time, and $O(n)$ space.

**Variants:**

- **Distance and time-window rules:** Only the rule function changes. The removal code stays the same.
- **Longest waiting first:** Keep a queue of qualifying orders. After a removal, test the two former neighbors and add the ones that qualify. Test each order again when it leaves the queue, because it may have stopped qualifying. There are at most $3n$ queue entries, so the time is $O(n)$.
- **Smallest key first:** Replace the queue with a heap keyed by (key, position). The time is $O(n \log n)$. If every order always qualifies, the output is a sort by key. A comparison-based method therefore needs $\Omega(n \log n)$ comparisons in the worst case.
- **Any order will do:** The source's design is a set of qualifying orders plus a doubly linked list. It is linear if you test each order again when you take it from the set. Python's `set.pop` promises no useful order, so a queue or a stack makes runs easier to repeat.

**Follow-ups:**

- **From quadratic to linear:** The rescan repeats tests whose three inputs have not changed. Only the two former neighbors have new inputs, so test only those.
- **A neighbor stops qualifying:** A set that only gains members would then remove an order that no longer qualifies. The cursor method stores no earlier answers, so it is safe. The queue and heap methods test again before removing.
- **Does the choice change the leftovers:** Yes, it can. With `[0, 1, 2]` and distance 1, front first removes `0, 1` and leaves `2`. Largest first removes `2, 1` and leaves `0`. Ask the interviewer for the choice rule early.
- **Two orders on each side:** A removal then changes the inputs of up to two orders per side. In the cursor version, step back two positions. In the queue version, test those four orders. With $k$ per side there are $O(nk)$ calls, and each call needs $O(k)$ work to collect its inputs.
- **New orders arrive:** An insert changes the inputs of the new order and of the orders beside it. Test those three. The queue version adds the ones that qualify. Front first then needs a heap over position labels, because a new candidate can appear anywhere. The labels must stay comparable after inserts.
- **A rule that uses global state:** Consider a rule such as "qualifies when fewer than five orders remain". One removal can change the answer for every order. Testing two neighbors is then not enough, and you need to know which orders each change affects.

**Pitfalls:**

- A removal must update the links of both neighbors, including the cases at each end.
- Removing from a Python list with `pop(i)` costs $O(n)$, so the whole method stays quadratic.
- A queue without an "already waiting" flag can hold the same order twice and output it twice.
- The source says each neighbor is rechecked at most twice. That is not right per order, because one order can gain many new neighbors in turn. The bound that holds is the total: at most two rechecks per removal, so at most $2n$ rechecks.
- A recursive walk would hit Python's recursion limit of 1000 on long chains. The code here is iterative.
- `None` marks a missing neighbor, so it cannot also be an order. The code raises `ValueError`.

**Notes from the source:**

- The interviewer is said to grade a clear data structure, here the two-way linked list and the record of which orders qualify. The speedup alone is not enough.
- The candidate understood the fastest version only after the interview, with help from a GPT model. Treat the problem as hard to solve cold.
- The source's preparation advice is to write the remove-and-recheck pattern from memory, to explain the amortized bound, and to walk through 5 to 6 elements before you code.
- The source page had no comments.

**How to say it in the interview:**

1. "Let me fix the contract. The rule sees an order and its two neighbors, and ties go to the front. Is that right?"
2. "I will walk a small case. In `[1, 3, 2, 5, 4]` with the peak rule, removing 5 lets 4 qualify."
3. "The direct solution rescans after each removal, which is quadratic."
4. "A removal changes only two neighborhoods. So I link the orders both ways and step the cursor back one."
5. "Every call removes something or moves right, and I step back at most once per removal. That gives at most $2n$ calls."
6. "I will test the ends, a lone order, an empty list, and a neighbor that stops qualifying."
