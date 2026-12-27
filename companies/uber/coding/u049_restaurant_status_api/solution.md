# u049: Restaurant open status and delivery zone APIs, solution

The report gives only the four method names. This answer solves the street model from question.md, which is a study assumption. The clarifying questions therefore matter more here than in most entries.

**Clarifying questions:**

- What identifies a restaurant: an id, a position on a line, or a block on a grid?
- What do the count and has methods take: a range of positions, a time, or nothing?
- What is a delivery zone? I would offer three readings: overlapping stretches on a line, connected blocks on a grid, or named areas from a table.
- Do two zones that only touch count as one?
- Can a restaurant close again? This decides whether merged zones can be stored for good.
- Do all restaurants deliver equally far?
- Do calls arrive one at a time, or can I sort everything first?

**Brute force:** Keep every opening in a list. Count and has scan the list in $O(n)$. For the zones, sort the stretches by start and sweep once, which costs $O(n \log n)$ per call. With $10^5$ calls split evenly over the four methods, the count and has scans alone read up to about $6 \cdot 10^8$ entries.

**Optimal approach:** Keep the data sorted at all times, so that each query is a binary search.

1. `_positions` is a sorted list of open positions. The count is the number of positions up to `right`, minus the number of positions before `left`. Two binary searches give both numbers.
2. `hasOpenRestaurant` needs one search. It finds the first position at or after `left` and checks that it is not beyond `right`.
3. The zones are stored as separate merged stretches in two sorted lists, `_starts` and `_ends`.

The key insight is about step 3. Merged zones never overlap, so sorting them by start also sorts them by end. A new stretch from `low` to `high` meets exactly the zones that do not end before `low` and do not start after `high`. These zones sit next to each other in the lists, and two binary searches find the first and the last. I replace that block with one zone that runs from the smallest start to the largest end. When the block is empty, the same code inserts a new zone. The answer to `countDeliveryZone` is the length of the list.

**Why it is optimal:** Suppose positions can only be compared with each other. Open $n$ different positions and then ask for the count from the smallest position to each position. These $2n$ calls reveal the rank of every restaurant, so they sort the input. Sorting needs $\Omega(n \log n)$ comparisons in the worst case, so the calls need $\Omega(\log n)$ comparisons on average. My version uses $O(\log n)$ comparisons per call, which matches this bound. The zone count is a constant-time read.

The list version is not optimal in moved entries. An insertion into a Python list shifts up to $n$ entries, so its worst case is $O(n)$. The shift is one fast memory move. In local runs, $10^5$ random openings took about 2 to 3 seconds. A balanced tree that stores subtree sizes makes the whole opening $O(\log n)$ amortized. I would offer it and write the list version first.

**Complexity:** Let $n$ be the number of open restaurants.

| Method | Comparisons | Total time |
|---|---|---|
| `openRestaurant` | $O(\log n)$ | $O(n)$ worst case, because of the list shift |
| `countOpenRestaurant` | $O(\log n)$ | $O(\log n)$ |
| `hasOpenRestaurant` | $O(\log n)$ | $O(\log n)$ |
| `countDeliveryZone` | none | $O(1)$ |

Memory is $O(n)$. Each opening adds at most one zone, and a merged zone disappears for good. The total number of zones removed by merging is therefore at most $n$.

**Variants:**

1. **Restaurants that close again:** With one shared reach $R$, only neighbors in sorted order matter. Two neighbors are linked when their gap is at most $2R$. The number of zones is the number of open restaurants minus the number of links. An opening removes one old neighbor pair and adds up to two new pairs, and a closing does the reverse. Each update checks at most three pairs after an $O(\log n)$ search, plus the list shift.
2. **Opening hours:** A restaurant is open at minute $t$ when it has started and has not ended. The count is the number of starts at or before $t$, minus the number of ends at or before $t$. Two separately sorted lists are enough, because every end comes after its own start. A query costs $O(\log n)$.
3. **Grid blocks:** Each new block starts as its own zone. For each open neighbor in a different group, I join the two groups with union-find and lower the zone count by one. The amortized cost per call is close to constant: $O(\alpha(n))$, where $\alpha$ is the inverse Ackermann function, with expected constant-time hashing. Entry u004 covers this in depth.

**Follow-ups:**

1. **Add the zone count:** The base class does this. The first three methods do not change, because the zones live in their own two lists. If the interviewer adds `reach` only at this point, a default of 0 keeps the old calls valid.
2. **Closing with different reaches:** Merged zones no longer work, because a merged zone forgets which stretches built it. The neighbor trick also fails, because a wide stretch can pass over several restaurants. I would use a segment tree over the coordinates. Each node stores how many stretches cover it completely, how many separate covered runs it has, and whether its left and right ends are covered. A parent adds the runs of its children and subtracts one when a run crosses the middle. Opening adds one to the nodes of a stretch, and closing subtracts one from the same nodes. The root gives the number of zones, and each update costs $O(\log U)$ for a coordinate range of size $U$. The tree needs separate leaves for the points and for the gaps between them, so that 1 to 3 and 4 to 6 stay apart. I have not coded this version.
3. **Zones that touch a range:** Count the zones that start at or before `right`, and subtract the zones that end before `left`. In code this is `bisect_right(starts, right) - bisect_left(ends, left)`. It is $O(\log n)$, because the two lists are sorted and the zones are separate.
4. **Two dimensions:** With circles on a map, two restaurants connect when their distance is at most the sum of their reaches. I would put restaurants into square cells whose side is twice the largest reach. A new restaurant then checks only its own cell and the eight around it, and union-find joins the groups. Crowded cells still cost time, and closing needs a different method or a periodic rebuild. Range counts can use a quadtree or a k-d tree.
5. **Many reads and many threads:** I would start with one lock around each method, because an opening changes three lists that must agree. If reads dominate, a writer can build a new immutable snapshot and publish it with one reference change. Readers then take no lock and may see a slightly old state. Copying costs $O(n)$ per publish, so I would group openings into batches.

**Pitfalls:**

- Coding before the names are defined is the largest risk in this question.
- Using `bisect_right` on the ends, or `bisect_left` on the starts, separates zones that share one point.
- Taking the new `high` without comparing it to the old end shrinks a zone when the new stretch lies inside it.
- Applying the reach from a repeated opening changes the zones while the method reports that nothing changed.
- Checking only `left <= position` in `hasOpenRestaurant` returns True for a restaurant beyond `right`.
- Lowering the zone count by only one for an opening is wrong when that opening joins three or more zones.

**How to say it in the interview:**

1. "I only have method names so far, so let me propose a model: positions on a street, range queries, and a reach for each restaurant. Does that match what you want?"
2. "I will fix the edge rules first. Range ends are included, touching stretches join, and opening twice changes nothing."
3. "A scan answers everything in linear time. If I keep the open positions sorted, count is two binary searches and has is one."
4. Write the first three methods. Test a range that starts and ends exactly on a restaurant.
5. "For delivery zones, I keep separate merged stretches in sorted order. A new stretch meets one continuous block of them, so I replace that block with one zone." Trace Example 1, where the last opening joins two zones.
6. "Searches are logarithmic, and the list shift is linear but fast. A balanced tree removes the shift. If restaurants can close, I would change the zone structure, and with equal reaches I only need neighbor gaps."
