# s046: Palindrome linked list in O(1) space, then restore it: solution

**Clarifying questions:**

- Is an empty list a palindrome? I assume yes.
- May I change the links during the call, and must I put them back? The base problem allows a change, and the follow-up asks for the original structure.
- Can another thread read the list while my function runs? I assume no.
- Can the list contain a cycle? I assume it should not, and I raise `ValueError` if it does.
- How are values compared? I use ordinary inequality, so any type with that test works.

**Brute force:** Copy the values into an array and compare it with its reverse. This takes $O(n)$ time and $O(n)$ space. It is simple and never writes to the list, but it breaks the space limit.

**Optimal approach:** The difficulty is that a singly linked list cannot be read backwards. The key insight is that the list itself can hold the reversed order. If we reverse the links of the second half, we can walk inward from both ends at once.

1. Move `slow` by one node and `fast` by two nodes. When `fast` cannot take another full step, `slow` is at the end of the first half.
2. Reverse the links of the nodes after `slow`.
3. Compare the first half with the reversed second half until the second half ends.
4. For the follow-up, reverse the second half again and attach it to `slow`.

Take 1, 2, 3, 2, 1 as an example. `slow` stops on 3, and the reversed second half reads 1, 2. It matches the first two values, so the answer is `True`. The middle value 3 is never compared.

The second half has $\lfloor n/2 \rfloor$ nodes, and the first half has $\lceil n/2 \rceil$ nodes. The first half is therefore long enough for every comparison, and one loop covers both odd and even lengths.

**Why it is optimal:** Suppose an algorithm answers `True` without reading some value that has a partner. We could change that one value so that it differs from its partner. The algorithm would see the same input and still say `True`, which would be wrong. So every correct algorithm must read at least $2\lfloor n/2 \rfloor$ values on a palindrome, which is $\Omega(n)$ time. The method uses $O(n)$ time and a fixed number of pointers, so neither bound can improve by more than a constant factor.

**Complexity:**

| Function | Time | Extra space | Writes to the list |
|---|---|---|---|
| `is_palindrome` | $O(n)$ | $O(1)$ | yes, and they stay |
| `is_palindrome_restoring` | $O(n)$ | $O(1)$ | yes, and they are undone |
| `is_palindrome_read_only` | $O(n^2)$ worst case | $O(1)$ | none |

**Variants:**

- **No writes at all:** Count the nodes first. The partner of index $i$ is index $n - 1 - i$, which is $n - 1 - 2i$ steps further on. For each $i$ in the first half, walk to the partner and compare. For even $n$, the walks add up to $n^2/4$ steps. The code is `is_palindrome_read_only`.

**Follow-ups:**

1. **Restore the list:** Reverse the second half a second time, and set `slow.next` to its head. The restore step must run for both answers. An early `return False` inside the comparison loop would skip it, so I put the step in a `finally` block. The total time stays $O(n)$.
2. **A comparison that raises:** The `finally` block also runs in this case, so the caller gets the exception and an intact list. It does not help if the process is killed in the middle of the call.
3. **Other threads:** The restoring version is not safe with concurrent readers. A reader that arrives during the call can see a list that ends too early. The caller needs a lock that excludes readers, or a version that does not write. I would state this in the function's documentation.
4. **No writes, with linear time and constant space:** For integer values, one pass can compute a hash of the list in each direction. Pick a large prime $p$ and a random base $b$. Update `forward = forward * b + v`, `backward = backward + v * power` and `power = power * b`, all modulo $p$. Different hashes prove that the list is not a palindrome. Equal hashes can be wrong with probability at most $(n-1)/p$ when the values lie between 0 and $p - 1$. The reason is that a nonzero polynomial of degree at most $n - 1$ has at most $n - 1$ roots modulo $p$. I did not code this version, because its answer is probabilistic.
5. **Testing the restore:** Save the node objects in order before the call. Afterwards, check that every `next` field points to the same object as before, and that the last one is `None`. Test odd and even lengths, matches and mismatches. Comparing only the values would miss a solution that swaps in new nodes. Use at least four nodes, because reversing a second half of one node changes nothing.
6. **Doubly linked list:** Start one pointer at each end and move them inward. No link changes. Finding the tail costs one pass if the list does not store it.

**Pitfalls:**

- The base version really does damage the input. After the call, the list 1, 2, 3, 2, 1 reads 1, 2, 3, 2 from the head. Say this before the interviewer asks.
- Restoring only on the `True` path is the most likely bug in the follow-up.
- In the reversal, save `node.next` before you overwrite it, or the rest of the list is lost.
- Recursion looks elegant here, but it uses $O(n)$ stack space. It also fails near 1,000 nodes under Python's default recursion limit.
- A list with a cycle would make a simple node count run forever. The two-speed walk detects the cycle before any link changes.

**How to say it in the interview:**

1. "I will treat an empty list as a palindrome. Copying the values gives linear time, but it uses linear space."
2. "I cannot walk backwards, so I will reverse the second half in place and compare it with the first half."
3. "I find the end of the first half with a slow and a fast pointer. For an odd length, the middle node stays in the first half and is never compared."
4. "This changes the caller's list. In production I would not accept that, so I will reverse the half again before I return."
5. "I put the restore step in a finally block, so it runs after a match, a mismatch or an exception."
6. "The time is linear and the space is constant. The function is not safe for concurrent readers, and I would test it by comparing node identities before and after."
