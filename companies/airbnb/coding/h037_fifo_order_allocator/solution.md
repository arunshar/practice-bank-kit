# h037 solution: Inventory order allocator with the oldest batches first

**Clarifying questions:**

- Is the list already ordered from oldest to newest, or do I get a date and order it myself?
- If the stock is too small, do I ship what I have or reject the order?
- Do I print a batch that gives 0 units?
- Is this one order, or do many orders arrive against the same stock?
- How large can the quantities be? They reach $10^{18}$ here, so I need exact integers.
- Can an id repeat, and what should happen with a negative quantity?

**Brute force:** Hand out one unit at a time. For each unit, look for the first batch that still has stock. With a pointer to the current batch this takes $O(Q + N)$ time, and with a fresh search it takes $O(Q \cdot N)$. Both are far too slow when $Q = 10^{18}$. The tests use the slow version on small inputs as a reference.

**Optimal approach:** Go through the batches once and keep one number, the units that the order still needs.

1. Start with `remaining = quantity`.
2. For each batch, take `min(remaining, available)` units.
3. If that number is positive, record `(reference_id, taken)` and subtract it from `remaining`.
4. At the end, `remaining` is the unfulfilled quantity.

The key insight is that the policy leaves no choice. A batch may be used only when all the older ones are empty, so the amount from each batch is forced. A batch gives everything it has, or it gives exactly what is still missing. Handling a whole batch in one step removes $Q$ from the running time. No sort and no special data structure are needed, because the input order is already the age order.

**Why it is optimal:** The result is correct because it is the only one that the rules allow. Let $S_i$ be the total stock in the batches older than batch $i$. The order reaches batch $i$ with $\max(0, Q - S_i)$ units missing, so batch $i$ must give $\min(a_i, \max(0, Q - S_i))$. The loop computes exactly this number.

The time is also the best possible in the worst case. Take $Q = 1$ and let every batch hold 0 units. The answer is "1 unfulfilled", but changing any single batch to 1 unit changes the answer. A correct program must therefore look at all $N$ batches on this input, which takes $\Omega(N)$ time.

**Complexity:** The time is $O(N)$, counting one id hash as constant expected time. The loop itself needs $O(1)$ working memory beyond the output. The code also checks for repeated ids, and the set for that check takes $O(N)$ memory. If the input is trusted, drop the check and stop as soon as `remaining` is 0. The time is then $O(k)$, where $k$ is the number of batches that the scan visits.

**Variants:**

- **All or nothing:** Run the same loop. If `remaining` is above 0 at the end, throw the list away and return the full quantity as missing. Nothing was changed in the stock, so nothing must be undone.
- **Batches in any order:** Sort by `received_at` and call the base function. Python's sort is stable, so equal times keep their input order. The time is $O(N \log N)$. If an order usually needs few batches, build a heap in $O(N)$ and pop only the $k$ batches that you need, for $O(N + k \log N)$ in total. The heap key then needs the input index as a tie breaker.
- **Many orders over time:** Keep the non-empty batches in a queue (a `deque`). An order removes whole batches from the front and reduces at most one batch in place. Each batch is removed at most once, so $M$ orders and $K$ received batches cost $O(M + K)$ in total. One order can still cost $O(K)$. A running total lets the all-or-nothing check decide in $O(1)$ before any stock changes.

**Follow-ups:**

1. **Hidden difficulty:** One pass is enough for the problem as stated, and the argument above proves it. The difficulty is in the details: a zero batch, an exact fit, a shortage, and clean tests. Say this plainly, and then ask whether stock must persist between orders, because that is where a queue becomes useful.
2. **Large numbers:** A single quantity of $10^{18}$ fits in a signed 64-bit integer, whose maximum is about $9.22 \times 10^{18}$. The sum of the stock can reach $2 \times 10^{23}$, which does not fit. The loop is safe because it only subtracts from `remaining`. A version that first adds up the stock can overflow. JavaScript numbers are exact only up to $2^{53} - 1$, so use `BigInt` there. Python integers have no such limit.
3. **Many what-if questions on a fixed stock:** Compute the prefix sums of the stock once in $O(N)$. For an order of size $Q$, a binary search finds the first prefix sum that is at least $Q$, which is the last batch used. That takes $O(\log N)$ per question. Drop the empty batches before you build the sums. Listing the allocation then costs time in proportion to its length.
4. **Cancellation:** Store the allocation lines with the order, so you know which batch gave how many units. Add the units back to the same batches, and never create a new batch, because the age must stay the same. A batch may have left the front of the queue already. Keep a map from id to batch and a heap of non-empty batches ordered by arrival number. A return then pushes the batch back in $O(\log N)$. In a database, the return is an update of the batch row plus a reversing line in the allocation table.
5. **Two servers at once:** Read and update the stock in one database transaction. Lock the product's batch rows in a fixed order, for example with `SELECT ... FOR UPDATE` ordered by arrival, and write the allocation lines before the commit. A second order for the same product waits and then sees the reduced stock. Skipping locked rows would be faster, but it would break the oldest-first rule. Give each order an idempotency key with a unique constraint, so that a retry does not take stock twice.
6. **Many products or expiry dates:** Keep one queue per product in a dictionary, and route each order line by product. If batches expire, order them by expiry date instead of arrival, which needs a heap because a new batch can expire sooner than an old one. Drop expired batches when they reach the top.

**Pitfalls:**

- Do not print a line for a batch that gives 0 units. This covers empty batches and all batches after the order is full.
- An exact fit must not touch the next batch, and it must not print `UNFULFILLED 0`.
- Do not read the batches in reverse. Later readers of the report assumed first in, first out, and the source agrees.
- Do not change the caller's list. Someone may still need the stock before the allocation.
- Do not use floating point. A Python float cannot represent $10^{18} - 1$ exactly.
- In a stateful version, check the total before you remove anything for an all-or-nothing order.

**How to say it in the interview:**

1. "I will confirm three rules first: the list is oldest first, a short stock ships partially, and unused batches are not printed."
2. "The policy forces the answer. Each batch gives the smaller of what it has and what the order still needs."
3. "So I make one pass with a single counter. It takes $O(N)$ time. The loop needs constant memory beyond the output, and the check for repeated ids adds a set of size $O(N)$. I cannot skip batches in the worst case."
4. Write the function on plain data first, and add the parsing and printing as a thin layer around it.
5. Run the example by hand: 12 takes 5 from A and 7 from B. Then test an exact fit, a zero batch, a zero order and a shortage.
6. "If orders keep arriving, I would hold the batches in a queue, and with several servers I would do the update in one transaction."
