# f048 solution: Merge two sorted lists

The source gave only a title, one line about the input and a few tags. The full statement follows the standard problem, and the examples, variants and follow-ups are mine. One tag is recursion, so be ready to write that form too. It is under Follow-ups.

**Clarifying questions:**

- Are the lists singly linked and in ascending order?
- May I change the links of the input nodes, or must the inputs survive?
- Can either list be empty, and can values repeat?
- On a tie, does it matter which list goes first? I put `first` before `second`, which keeps the merge stable.
- Can the two lists share nodes? I assume that they do not, and the code rejects it.

**Brute force:** Collect all nodes of both lists in an array, sort it by value, and relink the nodes in that order. With $n$ and $m$ nodes this takes $O((n+m)\log(n+m))$ time for a general comparison sort and $O(n+m)$ extra memory. It ignores the fact that both inputs are already sorted.

**Optimal approach:** The smallest remaining value is at one of the two heads, because each list is sorted. So one comparison is enough to pick the next node.

1. Create a dummy node before the result, and let `tail` point to it.
2. While both lists have nodes, compare the two heads. Link the smaller one after `tail`, and take the node from `first` on a tie.
3. Move forward in the list that gave the node, and move `tail` forward.
4. When one list runs out, link the rest of the other list in one step. It is already sorted, and none of its values is smaller than the value at `tail`.
5. Return `dummy.next`.

The loop keeps this invariant: the nodes after the dummy, up to `tail`, are in sorted order, and every remaining node has a value at least as large as each of them. The placeholder value in the dummy is never compared.

The dummy node removes the special case for the first node. It is one temporary object that never becomes part of the result, so the rule against new list nodes still holds.

The function in `solution.py` first makes one read-only pass over each list. That pass finds an unsorted list or a shared tail before any link changes. In an interview I would state those preconditions aloud and write only the merge loop.

**Why it is optimal:** Suppose both lists are nonempty, and let the longer one have $L = \max(n, m)$ nodes. Consider inputs where every value in the shorter list is larger than every value in the longer list. The result must link the shorter list after the last node of the longer one. That last node is reachable only by following $L - 1$ links from its head. So any correct algorithm needs $\Omega(L)$ time in the worst case, and $L \ge (n+m)/2$. This matches the $O(n+m)$ upper bound.

The number of comparisons is also the best possible when $n = m$. Take the interleaved input $a_1 < b_1 < a_2 < b_2 < \dots < a_n < b_n$. Suppose an algorithm that learns the order only through comparisons never compares some pair that is adjacent in this order. Swapping the order of that pair changes no other comparison, and both lists stay sorted, so the algorithm cannot tell the two inputs apart. Their correct outputs differ. So it must compare all $2n - 1$ adjacent pairs, and the merge loop never uses more than $n + m - 1 = 2n - 1$ comparisons between the lists.

**Complexity:** The time is $O(n+m)$. The extra memory is $O(1)$, because only a few pointers and the dummy node are added. Without the validation pass, the merge loop alone stops as soon as one list runs out.

**Variants:**

- **Keep the inputs intact:** `merge_lists_copy` runs the same loop but creates a node for each value. It cannot attach the rest of a list in one step, because the result would then share nodes with an input. It takes $O(n+m)$ time and $O(n+m)$ memory for the output.
- **Each value once:** `merge_lists_distinct` merges first and then unlinks each node whose value equals the one before it. Equal values are next to each other after the merge, so one pass is enough. The pointer stays in place after a removal, because a third copy may follow. It takes $O(n+m)$ time and $O(1)$ extra memory.
- **Plain arrays:** `merge_arrays` uses two indices and appends to a new list. It takes $O(n+m)$ time and $O(n+m)$ memory for the output.
- **Array with spare room:** `merge_into` fills `target` from the back, starting with the largest value. If $i$ and $j$ are the last unread indices, the write index is $i + j + 1$. It is at least $i$ because $j \ge -1$, so no unread value is lost. A merge from the front would overwrite unread values of `target`. The time is $O(n+m)$ and the extra memory is $O(1)$.

**Follow-ups:**

1. **Recursion in production:** I would not use it here. The recursive form uses one stack frame per merged node, so its memory is $O(n+m)$. Python's default recursion limit is 1000, so lists of moderate length would raise `RecursionError`. In C++ a long list can overflow the stack too, because the usual form sets a link after the inner call returns, so it is not a tail call. If the interviewer asks for recursion, I write the form below and state this limit. I ran it on the four examples. It leaves out the input checks.

   ```python
   def merge_recursive(first, second):
       if first is None:
           return second
       if second is None:
           return first
       if first.value <= second.value:
           first.next = merge_recursive(first.next, second)
           return first
       second.next = merge_recursive(first, second.next)
       return second
   ```

2. **Descending order:** I flip the comparison to `>=` and keep everything else. If the inputs are ascending but the output must be descending, I push each chosen node to the front of the result. That reverses the merged order in the same pass. The leftover list must then also be moved node by node. The reversal also reverses the order among equal values.
3. **Merging k lists:** I keep the k heads in a min-heap and pop the smallest one each time. For $N$ total nodes this takes $O(N \log k)$ time and $O(k)$ memory. Merging the lists in pairs, round by round, has the same time and reuses this function. Merging them one after another into a growing result can take $O(Nk)$ time. Question f051 covers this version.
4. **10 values against 10 million:** For linked lists, the worst case still walks the long list, as the argument above shows. The merge loop does stop once the 10 values are placed, and it could skip link writes inside a run from the same list. For sorted arrays, I binary search the position of each short value, which takes $O(m \log n)$ comparisons for $m$ short values. Exponential search from the last position also works well when the positions are close together. Building one contiguous output still copies all $n + m$ values, but bulk copies of whole blocks are fast.
5. **Shared nodes:** Each node has one `next` link, so two lists that meet stay together until the end. They share a node exactly when both are nonempty and their last nodes are the same object. That check needs one pass per list and constant memory. Without it, passing the same list twice makes a node point to itself. I raise an error, or I use the copying version, which only reads the inputs.
6. **A concurrent reader:** The merge changes links in place, so a reader can jump from one list into the other and see values that it did not expect. I would hold a lock that covers both lists. The other option is to build a new merged list with the copying version and publish its head with one atomic store. The old nodes can be freed only when no reader still uses them.

**Pitfalls:**

- Using `<` in place of `<=` gives ties to `second`. The values still look right, but the merge is no longer stable.
- Forgetting to attach the leftover list drops the end of the result.
- Forgetting to move `tail` overwrites the same link again and again.
- Returning `dummy` in place of `dummy.next` adds a false value at the front.
- Comparing `ListNode` objects directly fails, because the class defines no order. The code compares `value`.
- Using the old heads after the merge is a bug, because they now lead into the merged list.

**How to say it in the interview:**

1. "I will assume singly linked lists in ascending order, and that I may reuse the nodes. Please tell me if the inputs must stay intact."
2. "Sorting everything again takes $O((n+m)\log(n+m))$ time and ignores the existing order. The smallest remaining value is at one of the two heads, so one comparison picks the next node."
3. "I use a dummy node and a tail pointer, so the first node needs no special case. On a tie I take the node from the first list, which keeps the merge stable."
4. "When one list ends, I attach the rest of the other list in one step."
5. I trace `1 -> 3 -> 5` with `2 -> 3 -> 8 -> 9`, and then I test an empty list, two empty lists and all-equal values.
6. "This takes linear time and constant extra memory. The worst case needs linear time, because one list may have to go after the last node of the other. For k lists I would use a heap of the heads."
