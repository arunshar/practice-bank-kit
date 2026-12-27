# o032: Dynamic array with indexed insert on a linked structure, solution

The source gives no worked example, so the tests use the bank's own examples and a comparison with a Python list. Below, $n$ is the current length, $i$ is the index in the call, and a checkpoint is a saved pointer to a node.

**Clarifying questions:**

1. Do you mean an array-like sequence with insert and read by position? One candidate lost much of the round by designing an embedding store, so confirm this in the first minute.
2. Is `add(len, val)` legal as an append? I assume yes.
3. What should a bad index do? I assume that it raises an error and changes nothing. Python code would usually raise `IndexError`. This bank uses `ValueError` for every bad argument.
4. Is `k` given, or may I choose it and change it later?
5. Are reads or inserts more common? The answer decides the best `k`.
6. May each node hold a `prev` pointer?

**Brute force:** A flat array reads in $O(1)$ time, but an insert at $i$ moves $n - i$ elements. A plain linked list changes a constant number of links per insert, but it must first walk to position $i$. Both `get` and a middle `add` then cost $O(i)$ time. `SimpleVector` is the linked version. It is the right first step, because the final answer reuses its linking code.

**Optimal approach:** Keep the doubly linked list and add an array of checkpoints. Entry $c$ points at the node whose index is $c \cdot k$.

- **Read:** Go to checkpoint $\lfloor i / k \rfloor$ and walk $i \bmod k$ nodes forward. The walk is at most $k - 1$ steps.
- **Insert:** Find the old node at $i$ with the same jump and link the new node before it. An append uses the tail pointer.
- **Repair:** Every old node at an index of $i$ or more has moved one place right. The node that now sits at $c \cdot k$ is therefore the predecessor of the node that the checkpoint held. Set `marks[c] = marks[c].prev` for each $c$ with $c \cdot k \ge i$. The first such $c$ is $\lceil i / k \rceil$.
- **Growth:** The only new index is the last one, $n$ in terms of the old length. When $k$ divides it, append the tail as a new checkpoint.

The key insight is that one insert shifts every later index by exactly one. A stale checkpoint is always one step away from its correct node, so the repair never needs a walk.

The case $c \cdot k = i$ needs no special code. The new node was linked just before the old one, so `prev` gives the new node.

**Why it is optimal:** The claim here is limited to designs that keep $m$ pointers to fixed positions in a linked list and otherwise follow `next` and `prev` links.

- **Reads:** At most $m(2d + 1)$ nodes lie within $d$ steps of some checkpoint. All $n$ nodes must be covered, so the worst read takes $d \ge (n/m - 1)/2$ steps.
- **Head inserts:** An insert at the head changes the correct node for all $m$ fixed positions, so an eager repair writes $m$ pointers.
- **Together:** The sum $m + (n/m - 1)/2$ is smallest at $m = \sqrt{n/2}$, where it equals $\sqrt{2n} - 1/2$. A worst-case read plus a worst-case head insert therefore costs $\Omega(\sqrt{n})$ in this design. The choice $k \approx \sqrt{n}$ gives $O(\sqrt{n})$ for both, so it is optimal up to a constant factor.

A different design, such as a balanced tree, can beat this bound. Follow-up 7 covers it.

**Complexity:**

| Class | `get` | `add` | Extra space |
|---|---|---|---|
| `SimpleVector` | $O(i)$ | $O(i)$, or $O(1)$ for an append | $O(1)$ |
| `Vector` | $O(k)$ | $O(k + (n - i)/k)$ | $O(n/k)$ |
| `OneWayVector` | $O(k)$ when the checkpoints reach $i$, otherwise up to $O(n)$ | the same as a read of $i - 1$, plus dropping stale checkpoints | $O(n/k)$ |
| `GrowingVector` | $O(\sqrt{n})$ | $O(\sqrt{n})$ | $O(\sqrt{n})$ |

Extra space means space beyond the nodes, which take $O(n)$. The checkpoint array grows by appends, so its own growth cost is amortized $O(1)$.

**Variants:**

1. **One-way links (`OneWayVector`):** A node cannot step back, so the cheap repair is gone. An eager repair would walk from the last good checkpoint to the end, which costs $O(n - i + k)$. I chose the lazy method. An insert at $i$ keeps the checkpoints with $c \cdot k < i$ and drops the rest. A later read starts at the last good checkpoint and saves new ones as it walks. The method suits a batch of inserts followed by many reads. It is poor when head inserts alternate with reads near the end, because each such read costs $O(n)$.
2. **No fixed k (`GrowingVector`):** Start with $k = 1$ and double $k$ when the length passes $k^2$. An index that is a multiple of $2k$ is an even multiple of $k$, so the new checkpoints are every second old one. The slice `marks[::2]` finishes the job and touches no nodes. The rule keeps $\sqrt{n} \le k < 2\sqrt{n}$. Each doubling copies $O(\sqrt{n})$ pointers, so even the worst single `add` stays at $O(\sqrt{n})$.

**Follow-ups:**

1. **How a read uses the pointers:** Integer division gives the checkpoint, and the remainder gives the number of steps. With `prev` pointers, a read may also start at the next checkpoint and walk back, which cuts the worst walk to about $k/2$. I leave that out at first because it adds a boundary case near the tail.
2. **Upkeep after an insert:** Every checkpoint at an index of $i$ or more moves back one node. Checkpoints before $i$ stay. A new checkpoint is due when the old length is a multiple of $k$, and this includes the first insert into an empty sequence.
3. **Faster reads without $O(n)$ inserts:** An insert costs at most $k$ steps to find the place and about $n/k$ pointer moves to repair. With $k \approx \sqrt{n}$ both parts are $O(\sqrt{n})$. Appends are cheaper still, because no checkpoint moves.
4. **Choosing k:** A read costs up to about $k$. An insert costs up to about $k + n/k$, for the walk plus the repair. By the inequality of arithmetic and geometric means, $k + n/k \ge 2\sqrt{n}$, with equality at $k = \sqrt{n}$. Suppose that the work has $r$ reads and $w$ inserts. The total is about $rk + w(k + n/k)$, and it is smallest at $k = \sqrt{wn/(r + w)}$. More reads call for a smaller $k$. The two kinds of step may also differ in real cost, so I would measure before fixing the number.
5. **Testing:** Run each operation on the class and on a Python list, and compare every read after each insert. Use a small $k$ such as 1, 2 and 3, so that short sequences cross many boundaries. Insert at every position of every small length. Also check the number of steps, because a version that ignores its checkpoints still returns correct values.
6. **Removing an element:** The shift goes the other way. For each checkpoint with $c \cdot k \ge i$, set it to its `next` node before you unlink the removed node. Drop the last checkpoint when its `next` is empty, because that index no longer exists. The cost is again $O(k + n/k)$. I have not coded this one.
7. **Beating the square root:** A balanced tree that stores subtree sizes finds a position by comparing the index with the size of the left subtree. A treap or a skip list with span counts works in the same way. Both operations take $O(\log n)$ time, in expectation for the randomized forms. An unrolled list is a practical middle choice. It keeps blocks of about $\sqrt{n}$ strings and splits a full block, so an insert shifts only one block and memory access is more local.

**Pitfalls:**

- The word "vector" may suggest an embedding store. Ask before you design anything.
- Starting the repair at $\lfloor i/k \rfloor$ moves a checkpoint that lies before the insert. Starting at $\lfloor i/k \rfloor + 1$ misses the checkpoint exactly at $i$.
- The test for a new checkpoint uses the last index, which is the new length minus one. Using the new length creates it one insert too early.
- An insert at the head must update the head pointer, and an append must update the tail pointer. The first insert must update both.
- A negative index would silently read from the end of the Python checkpoint array, so validate first.
- A Python `list.insert` on a flat array is $O(n)$, but it moves a compact block of memory. It can win at moderate sizes, so do not promise that the linked version is faster in practice.

**How to say it in the interview:**

1. "I read this as an array-like sequence with insert and read by position. Is that right, and is an insert at the end allowed?"
2. "I will write a doubly linked list first. The links change in constant time, but finding a position is linear, so this is only the base."
3. "Now I save a pointer to every k-th node. A read jumps to the closest one before it and walks fewer than k steps."
4. "After an insert, each later index shifts by one. Each affected checkpoint moves to its previous node, and I add one when the last index is a multiple of k."
5. "An insert costs k plus n over k, so I choose k near the square root of n. I can double k as the list grows by keeping every second checkpoint."
6. "I will test head, middle and boundary appends with k equal to 2, and then compare random operations with a Python list. If you want logarithmic time, I would move to a tree with subtree sizes."
