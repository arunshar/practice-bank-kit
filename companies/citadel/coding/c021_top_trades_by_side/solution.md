# c021: Top ten buy trades and top ten sell trades

The source gives one sentence and no example, so there is no source example to check. The record format, the ranking amount and the tie rule are choices of this bank.

**Clarifying questions:**

- What makes a trade a top trade: notional, quantity or price? I assume the largest notional on both sides.
- Which trade wins a tie? I use the earlier timestamp and then the smaller id, so the answer is the same for every input order.
- How many trades are there, and do they fit in memory? Is it one file or a live feed?
- Can one order appear as several partial fills? If so, do you want the largest fills or the largest orders?
- What precision do prices and timestamps have? Are all prices in one currency?
- Should a bad line stop the run or be reported and skipped? I stop and name the line.

**Brute force:** Split the trades by side, sort each side by the ranking rule, and take the first $k$. This costs $O(n \log n)$ time and $O(n)$ memory. It is short and correct, and it is a good first statement. It does more work than needed, because it orders trades that nobody asked for.

**Optimal approach:** Keep only the $k$ best trades seen so far for each side. The key insight is that a new trade only has to beat the worst trade that you kept. If it loses to that one, then $k$ better trades already exist, and it can never return to the answer.

A heap with the worst kept trade at the top gives that comparison in $O(1)$. If the new trade wins, it replaces the top in $O(\log k)$. At the end, the $k$ kept trades are sorted once, best first.

The rank key is `(negated amount, timestamp, id)`, where a smaller key is better. A Python heap shows its smallest entry, and I need the worst one, which has the largest key. An id is text and cannot be negated, so a small `_Entry` class reverses the comparison.

The code has one piece for each job:

| Piece | Job |
|---|---|
| `Trade` | Checks one record and computes the exact notional |
| `parse_trade`, `parse_trades` | Turn text into records and name the bad line |
| `_trade_key` | Holds the ranking and tie rule |
| `_BoundedTop` | Keeps the $k$ best items and knows nothing about trades |
| `TopTradeTracker`, `top_trades` | Route each trade to its side and return the result |

**Why it is optimal:**

- **Correctness:** After each trade, the heap holds the $k$ best trades so far, or all of them if there are fewer than $k$. A trade is dropped only when $k$ better trades exist. The rank order is strict because ids are unique, so the answer is unique.
- **Time:** Every correct method must read all $n$ trades when $k \ge 1$. An unread trade could be the largest one. So $\Omega(n)$ is a lower bound, and for a fixed $k$ such as 10 the heap method runs in $O(n)$ and matches it.
- **General k:** The heap method does not match the best known bound when $k$ grows with $n$. Quickselect finds the $k$ best in $O(n)$ expected time, and sorting them adds $O(k \log k)$. It needs all trades in memory, so I prefer the heap for a small $k$ or a feed.
- **Memory for a feed:** The feed can stop after any trade. The current top $k$ must therefore be available at every moment, and the heap stores only those trades.

**Complexity:** Let $n$ be the number of trades. Costs count comparisons and arithmetic on amounts of ordinary length.

| Step | Time | Extra space |
|---|---|---|
| Parsing with the check for repeated ids | $O(n)$ expected | $O(n)$ |
| Selection | $O(n \log k)$ worst case | $O(k)$ |
| Final order | $O(k \log k)$ | $O(k)$ |

The worst case needs trades that keep getting larger. If the amounts on one side are distinct and arrive in random order, trade number $i$ enters the heap with probability $\min(1, k/i)$. The expected number of entries is then about $k(1 + \ln(n/k))$. That is about 125 for one million trades and $k = 10$. The first ten trades fill the heap, so about 115 of those entries are replacements. Three shuffled runs of this code, with seeds 0, 1 and 21, made 99, 100 and 124 replacements.

**Variants:**

1. **Live feed:** `TopTradeTracker` is the main class, and `top_trades` is a loop around it. `add` costs $O(\log k)$, and `top` costs $O(k \log k)$ because it returns a fresh sorted list.
2. **Other ranking amounts:** Only `_trade_key` changes. The selection code does not know what is ranked.
3. **Many files:** Feed the partial results into a new tracker. A trade in the overall top $k$ is also in the top $k$ of its own file, because fewer than $k$ trades beat it anywhere. With $m$ files this costs $O(mk \log k)$. Each part must use at least the same $k$ and the same ranking, and the code cannot check that.
4. **Partial fills:** Add up the fills of each id first, and select afterwards. A small early fill can belong to a large order, so nothing can be dropped before the last fill. This needs memory for every order. The time is $O(f + u \log k)$ expected for $f$ fills and $u$ orders.

**Follow-ups:**

1. **Floats and money:** A binary float cannot store most decimal fractions exactly. In Python, `0.1 + 0.2` gives `0.30000000000000004`, and `3 * 0.1 > 0.3` is true. So a float can break a tie that should exist, and long sums can drift. I use `Decimal` built from the text. In a fast system I would store integers in the smallest price step, and I would check that price times quantity fits in 64 bits. Python's `Decimal` also rounds results to 28 digits by default. The code uses a wider context that raises an error if rounding would be needed.
2. **Resume deep dive:** Pick two projects and prepare the goal, your own part, one hard decision, one failure and one measured result for each. Practice the numbers and how they were measured.
3. **Other methods:** Sorting is simplest, and it is fine for small files or when $k$ is close to $n$. Quickselect suits a large $k$ with all data in memory. The heap suits a small $k$ and a feed. In practice `heapq.nsmallest(k, trades, key=...)` does the batch case in one line, and I would say so. I write the heap out because the live feed needs it.
4. **Cancels and corrections:** A bounded heap fails here. When a top trade is cancelled, the eleventh trade must come back, and it was dropped. I would keep every live trade by id, plus an ordered structure for each side. A balanced tree gives $O(\log n)$ for each change and reads the first $k$ in order. A correction is a removal followed by an insert.
5. **Last five minutes:** Trades now leave as time passes, so a dropped trade could matter later. If trades arrive in time order, one can be dropped safely once $k$ better trades have arrived after it, because all of those expire later. The simple version uses the ordered structure from the previous answer plus a queue of trades by time, and it removes expired trades from the front of the queue.
6. **Clock differences:** The tie rule compares recorded times exactly, so the result is repeatable but may not show the true order. I would not treat close times as equal in the ranking. With a tolerance of 5, time 0 matches 4 and 4 matches 8, but 0 does not match 8. A sort needs a consistent order, so that rule would break it. A tolerance belongs in matching two records of the same event. If the order matters, I would use the sequence number of the exchange.
7. **Currencies:** Notionals in different currencies cannot be compared directly. I would add a currency field and convert with a stated rate and rate time. The converted amount becomes the ranking amount, and the original stays on the record. The other choice is one top list for each currency.
8. **Design:** Each piece has one reason to change. A new file format touches the parser. A new ranking touches the key. The selection code can be tested with plain numbers. The record checks itself, so later code can trust it.

**Pitfalls:**

- Keeping the best trade at the top of the bounded heap. The top must be the worst kept trade, because that is the one to replace.
- Putting `(amount, timestamp, id)` in a min-heap. The amount order is right, but ties then keep the later trade and the larger id.
- Writing `-amount` for a `Decimal`. The unary minus rounds to the current context, so two long amounts can become equal. `copy_negate` only flips the sign.
- Building a `Decimal` from a float. `Decimal(0.1)` keeps the float error.
- Trusting `str.isdigit`, `int` or `Decimal` to check text. They accept some of these forms: other scripts' digits, `1_000`, `1e5` and `NaN`.
- Ranking single fills when the interviewer wants whole orders.
- Forgetting `k = 0`, where the heap has no top to compare with.

**How to say it in the interview:**

1. "Before I code, I want to fix what top means. I will use price times quantity, largest first, with the earlier trade winning a tie."
2. "I also want to know the data size, whether trades stream in, and whether one order can have several fills."
3. "Sorting both sides works in $n \log n$. Since $k$ is ten, I will keep the ten best trades per side in a small heap with the worst one on top."
4. "I will separate the record, the parser, the ranking rule and the selection, so each one can change and be tested alone."
5. "Prices are parsed as exact decimals. I never use floats, because a rounding error can change a tie."
6. "Now I will run a small example with a tie, an empty side and fewer than ten trades, and then talk about cancels and partial fills."
