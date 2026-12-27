# l054: Merge two sorted linked lists, solution

The source gives only a title, so every example here is mine and none of them needs a correction.

**Clarifying questions:**

- Does "sorted" mean ascending, and may values repeat? I assume yes to both.
- Should I reuse the nodes, or build a new list? I assume that I reuse them.
- Which list goes first on a tie? I let list A go first, which keeps the merge stable.
- Can either list be empty? I assume yes.
- Can the two lists share nodes or contain a cycle? I reject shared nodes, and I assume that there are no cycles.

**Brute force:** Collect all the nodes in an array, sort the array by value, and link the nodes again. This takes $O((m + n) \log(m + n))$ time for a general comparison sort and $O(m + n)$ extra space. It ignores the fact that both lists are already sorted.

**Optimal approach:** The smallest node that is not yet placed must be at the front of one of the two lists, because each list is sorted. So one comparison of the two front nodes finds the next node of the result.

Keep a pointer `tail` to the last node of the result. Link the smaller front node after `tail`, move that list forward, and move `tail` forward. When one list runs out, link the rest of the other list with a single assignment. That rest is already sorted, and none of its values is smaller than the last placed value.

A dummy node in front of the result removes the special case for the first node. The answer is `dummy.next`.

```python
dummy = tail = ListNode(0)
while a and b:
    if a.value <= b.value:
        tail.next, a = a, a.next
    else:
        tail.next, b = b, b.next
    tail = tail.next
tail.next = a or b
return dummy.next
```

The loop keeps one invariant. The nodes from `dummy.next` to `tail` are in sorted order, no unplaced node has a smaller value than any of them, and `a` and `b` point to the first unplaced node of each list. Each step places one node and keeps the invariant true, so the final list is sorted and complete.

`solution.py` first checks both lists in one pass. The check rejects unsorted lists and lists that share a node before any link changes. In an interview I would write the core above and only mention the check.

**Why it is optimal:** Let $m, n \ge 1$, and suppose that every value of B is larger than every value of A. The last node of A must then point to the first node of B, so the algorithm has to reach the last node of A. A node of a linked list can be reached only through the `next` link before it, so this takes $m - 1$ link reads. The same argument with the roles swapped gives inputs that need $n - 1$ reads. For every pair of lengths, some input therefore needs at least $\max(m, n) - 1 \ge (m + n)/2 - 1$ reads. The worst-case time $O(m + n)$ cannot be improved by more than a constant factor, and the space is already constant.

**Complexity:** Every loop step places one node, so the time is $O(m + n)$. The core uses $O(1)$ extra space, which is one dummy node and a few pointers. The check adds one more linear pass, and it stores at most two node identities.

**Variants:**

1. **Keep the inputs:** `merge_as_copy` runs the same comparison but creates a new node for each value. It copies the remaining nodes one by one, because linking to them would make the result share nodes with an input. The time is $O(m + n)$, and the output takes $O(m + n)$ space.
2. **Each value once:** `merge_unique` merges first, so equal values stand next to each other. A second pass removes each node whose value equals the value before it. The pointer stays in place after a removal, because a third copy may follow. The time is $O(m + n)$ and the extra space is $O(1)$.
3. **Largest first:** `merge_descending` takes the smaller front node as before, but it puts each node in front of the result. The largest node is taken last, so it ends up first. This needs no separate reversal. The time is $O(m + n)$ and the extra space is $O(1)$.
4. **Many lists:** `merge_many` keeps the front node of every nonempty list in a min-heap. For $k$ lists with $N$ nodes in total, each node costs one heap operation, so the time is $O(k + N \log k)$ for $k \ge 2$. The space is $O(k)$. The list index in each heap entry breaks ties, and it also stops Python from comparing two node objects. Merging the lists in pairs, round by round, has the same time bound for nonempty lists.

**Follow-ups:**

1. **Recursion:** Yes. Return the other list when one is empty. Otherwise take the smaller head, set its `next` to the merge of the rest, and return it. The code is short, but it uses one stack frame for each placed node until a list runs out, so the space is $O(m + n)$. Python's default limit is 1000 frames, so lists of moderate length already fail. I would ship the loop.
2. **Stability:** A stable merge keeps equal values in their input order, with the nodes of A before the nodes of B. The comparison `a.value <= b.value` decides it. With `<`, the nodes of B would win ties. Stability matters when nodes carry more data than the sort key, and merge sort needs it to be a stable sort.
3. **Shared nodes:** The core breaks. Suppose both arguments are the list 1 -> 2. The code places node 1 from A, and then it finds the same node 1 at the front of B. It links the node to itself. What happens next depends on when the code reads the old `next` link. The version in `solution.py` moves forward after it changes the link, so without the check it would stay on node 1 and never end. The short version above reads the old link first, so its loop ends, but the last node of the result points to itself. Two lists without cycles share a node exactly when they share their last node, so one pass over each list detects the problem. The solution raises an error in that case, and the copying variant handles such lists correctly.
4. **Arrays with free space:** Fill the first array from the back. Compare the last unplaced elements, and write the larger one into the last free slot. The write position never passes the unread part of the first array, so nothing is lost. This takes $O(m + n)$ time and $O(1)$ extra space. Merging from the front would overwrite unread values.
5. **Very different lengths:** A linked list does not allow a jump to the middle, so the merge may have to walk far into the long list. The core still stops early, because it links the rest as soon as the short list runs out. With arrays, a binary search finds each of the three positions in about 20 comparisons. Building a merged array still copies every element.
6. **Files larger than memory:** The merge reads both inputs strictly from front to back, so it needs only one buffer per file and one for the output. Reading in large blocks keeps the number of disk operations low. The heap version merges many sorted files at once, and this is the merge phase of an external sort.
7. **Other threads:** The merge changes links in place, so a reader could jump from one list into the other in the middle of the work. The simplest correct answer is one lock per list. Every thread takes the two locks in a fixed order, which prevents a deadlock between two merges, and readers take the lock too. When reads are common, I would treat the lists as immutable, build a merged copy, and publish the new head with one atomic assignment.

**Pitfalls:**

- Forgetting to link the rest of the longer list loses its nodes.
- Forgetting to move `tail` overwrites the same link again and again.
- Returning `dummy` puts a false value at the front. The answer is `dummy.next`.
- Using `<` changes the tie order without any visible change in the values, so a test must compare node identities.
- In the unique variant, moving forward after a removal leaves a third copy in the list.
- In the heap version, leaving out the index makes Python compare nodes on a tie, and this raises a `TypeError`.

**How to say it in the interview:**

1. "I will confirm that both lists are ascending, that values may repeat, and that I may reuse the nodes."
2. "The smallest remaining value is at the front of one of the lists, so one comparison gives me the next node."
3. "I use a dummy node and a tail pointer, so the first node needs no special case."
4. "When one list runs out, I attach the rest of the other list in one step."
5. "The time is linear in the total length and the extra space is constant. A recursive version would use a stack frame per node."
6. "I will trace 2 -> 5 with 2 -> 2 -> 5 by hand to check the ties, and then I will try two empty lists. For many lists, I would put the front nodes into a min-heap."
