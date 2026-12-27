# a067: solution

**Clarifying questions:**

- Is an item a product with a type, or one physical unit with a serial number? I assume a product, and I count units.
- Does each warehouse belong to exactly one region, and are warehouse ids unique across regions? I assume yes to both.
- What happens when a removal asks for more than the stock? I raise an error and change nothing.
- Does a type with zero stock count as the lowest? I assume yes, and the earliest candidate wins a tie.
- Which questions are likely later: by warehouse, by region, by type, or by a mix? This answer decides which counts I keep.
- Will several threads use it? I start with one thread.

**Brute force:** Store one number for each (warehouse, item) pair and sum on demand. A write is expected $O(1)$. Let $S$ be the number of stored pairs. A region total scans all pairs in $O(S)$, and the lowest of $k$ candidates costs $O(S + k)$ with one grouped scan. This version is easy to trust, so the tests use it as the reference.

**Optimal approach:** List the questions first, then keep one counter for each question.

| Question | Counter | Owner |
|---|---|---|
| units of an item in a warehouse | `item_id -> units` | `Warehouse` |
| units of a type in a warehouse | `item_type -> units` | `Warehouse` |
| units of a type in a region | `region -> item_type -> units` | `Inventory` |

The key insight is that a region total is a sum of warehouse totals, and one write changes only one term of that sum. The write can therefore fix the total by the same amount, with no scan.

Three rules keep the counters equal to each other:

1. **One write path:** `Inventory` owns the warehouses and never hands one out. A direct `warehouse.add` would skip the region counter.
2. **Checks before changes:** Each method runs every check before its first write. `Inventory` calls the warehouse first, and it touches the region counter only after that call succeeds.
3. **One delta:** The same quantity goes to every counter in the same method.

Stage 1 stays as it was. `Inventory` calls `Warehouse.add` and `Warehouse.remove`, and neither method needs an edit. The later stages also read `count_type` and `type_counts`, so stage 1 has to keep the count per type. The source asks for that count in its first sentence.

**Trace of example 3:** The west has 7 books and 5 toys. Removing 3 novels from W1 changes three counters: novel in W1 goes from 5 to 2, book in W1 goes from 7 to 4, and book in the west goes from 7 to 4. The lowest of toy (5) and book (4) is now book.

**Why it is optimal:** A single-count question and a write each do a constant number of dictionary operations, so only constant factors can improve. For `lowest_stock_type`, take any list of $k \ge 2$ distinct candidates that all have positive stock. Suppose an algorithm answers without reading one entry of the list. If it answers with another entry, change the unread entry to a type with zero stock. If it answers with the position of the unread entry, change that entry to a type with more stock than all the others. The algorithm sees the same data in both cases, so its answer does not change and is now wrong. It must therefore read all $k$ entries, which gives $\Omega(k)$, and the code matches this bound in expectation.

**Complexity:** Let $k$ be the number of candidates and $T_w$ the number of types in stock in one warehouse.

| Operation | Expected time |
|---|---|
| `add`, `remove`, `lookup`, `count`, `count_in_region`, `transfer` | $O(1)$, amortized for writes |
| `lowest_stock_type` | $O(k)$ |
| `reassign_region` | $O(T_w)$ |

The space is $O(W + P + R)$, where $W$ is the number of warehouses, $P$ is the number of (warehouse, item) pairs ever stocked, and $R$ is the number of known regions plus the number of (region, type) counters. $P$ includes sold-out items, because the code remembers their type.

**Variants:** The source has one version. If the interviewer wants region totals in follow-up 1, `count_in_region` answers with one lookup. If the interviewer wants serial numbers, add a map from serial number to (item, warehouse). An add with a serial number that is already present must then fail.

**Follow-ups:**

1. **Count for a warehouse and a region:** Find the warehouse, check that its region matches, and read its type counter. The region adds no information when ids are unique, so it works as a check. If ids are unique only inside a region, the key becomes the pair (region, warehouse id).
2. **Lowest stock among candidates:** Read the region counter for each candidate and keep the first minimum. A missing type counts as 0. Using `counts[t]` on a `defaultdict` would insert an entry during a read, so the code uses `get`.
3. **One more requirement:** I wrote two examples.
   - `transfer` is a remove followed by an add. Both warehouses are checked first, so only the remove can fail, and it fails before anything changes.
   - `reassign_region` subtracts the warehouse's type counts from the old region and adds them to the new one. Changing only `warehouse.region` would leave both totals wrong.
   - A low-stock alert would fit in the same place, because every change passes through `Inventory`. It would compare the count before and after a write with the threshold.
4. **Many threads:** One lock around each public method is correct and is a good start. It must cover reads that touch more than one counter. For more parallel work, use one lock for each region. A transfer between regions takes both locks in a fixed order, such as by region name, so two opposite transfers cannot deadlock. A region change also takes both locks. A call that waited for a lock must check the warehouse's region again, because the warehouse may have moved during the wait. The shared maps of item types and of warehouses need their own lock.
5. **Restart or many machines:** Keep stock rows in a database with the key (warehouse, item), and update the region total in the same transaction. A conditional update such as "subtract $q$ where units are at least $q$" stops overselling. Give each request an id so that a retry does not count twice. If the data is split by region, a transfer between regions crosses two shards. It then needs a distributed transaction, or a recorded "in transit" state with a retry. A regular job should recompute the totals from the rows and report any difference.
6. **Lowest over all types, very often:** Keep an ordered set of (units, type) for each region. A write costs $O(\log T)$ for $T$ types in the region, and the lowest entry is at the front. A heap with lazy deletion also works in Python, but it needs cleanup of old entries. This structure does not help with a free candidate list, which still costs $O(k)$ to read. The set must also define which types exist, because a type that was never stocked has no entry.

**Pitfalls:**

- The start looks like an ordinary algorithm question, but the source says the round grades the data model and correct counts. Practice explaining how one removal updates every count.
- A model with only `item_type -> count` in one global map fits stage 1 but fails as soon as a warehouse or region is named.
- Updating the region counter before the warehouse accepts the removal leaves a wrong total when the removal fails.
- Python's `min` over a `set` of candidates loses the list order, so the tie rule breaks.
- `isinstance(True, int)` is true in Python, so a boolean quantity needs its own check.
- Skipping types with no stock gives a wrong answer, because zero is the lowest possible stock.
- Long design talk is costly here. The behavioral question takes time too, so agree on the entities in about three minutes and then write code.

**How to say it in the interview:**

1. "Before I write the two classes, I want to agree on the entities. A warehouse has one region, an item has one type, and I count units."
2. "I expect questions by warehouse, by region and by type. I will keep the per-type count in the warehouse now, because it costs one extra line."
3. "Stage 1 is `Item` and `Warehouse`. Removing more than the stock raises an error and changes nothing. I will trace one add and one failed remove."
4. "For the region questions I add an `Inventory` class that owns the warehouses. Every write goes through it, so it updates the region total by the same amount."
5. "The count is one lookup. The lowest-stock question reads one counter per candidate, so it is linear in the list, and a missing type counts as zero."
6. "For the next requirement I look for the counters it changes. A transfer is a remove and an add, and I check everything first so that it cannot stop halfway."

**Dive Deep story:** The source says that this round also asks for one. Prepare a true story that covers four points: why the usual approach failed, what you did yourself, whether the fix held, and the final result.
