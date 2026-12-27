# Solution for c009: Random pick by weight with insert and delete

**Clarifying questions:**

1. Are the weights integers or floats, and can a weight be zero?
2. Can the same item be inserted twice? If so, does the second call fail, replace the weight or add to it?
3. What should a pick from an empty set do?
4. Does a pick remove the item? Here it does not.
5. How do the counts of picks and changes compare? The answer decides whether a different structure is better.
6. Do all items have the same chance? If so, a much simpler design gives constant time.

**Brute force:** Keep a dictionary from item to weight. For a pick, draw a random integer below the total and walk through the items, subtracting each weight until the integer falls inside one. Insert and delete take $O(1)$ average time, and a pick takes $O(n)$ time. Storing the running totals in an array makes a pick $O(\log n)$, but then an insert or delete in the middle costs $O(n)$.

**Optimal approach:** Give each item a slot in an array. Lay the weights end to end on a line of length $W$, the total weight. The item in slot $s$ covers the integers from $P(s)$ up to but not including $P(s+1)$, where $P(s)$ is the sum of the weights before slot $s$. A uniform random integer $t$ in $[0, W)$ then lands on each item with chance weight over $W$. A pick is therefore a search for the slot with $P(s) \le t < P(s+1)$.

A Fenwick tree (binary indexed tree) stores these sums. Node $i$ holds the sum of a block that ends at position $i$. The block length is the lowest set bit of $i$. The three operations work as follows:

1. **Pick:** Start at position 0 with a jump equal to the largest power of two that is at most $n$. If the block after the current position sums to at most $t$, skip the block and subtract its sum from $t$. Halve the jump and repeat. The final position is the slot. This is a binary search inside the tree, so it needs one pass of $O(\log n)$ steps.
2. **Insert:** Append the item in a new last slot. The new node equals the new weight plus a few existing nodes that tile the rest of its block, so the tree grows without a rebuild.
3. **Delete:** Move the last item into the freed slot, then drop the last slot. No other node covers the last position, so dropping it is safe. One point update corrects the weight in the reused slot. A dictionary from item to slot finds both slots.

The key insight is the swap with the last slot. The order of items on the line does not affect any chance, so we are free to reorder them. The array stays dense, and memory follows the number of live items.

**Why it is optimal:** Suppose a pick learns about its random choice only through two-way decisions, such as comparisons or single random bits. With $n$ possible answers, its decision tree has at least $n$ leaves, so some path has at least $\log_2 n$ decisions. The Fenwick search makes at most $\lfloor \log_2 n \rfloor + 1$ of them, so it matches this bound up to a constant. The bound covers only that model. A machine that indexes an array with a random word can go faster, as follow-ups 4 and 5 show.

**Why the draw is right:** Draw $u$ uniformly from the integers in $[0, W)$. Slot $k$ is chosen when $P(k) \le u < P(k) + w_k$. Exactly $w_k$ integers satisfy this, so the chance is $w_k / W$.

**Complexity:** These counts treat arithmetic on weights as constant time and dictionary access as average constant time.

| Operation | Time |
|---|---|
| `insert`, `delete`, `update_weight` | $O(\log n)$, with amortized array growth on insert |
| `pick`, `owner_of_ticket` | $O(\log n)$ |
| `pick_distinct(k)` | $O(k \log n)$ |
| `remove`, `sample` | the same as `delete` and `pick` |
| `weight_of`, `total_weight`, `len`, `in` | $O(1)$ |
| `TickerPortfolio` calls | $O(1)$ average |
| `TickerStreamSampler.add`, `current` | $O(1)$ |

The space is $O(n)$.

**Variants:**

- **Fixed weights:** `FixedWeightPicker` builds an array of running totals in $O(n)$. A pick draws $t$ in $[0, W)$ and uses `bisect_right` to find the first running total above $t$ in $O(\log n)$. Ticker weights (2, 1, 1) give totals (2, 3, 4), so tickets 0 and 1 go to the first ticker.
- **Phone version (uniform tickers):** Keep the tickers in an array with no gaps, and keep a dictionary from ticker to position. An add appends. A remove moves the last ticker into the freed position and then drops the last position. A pick draws a uniform position. Each call takes $O(1)$ average time, with amortized array growth. Solve this cleanly before you talk about weights.
- **Stream of symbols:** Keep one symbol and the total weight $W$ of the arrivals so far. When an arrival of weight $w$ comes, add $w$ to $W$ and replace the kept symbol with chance $w/W$. This is weighted reservoir sampling with one slot. Each arrival takes one draw and $O(1)$ memory, not counting the size of the integer $W$.
- **Why the stream rule is correct:** Suppose arrival $i$ has weight $w_i$, and $W_m$ is the total after $m$ arrivals. It is chosen on arrival with chance $w_i/W_i$. It survives a later arrival $m$ with chance $1 - w_m/W_m = W_{m-1}/W_m$. The product from $i+1$ to $n$ is $W_i/W_n$, so the final chance is $w_i/W_n$.

**Follow-ups:**

**The two source follow-ups:** They come after the phone version.

- **Each ticker carries a weight:** A uniform position no longer works, so a pick becomes a search over running totals. Weights change the structure to the Fenwick tree above, and each call costs $O(\log n)$. The swap with the last slot stays. Say that copying a ticker $w$ times would keep constant time, but memory and each weight change would then grow with $w$.
- **Symbols arrive as a stream:** Ask first whether symbols can also be removed, and whether the answer is needed at any moment. With arrivals only, use the reservoir rule under Variants. One kept symbol does not support removal, because the other arrivals are gone. With removals, you must store the live set and use the structures above.

**The bank follow-ups:**

1. **Change a weight:** Find the slot in the dictionary and add the difference to the tree. This costs one $O(\log n)$ point update. A delete followed by an insert gives the same chances with more work.
2. **Several distinct items:** Draw an item, remove it, and repeat. Put the drawn items back at the end, inside a `finally` block so that an error cannot lose them. This takes $O(k \log n)$. Drawing $k$ times and dropping repeats before counting them is slow when one item holds most of the weight. For a one-time pass over a stream, give each item the key $\ln(u)/w$ with $u$ uniform in $(0, 1)$, and keep the $k$ largest keys in a heap. Ordering by that key gives the same distribution as the draws one by one.
3. **Floating-point weights:** Repeated additions and subtractions leave rounding error in the tree. The stored total can then disagree with the true sum, and the search can run past the last slot. The best fix is to convert the weights to integers, for example a count of ticks or shares. Otherwise, reject NaN and infinity, clamp the result to the last slot, and rebuild the tree from the stored weights after a set number of updates. The chances are then approximate.
4. **Fixed weights with many picks:** Use the alias method. Scale the weights so that the average column is full, then pair each column that is short with an item that has weight to spare. Each column holds at most two items. A pick chooses a column uniformly and then chooses between its two items, so it takes $O(1)$ after an $O(n)$ build. Integers keep it exact: multiply every weight by $n$ and use $W$ as the column height. A weight change forces a rebuild in this basic form.
5. **Changing weights with many picks:** Put each item in a bucket by the power of two just at or below its weight. Choose a bucket in proportion to its total, then choose a uniform item in it and accept with chance $w / 2^{j+1}$ for bucket $j$. After a rejection, try again inside the same bucket, because a new bucket choice would favor buckets with fuller items. Every weight in the bucket is at least half of $2^{j+1}$, so the expected number of tries is at most two. The cost is a scan over the buckets plus expected $O(1)$ work. With weights below $2^{32}$ there are at most 32 buckets, whatever $n$ is. Insert and delete take $O(1)$ average time with the same swap with the last slot.
6. **Testing:** Separate the random draw from the lookup. The lookup is deterministic, so a test can ask for every ticket and count the owners. Those counts must equal the weights exactly. Then run many seeded picks and check that each count lies within about six standard deviations of its mean. The second check catches a wrong range in the draw, which the first check cannot see.
7. **Threads:** Start with one lock around every call, because each call is short. A reader must see the total and the tree from the same version, so an atomic total alone is not enough. If picks dominate, let writers build an immutable snapshot and publish it with one pointer swap. Readers then need no lock, and they accept slightly old weights. Each reader thread should own its random generator.

**Pitfalls:**

- A max-heap or a list sorted by weight finds the largest item quickly, but it does not by itself find the slot that owns a ticket. A balanced tree works only when each node also stores the total weight of its subtree.
- The draw must use the total as it is now. A total that was saved before the last insert or remove gives wrong chances.
- Binary search over $O(\log n)$ prefix-sum queries is correct, but it costs $O(\log^2 n)$. The descent inside the Fenwick tree costs $O(\log n)$, so practice it.
- The search must use `<=` when it compares a block sum with the ticket. With `<`, a ticket on a boundary goes to the wrong neighbor.
- The draw must cover 0 to $W - 1$. Drawing from 1 to $W$ needs a different comparison, and mixing the two conventions gives a small bias that is hard to see.
- `int(random() * W)` is not exact for large $W$, because a float has 53 bits of precision. `randrange(W)` is exact with respect to the generator's bits.
- Deleting the item that is already in the last slot needs care. The code must not write to a slot that no longer exists.
- After the swap, the moved item's entry in the dictionary must be updated.
- Setting a deleted weight to 0 without reusing the slot gives correct picks, but memory then grows with every insert ever made.
- In C++, use a 64-bit type for the sums and `std::uniform_int_distribution` for the draw. The expression `rand() % W` is biased.

**A note on testing the size check:** In `_PrefixTree.find`, changing `candidate <= size` to `candidate < size` does not change any result. The prefix up to `size` equals the total, and a valid ticket is below the total, so that last position is never accepted. The check is still needed to stay inside the array.

**Practice order:** The source advises writing a plain Fenwick tree with prefix sums first. Then add the search for the smallest slot whose prefix sum is above the ticket. It also suggests drilling weighted random pick and weighted reservoir sampling.

**How to say it in the interview:**

1. "I will first confirm that the weights are positive integers, that a repeated insert is an error, and that a pick does not remove the item. If all chances are equal, I can do each call in constant time with a dense array and a dictionary."
2. "The simple version scans the items for each pick, which is $O(n)$. Running totals make the pick fast but make changes slow."
3. "I picture the weights end to end on a line. A random integer below the total lands on each item in proportion to its weight, so a pick is a prefix-sum search."
4. "A Fenwick tree gives me both the update and the search in $O(\log n)$. For a delete, I swap in the last item so the array has no gaps."
5. "I will write the tree first, then the class. I will test a boundary ticket, a delete of the last slot, and an empty set."
6. "To test the randomness, I check the owner of every ticket exactly, and then I check the counts of many seeded picks. If picks dominate, I would discuss the alias method or buckets by powers of two."
