# p035: Insert an interval into a sorted list (solution)

**Clarifying questions:**

- Are both ends included, and does a shared endpoint count as an overlap? The source says yes to both.
- Can I rely on the list being ordered and free of overlaps? The source says yes.
- Should I return a new list or change the given one? I return a new list unless you prefer otherwise.
- Can the list be empty? I return a list that holds only the new interval.
- Can an interval be a single point, such as `[5, 5]`? I treat it as a normal interval.

**Brute force:** Append the new interval, sort everything by start, and merge neighbors that overlap. This costs $O(n \log n)$ comparisons in general and $O(n)$ extra space. It is correct, but it ignores the fact that the list is already in order.

**Optimal approach:** The new interval $[a, b]$ splits the ordered list into three consecutive groups.

1. Entries with `end < a` lie fully to the left. Copy them.
2. Entries that share a point with the new interval come next. Absorb each one by taking the smaller start and the larger end.
3. Entries with `start > b` lie fully to the right. Write the merged interval once, and then copy these entries.

The key insight is that the overlapping entries sit next to each other. Entries that are ordered and disjoint have increasing starts and also increasing ends. So the test "ends before $a$" is true for a first block only, and the test "starts after $b$" is true for a last block only. Everything between those blocks overlaps the new interval.

The code uses one loop and a flag named `placed`. The flag records whether the merged interval is already in the output. If the loop ends and the flag is still false, the merged interval goes at the end. That one line covers the empty list, the insert after every entry, and the case where the last entry is absorbed.

**Why it is optimal:** A function that returns a new list must write the whole answer. When nothing overlaps, the answer has $n + 1$ entries, so the function needs at least $n + 1$ writes. The loop does $O(n)$ work, so it matches this bound up to a constant factor.

**Complexity:** The time is $O(n)$, because each entry is examined once. The extra space is $O(1)$ besides the output.

**Variants:**

1. **Change the list itself (`insert_in_place`):** Two binary searches find the overlapping block. `low` is the first entry whose end is at least $a$, and `high` is the first entry whose start is greater than $b$. The entries from `low` to `high - 1` overlap. Only the first and the last of them affect the merged interval, so the function reads $O(\log n)$ entries. The slice assignment then shifts the tail, which is $O(n)$ memory movement in the worst case. This shift is a fast block move in CPython, but the total worst-case time is still $O(n)$. When `low == high`, nothing overlaps and the slice assignment is a plain insert. The `key` argument of `bisect` needs Python 3.10 or newer.
2. **End not included (`insert_half_open`):** The loop is the same with two changed tests. An entry is to the left when `end <= a`, and it is to the right when `start >= b`. An empty new interval needs its own early return, because it would otherwise be stored as an empty entry when no entry contains it. The cost is $O(n)$ time.
3. **Many new intervals (`insert_many`):** Sort only the $k$ new intervals. Then walk through both ordered sequences together and merge as in p009. The cost is $O(n + k \log k)$ time and $O(k)$ extra space besides the output. Calling the base function $k$ times costs $O(k(n + k))$.
4. **Remove a range (`remove_range`):** Each overlapping entry can leave a left piece, a right piece, both or neither. The left piece exists when `start < cut_start`, and the right piece exists when `cut_end < end`. An empty cut inside an entry must be skipped, because it would split that entry into two touching pieces. The cost is $O(n)$ time.

**Follow-ups:**

1. **What is true at each step?** Before each step, three facts hold.
   - While `placed` is false, the output holds exactly the entries seen so far that end before the merged interval starts, in order.
   - The merged interval covers the new interval and every absorbed entry, and it covers no other point. This is true because each absorbed entry shares a point with it.
   - Once `placed` is true, the merged interval is in the output, and every entry not yet seen starts after it ends.

   Each branch keeps these facts true. At the end, every entry was either copied or absorbed, so the output covers the right points. The output is in order and nothing in it overlaps.
2. **Costs and improvement:** The time is $O(n)$ with $O(1)$ extra space besides the output. The output size forces linear time when a new list is returned. If I may change the list, I can find the position with $O(\log n)$ reads. A comparison-based search needs at least $\lceil \log_2(n + 1) \rceil$ comparisons in the worst case. The reason is that $n + 1$ gaps are possible, and each comparison only splits the remaining ones in two.
3. **Why not append and merge an unordered list?** It gives the right answer, and it is a fair fallback. A general sort costs $O(n \log n)$. Python's sort does detect ordered runs, so the sort itself is close to linear on this input. The single pass is still better to present, because it uses the promise directly and does not depend on the sort of one language.
4. **Many inserts mixed with point queries:** I keep the entries in an ordered map keyed by start, such as `TreeMap` in Java or `std::map` in C++. A query finds the last entry with `start <= x` and checks whether `x <= end`, which costs $O(\log n)$. An insert finds the first overlapping entry, removes each overlapping one, and adds the merged one. An insert that absorbs $m$ entries costs $O((m + 1) \log n)$. Each insert adds one entry, and an entry can be removed only once. So $q$ inserts into an empty map cost $O(q \log q)$ in total. In plain Python I would start with `insert_in_place`, and I would measure before adding a more complex structure.
5. **The promise may be broken:** I ask which behavior the caller wants. One choice is to raise an error at the first bad entry, which costs one comparison per entry. This bank does that. The other choice is to repair the data with a full merge as in p009 and then insert. A silent wrong answer is the worst result, because the single pass can return overlapping entries.
6. **Testing:** I check the empty list, an insert before and after every entry, a touch on each side, a new interval inside one entry, and a new interval that covers several entries. Then I compare random small inputs with a slow version that marks every covered point. I also check that the caller's list did not change.

**Pitfalls:**

- Using `end <= a` in the base problem keeps `[1, 3]` and `[3, 4]` apart, although they share the point 3.
- Setting the merged end to the entry's end without `max` shrinks the result when the new interval reaches further.
- Forgetting the final append loses the new interval when nothing lies to its right. The empty list is the smallest failing case.
- Appending the merged interval before all overlaps are absorbed leaves overlapping entries in the output.
- Joining `[1, 2]` and `[3, 4]` is wrong here, because the points between 2 and 3 are not covered.
- Changing `new_interval` or a stored pair while merging surprises the caller.

**How to say it in the interview:**

1. "Let me confirm the rules. Both ends are included, a shared endpoint joins, and the list is already ordered with no overlaps."
2. "A simple answer is to append, sort and merge. That does not use the order I was given, so I will do one pass."
3. "The new interval splits the list into a left part, an overlapping part and a right part. I copy the left part, absorb the overlapping part with min and max, write the merged interval once, and copy the right part."
4. "While I code, I keep one fact true. The output holds finished entries only, and the merged interval covers all that I absorbed."
5. "Now I trace the empty list, a touch such as `[1, 3]` with `[3, 6]`, and a new interval that covers several entries."
6. "This takes linear time and constant extra space besides the output. If you let me change the list, I can find the position with two binary searches, although the shift is still linear."

**Note on the source:** The source shows no examples, so there is no source example to check. The examples in question.md were written for this bank, and the tests cover all of them.
