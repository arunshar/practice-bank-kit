# p101: solution

**Clarifying questions:**

- Is the input a search tree, or any binary tree? The order left, node, right works for both, and only a search tree gives increasing values.
- Can the tree change while an iterator is open? I assume that it cannot.
- Can values repeat? I hand out each node once.
- What should `next()` do at the end? The source says that it is never called there. I raise `StopIteration`.
- Does the $O(h)$ memory limit apply to the worst single call, to the average call, or to both?

**Brute force:** Walk the whole tree in the constructor, store the values in a list and keep an index. Each call costs $O(1)$, the constructor costs $O(n)$ time, and the list costs $O(n)$ memory. It breaks the rule against computing everything up front.

**Optimal approach:** A recursive inorder walk uses the call stack to remember where to go back to. The iterator keeps that stack itself, so it can stop after one value and continue later.

- The stack holds the nodes whose own value has not been handed out yet. The top of the stack is the next value.
- The constructor pushes the root, then its left child, and so on down to the smallest node.
- `next()` pops the top node. It then pushes the right child of that node and the whole left edge under it. Those values come before anything still on the stack.
- `hasNext()` says whether the stack is non-empty.

The rule that stays true is this: the stack lists the unfinished ancestors, and each of them still needs its value and its right subtree.

**Why it is optimal:**

- **Time:** Handing out $n$ values takes at least $n$ calls, so a full pass costs $\Omega(n)$. This method pushes and pops each node once, so a full pass costs $O(n)$.
- **Memory:** The stack holds nodes from one downward path, so its size is at most $h$. This meets the source's target. It is not the least memory that any method can use. Parent links or temporary rewiring of the tree can do it in $O(1)$, and the follow-ups below give their costs.

**Complexity:**

- The constructor takes $O(h)$ time.
- `next()` takes $O(h)$ time in the worst case and $O(1)$ amortized time. Amortized means averaged over a whole sequence of calls. A full pass has $n$ pops and $n$ pushes in total.
- `hasNext()` and `peek()` take $O(1)$ time.
- Extra memory is $O(h)$. That is $O(\log n)$ for a balanced tree and $O(n)$ for a chain.

**Variants:**

- **Look ahead:** `peek()` reads the value at the top of the stack and does not pop it.
- **Largest first:** Swap left and right. The constructor walks the right edge, and `next()` walks the right edge of the left child.
- **Both directions:** Keep the values already handed out in a list with an index, so that a step back is cheap. That list grows to $O(n)$. Without the list, parent links let you find the previous node directly.
- **Parent links:** If each node knows its parent, keep only the current node. The next node is the smallest node of the right subtree. If there is no right subtree, climb until you come up from a left child. This costs $O(1)$ memory, $O(h)$ per call at worst and $O(n)$ for a full pass.

**Follow-ups:**

1. **Several iterators over one tree:** Each iterator owns its stack and only reads the tree, so they do not affect each other. $k$ iterators cost $O(kh)$ extra memory and share the nodes. If the tree can change, this breaks, because a stack may hold a removed node or miss a new one. There are three common fixes.
   - A version number on the tree lets each iterator fail fast after a change.
   - A persistent tree copies only the changed path on each update, so an old iterator keeps a fixed snapshot.
   - A read-write lock held for the whole pass blocks writers, which is simple but can starve them.

   Temporary rewiring (Morris traversal) reaches $O(1)$ memory, but it edits child links during the walk. A second iterator would see those edits, and an iterator that stops early leaves the tree altered. I would not use it here.

2. **Thread safety:** `next()` pops and then pushes, and another thread must not run between those steps. One lock per iterator covers both. The lock in each method is still not enough for the caller. Two threads can both see `hasNext()` return true when one value is left, and then one of them fails. `try_next()` tests and takes under a single lock hold. CPython's global interpreter lock does not make these multi-step methods atomic. Separate iterators need no lock while the tree stays unchanged. A lock-free design is not worth it here, because the critical section is short.

3. **Very large tree on disk (mine):** Keep node ids on the stack and load nodes when they are needed. A B+ tree with linked leaves is a better layout for ordered scans.

**Pitfalls:**

- Storing the full inorder list breaks the lazy requirement.
- Pushing only `node.right` and forgetting its left edge gives the wrong order.
- A recursive helper fails on a chain of $10^5$ nodes, because Python's default recursion limit is 1000. Both walks here are loops.
- Saying that `next()` is $O(1)$ without the word amortized is wrong.
- Using a generator is neat, but `hasNext()` then has to read one value ahead. A recursive generator also has the depth limit.
- Testing `if value:` in place of `if value is not None:` drops the value 0 in `try_next()` callers.

**How to say it in the interview:**

1. "A list built in the constructor works, but it costs $O(n)$ memory and does all the work early."
2. "I will keep the call stack of the recursive inorder walk as my own stack."
3. "The stack holds the path of nodes still waiting, and the top is the next value."
4. "`next()` pops one node and then walks down the left edge of its right child."
5. "Each node is pushed and popped once, so `next()` is $O(1)$ amortized with $O(h)$ memory."
6. "Iterators are independent while the tree is unchanged. To share one iterator across threads, I lock it and offer one call that tests and takes."
