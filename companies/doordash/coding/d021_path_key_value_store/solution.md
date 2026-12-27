# Solution d021: Key-value store with directory paths

**Clarifying questions:**

- Must the parent exist before `create`? I assume that it must.
- Does `create` overwrite? I assume no.
- Is `set` on a missing path an error, or does it add the path? I treat it as an error, and `upsert` covers the other choice.
- What do the calls return, and how is a failure shown? I return `"OK"` for a change and raise a named error for each failure. A status text from `get` could look like a stored value.
- May the root's value change? I assume yes, because only deletion is ruled out.
- Which path texts are valid? I reject a missing first slash, a trailing slash and a double slash.
- How deep and how wide can the paths get? This decides whether recursion and scans are safe.

**Brute force:** Keep one flat dictionary from the full path to its value. `get`, `set` and `create` work well, because the parent path is the text before the last slash. `remove` has to know whether anything is below the path, so it scans all $n$ keys for the prefix `path + "/"`. That costs up to $O(n \cdot L)$ time for a path of $L$ characters. The prefix needs its final slash, because `/ab` is not below `/a`.

**Optimal approach:** Store the paths as a tree, which is often called a trie over path names. Each node holds its value and a dictionary from a child's name to the child's node. To find a path, split it on `/` and follow one dictionary entry per name, starting at the root.

The key insight is that the leaf rule is a question about one node. A node is a leaf exactly when its children dictionary is empty, so `remove` needs no scan.

- `get` and `set` walk to the node and then read or replace its value.
- `create` walks to the parent, checks that the last name is new, and adds a node.
- `remove` walks to the parent, checks that the child exists and is a leaf, and removes the entry from the parent.

One helper checks and splits the path, and one helper walks the tree. All checks run before the first change, so a failed call leaves the store as it was.

**Why it is optimal:** Take a `get` on a path of $L$ characters that exists. Suppose a method answers without reading some character inside a name. Change that character so that the new path is missing from the store. The method sees the same input and gives the same answer, but the right answer is now an error. A correct method therefore reads every such character in this case, which takes $\Omega(L)$ time when the names make up most of the path. The tree does expected $O(L)$ work, so it matches this bound.

**Complexity:** Let $L$ be the path length in characters. Each base operation takes expected $O(L)$ time, because splitting and hashing touch each character a constant number of times. The word "expected" is there because Python dictionaries use hashing. The cost does not grow with the number of stored paths or siblings. The splitting step uses $O(L)$ extra space. The tree uses $O(n + S)$ space besides the values, where $n$ is the number of paths and $S$ is the total length of the last names of all the paths.

`delete` is a second name for `remove`, because the source uses both words.

A flat dictionary plus a child count per path also gives expected $O(L)$ time, and it is a good answer too. It stores each full path as a key, so a single chain of $n$ one-letter names needs $O(n^2)$ characters. The tree needs $O(n)$ for the same chain, and it also makes listing and subtree removal simple.

**Variants:**

1. **Set that also adds:** Walk to the parent. Replace the child's value if the child exists, and add the child if it does not. This takes expected $O(L)$ time. The risk of this rule is that a mistyped last name creates a new path without any error.
2. **List children:** Walk to the node and sort its child names. With $k$ children this takes expected $O(L)$ time plus $O(k \log k)$ name comparisons.
3. **Create with parents:** Walk down while the names exist. If the whole path exists, raise the error before any change. Otherwise add the missing nodes, and give the last one the real value. This takes expected $O(L)$ time.
4. **Remove a subtree:** Remove the entry from the parent. The logical removal takes expected $O(L)$ time. CPython then frees the $m$ removed nodes, which takes $O(m)$ time inside the same call. If that pause matters, a background worker can release large subtrees.

**Follow-ups:**

1. **Many threads:** I would start with one lock around each public operation, because the check and the change must happen together. If reads are much more common, a read-write lock lets readers share, but Python's standard library does not supply one. A read-write lock per node allows more parallel work. A walk locks the child before it releases the parent, and it always moves downward, so two walks cannot wait on each other in a cycle. `remove` holds write locks on the parent and then the child, so no other thread can add a grandchild between the leaf check and the removal. Another choice for read-heavy work is copy-on-write. A writer copies the nodes and child dictionaries along the path and then swaps in the new root. Readers take the current root and need no lock, writers still lock against each other, and each write costs as much as the dictionaries that it copies.
2. **Restart:** I would check the call first, then append the change to a log on disk and force it to the disk with `fsync`, and only then apply it and confirm. A flush alone leaves the data in the operating system's memory. Startup loads the last snapshot and replays the later log entries. Each entry has a sequence number, so replay skips changes that the snapshot already holds. A checksum per entry lets replay drop a half-written last entry. A new snapshot from time to time keeps the log short.
3. **Watching a path:** I would keep a list of callbacks per path. After a change, the store calls the watchers of that path, and it also calls the watchers of its ancestors if the caller asked for the whole subtree. I would run callbacks after the lock is released, so a slow or failing callback cannot block or break the store. We must also agree on whether a watcher survives the deletion of its path.
4. **Moving a subtree:** In the tree, a move removes one entry from the old parent and adds it to the new parent. The time depends on the two path lengths and not on the subtree size. The store must first reject the root, an existing target, a missing target parent, and a target inside the moved subtree. The last case would cut the subtree off from the root and form a cycle. A flat dictionary has to rewrite every key below the path.
5. **Many machines:** I could split by the first name in the path, which keeps each top-level subtree on one machine. The parent check and the leaf check then stay local. One very busy subtree can overload its machine, so I would allow a split at a deeper path and keep a small routing table. Hashing the full path spreads load better, but a parent and its child can then live on different machines. Creating a child while its parent is being deleted would need a transaction across both.

**Pitfalls:**

- `"/".split("/")` gives two empty strings, so the root needs its own case.
- The source suggests `path.strip('/').split('/')` as a line to memorize. It returns `['']` for the root, and it accepts `a/b`, `/a/b/` and `//a` without complaint. Use it only after you decide that those texts are allowed, and handle the root first.
- Dropping empty names without a check makes `/a//b` and `/a/b` the same path. Reject them, or agree on that rule.
- A test such as `if not value` treats `""`, `0` and `None` as missing. Check whether the node exists.
- A prefix test without the final slash treats `/ab` as a child of `/a`.
- `create_with_parents` can leave extra parents behind if it finds the error late. Check for the existing target first.
- A recursive walk fails on a path deeper than Python's default recursion limit of 1000. The loops here have no such limit.
- A method named `set` hides the built-in only inside the class body. A type hint such as `set[str]` in that body can then refer to the wrong object.

**Practice targets from the source:**

- Write the tree version from a blank file in under 25 minutes.
- Prepare a spoken answer of about 60 seconds for thread safety, and another one for persistence.

**How to say it in the interview:**

1. "I will first agree on the contract: the parent must exist, `create` does not overwrite, and each failure raises its own error."
2. "A flat dictionary works for reads, but the leaf rule on `remove` would need a scan or a separate child count."
3. "The keys form a tree, so I will store a tree. Each node has a value and a dictionary of children."
4. "I will write one function that checks the path and one that walks to a node. The four operations are then a few lines each."
5. "Each operation costs time in the length of the path, whatever the size of the store. I will test the root, bad paths, a non-leaf removal and a removal followed by a new create."
6. "If we have time, I can add listing, parent creation or subtree removal, and then discuss locks and storage on disk."
