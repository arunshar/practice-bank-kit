# b070 solution: Flatten a multilevel doubly linked list and skip empty nodes

The source has no example, and it tags the question as linked list and DFS. The source does not define an empty value, and the first question below settles it. The source says that the nodes reachable through an empty node stay, and the second question confirms that.

**Clarifying questions:**

1. How is an empty value stored? I assume `None`, and I treat `0` and an empty string as real values.
2. If an empty node has a child list, does the child list stay? I assume yes, and it takes the place of the empty node.
3. Can the head be empty, and can every node be empty? I assume yes to both. The head can then change, and the result can be `None`.
4. Should I change the list in place? I assume yes, with the original nodes.
5. How deep can the nesting be? The answer decides whether recursion is safe in Python.

**Brute force:** Walk the structure depth first and put every node that has a value into an array. Then link the array from left to right and clear the `child` fields. This takes $O(n)$ time, but the array uses $O(n)$ extra space. A recursive walk also uses one stack frame per level. The tests use this idea to compute the expected nodes.

**Optimal approach:** The key insight is that a child list can be hooked into the chain at the moment we meet its parent. After that, the chain through `next` holds the rest of the work in the right order, so no stack is needed.

Keep two things:

- `tail` is the last node of the finished result.
- `current` is the start of the chain that still has to be visited.

For each `current`, do three steps:

1. If it has a child list, walk to the last node of that child list. Link this last node to `current.next`. The rest of the work now starts at the child head.
2. Cut all links of `current`.
3. If `current` has a value, append it after `tail`. If it is empty, do nothing, which drops it.

Step 1 comes before the test for an empty value. This order is what keeps the child list of an empty node.

This is the whiteboard version:

```python
def flatten(head):
    new_head = tail = None
    current = head
    while current:
        rest = current.next
        if current.child:
            child_tail = current.child
            while child_tail.next:
                child_tail = child_tail.next
            child_tail.next = rest
            rest = current.child
        current.prev = current.next = current.child = None
        if current.val is not None:
            if tail is None:
                new_head = current
            else:
                tail.next = current
                current.prev = tail
            tail = current
        current = rest
    return new_head
```

The step that hooks the rest behind the child list does not repair `rest.prev`. This is safe because the loop never reads `prev`, and it writes the final `prev` when it appends a node.

Here is a trace of `1, _{2, 3}, 4`:

| current | child list hooked | chain still to visit | result so far |
|---|---|---|---|
| `1` | none | `_{2, 3}, 4` | `1` |
| `_` | `3` now points to `4` | `2, 3, 4` | `1` |
| `2` | none | `3, 4` | `1, 2` |
| `3` | none | `4` | `1, 2, 3` |
| `4` | none | nothing | `1, 2, 3, 4` |

**Why it is optimal:**

- **The order is correct:** Placing the child list between the parent and the rest is exactly the rule in the problem. The chain therefore holds the unvisited nodes in the required order after every step.
- **The walk to the child tail is linear in total:** When we reach a parent, its child list still has its original nodes, because the loop changes only lists that it has already entered. Each node belongs to one original level list, and that list is walked at most once. All these walks together take fewer than $n$ steps, and the main loop takes $n$ steps.
- **No method can skip nodes:** Suppose that a correct method never reads the value of some node. We could switch that node between empty and not empty. The method would do the same work and give the same nodes, but the right answers differ. Every correct method must therefore read all $n$ values, so $\Omega(n)$ time is needed.
- **Space:** The method keeps a fixed number of pointers, so $O(1)$ extra space cannot be improved beyond a constant.

**Complexity:** The time is $O(n)$ and the extra space is $O(1)$, where $n$ counts all nodes, including the empty ones. The depth does not matter.

**Variants:**

1. **Keep every node:** Use the same loop and treat no node as empty. The function is `flatten_keep_all`.
2. **Drop the whole subtree:** Hook the child list only when the node has a value. The function is `flatten_drop_subtrees`. It never enters a removed list, so it can visit fewer than $n$ nodes. The dropped node keeps its `child` pointer, so the caller can still use or free that list.
3. **Do not change the input:** The links cannot store the way back now, so `iter_values` keeps a stack. When it goes down into a child list, it pushes the parent's `next` node if there is one. At the end of a list it pops the most recent one. The time is $O(n)$. The stack holds at most one node for each level that is still open, so the space is $O(d)$ for nesting depth $d$.
4. **Use a stack:** In `flatten_version_b`, detach each node and append it if it has a value. If it has a child list, push its `next` node and go down. At the end of a list, pop the most recent one. The time is $O(n)$ and the space is $O(d)$. It never walks to a child tail.
5. **Use recursion:** In `flatten_version_c`, one call handles one level. For each node it appends the node, then calls itself on the child list, then moves to the saved `next`. The result tail is shared by all calls, so no call has to search for a tail. The time is $O(n)$ and the call stack uses $O(d)$ space. It raises `RecursionError` when the nesting passes Python's limit.
6. **Filter in a second pass:** In `flatten_version_d`, run the standard flattening on every node, and then walk the flat list and rebuild the links between the kept nodes. The time is $O(n)$, below $3n$ steps, and the extra space is $O(1)$.

**Follow-ups:**

1. **Can you use $O(1)$ extra space, and is the running time still linear?** Yes, the base solution does both. The inner loop looks quadratic, but it walks only one original child list, and it does so once per list. The total is below $2n$ steps. The time would become quadratic if the inner loop walked on into the rest of the list. This is why I find the tail before I hook the rest behind it.
2. **What happens when the nesting is 50,000 levels deep?** The loop has no recursion, so nothing changes. A recursive version needs one frame per level, and Python's default recursion limit is 1000. It would raise `RecursionError`.
3. **What if "empty" means something else?** I pass the rule in as a function, `is_empty(val)`, and the default is `val is None`. I do not write `if not node.val`, because that also drops `0` and an empty string. The rule must accept every value and must not raise, because an error in the middle of the loop would leave the list partly relinked.
4. **How do you protect the function from a broken input?** I check it before I change anything. The function `check_multilevel` visits all nodes, keeps a set of node identities, and raises `ValueError` when it meets a node twice or finds a `prev` that does not match. It costs $O(n)$ time and $O(n)$ space. I keep it separate, so a caller with trusted input does not pay for it.
5. **Can you undo the flattening?** The flat list alone is not enough. The inputs `1, 2` and `1{2}` both give `1, 2`, so the result does not say which one it came from. To make it reversible, I would record the parent and the last node of each child list, and I would also keep the dropped nodes and their places.
6. **Who frees the empty nodes in C++?** A dropped node can no longer be reached from the result, so it leaks unless someone frees it. I would agree on the owner first. If the list owns its nodes, I save `rest` and then delete the empty node in the same step. In Python, the dropped node is freed when no other reference to it is left.
7. **How do you check that `prev` and `next` mirror each other?** I walk from the head and remember the node I came from. Each `prev` must be that node, and each `child` must be `None`. This is `checked_values`, and it takes $O(n)$ time. It also stops on a cycle. Take the first node that the walk reaches twice. Its `prev` matched on the first visit. On the second visit the walk comes from a different node, because otherwise that node would have been repeated earlier. The test therefore fails. No set of seen nodes is needed. Printing from the front alone does not test `prev`.
8. **Should you filter while you flatten, or in a second pass?** One pass touches each node fewer times, and it has one place where nodes are appended. Two passes keep the standard flattening unchanged, so each part is easy to test. Both are $O(n)$. I would write one pass, and I would choose two passes if I already had tested flattening code.
9. **Which nodes can be empty?** The report ties emptiness to nested nodes. I would still ask about the top head, the top tail and a parent node. My code tests every node the same way, so the answer does not change it. If only child nodes could be empty, the head of the whole list could not change.

**Pitfalls:**

- This round also had the best tree path sum (b014). A long discussion of the variants here can use up the time for the second problem.
- A splice that skips a node can leave a neighbor's `prev` or `next` pointing at it. Test an empty head, an empty tail and several empty nodes in a row.
- Skipping an empty node before looking at its `child` loses the whole child list.
- Returning the original `head` is wrong when the head is empty.
- Leaving the old `next` on the last kept node can let a dropped node back into the result. The input `1, _` shows this bug.
- Forgetting to clear `child` leaves a structure that is not flat.
- Forgetting `prev` gives a list that looks right when it is printed from the front. Check both directions.
- Testing the truth of the value drops `0`.
- A Python dataclass for the node generates `__eq__` and `__repr__` methods that follow the links. On a long list they can hit the recursion limit. Use a plain class.

**How to say it in the interview:**

1. "I will first confirm two rules. Empty means `None`, and the children of an empty node stay in its place."
2. "The simple way is a depth-first walk into an array and then relinking. It is linear in time, but it needs linear extra space."
3. "I can avoid the array. When I meet a node with a child list, I link the end of that list to the rest of the current level. The chain then holds all remaining work in the right order."
4. "I build the result with a tail pointer. I detach each node, and I append it only when it has a value. This handles an empty head and an empty tail without special cases."
5. "Each child list is walked once to find its end, so the total is linear time with constant extra space."
6. "I will trace `1, _{2, 3}, 4`, and then I will test an empty head, a list with only empty nodes, and the value zero."
