# u123: Number of ways to give each person a different hat

**Clarifying questions:**

- Must every person get a hat, and may hats stay unused? Both are true.
- Does "different" mean a different hat number? Yes, each number exists once.
- What are the limits on people and hats? They are 10 and 40. The difference between them decides the method.
- Should I return 0 when no assignment exists? I assume yes.

**Brute force:** Go person by person, try each liked hat that is still free, and count the complete assignments. With 10 people who like all 40 hats there are $40!/30! \approx 3.1 \times 10^{15}$ complete assignments, so this does not finish at the limits. It is fine for small inputs, and the tests use it in that role.

**Optimal approach:** Go through the hats one at a time. The later hats only need to know which people already have a hat. They do not need to know which hat each person wears.

- The state is a set of people, stored as a bitmask of $n$ bits. There are at most $2^{10} = 1024$ such sets.
- `ways[mask]` counts the partial assignments that use only the hats seen so far and in which the people in `mask`, and nobody else, have a hat. At the start `ways[0] = 1`.
- First turn the input around, so that each hat has the list of people who like it.
- For each hat there are two options. We can skip it, which changes nothing. We can also hand it to one person outside `mask` who likes it, which adds `ways[mask]` to `ways[mask | bit]`.
- The answer is the entry for the mask that holds everyone.

One list is enough when the masks go from high to low. Every target mask is larger than its source mask, so each source is read before the current hat can change it. This keeps one hat from being given to two people. Copying the list for each hat works too.

**Example trace:** In the second source example, person A likes hats 3, 5 and 1, and person B likes hats 3 and 5. The code may take the hats in any order.

| After hat | nobody | A only | B only | A and B |
|---|---|---|---|---|
| start | 1 | 0 | 0 | 0 |
| 1 | 1 | 1 | 0 | 0 |
| 3 | 1 | 2 | 1 | 1 |
| 5 | 1 | 3 | 2 | 4 |

For hat 5, the entry for both people grows from 1 by 2 (A had a hat and B takes 5) and by 1 (B had a hat and A takes 5). That gives 4.

**Why it is optimal:** The count is correct because in any partial assignment the current hat is either unused or worn by exactly one person. The cases do not overlap, and removing the hat leaves a partial assignment of the earlier hats. So each assignment is counted once. I do not claim a proven lower bound for the running time. With $n$ people and $n$ hats this count is the permanent of a 0/1 table, and computing it is #P-complete (Valiant, 1979). No polynomial method is known for that, so an exponential factor is expected.

**Complexity:** Let $E$ be the total length of the lists, and let $H$ be the number of different hats in them. $H$ is at most $E$.

- The time is $O((H + E) \cdot 2^n)$, which is $O(E \cdot 2^n)$. At the limits $E \le 400$ and $H \le 40$, so this is at most about 450,000 steps.
- The space is $O(2^n + E)$.
- When the lists name fewer than $n$ different hats, the code returns 0 in $O(n + E)$ time and builds no table.

**Variants:**

1. **Hats with values:** Keep a second list `best[mask]`, the largest score for that set of people. When hat $h$ goes to a new person, the score `best[mask] + value` competes with the stored one. Use `ways` to decide whether a mask was reached, because a best score of 0 can be real. The count stays exact here. With a modulus, a real count could become 0 and look unreachable. If one addition of these larger numbers counts as one step, the time is the same as above plus one check of each entry in `points`. The space is also the same.

**Follow-ups:**

1. **Why the mask holds people:** The other natural choice is to go person by person and store the set of used hats. Only sets of at most 10 hats can occur, but there are still about $1.2 \times 10^9$ of them out of 40. The sets of people number only 1024. Whenever a valid assignment exists, there are at least as many hats as people, so the people are the smaller side.
2. **One assignment for a few hundred people:** This is bipartite matching, so it does not need the exponential table. Add the people one at a time. For each newcomer, search breadth-first for a free hat, where a person who already has a hat may give it up if another liked hat can be found. If some newcomer cannot be placed, no valid assignment exists. There are $n$ searches of $O(n + E)$ time each, so the total is $O(n(n + E))$ with $O(n + E)$ space. The search uses a queue, so a long chain of swaps does not hit Python's recursion limit.
3. **The count at that size:** No fast exact method is known, because the problem is #P-complete. I would ask whether a yes or no answer, one assignment or an estimate is enough.
4. **A person may go without a hat:** Every mask is now a legal final state, so the answer is the sum of `ways[mask]` over all masks. The early return for too few hats must go.
5. **Three copies of every hat:** One hat number can now go to zero, one, two or three people. Treating the copies as three separate hats is wrong, because it counts the same assignment several times. Instead, each hat adds `ways[mask]` to `ways[mask | group]` for every group of one to three people who like it and are not in `mask`. The masks again go from high to low. For 10 people there are at most $10 + 45 + 120 = 175$ such groups. The early return changes too, because $H$ hat numbers can now serve $3H$ people.

**Pitfalls:**

- Going from low to high masks in one list gives the same hat to several people. On the second source example it returns 8 when the hats are taken in the order 1, 3, 5.
- Returning the sum of all entries counts assignments that leave someone without a hat.
- A mask over hats has up to $2^{40}$ values, so a plain array for it cannot be built.
- Hat numbers start at 1 and go up to 40. An array indexed by hat needs 41 entries.
- Apply the modulus at each addition. The exact count can reach about $3.1 \times 10^{15}$. That fits in 64 bits, but it does not fit in 32 bits.

**How to say it in the interview:**

1. "Everyone needs one liked hat, hats cannot repeat, and I return the count modulo a prime. There are at most 10 people and 40 hats."
2. "Trying hats person by person can reach about $3 \times 10^{15}$ assignments, so I need to merge states."
3. "If I go hat by hat, the only thing that matters is who already has a hat. That is a bitmask over at most 10 people."
4. "Each hat is skipped or given to one person who likes it and has none yet."
5. "I update the masks from high to low, so one hat is never used twice."
6. "The cost is at most 40 hats times 1024 masks times 10 people, and the memory is 1024 numbers."
7. "I will trace the example with answer 4, and then test two people who want the same single hat."
