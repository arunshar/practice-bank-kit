# p115: solution

**Clarifying questions:**

- Is it a search tree? Without an order rule I must look at every node.
- How large and how deep is the tree? A long chain breaks a recursive solution.
- Is there one query, or many queries on the same tree?
- Can other threads change the tree while I count? If so, must the count match one exact moment?
- Do I control how the tree is stored?

**Brute force:** The plain recursive function adds 1 for a match and then adds the counts of both subtrees. It visits every node once, so its time is already good. Its weakness is the depth. Python stops at about 1000 nested calls by default, so a long chain fails.

**Optimal approach:** Walk the tree with my own stack. Take a node, compare its value, and push its children. This takes about ten lines, and the depth of the tree no longer matters. I would say this, write it, test it on the example and move on, because the interviewer wants to spend the time on the follow-ups.

**Why it is optimal:** Suppose that a method never reads the value of some node. Changing that value to or from $x$ changes the right answer, but the method would return the same number. So every correct method for one query on a plain tree reads all $n$ values. This gives a lower bound of $\Omega(n)$, and the walk matches it. Faster answers need work that is done before the query, or more workers.

**Complexity:** Let $n$ be the number of nodes, $h$ the number of links on the longest path from the root, and $w$ the number of workers.

| Method | Time | Extra memory |
|---|---|---|
| `count_value` | $O(n)$ | $O(h + 1)$ for the stack |
| `count_value_parallel` | $O(n + w)$ total work | $O(w(h + 1))$ |
| `count_value_constant_memory` | $O(n)$ | $O(1)$ |
| `flatten_values`, then `count_in_values` | $O(n)$ once, then $O(n)$ per query | $O(n)$ |
| `ValueIndex` | $O(n)$ once, then $O(1)$ expected per query | $O(u)$ for $u$ different values, and $O(n)$ during the build |
| `SharedTree` and `NonBlockingTree` | $O(n)$ to copy, $O(n)$ per count, and the sum of the path lengths plus the number of changes per update | $O(n)$ |

The bank timed the methods on a laptop with standard CPython 3.14.6 and a full tree of 1,048,575 nodes. The table shows the range over three runs, and each run keeps the best of three calls.

| Method | One count |
|---|---|
| `count_value` | 69 to 76 ms |
| `count_value_parallel` with 4 threads | 79 to 88 ms |
| `count_value_constant_memory` | 134 to 153 ms |
| `count_in_values` on the finished flat list | 13 to 14 ms |
| `ValueIndex.count` | about 0.0001 ms |

The threads made it slower, because standard Python lets only one thread run Python code at a time. The flat list was about five times faster with one thread.

**Variants:**

1. **Several workers:** The caller takes whole levels off the top of the tree until it has at least $4w$ separate subtrees. It counts the removed nodes itself and gives each subtree to a pool of $w$ threads. A common version starts a new task inside each task and waits for its result. With too few workers, all of them can wait for tasks that still sit in the queue, and the program hangs. That version therefore needs a depth cutoff, below which a subtree is counted in one task. A cutoff of $c$ levels starts at most $2^c - 1$ tasks per count, and the source's rule of thumb keeps $2^c$ at or below the number of workers. The rule covers one count at a time on the pool. In my version no task waits for another task, so the hang cannot happen.
2. **Writers, simple version:** `SharedTree` uses a lock with two modes. Any number of counts can hold it together, or one update can hold it alone. A waiting update stops new counts from entering, so a steady flow of counts cannot block it forever. If one change in a list is bad, the code undoes the earlier ones before it raises the error.
3. **Writers that do not block counts:** `NonBlockingTree` never changes a node that other threads can see. An update copies only the nodes on the path from the root to the change, and it shares all other nodes with the old tree. Then it replaces the root with one assignment. A count reads the root once and walks that version. In CPython this read and this assignment are each one indivisible step. In C++ or Java I would make the root an atomic or volatile reference. A small lock keeps two updates from overwriting each other.
4. **Many queries:** One walk fills a dictionary from value to count. Each later query is one lookup. The price is that every change to the tree must also update the dictionary.
5. **One thread, less work per node:** The constant memory version is Morris traversal. It uses the free right link of the last node in a left subtree as the way back, and it removes that link later. It saves memory, but it was slower in the timing above. The flat list removes the jumps from node to node.

**Follow-ups:**

1. **Speed for a huge tree:** The two subtrees of a node are independent, so split the tree and add the partial counts. With real parallel threads, the pool needs at most about $n / w$ steps plus the size of the largest subtree that it receives. The split itself runs on one thread, so a chain gains nothing. A balanced tree gives a good speedup. Very small tasks lose, because starting a task costs more than counting a few nodes. In CPython with the global interpreter lock, threads do not speed up this loop, as the timing shows. Processes avoid the lock, but sending the nodes to them costs $O(n)$ as well. In Java I would use `ForkJoinPool` with a `RecursiveTask`, and in Rust `rayon::join`. Their workers run other waiting tasks while they wait, so nested tasks do not hang.
2. **Safe with writers:** I would walk through three designs.
   - *One reader and writer lock for the tree:* It is the easiest to get right, and counts can run together. An update waits for every running count, and a count on a big tree is long.
   - *One lock per node, taken from parent to child:* Work in different subtrees can overlap. It costs memory for every lock (the source estimates about 40 bytes per node), and rotations need several locks at once. All threads must take the locks in the same order, or they can block each other forever. The count also has to keep a lock on every branch that it still has to visit. Otherwise a writer can move a value from a part that is not counted yet to one that is, and the count matches no single moment.
   - *Snapshots, as in variant 3:* Counts take no lock and see one fixed version. Each update copies its path, and old versions stay in memory while a count still uses them. Swift's standard collections use a related idea, copy on write. The source expects this design to be the answer that the interviewer hopes for.
   
   Counts mostly read, so I would choose snapshots when updates are rare or come in batches. I would start with the single lock if the load is low.
3. **Faster without threads:** It depends on what repeats.
   - Many queries with different values call for the index of variant 4.
   - If I control the storage, I keep the values in one flat array. The processor then reads memory in order, and compiled code can compare several values per instruction. The table above shows the gain for Python.
   - Morris traversal removes the stack. It is an answer to a memory limit, and it is unsafe when other threads read the tree.
   - If most queries ask for values that do not occur, a Bloom filter can answer "not in the tree" at once. It can also say "maybe" for a missing value, and then the full count runs. A plain Bloom filter cannot handle deletions.
4. **Fixed value, few changes:** If I need only the total, one number is enough. I add or subtract 1 when a changed node matches $x$. A count stored in every node is useful when whole subtrees are cut off or attached, or when someone asks about a subtree. Then one change updates only the nodes on the path to the root, which is $O(h)$.
5. **Binary search tree:** I can skip subtrees. Below a node with a value smaller than $x$, only the right side can hold $x$. Below a larger value, only the left side can. At an equal value, the rule for duplicates decides whether one side or both can hold more. The cost becomes $O(h + c)$ for $c$ matches, because every visited node is a match or lies on one of the two border paths of the matching group.
6. **Testing threads:** Random runs rarely hit the bad moment. My tests pass in a value whose comparison stops in the middle of a count. While the count stands still, the test starts an update. With `SharedTree` the update must wait, and with `NonBlockingTree` it must finish. One update moves a value from one child to the other, so every correct count is 1, and a mixed view would show 0 or 2.

**Pitfalls:**

- Spending ten minutes on the first part leaves no time for the rest.
- Starting one task per node is slower than a plain loop.
- Creating a new pool for every small call adds the cost of starting threads. My function does this to stay simple. A service would keep one pool.
- Saying that a lock around each node access is enough is wrong. The whole walk must see one version.
- Changing nodes in place after publishing a snapshot breaks every count that still reads them.
- Forgetting that two writers can both copy the same old root loses one of the updates.
- Testing children with `if node.left` works only while the node class has no length and no truth value of its own. I compare with `None`.

**How to say it in the interview:**

1. "It is not a search tree, so I have to look at every node once. I use my own stack, because a chain of 100,000 nodes would break recursion."
2. "The time is linear, and that is the best possible for one query on a plain tree."
3. "For a huge tree I split it into separate subtrees and add their counts. That helps only for a tree with balanced parts and a language with real parallel threads."
4. "With writers, the simplest correct answer is one reader and writer lock. Since counting only reads, I prefer snapshots: updates copy a path and swap the root."
5. "Without threads, I first ask what repeats. Many queries call for an index. One fast scan calls for a flat array."
6. "I measured that in Python: the flat list was about five times faster than the walk, and four threads did not help."
