# q006 solution: Ways to give people different hats, and the best total score

**Clarifying questions:**

- Is the score the sum of the values of the worn hats? We assume yes.
- Must every person get a hat, and may hats stay unused? Both answers are yes here.
- Should the count be exact or modulo $10^9 + 7$? The score form shows no modulus, and the count form uses one.
- What are the limits on people and hats? The smaller of the two sides decides the method.
- What should I return when nothing works? The score form returns `0 0`.

**Brute force:** Go person by person. Try each accepted hat that is still free, and recurse. At the end, add 1 to the count and compare the score with the best one. With $n = m = 10$ and full lists, this visits $10! = 3{,}628{,}800$ complete assignments. The number of search nodes is $\sum_{i=0}^{n} m!/(m-i)!$, which is less than $e \cdot m!$, and each node tries up to $m$ hats. That is about 10 million nodes here, so it is slow in Python but it can finish. The June candidate reported that brute force was enough. With 40 hats and 10 people the count can reach $40!/30! \approx 3 \times 10^{15}$, so listing all assignments does not work there.

This is the short version to write first if time is limited:

```python
def backtrack(person, used, score):
    nonlocal count, best
    if person == n:
        count += 1
        best = max(best, score)
        return
    for hat in accepted[person]:
        if hat not in used:
            used.add(hat)
            backtrack(person + 1, used, score + points[hat - 1])
            used.remove(hat)
```

**Optimal approach:** The search repeats work. Suppose that we go through the hats one at a time. The later hats only care about which people already have a hat. They do not care which hat each person wears.

- The state is therefore a set of people, stored as a bitmask of $n$ bits. There are $2^n$ sets.
- `ways[mask]` is the number of ways to dress exactly the people in `mask` with the hats seen so far.
- `best[mask]` is the largest score among those ways.
- At the start, `ways[0] = 1` and `best[0] = 0`.
- For each hat, we may leave it unused, which keeps the arrays as they are. We may also give it to one person who accepts it and is not in `mask`. Then `ways[mask | bit]` grows by `ways[mask]`, and `best[mask | bit]` takes the larger of itself and `best[mask] + value`.
- The answer is at the mask that holds everyone.

One pair of arrays is enough. Every target mask is larger than its source mask. We visit masks from high to low, so each source is read before the current hat can change it. This keeps one hat from being used twice.

**Example trace:** In the source example, person A accepts hats 1 and 2, and person B accepts hats 2 and 3. The values are 5, 7 and 4. Each cell shows `ways, best`.

| After hat | nobody | A only | B only | A and B |
|---|---|---|---|---|
| start | 1, 0 | none | none | none |
| 1 (value 5) | 1, 0 | 1, 5 | none | none |
| 2 (value 7) | 1, 0 | 2, 7 | 1, 7 | 1, 12 |
| 3 (value 4) | 1, 0 | 2, 7 | 2, 7 | 3, 12 |

The final cell gives `3 12`, which matches the source.

**Why it is correct:** Take any partial assignment over the first $j$ hats. Either hat $j$ is unused, or exactly one person wears it. These cases do not overlap, and removing hat $j$ gives a partial assignment over the first $j-1$ hats. So each assignment is counted once. The score of hat $j$ is added separately from the rest, so the best total for a mask comes from the best total of the smaller mask.

**Why it is optimal:** We do not claim a proven lower bound for this running time. Counting these assignments is the same as computing the permanent of a 0/1 table when $n = m$, and that problem is #P-complete (Valiant, 1979). No polynomial method is known, so an exponential factor in one side is expected. This method puts the exponent on the number of people. That is the smaller side whenever a valid assignment exists, because $n$ people need at least $n$ hats.

**Complexity:** Let $E$ be the total length of all lists after repeats are removed.

- Time is $O((m + E) \cdot 2^n)$, which is at most $O(n \cdot m \cdot 2^n)$. For $n = 10$ and $m = 40$ this is at most about 450,000 steps.
- Space is $O(2^n + E)$.
- Parsing takes time linear in the input length.

The source also shows a person-by-person search that stores results for `(person, used hats)`. It states $O(n \cdot m \cdot 2^m)$ time and $O(n \cdot 2^m)$ space. Those bounds are correct but loose, because the person index always equals the number of used hats. Only one person index is possible for each hat set, so there are at most $2^m$ states. The time is $O(m \cdot 2^m)$ and the space is $O(2^m)$. This is fine for 10 hats. With 40 hats, $2^{40}$ is about $10^{12}$, so that version does not fit the count form at its standard limits.

**Variants:**

- **Count only, up to 40 hats:** Drop `best` and reduce `ways` modulo $10^9 + 7$ after each addition. The state is still a set of people, so 40 hats only add more passes. `count_assignments` stores hats in a dictionary, so large or sparse hat numbers work too.
- **Smaller interview limits:** The backtracking above is enough. Say so, write it, and then offer the faster method.

**Follow-ups:**

1. **Return one best assignment:** First compute the best total. Then go person by person and try hats in ascending order. Keep the first hat for which its value plus the best total of the remaining people still reaches the target. The result is the lexicographically smallest best list. The code calls `best_total` once for each hat it tries, so there are at most $E + 1$ calls. If ties do not matter, storing the last choice for every (hat, mask) pair also works, and it uses $O(m \cdot 2^n)$ space.
2. **A few hundred people, best score only:** The value belongs to the hat, so a greedy method is correct. Go through the hats from most to least valuable. Keep a hat if all kept hats can still be worn together, and test this with an augmenting path search that may move earlier hats to other people. The sets of hats that can be worn together form a transversal matroid, and greedy finds a best base of a matroid. If fewer than $n$ hats are kept, no valid assignment exists. Each of the $m$ searches takes $O(n + E)$ time, so the total is $O(m \log m + m(n + E))$. The search uses a queue, so a long chain does not hit Python's recursion limit.
3. **The count at that size:** No fast exact method is known, because the problem is #P-complete. For a real product I would ask whether a yes or no answer or an estimate is enough.
4. **How many assignments reach the best score:** Add a third array, `ways_at_best`. A strictly larger total replaces the stored count. An equal total adds to it. The final mask holds the answer.
5. **The value depends on the person and the hat:** The mask method still works, because the added value may depend on both. The greedy method in answer 2 stops being valid. At large sizes this is the assignment problem, and the Hungarian algorithm or min-cost flow solves it in polynomial time.
6. **A person may go without a hat:** Every mask is now a legal end state. The count is the sum of `ways[mask]` over all masks, and the best score is the largest `best[mask]` over masks with `ways[mask] > 0`. Both `return 0, 0` lines in `assignments_and_best` must also go, because leaving everyone without a hat is now valid. For example, two people who both accept only hat 1 now have 3 assignments.

**Pitfalls:**

- Visiting masks from low to high in one array gives the same hat to two people. Go from high to low, or copy the array for each hat.
- A best score of 0 can be real. Use the count to decide whether a mask was reached.
- Do not combine the modulus with that check. A count that is a multiple of $10^9 + 7$ becomes 0 and looks unreachable. The score form here keeps exact counts.
- Hat numbers start at 1 and Python lists start at 0. Hat 0 would silently read `points[-1]`, so the code checks every number.
- Taking the most valuable free hat for each person in turn is wrong. In Example 2 it gives hat 1 to the first person and leaves nothing for the second.
- The best score can reach $10^{10}$, which does not fit in a 32-bit integer in C++ or Java.
- If you put the used hats in the mask, check the hat limit first.

**How to say it in the interview:**

1. "Each person needs one accepted hat, hats cannot repeat, and I return the exact count and the largest sum. Let me confirm the limits and the output when nothing works."
2. "The direct method tries hats person by person. With 10 people and 10 hats that is up to 3.6 million full assignments, so it can pass, and I can write it quickly."
3. "To do better, I go hat by hat. Later hats only need to know who already has a hat, so my state is a bitmask of people."
4. "For each mask I keep the number of ways and the best score. Each hat is skipped or given to one uncovered person who accepts it."
5. "I update masks from high to low so that one hat is never used twice. The cost is $n \cdot m \cdot 2^n$ at most, and the memory is $2^n$."
6. "I will trace the sample, which gives 3 and 12, and then test two people who want the same single hat and a hat worth 0."

One candidate ran out of time on this question and was allowed to finish in pseudocode. Write the working backtracking first if the clock is short.
