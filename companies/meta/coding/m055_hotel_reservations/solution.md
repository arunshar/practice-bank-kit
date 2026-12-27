# m055: Solution

**Clarifying questions:**
1. When does a stay start? The given signature has no time argument, so I pass `timestamp` to `book_room` and allow bookings in any order.
2. Can one guest check in at the exact time when another one leaves? I assume yes, because the end of a stay is exclusive.
3. Which day numbers are the weekend? I assume 5 and 6, and I keep them as a constructor argument.
4. Does a canceled booking still earn money? I assume a full refund, while its nights stay in the ranking.
5. Does a rate change affect old bookings? I assume no, because `book_room` has already quoted a total price.
6. How should a fractional revenue be returned? I assume one rounding down at the very end.

**Brute force:** Keep one flat list of all $B$ bookings. A conflict check compares the new stay with every live booking, which costs $O(B)$. A merge compares every pair of stays from the two rooms, which costs $O(K_1 K_2)$ for rooms with $K_1$ and $K_2$ stays. Revenue walks through every night of every booking, so it costs $O(N)$ for $N$ booked nights in total. This walk is too slow when one stay lasts for billions of nights. The reference model in the test file is even simpler, because it counts single time units.

**Optimal approach:** The live stays in one room never overlap. When they are sorted by start time, their end times are sorted too. This one fact makes each operation short.

1. **Conflict check:** Binary search finds the first stay that starts at or after the new start `s`. The new stay `[s, e)` can only collide with that stay or with the one just before it. The next stay is a conflict when its start is below `e`. The previous stay is a conflict when its end is above `s`. Stays further away lie behind these two neighbors, so they cannot collide unless a neighbor does.
2. **Two kinds of state:** The room lists hold live stays only, so a cancellation deletes one entry. The nights counter per guest only goes up. The ranking reads the counter and never looks at the live stays.
3. **Price without a loop over nights:** Night number $i$ of a stay falls on day $(\lfloor s / D \rfloor + i) \bmod 7$, where $D$ is the day length. Every block of seven nights has the same number of weekend nights. So the first $m$ nights need one division by 7 and at most six single checks.
4. **Revenue as a difference:** Let $F(t)$ be the money that a booking has earned by time $t$. It is the price of the full nights before $t$ plus a share of the current night. The revenue in a window is $F(\text{end}) - F(\text{start})$. The same function gives the total price at booking time.
5. **Exact proration:** The code stores price times time as an integer and divides by $D$ once, after the sum over all bookings. This avoids floating-point error and repeated rounding.
6. **Move:** Check the target room first, and change something only after the check passes. A move into the same room returns early, because a booking would otherwise collide with itself.
7. **Merge:** Merge the two sorted lists and compare neighbors. If any two stays overlap, then some two neighbors overlap as well. To see this, let stay $j$ start before an earlier stay $i$ ends. The stay right after $i$ starts no later than $j$, so it also starts before $i$ ends.

**Why it is optimal:** The conflict check needs $\Omega(\log K)$ comparisons in the worst case for methods that compare the new start with stored times. Take $K$ stays of one night with a gap of more than one night before each of them, and ask about one-night stays. The free start times then form $K + 1$ separate ranges. Each leaf of the comparison tree covers one range of start times, so the tree has at least $K + 1$ leaves and a depth of at least $\log_2(K + 1)$. The binary search matches this bound.

This argument covers the check only. The insertion into a Python list shifts up to $K$ entries, so `book_room` is not optimal in theory. A balanced tree such as `TreeMap` in Java makes the insertion $O(\log K)$ too. In Python I accept the shift, because it is one fast memory move and `sortedcontainers` may be missing in the assessment.

**Complexity:** Let $K$ be the number of live stays in one room, $R$ the number of rooms with a live stay, $G$ the number of guests, and $H$ the number of stays that touch the revenue window.

| Operation | Time |
|---|---|
| `book_room` | $O(\log K)$ for the check, $O(K)$ worst case for the list insertion |
| `cancel_booking`, `move_booking` | $O(\log K)$ search, $O(K)$ worst case for the list change |
| `get_room_status` | $O(\log K)$ |
| `top_guests` | $O(G)$ for $n = 1$, $O(G \log n)$ for $1 < n < G$, or $O(G \log G)$ for all guests |
| `set_rate` | $O(1)$ |
| `get_revenue` | $O(R \log K + H)$ |
| `merge_room_history` | $O(K_1 + K_2)$ |

The space is $O(B)$ for $B$ bookings ever made. Each guest has at least one booking, and a room without live stays has no entry. Canceled bookings are kept, because the next booking number comes from their count.

**Variants:** The source shows none. The level structure is the only change it describes, and `solution.py` holds the final class after level 4. At level 1 alone, `book_room` could return only the booking id.

**Follow-ups:**
1. **Many revenue queries:** Treat the income of the hotel as a step function of time. Each booking changes the income rate at its start, at its end, and at the borders between weekday and weekend nights. If a change of size $\Delta$ happens at time $\tau$, the income up to $t$ is the sum of $\Delta (t - \tau)$ over all changes with $\tau \le t$. I would keep the sums of $\Delta$ and $\Delta \tau$ in a balanced tree or two Fenwick trees. A query then costs $O(\log M)$ for $M$ changes. The price is slower booking, because a stay of $w$ weeks adds up to about $2w$ changes.
2. **Rates per room:** Store a pair of rates per room and copy it into the booking, as the code does now with the hotel rates. I would then ask whether a move keeps the quoted price. I would keep it by default, because the guest has already accepted that price.
3. **Cancellation in the middle of a stay:** `cancel_booking` would need a timestamp. A cancellation before the start removes the stay, as now. A later one shortens the stay to the end of the current night, so the room is free from then on and earlier revenue stays. The ranking counter still keeps all booked nights.
4. **Many servers and one database:** A check followed by an insert is a race, because two servers can both pass the check. I would let the database enforce the rule. In PostgreSQL, an exclusion constraint on the room and the time range, limited to live bookings, rejects the second insert. It uses a GiST index with the `btree_gist` extension. The other choice is to lock the room row in the transaction. A merge or a move touches two rooms, so it should lock them in a fixed order to avoid a deadlock.
5. **Any free room:** Run the same conflict check on each room, which costs $O(R \log K)$ when $R$ counts all rooms of the hotel. The system would then also need a list of its rooms, because it stores only rooms with live stays. For a large hotel I would keep a bitmap of free rooms per day and combine the bitmaps over the days of the stay. That works well when stays start at a fixed check-in hour.
6. **Bookings that start now, in time order:** Without moves and merges, only the last stay in a room can still be active. The check becomes one comparison with its end time. Level 4 breaks this shortcut, because a move can bring an older stay into the room. The general check is safer from the start.

**Pitfalls:**
- Using `<=` in the overlap test refuses a guest who arrives when the last one leaves.
- Checking only the next stay misses an earlier long stay that is still running.
- Lowering the ranking counter on a cancellation breaks the level 2 rule.
- Moving half of the bookings in a merge before finding a conflict leaves a broken state.
- Forgetting to update `room_id` after a merge makes a later cancellation look in the wrong room.
- Pricing old bookings with the current rates changes past revenue.
- Unix time 0 was a Thursday. With real Unix timestamps in UTC, Saturday and Sunday are day numbers 2 and 3. The default of 5 and 6 fits a clock whose day 0 is a Monday.
- Rounding each part on its own loses money. Two half units should add up to 1.

**How to say it in the interview:**
1. "I will read all four levels first, because level 4 needs exact time ranges and that shapes the data I store in level 1."
2. "I treat a stay as a range with an exclusive end, so two stays that only touch are fine. Is that what you expect?"
3. "Each room keeps its live stays sorted by start. They never overlap, so a new stay only needs a check against two neighbors."
4. "The ranking reads a separate counter that never goes down, so a cancellation cannot disturb it."
5. "For revenue, I write one function for the money earned by time `t`. A window is the difference of two calls, and I divide by the day length once at the end."
6. "Move and merge check everything first and change state afterward. I will test touching stays, a failed merge, and a cancellation after a merge."
