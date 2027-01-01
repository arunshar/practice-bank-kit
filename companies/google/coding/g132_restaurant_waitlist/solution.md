# g132: Restaurant waitlist that finds the earliest party that fits a table

I use $W$ for the number of waiting parties, $D$ for the number of different party sizes among them and $G$ for the number of seats of the largest table.

**Clarifying questions:**

- Does the find call remove the party, or does it only look? I offer both.
- Does a party of 2 fit a table for 8? I assume yes, because the rule is "at most the number of seats".
- What happens when the same id joins twice, and may it come back later?
- Which call happens most often? In a restaurant, a find runs once for each free table, while guests join and leave all the time.
- Do several hosts use the list at once?

**Brute force:** Keep one list in the order of joining. A find scans from the front to the first party that fits. This costs $O(W)$, and a leave also costs $O(W)$ to find the party. A linked list with a map from id to node makes the leave $O(1)$, but the find stays $O(W)$.

**Optimal approach:** Parties of the same size are interchangeable for every table. Among them, only the first one can be the answer. So I keep one line for each party size.

- **Ticket:** Each party gets a number that grows by one with each join. A smaller ticket means an earlier party.
- **Lines:** Each size has an ordered dictionary from id to ticket. It gives the first party in $O(1)$ time, and it removes any party by id in $O(1)$ time. A doubly linked list plus a map does the same, as in an LRU cache.
- **Global map:** A second dictionary maps each id to its size. It finds the right line for a leave, and it detects an id that joins twice.
- **Find:** Look at the first party of each size that fits the table, and take the one with the smallest ticket.
- **Serve:** Find the party and remove it in one step.

**Why it is correct:** Take the earliest party that fits. It is also the earliest party of its own size, so it is at the front of its line. The find looks at the front of every line that fits, so it sees this party. No other front has a smaller ticket, because that party would fit and would have joined earlier.

**Why it is optimal:** `join` and `leave` take $O(1)$ expected time, so only a constant factor is left there. The find depends on $D$ and not on $W$. Party sizes are small, so I expect $D$ to stay below about 20. Follow-up 1 lowers the find to $O(\log G)$. I do not claim that this is a lower bound.

**Complexity:**

| Operation | One list | `RestaurantWaitlist` | `FastWaitlist` |
|---|---|---|---|
| `join` | $O(1)$ | $O(1)$ | $O(\log G)$ |
| `leave` | $O(W)$, or $O(1)$ with a map | $O(1)$ | $O(\log G)$ |
| `find_first_match`, `serve` | $O(W)$ | $O(D)$ | $O(\log G)$ |
| `waiting` | $O(W)$ | $O(W \log W)$ | $O(W \log W)$ |
| Space | $O(W)$ | $O(W)$ | $O(W + G)$ |

The times for the two classes are expected times, because the code uses hash maps. The page gives the cost of the find as the table size $t$, for a loop over the sizes 1 to $t$. My loop runs over the sizes that are present, so it costs $O(D)$ for every table. The lines need more memory than one plain list, but the order of growth is the same. `FastWaitlist` also needs $O(G)$ time at the start.

**Variants:**

1. **Look up or remove:** `serve` is a find followed by a removal under the same lock. Both calls share one private method, so they cannot disagree about the rule.

**Follow-ups:**

1. **Faster repeated finds:** There are two good answers.
   - **Cache:** Store the last answer for each table size. A join adds a party at the end, so it can only change answers that were "nobody", and only for tables that hold the new party. A leave can only change answers that name this party. This is cheap to write and fits a calm restaurant.
   - **Tree over the sizes:** `FastWaitlist` keeps a binary tree. Each leaf holds the first party of one size, and each inner node holds the earlier of its two children. A find for $t$ seats combines at most one node per level, which covers the sizes up to $t$. When the first party of a size changes, only the nodes above its leaf are updated.
   - The tree pays off only when there are many different sizes. For twenty sizes, I would keep the simple loop.
2. **Table much larger than any party:** The loop goes over the sizes that are present now, so a table for 1000 costs no more than a table for 10. If you store the lines in an array and loop from 1 to the table size, stop at the largest size on the list. `FastWaitlist` cuts the table size down to the largest table.
3. **Several hosts at once:** Three things can go wrong.
   - Two hosts call the find, get the same party and seat it twice. `serve` therefore finds and removes under one lock. A find followed by a separate leave is not safe, unless the host checks that the leave returned `True`.
   - A party leaves while a host serves it. Under the lock, one call wins. `leave` returns `False` if the party has just been served.
   - A join changes one of the two dictionaries while another call reads the other. The lock covers both.
   - One lock is enough, because every call is short. With several servers and one database, I would select the earliest waiting row that fits with a row lock and remove it in the same transaction.
4. **Extensions:**
   - **Tables of different shapes:** "Fits" then depends on more than a number, for example on a booth or a place for a wheelchair. I group the parties by their needs, which means by size and required features. A find looks at the front of every group that the table satisfies.
   - **One party across several tables:** Only neighboring tables can be joined, so I store the allowed pairs. A free pair counts as one table with the sum of the seats. Serving a party takes both parts in one step.
   - **Waiting time:** If $a$ parties are ahead, $c$ tables can seat this party and a meal takes $m$ minutes on average, the wait is about $(a + 1)\,m / c$. With 5 parties ahead, 3 tables and 45 minutes, this gives 90 minutes. It assumes that all tables are busy and that the parties ahead use the same tables. I would show a range and compare it with real waits.
5. **Large parties:** Yes, a party of 6 can wait forever if only small tables become free. A table for 8 can also go to an earlier party of 2. The restaurant can keep its large tables for large parties during busy hours, or hold the next large table after a maximum wait. That is a rule of the business, so I would ask and not decide it in the code.

**Pitfalls:**

- Removing a party from only one of the two dictionaries. If it stays in the global map, the party can never join again. If it stays in its line, `serve` can return a party that has left.
- Ordering by clock time. Two joins can fall into one millisecond, and a clock can be set back. A growing ticket has neither problem.
- Returning the first party of the whole list and giving up when it does not fit.
- Choosing the party that fills the table best. The rule asks for the earliest party that fits.
- Using one heap of tickets. The earliest party may be too large, and then you must dig through the heap. One heap for each size works with delayed removal, but an ordered dictionary is simpler.
- Using a plain Python `dict` as a line and removing its first key again and again. The search for the first key passes over the removed entries, so it can become slow. `OrderedDict` does not have this problem.
- Keeping empty lines. They cost time in each find and need an extra check.

**How to say it in the interview:**

1. "First I want to know whether the find call also removes the party. I will write both on top of one private method."
2. "A single list makes the find linear. For a table, only the earliest party of each size matters."
3. "So I keep one line for each size, plus a map from id to size. A ticket number gives the order of joining."
4. "Join and leave are constant time. The find looks at the front of each line that fits, so it depends on the number of sizes."
5. "Let me trace your serve example. B leaves from the line for 4, so that line disappears. Then `serve(4)` compares A in the line for 2 with C in the line for 3."
6. "For repeated finds, I can cache the answers, or keep a small tree over the sizes."

**Time plan:** The page says that the interviewer cares more about a clean class and a discussion of trade-offs than about one best solution. Write the class in about 20 minutes, trace both examples, and then talk about the cache, the tree and the lock.

**Related entries:** g032 hands out the smallest free locker, and g026 is another class design question.
