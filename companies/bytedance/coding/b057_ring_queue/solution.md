# b057 solution: Queue built from scratch without library containers

The report gives only a short summary and no reference answer. The base problem uses the standard circular queue form, and the two variants answer the follow-up that the interviewer kept asking. The source has no example to check, because every example in `question.md` was written for this bank.

**Clarifying questions:**

- Is the capacity fixed, or must the queue grow?
- What should happen on a push to a full queue and on a pop from an empty one?
- What is the element type? In C++, may I require a move constructor that does not throw?
- Does the ban cover only containers, or also helpers such as `std::unique_ptr` and `std::allocator`?
- Which matters more here: average speed, the slowest single call, or peak memory?

**Brute force:** Keep the front at index 0 of an array and shift everything left on each pop. A push is $O(1)$ and a pop is $O(n)$, so draining $n$ elements costs $O(n^2)$ moves. A second simple version lets a head index walk to the right and never reuses the cells behind it. Each operation is then fast, but the array grows with the total number of pushes even when the queue stays short.

**Optimal approach:** A queue changes only at its two ends, so the elements in the middle never need to move. The code stores `head`, the index of the oldest element, and `size`. The element at offset `i` from the front lives in cell `(head + i) % capacity`. A push writes at offset `size`. A pop clears the cell at `head` and moves `head` one step, and the modulo brings it back to cell 0 after the last cell. So a freed cell is used again and nothing shifts.

The state must separate a full ring from an empty one. With only `head` and `tail`, both cases give `head == tail`. Storing `size` removes the problem and lets all `k` cells hold data. The other common fix leaves one cell unused.

**Why it is optimal:** Each operation does a constant number of steps, and no operation can take less than constant time. The queue may hold `k` independent values at once, so it needs `k` cells. The class uses `k` cells plus three integers.

**Complexity:**

| Design | Push | Pop | Extra space for $n$ elements |
|---|---|---|---|
| Shifting array | $O(1)$ | $O(n)$ | depends on the array |
| `CircularQueue` | $O(1)$ | $O(1)$ | $k - n$ empty cells |
| `GrowableQueue` | $O(1)$ amortized, $O(n)$ worst | $O(1)$ amortized, $O(n)$ worst | fewer than $3n$ empty cells above the minimum size |
| `BlockQueue`, block size $B$ | $O(1)$ plus at most one block allocation | $O(1)$ | at most $3B - 2$ idle cells, and one pointer per block |

The $3B - 2$ limit is for $n \ge 1$. An empty block queue holds one block and at most one spare, so it has at most $2B$ idle cells.

In Python, creating a block also fills $B$ cells with `None`. The C++ version leaves the cells uninitialized, so it avoids that cost.

**Variants:**

*Variant A, a ring that resizes.* Double the array when it is full, and halve it when it is at most a quarter full. Copy the elements in queue order, and set `head` to 0.

The total copying is small. A resize that produces capacity $c$ leaves at most $c/2$ elements in it. The next growth copies $c$ elements, and at least $c/2$ pushes must come first, so it costs at most 2 copies per push. The next shrink copies at most $c/4$ elements after at least that many pops, so it costs at most 1 copy per pop. The very first growth from a minimum of $m$ cells copies $m$ elements after $m$ pushes. Each call is charged once, so the total number of copies is at most $2 \cdot \text{pushes} + \text{pops}$. The random test checks this bound after every step.

The gap between "full" and "a quarter full" matters. If the array shrank at one half, a pop and a push at that boundary could copy the whole queue on every pair of calls.

*Variant B, linked blocks.* Each block holds $B$ cells and a link to the next block. A push writes into the tail block, and a pop reads from the head block. No element moves after its push. When the head block is used up, it becomes the spare, and the next push that needs a block takes the spare.

The waste has a fixed limit. Only the head block can have used-up cells, and there are at most $B - 1$ of them. Only the tail block can have cells that are not used yet, and there are again at most $B - 1$. The spare adds $B$ more. A new block is created only after $B$ pushes have filled the current tail block, so at most $1 + (\text{pushes} - 1)/B$ blocks are ever created.

*C++ version.* The original task was in C++, so `ring_queue.h` holds real C++17 code for all three classes, and `ring_queue_test.cpp` tests it. Build and run it with:

```bash
c++ -std=c++17 -Wall -Wextra ring_queue_test.cpp -o "$TMPDIR/ring_queue_test" && "$TMPDIR/ring_queue_test"
```

The growing classes use raw memory with placement `new`. An empty cell therefore holds no object, and `T` needs no default constructor. In 25 minutes, write the `int` ring first with `new int[k]` and `delete[]`. Then explain how a template version would manage raw memory.

**Follow-ups:**

1. *How would you improve the design?* I would improve it in steps and name the cost that each step removes. The ring removes shifting. Doubling removes the fixed limit. Shrinking at a quarter gives memory back after a burst. Linked blocks remove copying and the short time when two large arrays exist together. The spare block removes repeated allocation. A power-of-two capacity also lets a bit mask replace the modulo, and the growing C++ ring `RingQueue` does this.

2. *How do you avoid moving storage often without wasting space overall?* Linked fixed-size blocks answer both parts. No element ever moves, and the idle space is limited by the block size and not by the queue length. Take 1,000 elements as an example. The ring with a minimum of 4 has either 1,024 or 2,048 cells, so 24 or 1,048 are empty. With $B = 64$, the block queue holds at most 17 blocks in the chain and one spare. That is 1,152 cells, so at most 152 are idle. The ring still has two advantages, which are simpler code and one contiguous array. I would keep the ring when copying is cheap and the size is stable. I would choose blocks when the elements are large, the size changes a lot, or peak memory matters.

3. *How do you bound the slowest call?* The block queue already does this, because a push does constant work plus at most one allocation of fixed size. A ring can also do it by copying in small steps. It allocates the larger array when the old one is full, and each later call then moves a few elements. The queue must look in both arrays until the move ends. That adds code and keeps both arrays in memory for longer, so I would prefer blocks.

4. *How do you choose the block size?* A large block wastes more cells at the two ends, and a small block spends more on pointers and allocations. For 4-byte integers and 8-byte pointers, $B = 64$ makes the link cost about 3% of the data. If the size is unknown, give each new block about $\sqrt{s}$ cells, where $s$ is the queue size at that moment. A block with $p$ live elements ahead of it then has at least about $\sqrt{p}$ cells, because those $p$ elements were already in the queue when it was created. So the chain has $O(\sqrt{n})$ blocks. The idle cells at the ends are $O(\sqrt{M})$, where $M$ is the largest size the queue has reached.

   This matches a simple lower bound for a queue that only receives pushes. Suppose $n$ elements sit in $j$ blocks, and each block costs at least one pointer. If $j \ge \sqrt{n}$, the pointers alone cost $\sqrt{n}$. If $j < \sqrt{n}$, some block has more than $\sqrt{n}$ cells, and all of them were empty right after it was allocated. So at some moment the extra space was at least about $\sqrt{n}$.

5. *How do you read position `i`?* The ring does it in $O(1)$ with `cells[(head + i) % capacity]`. The linked blocks need $O(i / B)$ steps. An array of block pointers brings this back to $O(1)$, and then only that small pointer array is copied when it grows.

6. *What changes with two threads?* The shared `size` is a data race, because both threads write it. For one producer and one consumer on a fixed ring, I would keep two counters that only increase. The producer alone writes `tail`, and the consumer alone writes `head`. Each side publishes its counter with a release store after touching the cell, and the other side reads it with an acquire load. The size is `tail - head`. With more threads on either side, I would start with one mutex and two condition variables, and I would measure before trying anything without locks.

**Pitfalls:**

- Using only `head == tail` cannot separate a full ring from an empty one.
- `Rear()` needs offset `size - 1`. In C++, `(head - 1) % capacity` is negative when `head` is 0.
- Copying the raw array on a resize breaks the order when the queue wraps around. Copy by offset from `head`, and then reset `head` to 0.
- Shrinking at one half causes repeated copying at the boundary.
- A popped cell that still holds a reference keeps the object alive. In C++, the element's destructor must run once.
- The spare block must drop its `next` link. In Python, a stale link would keep every drained block in memory.
- When the block queue becomes empty, both indices must return to 0. Otherwise the next push and pop disagree about the current cell.
- In C++, a class with a raw pointer needs a destructor and a decision about copying. This code disables copying. `q.push(q.front())` must also survive a resize, and passing the value by copy handles that.

**How to say it in the interview:**

1. "Let me first agree on the interface: fixed or growing capacity, the element type, and what a full or empty queue returns."
2. "A queue changes only at its ends, so shifting is wasted work. I will use a ring with a head index and a size. The element at offset `i` is in cell `(head + i) mod capacity`."
3. "I will write the fixed version now, and then trace a wrap with capacity 3, plus the empty, full and capacity 1 cases."
4. "To remove the limit, I double when full and halve at a quarter. Copies stay under about two per push and one per pop. The cost is one slow call at a resize and up to about four cells per element."
5. "If you want no moves and little waste, I switch to linked fixed-size blocks. Only the two end blocks are partly used, and I keep one emptied block for reuse."
6. "I would pick the ring for simple code and contiguous memory. I would pick blocks for large elements, sudden growth, or a limit on the slowest call."
