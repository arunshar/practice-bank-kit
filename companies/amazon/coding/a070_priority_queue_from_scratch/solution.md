# a070: Min priority queue without a library heap, solution

**Clarifying questions:**

- What should `peek` and `pop` report on an empty queue? The page says `EMPTY` in the printed output. My class returns `None`, and the text layer prints the word.
- Can values repeat? I assume yes, and each `pop` removes one copy.
- Do entries carry only an integer, or a payload with a priority? The base problem has only integers. The answer matters because equal priorities may then need an arrival-order rule.
- Do you want the queue as a class, or do you also want the input parsing? In a live round I write the class first.

**Brute force:** Keep an unsorted list. `push` appends in $O(1)$ amortized time, but `peek` and `pop` scan all $n$ values in $O(n)$ time. With 100,000 pushes followed by 100,000 pops, the scans touch about $100{,}000^2 / 2 = 5 \times 10^9$ values. A sorted list moves the cost to `push`, because an insert can shift $O(n)$ values.

**Optimal approach:** Use a binary min-heap stored in an array.

The queue only has to know the smallest value, so sorting everything is wasted work. A heap keeps one weaker rule: every parent is less than or equal to its children. By following parents upward from any value, you see that the root is the minimum.

The tree is filled level by level from left to right, so it needs no pointers. For the item at index $i$, the parent is at $\lfloor (i-1)/2 \rfloor$ and the children are at $2i+1$ and $2i+2$.

- **push:** Append the value at the end. While it is smaller than its parent, swap the two.
- **pop:** Save the root. Move the last item to the root and shorten the array. While that item is larger than its smaller child, swap it with the smaller child.
- **peek and size:** Read index 0 and the array length.

Each operation breaks the rule in at most one place, and the loop moves that place along one path until the rule holds again.

**Why it is optimal:** Suppose that the queue learns about values only through comparisons. Pushing $n$ values and popping them all sorts them. Any comparison sort needs $\Omega(n \log n)$ comparisons in the worst case, because it must tell $n!$ orders apart. So the amortized costs of `push` and `pop` cannot both be $o(\log n)$. The heap meets this bound with $O(\log n)$ for each one.

The bound does not cover methods that read the bits of a 32-bit integer. Structures such as the van Emde Boas tree use those bits and have different bounds. The question asks for $O(\log n)$, so the heap is enough.

**Complexity:**

| Operation | Time | Note |
|---|---|---|
| `push` | $O(\log n)$ | The append can sometimes copy the array, so this bound is amortized. |
| `pop` | $O(\log n)$ | A Python list may also shrink its storage, so this bound is amortized too. |
| `peek`, `size` | $O(1)$ | They read one item or the length. |
| `run_operations` | $O(q \log q)$ | The queue never holds more than $q$ values. |

The tree has $\lfloor \log_2 n \rfloor + 1$ levels. A `push` makes at most one comparison for each level it climbs, and a `pop` makes at most two for each level it goes down. The space is $O(n)$.

**Variants:**

1. **The queue inside a larger problem:** The real problem is not described in the report. My stand-in is `k_largest(values, k)`. Push each value into a min queue, and pop once when the size passes $k$. The queue then holds the best $k$ values, and its minimum is the one to drop next. For $k \ge 2$, this takes $O(n \log k)$ time and $O(k)$ space beyond the copy of the input, which my code makes only to check $k$. In the interview, write the outer solution against the names `push`, `pop` and `size` first. Then fill in the queue class.

**Follow-ups:** The source shows none, so these are my practice questions.

1. **Build from n values in O(n):** Copy the array and sift down every parent, from the last parent to the root. A node at height $h$ costs $O(h)$, and there are at most $\lceil n / 2^{h+1} \rceil$ such nodes. The sum $\sum_h h / 2^{h+1}$ is at most 1, and rounding up adds only $O(\log^2 n)$, so the total is $O(n)$. Pushing the values one at a time costs $O(n \log n)$ in the worst case, which is a descending input.
2. **Change a priority or cancel a task:** `TaskPriorityQueue` adds a dictionary from each task name to its index in the array. Every swap updates two dictionary entries. A change edits the entry and moves it up or down, whichever it needs. A cancel swaps the entry with the last one, removes it, and repairs the place that was filled. Both take $O(\log n)$ expected time, because a dictionary lookup is $O(1)$ on average. Arrival numbers break ties, and they also stop Python from comparing two names. A simpler option is lazy deletion: push a new entry, mark the old one as stale, and skip stale entries in `pop`. That option uses more memory when changes are frequent.
3. **Max queue:** Flip the comparisons, or push the negated value and negate it again on the way out. Negation is safe in Python. In Java or C++ it overflows for $-2^{31}$ in a 32-bit integer, so flip the comparison there.
4. **Testing without running the code:** I would trace the source example by hand and write the array after each step. After three pushes the array is `[2, 5, 8]`. The first `pop` moves 8 to the root, swaps it with 5 and leaves `[5, 8]`. I would then name the cases that break heaps: an empty queue, one item, a parent with only a left child, and equal values. With a runner, I would compare random operations against a sorted list.
5. **Many threads:** Put one lock around each operation, because even a small `push` can change the root. A caller that must wait for an item needs a condition variable. If one lock becomes the bottleneck, several queues with their own locks reduce waiting, but a `pop` then returns only an approximate minimum.
6. **Sorted array or balanced tree:** A sorted array gives $O(1)$ `peek`, and $O(1)$ `pop` when the smallest value sits at the end. Its `push` still costs $O(n)$ because of the shifts. A balanced search tree gives $O(\log n)$ for all of these and also supports ordered scans and finding the maximum. It needs pointers and rotations, so it is longer to write and uses more memory. A heap is the better choice when only the minimum matters.

**Pitfalls:**

- In `pop`, a swap with the left child without checking the right child breaks the rule. Choose the smaller child.
- A parent can have a left child and no right child, so check the bound before you read `child + 1`.
- When one item is stored, removing the last item also removes the root. Writing it back to index 0 would bring it back or raise an error.
- The value 0 is false in Python. `if value` would print `EMPTY` for a stored 0, so compare with `None`.
- The page's own code returns `None` for an empty queue, has no `size` and does not read the input. Its heap logic is correct, but it does not produce the required output as shown.
- A cancel from the middle can need a move up as well as a move down, because the last item can come from another branch. The test `test_cancel_add_more_then_drain` checks this case.
- `int()` accepts `+5`, `1_000` and digits from other scripts. The parser checks for the ten ASCII digits first.

**How to say it in the interview:**

1. "I need the smallest item quickly, and I never need the rest in order. So I will keep a binary min-heap in an array."
2. "The rule is that each parent is at most its children. The parent of $i$ is $(i-1)/2$ rounded down, and the children are $2i+1$ and $2i+2$."
3. "For push, I append and move the item up while it is smaller than its parent." Write `push` now.
4. "For pop, I move the last item to the root and move it down, always toward the smaller child." Write `pop`, and say the one-item case aloud.
5. "Both follow one path in a tree with about $\log_2 n$ levels, so they are $O(\log n)$. Peek is $O(1)$."
6. "Let me trace push 5, 2, 8 and then pop." Then return to the outer problem, because the reported candidate ran out of time on this part.
