# s032 solution: Deep copy of a doubly linked list with special pointers

**Clarifying questions:**

1. Can `special` be null, or lead to its own node? The source allows null and any node of the list, so I assume yes to both.
2. Can values repeat? I assume that they can, so I match nodes by identity and never by value.
3. Is the input well formed, so that each `left` undoes a `right`? I assume yes, and the code raises an error when it is not.
4. Should values be copied deeply too? I assume that values are simple, so I copy the reference.
5. May I change the input for a short time? The base solution does not need this. Only the small-memory variant does.

**Brute force:** Copy the chain of nodes first. Then handle each special pointer by walking both lists in step from their heads. When the original pointer reaches the special target, the other pointer is at the matching copy. This takes $O(n^2)$ time in the worst case and $O(1)$ extra space.

**Optimal approach:** A pointer in the input names an original node, and the copy needs the matching new node. The key insight is that one hash map from original node to new node answers this for every pointer. The map lives inside the function, so `Node` stays unchanged.

1. **First pass:** Walk from `head` along `right`. Append a new node with the same value to the new list, and store `original -> new` in the map. The `append` method only sees new nodes, so `left` and `right` are correct and cannot lead into the input.
2. **Second pass:** For each original with a special target, set the new node's `special` to the map entry of that target.

The special pointers need a second pass because a special pointer can lead forward to a node that has no copy yet.

**Two-map version from the source:** The source describes a map from old node to index and another from index to new node. In Python the second map is just a list. This version is equally fast. It also wires all three pointers in the same way, which makes the rule easy to show on a whiteboard. I ran it on 500 random lists, and it is not part of `solution.py`.

```python
def clone_with_index(source):
    originals = list(source)
    index_of = {node: i for i, node in enumerate(originals)}
    copies = [Node(node.value) for node in originals]

    def twin(target):
        return None if target is None else copies[index_of[target]]

    for node, new in zip(originals, copies):
        new.left = twin(node.left)
        new.right = twin(node.right)
        new.special = twin(node.special)
    result = LinkedList()
    result.head, result.tail = twin(source.head), twin(source.tail)
    return result
```

**Why it is optimal:** The output holds $n$ new nodes, and creating each one takes at least constant time. Any correct algorithm therefore needs $\Omega(n)$ time. The two passes match that bound in expected time. The $O(n)$ map is not a lower bound on space, as the small-memory variant shows.

**Complexity:**

| Function | Time | Extra space | Writes to the input |
|---|---|---|---|
| `clone_list` | $O(n)$ expected | $O(n)$ | never |
| `clone_list_small_memory` | $O(n)$ | $O(1)$ | during the call, then restored |
| `is_independent` | $O(n + m)$ expected, for $m$ nodes reached from the copy | $O(n + m)$ | never |

**Variants:**

- **Small memory:** In a well-formed doubly linked list, the `left` pointers can be rebuilt from the `right` pointers. So each original can lend its `left` field to hold its own copy.
  1. Check that the links are consistent before any write, because the repair relies on it.
  2. For each original `x`, append a copy to the new list and set `x.left` to that copy.
  3. For each `x` with a special target, set `x.left.special = x.special.left`. The target's `left` holds the target's copy.
  4. Walk along `right`, which never changed, and set each `left` back to the previous node.

  Steps 3 and 4 need separate passes. A later node may have a special pointer to an earlier node, and that earlier node must still hold its copy. The repair sits in a `finally` block, so the input is also restored when creating a node fails.

**Follow-ups:**

1. **Can you do it without changing `Node`?** Yes. The map inside the clone function holds all the bookkeeping, and it disappears when the function returns. An index field would cost memory in every node for the life of the list. It would also go stale after an insert or a delete, and two clones running at once could overwrite each other's numbers. In the code, `__slots__` makes Python reject any extra field on a `Node`.
2. **Are `left` and `right` fully independent of the input?** Yes. They are set by `append`, which links only nodes that the new list created. The risky version is `new.left = old.left`, because it leaves the copy leading into the input. In the two-map version, all three pointers go through the same `twin` lookup for this reason.
3. **How would you prove that nothing is shared?** Put all original nodes in a set. Then start at the copy's `head` and `tail`, follow every pointer, and fail if an original appears. `is_independent` does this. I also compare the shape of the copy with the input, because an empty copy is independent and still wrong. Last, I compare the input with a record from before the call.
4. **Can the extra memory be constant?** Yes, with the small-memory variant. The price is that the input changes for a short time. If the input is read-only, the brute force also uses constant space, but it takes quadratic time.
5. **Why not use the library's deep copy?** The interviewer wants to see the pointer work. There is also a real limit in Python. `copy.deepcopy` follows the pointers recursively, and it raised `RecursionError` on a list of 5,000 nodes when I ran it on Python 3.14. It also copies the values deeply, which may not be wanted.
6. **What about other threads?** `clone_list` only reads the input, so other readers are safe. If another thread writes, take a lock for the whole call, or copy from an immutable snapshot. The small-memory variant needs exclusive access, because a reader that follows `left` would step into the copy.

**Pitfalls:**

- Copying `left` and `right` straight from the original is the common miss in the source. It happens because all the attention goes to `special`.
- Proposing an index field on `Node` gets pushback, because the interviewer does not want the data structure to change.
- A map keyed by value breaks when values repeat. Key it by node identity.
- In Python, a dataclass node gets an `__eq__` that compares contents, and by default it is then not hashable. Use a plain class or `eq=False`.
- The new `tail` is easy to forget when you wire nodes by hand. Using `append` sets it for you.
- Looking up null in the map fails, so handle a null pointer first.
- Writing the two classes takes time. Keep only the constructor, `append` and iteration, so that most of the hour goes to the pointers. The source suggests practicing the full code in under 20 minutes.

**How to say it in the interview:**

1. "Each special pointer is null or leads to a node of the same list, possibly itself, and values may repeat. Is that right?"
2. "I will write a small `Node` with exactly your four fields, and a `LinkedList` with `head`, `tail` and `append`." Write both in a few minutes.
3. "I cannot copy any pointer directly, because it names a node of the input. I need a map from each original node to its new node, and I keep it inside the clone function."
4. "The first pass appends a new node for each original, so `left` and `right` are correct by construction. The second pass translates `special` through the map, because it can lead forward."
5. "Let me trace a list of three nodes with one forward pointer, one null and one pointer to itself. I will also check the empty list and the new `tail`."
6. "This takes linear expected time and linear extra space. My test walks the copy and confirms that no pointer reaches an input node. If memory matters, I can lend out the `left` fields and restore them, which needs constant extra space."
