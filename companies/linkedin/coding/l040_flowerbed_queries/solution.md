# l040 solution: Can Place Flowers with many queries

**Clarifying questions:**

- Is each query one number `n` about the whole bed, or does it also name a part of the bed? I assume the whole bed. Ask this first, because the second reading is a harder problem (variant 2).
- Does a query plant anything? I assume that it does not, so all queries see the same starting bed.
- Does "at least `n`" include the exact maximum? Yes, so the test is `n <= capacity`.
- Does the starting bed already obey the rule? The source says that it does. My code raises `ValueError` when it does not.
- May I change the input list? I leave it alone, and that costs no extra memory here.

**Brute force:** For every query, scan the whole bed again and count the flowers that fit. One query costs $O(m)$, so all of them cost $O(mq)$. At the limits this is $4 \times 10^{10}$ steps, which is too slow. Trying every subset of plots to find the count would be far worse, because it costs $O(m \cdot 2^m)$. The tests use that method on short beds.

**Optimal approach:** All queries ask about one number. Let the capacity $C$ be the largest number of flowers that can be added. If $C$ flowers fit, then any smaller number fits too, because you can leave some out. So the answer to a query is `n <= C`.

One scan from left to right finds $C$:

1. Remember the position of the nearest flower on the left, whether it is old or new.
2. At an empty plot, check that this flower is at least two plots away and that the plot on the right is empty or missing.
3. When both checks pass, plant there, add one to the count, and update the remembered position.

The source's solution writes each new flower into the bed, so it needs a copy or permission to change the input. Remembering one position does the same job with $O(1)$ extra space.

Here is a dry run on the source example `[1, 0, 0, 0, 1]`:

| Plot | Value | Nearest flower on the left | Right side clear | Action |
| --- | --- | --- | --- | --- |
| 0 | 1 | none | not checked | remember plot 0 |
| 1 | 0 | plot 0, one away | yes | skip |
| 2 | 0 | plot 0, two away | yes | plant, count is 1 |
| 3 | 0 | plot 2, one away | no | skip |
| 4 | 1 | plot 2 | not checked | remember plot 4 |

The capacity is 1, so the queries 0, 1 and 2 give true, true and false.

**Why it is optimal:**

- **The greedy count is the maximum:** Let $p$ be the leftmost plot that can take a flower, and take any best plan. If the plan does not use $p$, then it must use $p + 1$, because otherwise adding $p$ would improve it. Move that flower from $p + 1$ to $p$. The plot $p$ is legal in the starting bed, and the plan uses nothing to the left of $p$. The move is therefore legal and keeps the count. So some best plan uses $p$. Plant there and repeat the argument on the new bed.
- **The scan time cannot be beaten:** Take a bed of $m$ empty plots. Its capacity is $\lceil m/2 \rceil$, so the query $n = \lceil m/2 \rceil$ is true. Suppose that an algorithm answers it without reading plot $i$. Put a flower in plot $i$. A legal bed holds at most $\lceil m/2 \rceil$ flowers in total, so at most $\lceil m/2 \rceil - 1$ can now be added, and the right answer is false. The algorithm saw the same data, so it is wrong on one of the two beds. It must read all $m$ plots, which takes $\Omega(m)$ time.
- **The queries:** Writing $q$ answers takes $\Omega(q)$ time, so $O(m + q)$ in total matches both bounds.

**Complexity:**

| Piece | Time | Extra space |
| --- | --- | --- |
| `can_place_flowers` | $O(m)$ | $O(1)$ |
| `FlowerBed(bed)` | $O(m)$ | $O(1)$ |
| `FlowerBed.can_plant` | $O(1)$ | $O(1)$ |
| `answer_queries`, `solve_text` | $O(m + q)$ | $O(q)$ and $O(m + q)$ |
| `RangeFlowerBed(bed)` | $O(m)$ | $O(m)$ |
| `RangeFlowerBed.can_plant` | $O(1)$ | $O(1)$ |

**Variants:**

1. **One query only:** `can_place_flowers` computes the capacity and compares once. In an interview you can also stop the scan as soon as the count reaches `n`. My code reads the whole bed because it also checks that the bed is valid.
2. **Queries on part of the bed:** Call a plot open when it is empty and has no old flower beside it. New flowers can stand only in open plots, and this does not depend on the range. Open plots form runs of neighbors, and different runs do not affect each other. A run of length $L$ holds $\lceil L/2 \rceil$ new flowers.
   - Store `run_stop[i]`, the first plot at or after `i` that is not open.
   - Store `planted[i]`, the number of new flowers in plots before `i` when every run is filled from its left end.
   - A range may start in the middle of a run. Count that first piece directly as $\lceil \text{length}/2 \rceil$.
   - Every later run starts inside the range, so `planted[end + 1] - planted[first_stop]` counts the rest. If the range cuts the last run short, filling from the left is still best for the part that remains.
   - The difference `planted[end + 1] - planted[start]` alone is wrong. With the bed `[0, 0, 0, 0]` and the range 1 to 1, it gives 0, and the right answer is 1.

**Follow-ups:**

1. **Is it time or space?** It can be time. One query is one comparison with a stored number, so it takes $O(1)$ time after $O(m)$ preparation. The first answer cannot take $O(1)$ time from nothing, because the proof above shows that all $m$ plots may need to be read. The stored state is also $O(1)$ here.
2. **Real planting and removal:** Look at the gap of $L$ empty plots between two flowers. It holds $\lfloor (L-1)/2 \rfloor$ new flowers. A gap that touches one end of the bed holds $\lfloor L/2 \rfloor$, and a bed without flowers holds $\lceil L/2 \rceil$. Planting splits one gap into two, and removal joins two gaps into one. Keep the flower positions in a balanced search tree, find the neighbors in $O(\log m)$, and adjust the stored capacity by the difference. A query is still one comparison. I have not coded this one.
3. **Return the plots:** Append `i` to a list whenever the scan plants. The first `n` entries are a valid answer for any `n` up to the capacity. The list takes $O(C)$ space.
4. **At least `k` empty plots between flowers:** The same scan works. The flower on the left must be at least $k + 1$ plots away, and so must the next old flower on the right. In gap form, a gap between two flowers holds $\lfloor (L-k)/(k+1) \rfloor$, an end gap holds $\lfloor L/(k+1) \rfloor$, and an empty bed holds $\lceil L/(k+1) \rceil$. The first formula needs $L \ge k$, which holds in every valid starting bed. Setting $k = 1$ gives the formulas above.
5. **A stream:** Keep the length of the current gap, whether a flower has been seen, and the running total. Add the gap's count when a flower arrives, and add the last gap when the stream ends. This takes $O(1)$ memory and needs no look at the next plot.

**Pitfalls:**

- Scanning the bed again for every query is correct but costs $O(mq)$.
- Planting into the caller's list breaks the rule that queries leave the bed unchanged.
- The test must be `n <= capacity`. A strict comparison fails when `n` equals the maximum.
- The two ends need care. In Python, `bed[i - 1]` with `i = 0` silently reads the last plot, and `bed[i + 1]` at the last plot raises an error.
- The formula $\lceil L/2 \rceil$ applies to a run of open plots. A gap of empty plots between two flowers holds only $\lfloor (L-1)/2 \rfloor$.
- The value of `n` can be $10^9$, so do not build a table with one entry per possible `n`.

**How to say it in the interview:**

1. "I will first confirm the query. Each one is a number about the whole bed, and it does not change the bed. Is that right?"
2. "If I can add C flowers, I can also add any smaller number. So every query is a comparison with one number, the maximum."
3. "I find the maximum with one scan. I plant in the leftmost legal plot each time. This is safe because I can move the first flower of any best plan left to that plot and keep the count."
4. "I keep only the position of the last flower, so I do not change the input and I use constant extra space."
5. "Preparation is O(m) and each query is O(1). I will trace `[1, 0, 0, 0, 1]`: only the middle plot works, so the answers for 0, 1 and 2 are true, true and false."
6. "If queries could name a range, I would store run ends and prefix counts, and count the first cut run separately. That is still O(1) per query."
