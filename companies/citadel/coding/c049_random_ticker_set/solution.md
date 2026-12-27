# c049 solution: Portfolio with constant-time add, remove and random ticker

**Source note:** The source gives a short statement of the task and the titles of two follow-ups, weights and a stream. The API, the examples, the lots variant and the other follow-ups were written for this bank. There is no source example to check.

**Clarifying questions:**

- Can the same ticker appear twice? I assume it cannot. The lots variant covers the other case.
- What should a repeated add or a missing remove return? I return `False` and change nothing.
- What should a draw from an empty portfolio do? I raise `ValueError`.
- Must the choice be exactly uniform over the tickers that are present now? I assume yes.
- Does the caller need the tickers in any order? I assume not, and the fast remove depends on this.
- Is average time enough, or does the caller need a worst-case bound? The source asks for constant time, and I read it as average time.

**Brute force:** Keep only a hash set. Add and remove take $O(1)$ average time. A set has no index, so a uniform draw copies it into a list first, and that costs $O(n)$ per draw. Keeping only a list has the opposite problem. The draw is $O(1)$, but add and remove must search the list in $O(n)$.

**Optimal approach:** Use both structures together.

- A list `tickers` holds the tickers with no gaps.
- A dictionary `slot` maps each ticker to its index in the list.

The key insight is that order does not matter, so a removal can fill its own gap with the last ticker.

1. To add, check the dictionary, append the ticker and record its index.
2. To remove, look up the index of the ticker, which is the hole. Pop the last ticker from the list. If the hole is still inside the list, write the last ticker there and update its index.
3. To draw, choose a uniform index from 0 to $n - 1$ and return the ticker there.

The invariant is that `slot[t] == i` exactly when `tickers[i] == t`. The list has no gaps, so each ticker owns exactly one of the $n$ indices. A uniform index therefore gives a uniform ticker.

Here is Example 3. The list is `[A, B, C, D]`, and B is at index 1. We pop D and write it at index 1, so the list becomes `[A, D, C]` and `slot[D]` becomes 1.

**Why it is optimal:** Every call must do at least one step, so constant time cannot be improved by more than a constant factor. For space, a structure that answers membership must tell apart every possible set of tickers. With $n$ tickers chosen from a universe of $U \ge 2n$ names, that needs at least $\log_2 \binom{U}{n} \ge n$ bits. This follows from $\binom{U}{n} \ge (U/n)^n \ge 2^n$. The space therefore has to grow at least linearly with $n$, and ours is $O(n)$ words when tickers have bounded length.

**Complexity:**

| Call | Time | Reason |
|---|---|---|
| `add` | $O(1)$ average and amortized | One dictionary insert and one list append |
| `remove` | $O(1)$ average and amortized | A constant number of dictionary steps and one pop |
| `random_ticker` | $O(1)$ expected | One random index and one list read |
| `sample(k)` | $O(k)$ expected | See follow-up 3 |

Space is $O(n)$, where $n$ is the largest recent size, because a dictionary keeps its table after removals until a later insert resizes it. These bounds treat a ticker as a short string, so hashing it is one step.

**Variants:**

1. **Weighted items, the onsite form:** Equal slots no longer give the right chances. A tree of partial sums over the slots gives $O(\log n)$ updates and draws. Follow-up 1 explains it for tickers, and c009 is the full entry.

2. **Repeated lots:** The list now has one entry per lot. The dictionary maps each ticker to a list of the indices that hold it. A second list, `ranks`, stores for each lot its place inside that index list. To remove a lot, pop the newest index of that ticker and move the last lot into the hole. The rank of the moved lot shows which entry of its index list must change to the hole. A uniform index lands on a ticker with chance equal to its lots divided by all lots. Each call is still $O(1)$ on average and amortized, and the space is $O(L)$ for $L$ lots. The moved lot can have the same ticker as the removed lot. That is safe, because the popped index was the newest one, so every other rank stays valid.

   A set of indices looks simpler, but it can break the time bound in CPython. A set does not shrink when items leave, and `set.pop()` searches the table for an item. After a ticker loses most of its lots, one pop can cost time in proportion to the old size. A test with a shrinking ticker guards against this.

   Another design stores a count per ticker. It uses less space when lots are many, but the draw then needs weights, as in follow-up 1.

**Follow-ups:**

1. **Weights (source):** I keep the list and the dictionary, and I add a Fenwick tree of the weights over the slots. A Fenwick tree is an array where each cell holds the sum of one block of slots. It changes a weight and finds a prefix sum in $O(\log n)$ time.

   To draw, choose a ticket $u$ uniformly from 0 to $W - 1$, where $W$ is the total weight. Walk down the tree to the first slot whose prefix sum is larger than $u$. A slot with weight $w$ owns exactly $w$ tickets, so its chance is $w / W$. The walk is $O(\log n)$. A binary search that asks for a fresh prefix sum at each step also works, but it costs $O(\log^2 n)$.

   A removal moves the last ticker into the hole, as before. It first drops the last tree cell, which no earlier cell covers. It then changes the weight of the hole to the weight of the moved ticker. An add appends one cell, and that cell is the new weight plus the sum of the earlier slots in its block.

   Adds, removals, weight changes and draws are $O(\log n)$, with average-case dictionary lookups and amortized appends. The space is $O(n)$. These bounds treat one integer operation as one step. A max-heap or a sorted list by itself does not find the slot that holds a given ticket. If the weights never change, an alias table draws in $O(1)$ time after $O(n)$ setup. See `WeightedPortfolio` in `solution.py`.

2. **Stream (source):** The source shows only the title, so I first ask what may be stored and whether repeats count. If every distinct symbol fits in memory and each counts once, `Portfolio` already works. If the stream cannot be stored, I keep one chosen symbol and a counter $n$. The $n$-th arrival replaces the choice with chance $1/n$. This is reservoir sampling with a reservoir of size one, and c048 is the full entry.

   For the proof, arrival $i$ is chosen with chance $1/i$. It then survives each later step $j$ with chance $(j-1)/j$, and the product is $1/n$. Each arrival costs $O(1)$ time, and the picker stores $O(1)$ items. See `StreamPicker` in `solution.py`.

   A related drill is weighted reservoir sampling. If each arrival carries a weight $w$, keep the total weight $W$ so far, including this arrival, and replace the choice with chance $w/W$. The same product argument gives each arrival a chance equal to its share of the final total.

   This gives a symbol that appears often a larger chance. A uniform choice over distinct symbols needs another rule: hash each symbol with a random seed and keep the symbol with the smallest hash. That is uniform only as far as the hash behaves like a random one. Removals from the stream break the one-item method, because it stores no second candidate.

3. **Several at once:** Choose $k$ different indices from the list. `random.sample` does this in $O(k)$ expected time. For a small $k$ it draws indices and redraws any index it has already used. It copies the whole list only when $n$ is at most a constant multiple of $k$ plus a constant. Drawing with `random_ticker()` until there are $k$ different tickers is also correct, but it gets slow when $k$ is close to $n$. For $k = n$ it needs about $n \ln n$ draws.
4. **Average or worst case:** A list append sometimes resizes and copies, which takes $O(n)$ for that one call. A dictionary insert can also resize, and bad hash collisions can make a lookup slow. The average stays constant, but one call can miss a latency target. If the largest size is known, I would reserve the memory before trading starts. In C++ that is `reserve` on both the vector and the hash map. I could also map tickers to small integer ids once at startup. The dictionary then becomes a plain array, and each add or remove takes $O(1)$ worst-case time.
5. **Fair random index:** Taking a random $b$-bit number modulo $n$ is biased when $n$ does not divide $2^b$, because some remainders come up more often. The fix is rejection. Take the smallest $b$ with $2^b \ge n$, draw $b$ bits, and draw again when the value is $n$ or more. Each try succeeds with chance above 1/2, so the expected number of tries is below 2. No method with a fixed number of bits can be exact for every $n$. With $t$ bits, every outcome has a chance that is a multiple of $2^{-t}$, and 1/3 is not such a multiple. Python's `randrange` already uses rejection.
6. **Many threads:** A remove changes the list and the dictionary in several steps. Another thread can see the state between two steps, so it may read a wrong index or return a removed ticker. The simple fix is one lock around each call, because each call is short. If draws are far more common than changes, a writer can publish an immutable snapshot of the list, and readers draw from the snapshot without a lock. Each publish then costs $O(n)$, and readers may see slightly old data.
7. **Insertion order:** Moving the last ticker breaks the order. In Python, a dictionary already lists its keys in insertion order, and that order survives removals. The `slot` dictionary only updates the value of an existing key when a ticker moves, so its key order is the order of adds. Listing `slot` therefore gives the answer in $O(n)$. In C++ I would add a doubly linked list and store each node next to its slot.

**Pitfalls:**

- Removing the last ticker is the special case. If the code deletes the dictionary entry first and then writes the index of the "moved" ticker, it puts the removed ticker back. The check `hole < len(tickers)` after the pop avoids this.
- The index of the moved ticker must be updated. If it is not, the error shows up only at a later remove.
- `list.remove(x)` and `del tickers[i]` both take $O(n)$ time, even though they are one line each.
- `random.choice` does not accept a set, and `next(iter(s))` on a set is not a uniform draw.
- `randint(0, n)` includes `n`, so it can go out of range. `randrange(n)` does not.
- An empty portfolio needs its own check before the draw.
- With weights, the total changes on every add, remove and weight change. A draw must use the current total.
- With weights, the walk down the tree must compare with `<=`. With `<`, the first ticket of a slot goes to the slot before it.
- In the stream version, the counter must grow before the draw, so that the $n$-th arrival wins with chance $1/n$.

**How to say it in the interview:**

1. "First I will confirm the rules. Tickers are unique, order does not matter, and a repeated add or a missing remove returns false."
2. "A hash set gives me add and remove, but it has no index for a random draw. A list gives me the draw, but its removal is linear. I will combine them."
3. "The list has no gaps, and the dictionary stores the index of each ticker. To remove, I move the last ticker into the hole and update its index."
4. "Every ticker owns exactly one index, so a uniform index gives a uniform ticker."
5. "I will write it now, and I will test removing the last ticker, removing the only ticker and adding a ticker again after a removal."
6. "Each call is constant time on average with linear space. A resize can make one call slow, so I would reserve memory on a latency-critical path. For weights I would add a Fenwick tree, and for a stream I would keep one choice and a counter."
