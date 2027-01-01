# h010 solution: Menu bundles at the lowest total cost

The source gives the input format, one worked example and the size hint. The function names, the tie-break and the error rules are this bank's choices.

**Clarifying questions:**

- How many foods can the wish list hold, and how many bundles are on the menu? The first number decides the method. The source says that the usual answer is 3 foods, and sometimes 15.
- Can I buy one bundle more than once? The source allows it in the base problem.
- What should I return when a wanted food is not sold? I return `None`.
- Are extra foods acceptable? I assume yes.
- Do I need one portion of each food, or several? The base problem needs one.
- Which answer do you want when two orders cost the same? I take the fewest bundles, then the earliest positions.
- Can a price be zero or negative? I accept zero and reject negative prices.

**Brute force:** Try every subset of the $m$ bundles, keep those that supply all wanted foods, and take the cheapest. Buying a bundle twice adds no new food, so subsets are enough. With $k$ wanted foods this costs about $O(2^m \cdot m \cdot k)$ time. It works for about 15 bundles and is far too slow for a menu of 300.

**Optimal approach:** Two partial orders that hold the same wanted foods have the same future. Only the cheaper one can matter, so I remember one best order for each set of wanted foods.

1. Give each wanted food one bit. A set of wanted foods becomes an integer called a mask. Foods that nobody asked for get no bit.
2. Turn each bundle into its mask. If two bundles have the same mask, keep the cheaper one, and keep the earlier one on equal prices. Drop bundles with mask 0.
3. Start with `best[0] = (0, 0, ())`, which means no money, no bundles and no positions.
4. Go through the bundles in menu order. For each known mask `have`, buying the bundle leads to `have | gives`. Keep the smaller tuple `(total, count, positions)`.
5. Return the entry for the full mask, or `None` when that mask was never reached.

The dictionary holds only the masks that some order can reach. This helps when the wish list is long and the menu is short.

Here is the reported example, with bits a = 1, c = 2 and d = 4. The bundles have masks 3, 4 and 3. The first and third share a mask, so step 2 keeps the third one, which costs 1.

| Bundle | Mask | Entries after it |
|---|---|---|
| `["d", "e"]` for 2 | 4 | `{0: 0, 4: 2}` |
| `["a", "c"]` for 1 | 3 | `{0: 0, 4: 2, 3: 1, 7: 3}` |

The full mask is 7, so the total is 3, and the bundles are at positions 1 and 2.

**The version with parent links:** The source describes the same table from the other side. Let `cost[need]` be the lowest price of the foods in `need`. Then `cost[need]` is the minimum of `cost[need & ~gives] + price` over the bundles that hold at least one needed food. The masks are filled in increasing order, because `need & ~gives` is smaller than `need`. Beside each cost I store a parent link: the bundle that won and the mask that is still needed. To list the bundles, I follow the links from the full mask down to 0. `cheapest_order_any_tie` is this version. It stores one link for each mask and no position lists, but it applies no tie-break.

**Why it is optimal:** The proof is by induction over the bundles in menu order. Take the best order for a mask $U$, and let its last bundle be $i$. The remaining bundles reach some mask $M$ with $M \mathbin{|} b_i = U$, where $b_i$ is the mask of bundle $i$. If a better order for $M$ existed among the earlier bundles, then adding $i$ to it would give a better order for $U$. So the stored order for $M$ is enough. The tie-break survives this step too. Both position tuples have the same length when price and count are equal, and appending the same later position to both keeps their order.

The exponential term has a reason. If every price is 1, the task is the minimum set cover problem, which is NP-hard. A polynomial algorithm would therefore prove P = NP. The Set Cover Conjecture goes further and says that the base 2 in $2^k$ cannot be improved in general. That statement is a conjecture and has no proof.

**Complexity:** Let $F$ be the number of bundles on the menu plus the number of food names on the menu and in the wish list, with repeats counted. Let $u \le \min(m, 2^k - 1)$ be the number of bundles left after step 2. The time is $O(F + u \log u + u \cdot 2^k \cdot k)$. The factor $k$ covers copying the positions, because a stored order never holds more than $k$ bundles. The space is $O(2^k \cdot k)$. With 12 foods and 300 bundles, this is at most about 1.2 million transitions, and with 15 foods it is at most about 9.8 million. `cheapest_order_any_tie` takes $O(F + (u + 1) \cdot 2^k)$ time and $O(2^k)$ space. In one run on a laptop with 15 foods and 300 bundles, `cheapest_order` took 5.8 seconds and `cheapest_order_any_tie` took 1.6 seconds. The source says that 20 foods run in milliseconds. That needs a short menu and a fast language, because 300 bundles and 20 foods allow up to about 315 million steps.

**Variants:**

- **Combo deals:** A single dish is a bundle with one food, so the same function answers a menu of dishes and combos. The source gives only a title for this one, so confirm the rules first.
- **Several portions of one food:** One bit per food is no longer enough. The state becomes the number of portions so far for each food, capped at the number wanted. There are $\prod_f (n_f + 1)$ states, where $n_f$ is the number of portions wanted of food $f$. Repeats now matter, so the code buys each bundle once, twice and so on until it adds nothing new. With $r = \max_f n_f$, there are at most $r$ purchases in a row, so the loop makes $O(m \cdot r \cdot \prod_f (n_f + 1))$ transitions. Each transition also copies one tuple of positions and one tuple of portion counts.
- **Each bundle only once (reported):** The base answer does not change. A second copy of a bundle adds no new food, so some cheapest order holds no repeat, and neither base function ever returns one. I say this first, because the source describes the change as a switch to a 0/1 version. The answer changes when portions are counted. In that case each state may use the bundle at most one time. The loop reads from a copy of the table, so a state that already holds the bundle cannot buy it again in the same round. `each_once=True` turns this on, and it allows at most $O(m \cdot \prod_f (n_f + 1))$ transitions.
- **Any cheapest order:** `cheapest_order_any_tie` is the version with parent links that is described above.

**Follow-ups:** Number 3 is the reported one. The others are this bank's practice questions.

1. **Buying a bundle twice in the base problem:** It never helps. The second copy adds no new food, and its price is 0 or more. With the tie-break on the number of bundles, an answer never holds a repeat. The rule starts to matter when portions are counted.
2. **100,000 bundles and 12 foods:** Step 2 already leaves at most $2^{12} - 1 = 4095$ different masks. I can also drop a bundle when another one costs no more and holds a superset of its wanted foods. I must keep the first position among equal bundles, and I must settle how this pruning affects the tie-break. For the total alone it is safe.
3. **A long wish list (reported):** With 40 foods the number of masks can reach $2^{40}$. The general problem is NP-hard, so I do not expect a fast exact method for every input, and I look at the data first. If the menu is short, the dictionary holds at most $2^m$ masks. If the foods split into groups that share no bundle, I solve each group alone and add the totals. For the general case I would use an integer programming solver. The source expects the greedy approximation here: again and again, buy the bundle with the lowest price per new wanted food. Its total is at most $1 + 1/2 + \dots + 1/k \le \ln k + 1$ times the best total. For 40 foods that factor is about 4.3.
4. **Many wish lists on one menu:** If all customers choose from the same small set of foods, I run the table once over that whole set. I then set `cover[S]` to the cheapest entry over all supersets of `S`. That takes one pass per food, with `cover[S] = min(cover[S], cover[S | bit])`. Each query is then one lookup until the menu changes. If the foods are too many for that, I index bundles by food and cache answers by wish list.
5. **No extra foods:** I drop every bundle that holds an unwanted food. If a wanted food may still arrive twice, nothing else changes. If each food must arrive exactly once, I allow a step only when `have & gives == 0`. With portion counts, I skip a step that would pass the goal and do not cap it.

**Pitfalls:**

- Picking the best price per new food can fail. With `([a, b, c], 300)`, `([a, b], 210)` and `([c, d], 210)`, that rule starts at 100 per food and ends at 510. The best order costs 420.
- Reading the full mask from the table without a check fails when a food is not sold.
- A plain string passed as the food list turns into one-letter foods, so the code rejects it.
- Changing the dictionary while looping over it raises an error, so the loop uses a copy of the entries.
- A wish list with a repeated name must not get two bits for one food.
- A test with only one valid answer hides tie-break bugs. The random tests use prices from 0 to 6, so ties are common.

**Preparation (from the source):** Trace Example 1 by hand, and be able to list the bundles from parent links. Practice both versions of the repeat rule. The split stay question (h007) and the refund question (h020) are good partners, because the same interview slot often uses them. The layover question (h009) also builds a table toward a target. This question is close to the known problem Smallest Sufficient Team. That one picks the fewest people who cover a list of skills, so it is the same table with every price equal to 1.

**How to say it in the interview:**

1. "I want to check the limits first. I expect a short wish list and a longer menu."
2. "Trying every subset of bundles is correct, but it is exponential in the menu size."
3. "Two partial orders with the same wanted foods have the same future, so I keep only the cheaper one."
4. "I store each set of wanted foods as a bitmask, and each bundle moves me from one mask to a larger one."
5. "I keep a parent link or the positions next to the total, so I can return the bundles as well. That is about $m \cdot 2^k$ steps."
6. "If a bundle can be bought only once, the answer here stays the same, because a second copy adds no new food."
7. "I will test a food that is not sold, an empty wish list, overlapping bundles, a price tie, and a case where the greedy choice fails."
