# m054: Solution

**Clarifying questions:**
1. Does the earliest expiry leave first, or does the oldest arrival leave first? The two summaries can be read in different ways. I build the first rule and keep the second one as a constructor option.
2. Is a batch still good at exactly `expires_at`? I assume that it is not.
3. Where does the current time come from? The reported methods have no time argument, so I add `set_time`. If the real task passes a timestamp to every method, each method would call `set_time` first.
4. When there are too few units, do I remove what is there or refuse? I refuse and change nothing.
5. Does a transfer count as movement? I assume that it does not, because no unit enters or leaves the business.

**Brute force:** Keep one flat list of batches. For every unit that leaves, scan the whole list for the live batch with the earliest expiry. With $R$ rows in the list, a removal of $q$ units costs $O(q \cdot R)$, and reading a quantity costs $O(R)$. The test file uses this version as its reference.

**Optimal approach:** The key insight is that a quantity is not enough to describe the stock. The class needs three separate records, because they change at different moments.

1. **Total:** Each pair of warehouse and item has a shelf, and the shelf stores its live total. A read returns this number and does not add up batches.
2. **Movement:** One dictionary maps each item to all units added plus all units removed. It never goes down, so it cannot be computed from the quantity.
3. **Lots:** Each shelf maps an expiry time to the number of units with that expiry. A min-heap of the expiry times gives the next lot to leave. Units without an expiry use infinity, so they leave last without any special case.

Two rules connect these records:
- **Expiry on read:** Every method that looks at a shelf first drops the lots with `expiry <= now`. No timer is needed, because the shelf only has to be right when somebody looks at it.
- **Transfer:** `take` returns the list of lots that it removed, and the target shelf puts each of them in with its own expiry. `remove_stock` calls the same `take` and ignores the list. So both methods agree on the order by construction.

**Why it is optimal:** The heap cost cannot be beaten by a comparison-based method, up to a constant factor. Add $B$ batches of one unit with distinct expiry times to one warehouse. Then transfer one unit at a time, each to its own new warehouse, and read the single batch in each new warehouse. The answers list the expiry times in sorted order. Sorting $B$ values needs $\Omega(B \log B)$ comparisons in the worst case. This solution handles that sequence of $3B$ calls in $O(B \log B)$. The argument does not cover integer methods such as bucketing by day, and it does not cover `top_items`.

**Complexity:** Let $B$ be the number of lots on the shelf, $k$ the number of lots that a call touches, and $I$ the number of items. For a transfer, $B$ is the larger of the two shelves.

| Operation | Time |
|---|---|
| Dropping expired lots | $O(\log B)$ for each lot, and a dropped lot never comes back |
| `add_stock`, `add_stock_with_expiry` | $O(\log B)$, plus the drop |
| `remove_stock` | $O(1 + k \log B)$, plus the drop |
| `get_quantity` | $O(1)$ expected, plus the drop |
| `get_batches` | $O(B \log B)$, plus the drop |
| `transfer` | $O(1 + k \log B)$, plus the drop |
| `top_items` | $O(I)$ for $n = 1$, $O(I \log n)$ for $1 < n < I$, or $O(I \log I)$ for all items |

A removal empties each lot at most once, so a series of removals pays for each lot once, plus one partly used lot per call. A transfer has no such bound, because the same lots can move back and forth many times. The space is $O(I + S + L)$. Here $S$ is the number of shelves ever used, because an empty shelf is kept. $L$ is the number of lots on all shelves, including expired lots that nobody has looked at yet.

**Variants:** `Inventory(by_arrival=True)` uses a second kind of shelf.
- In the base rule, the next lot to leave is also the next lot to expire, so one heap serves both purposes. In arrival order these are two different lots, so the shelf has two heaps.
- Each addition gets a number from one counter. The number is the lot key, and it travels with the units in a transfer.
- A lot can leave through one heap while the other heap still names it. The dictionary of lots decides what is real, and an entry without a lot is skipped.
- In this variant, $B$ also counts the old heap entries that wait to be skipped. Each put adds at most two entries, so this number is limited by the number of puts.
- `get_quantity` needs the expiry heap here. If the code checks only the oldest arrival for expiry, it misses an expired lot behind a fresh one.

**Follow-ups:**
1. **Many ranking calls:** Keep the items in an ordered structure keyed by `(-movement, item)`, such as a balanced tree. An update costs $O(\log I)$, and a ranking call costs $O(\log I + n)$. In an assessment I would keep the simple version. Caching the sorted list until the next stock change is a cheap middle step.
2. **Many threads or servers:** On one machine I would start with one lock around each public method, reads included, because a read can drop expired lots. With one lock per warehouse, a transfer must take both locks in a fixed order, such as by name, to avoid a deadlock. The movement totals cover all warehouses, so they need their own lock. Across servers I would split the data by item. All warehouses of one item then live on one server, so a transfer stays local. `top_items` asks each server for its top `n` and merges the answers.
3. **Waste report:** `drop_expired` already sees each expired lot once, so it can add the units to a waste counter for the item. The report must first sweep all shelves, because an untouched shelf can still hold expired lots. A global heap of `(expiry, warehouse, item)` avoids visiting shelves with nothing to drop.
4. **Reservations:** A reservation calls `take` and stores the returned lots under a reservation id. A confirmation counts them as removed. A cancellation puts them back with their own expiry times, and lots that expired in the meantime are dropped on the next read. The product must decide whether reserved units may expire while they are held.
5. **Slow transfers:** Split the transfer into a departure and an arrival. The departure stores the taken lots under a transfer id with an arrival time, and the arrival puts them into the target. Units on the road appear in neither warehouse, so I would report them as a separate number.
6. **Order of work:** I would write the shelf with `take` and `put` as soon as I can see level 3, and keep the first two levels very small. I would run the visible tests after each level. The time saved goes to the transfer, where the hidden cases are the expiry boundary and a split lot.

**Pitfalls:**
- A transfer that only subtracts from one number and adds to another loses the expiry times. The totals look right until the clock moves.
- Checking `total < quantity` before dropping expired lots accepts a removal that the shelf cannot serve.
- Removing units in a loop and then finding out that there are too few leaves the stock half changed. Check first.
- Computing the ranking from the quantity gives a wrong order, because removals raise the movement and lower the quantity.
- Sorting with `reverse=True` on `(movement, item)` also reverses the names. Use the negative movement.
- Mixing `None` and integers in a heap raises `TypeError` in Python. Infinity avoids this.
- `remove_stock` returns 0 when it takes the last units and `None` when it refuses. A caller that tests `if not result` mixes up the two cases, so compare with `None`.

**How to say it in the interview:** The assessment has no interviewer, so this talk track suits a later review or a live version of the problem.
1. "I will first fix the removal order and the boundary. The earliest expiry leaves first, and a batch is expired at its own expiry time."
2. "I keep the live total, the movement and the batches apart, because each one changes for a different reason."
3. "Each shelf has a heap of expiry times and a count for each time. Before any read, I drop what has expired, so no timer is needed."
4. "Removal goes through one function that returns the pieces it took. A transfer puts those pieces into the other warehouse, so every unit keeps its expiry."
5. "I check the total before I touch anything, so a refused call changes nothing."
6. "I test the exact expiry time, a lot that is split by a transfer, and a round trip that must restore the original state."
