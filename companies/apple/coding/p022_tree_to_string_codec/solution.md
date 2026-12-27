# p022: Solution

**Clarifying questions:**

- May I choose the format, or must it match an existing one?
- Can values repeat or be negative? Both are allowed here, so values cannot serve as node ids.
- How deep can the tree be? A chain of $10^4$ nodes breaks plain recursion in Python, whose default limit is 1000.
- Should the reader reject bad input, or may it trust the string?
- For the service, does a writer need to know that someone else changed the tree first?

**Brute force:** Write one pair for each node, made of its path from the root (such as `LRR`) and its value. To rebuild, walk each path from the root. This is correct because a path names exactly one position. In a chain of $n$ nodes the paths have total length $0 + 1 + \dots + (n-1)$, so the string and the work are both $O(n^2)$ in the worst case. The test file uses this path map as its independent check.

**Optimal approach:** The key insight is that a path is not needed when the order of the tokens already tells the reader which position comes next.

1. To write, put the root in a queue. Take positions from the front. A real node writes its value and adds both child positions. A missing node writes `#` and adds nothing.
2. To read, make the root from the first token and put it in a queue. Take the front parent, and use the next two tokens as its left and right children. Add each real child to the queue.
3. At the end, check that no token is left.

The method is correct because the writer and the reader use the same queue rule. Suppose both queues hold the same nodes in the same order at some step. The front node then receives the two tokens that the writer produced for its own children, and both sides add the same real children. The queues stay equal, so by induction every node gets its own children.

**Why it is optimal:** The writer must read every value and every child pointer. If it skipped one, two trees that differ only there would give the same string, and the reader could not tell them apart. The output holds a token for each of the $n$ nodes, and any reader has to create $n$ nodes. So $\Omega(n)$ time is needed in both directions, and the method meets this bound.

**Complexity:** There are $n$ value tokens and $n + 1$ markers, because $n$ nodes have $2n$ child positions and $n - 1$ of them are filled. Both functions take $O(n)$ time with bounded value length. The string takes $O(n)$ space, and the queue also takes $O(n)$ space in the worst case. The Python reader splits the whole string first, which adds another $O(n)$ list.

**Variants:**

- **N-ary tree:** Two child slots are no longer enough, so each node writes its value and its child count. The reader keeps each parent together with its count, and it reads that many children when the parent reaches the front of the queue. No missing marker is needed except for the empty tree. Time and space are $O(n)$. An end marker after each child list also works, and it suits a writer that does not know the count in advance.
- **Preorder version of the base problem:** Write the node, then its left subtree, then its right subtree, with `#` for a missing child. The recursive code is shorter, but a deep chain exceeds Python's recursion limit. An explicit stack removes that limit. Its working memory depends on the depth of the tree, while the queue depends on the width.

**Follow-ups:**

1. **Concurrent service:** I separate the pure conversion from the shared storage.
   - **Conversion:** `serialize` and `deserialize` hold no shared state, so many workers can run them at once. In CPython, threads do not speed up this CPU work under the standard interpreter lock, so I would run several processes.
   - **API:** `PUT /trees/{id}` takes a whole tree and an optional expected version, and it returns the new version. `GET /trees/{id}` returns the tree with its version. A version mismatch returns a conflict status, and the client reads again and retries. A request id lets a client repeat a timed-out write without creating a second version.
   - **No partial reads:** Every version is immutable. The writer builds and checks the full string first, and then swaps one small record that points to it. A reader sees the old record or the new one.
   - **Locking:** `TreeStore` holds its lock only for a dictionary read, a version check and a pointer swap. The $O(n)$ work stays outside. If the lock becomes a bottleneck, I would use one lock per group of keys, chosen by a hash of the key.
   - **Durable storage:** I would write the string to an object store under a new version name, and then update a metadata row in a transaction that checks the expected version. If the writer dies between the two steps, the new object is unreachable and a cleanup job removes it later. On one disk, the same idea is a temporary file, a flush to disk, and an atomic rename.
   - **Throughput:** Reads scale through replicas and caches, because the pair (id, version) never changes its content. The lookup of the latest version is the part that can be stale. A client that needs its own latest write reads from the primary, or sends the minimum version it accepts. Writes scale by splitting ids across partitions. One very hot id still has to put its writes in order.
   - **Overload:** I would bound the queue and the request size, and reject extra work early.
   - **Limits of the code here:** `TreeStore` is in memory, serves one process, and has no delete. A delete would need to keep the last version number, or an old expected version could match a new tree with the same key.
2. **Shorter string:** The shape needs only one bit for each position, so $2n + 1$ bits replace the markers. The values can follow in a fixed 11 bits each, because there are 2001 possible values and $2^{11} = 2048$. For a binary search tree with distinct values, the preorder values alone are enough. I could also drop the trailing `#` tokens, but then a cut-off string can look complete.
3. **Very large tree:** I would write tokens to a stream in preorder and read them one at a time. The conversion then keeps only the current path in memory. The tree itself must also come from storage in pieces. Large trees should be split into subtrees with their own ids, so that one change does not rewrite everything. A final checksum or length shows the reader that the stream is complete. A writer publishes a new root id last, so readers still see one whole version.
4. **Hostile input:** I would limit the byte size before parsing, limit the node count, accept only one spelling of each integer, and reject missing or extra tokens. I would not use `pickle` or `eval` on outside data, because both can run code. The loop avoids recursion, so a deep tree cannot overflow the call stack.

**Pitfalls:**

- Writing only the values loses the shape. The trees `1,2,#,#,#` and `1,#,2,#,#` hold the same values.
- A missing node must not add children. If it did, the writer would never stop.
- A test such as `if node.val` drops a node whose value is 0. Compare the node with `None`.
- `str.isdigit` accepts digits from other scripts, and `int` accepts spaces, `+1` and `1_0`. The code checks for the ten ASCII digits itself.
- Joining strings with `+=` in a loop can cost $O(n^2)$. Collect tokens in a list and join once.
- `list.pop(0)` takes linear time, so use `collections.deque`.
- In the store, a check of the version outside the lock allows two writers to pass it, and one update is lost.
- Storing the caller's tree object directly lets later changes leak to readers. The store keeps the immutable string.

Both source examples are correct under this format. The threaded tests raise the thread switch rate, but a passing run does not prove that no race exists. The short locked sections are the real argument.

**How to say it in the interview:**

1. "I will confirm the format, the value range, the depth, and whether input can be malformed."
2. "Values alone lose the shape, so I will write a marker for each missing child."
3. "I will use a queue in both directions. Each real node owns the next two tokens on the read side."
4. "I will trace the five-node example, then test the empty tree, a left-only child, a right-only child and a long chain."
5. "Both directions take linear time and linear space, and any correct method has to look at every node."
6. "For the service, I convert outside the lock, store immutable versions, and publish with one atomic swap that checks the expected version."
