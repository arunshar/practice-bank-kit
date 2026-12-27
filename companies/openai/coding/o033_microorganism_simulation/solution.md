# o033: Solution notes

**Clarifying questions:**

- What does the input look like, and is the family always one letter?
- Can an organism eat more than once in a round? I assume that it cannot.
- If the left neighbor has already eaten, may an organism eat its right neighbor? I assume that it may.
- Does the answer mean the largest single organism or the largest family total? The detailed rules say the largest organism.
- What should I return for a tie? The tests promise a unique largest organism.

**Brute force:** Copy the rules literally. Keep a Python list of organisms with an "already ate" flag. In each round, visit every organism that is still present, find its current position, look left and then right, and delete the one it eats. Finding a position and deleting an entry each cost $O(n)$, so a round costs $O(n^2)$. There can be $n - 1$ rounds with a meal, so the total is $O(n^3)$ time and $O(n)$ space. That is about 8,000 basic steps for $n = 20$, which is fast enough. The risk is index errors, because the list shrinks while the loop walks over it. The test file uses this version as its reference.

**Optimal approach:** For the assessment, write one round as a single pass that never deletes anything.

1. Give each organism a `busy` flag, which becomes true when it eats or is eaten.
2. Visit positions from left to right and skip the busy ones.
3. Look at position $i - 1$ and then $i + 1$. Eat the first neighbor that is not busy, has another family and is strictly smaller.
4. Mark both as busy and store the gain.
5. After the pass, build the new row from the survivors.
6. Stop when a pass has no meal.

The key insight is that an eater is out of play for the rest of the round. Suppose that the neighbor at $i - 1$ was already eaten when we reach $i$. Its eater must be the organism at $i - 2$, and that one now stands next to $i$. It has eaten, so it can neither eat again nor be eaten. Skipping it gives the same result as finding the new neighbor. The neighbor at $i + 1$ cannot be gone yet, because only $i$ or $i + 2$ could eat it, and neither has acted. So old positions and old sizes give the same result as updated ones, and nothing has to shift during the pass.

This version takes $O(n)$ per round and $O(n^2)$ in total. For 20 organisms it is the one to submit.

**Long row:** `largest_organism_long_row` removes the repeated passes. It keeps the row as a linked list, with left and right neighbor arrays, and it visits only organisms that could have a meal.

After a round, only an eater or an organism standing next to an eater can have a meal in the next round. Take a pair $x$ and $y$ that is adjacent after the round, where neither one ate.

- If something between them had been eaten, its eater would have survived the round. That eater would have to be $x$ or $y$, which contradicts the choice of the pair. So $x$ and $y$ were already adjacent, with the same sizes.
- If $x$ could eat $y$, then $x$ was free and $y$ was free when the turn of $x$ came. So $x$ would have eaten something in that round, which is again a contradiction.

Each meal therefore adds at most 3 candidates to the next round. The eaters are recorded from left to right, so the candidate list comes out in order without sorting.

**Why it is optimal:** Every meal removes one organism, so there are at most $n - 1$ meals. The first round checks $n$ candidates, and all later rounds together check at most $3(n - 1)$. The long-row version is therefore $O(n)$. Any correct algorithm must read every size, because an unread organism could be the largest one. So $\Omega(n)$ is a lower bound, and the long-row version meets it. The simple version is not optimal in this sense, but the difference does not matter for 20 organisms.

**Complexity:**

| Version | Time | Extra space |
|---|---|---|
| Literal list with deletions | $O(n^3)$ | $O(n)$ |
| `largest_organism` | $O(n^2)$ | $O(n)$ |
| `largest_organism_long_row` | $O(n)$ | $O(n)$ |
| `round_history` | $O(n^2)$ | $O(n^2)$ for the stored rows |

The quadratic bound is reached. In the row `A10 B1 C1 B1 C1 ...`, the first organism eats one neighbor per round, and nobody else can eat.

**Variants:**

- **Named targets:** Choose every target from the row at the start of the round, and then resolve the choices from left to right. A choice works only when neither side is busy. This version cannot stop early. The leftmost organism that has a target either eats, or it is blocked because a meal has already happened. So a round with no meal means that nobody has a target.
- **Largest family:** Run the same simulation and add up the sizes per family in the final row. A Python dictionary keeps insertion order, so `max` returns the family that appears first when totals tie.
- **Long row:** The linked list version above handles 200,000 organisms.

**Follow-ups:**

1. **Do start-of-round values matter?** They do not matter under these rules. Only an eater changes size or gains a new neighbor, and an eater is out of play until the next round. The answer would change if an eater could act twice or could be eaten in the same round. It also changes if targets are fixed at the start, as in Variant 1.
2. **Does it end?** It does. Each round with a meal removes at least one organism, so there are at most $n - 1$ such rounds. One more pass finds that nothing changed.
3. **Can several organisms remain?** They can. In the final row, every adjacent pair shares a family or has equal sizes. The row `A3 A2 B2` is an example.
4. **How would I test it with no samples?** I would trace four or five organisms by hand for each rule. The cases are a target with two possible eaters, an eater with two targets, equal sizes, one family, and an organism that eats just before it would be eaten. Then I would compare the code with a literal version on small random rows.

**Pitfalls:**

- A loop that lets a fresh eater act again gives the wrong size. In Example 3, B would eat both neighbors at once and the answer would become `"A 4"`.
- Letting an organism be eaten after it has eaten is also wrong. In Example 4 the answer would become `"A 8"`.
- Deleting from a list while a `for` loop walks over it skips organisms.
- Position $-1$ is a valid index in Python and means the last item. The bounds check prevents the first organism from eating the last one.
- Using `>=` for the size test lets equal organisms eat each other.
- The largest organism at the start is not a shortcut to the answer. In `B3 C2 A4`, A starts as the largest, but B grows to 5 in the first round and then eats A, so the answer is `"B 9"`.

**How to say it in the interview:**

This task was reported in an online assessment, so nobody may be listening. The same steps work as a plan on paper or as comments.

1. "I will restate the tie rules first: the left target is preferred, the left eater wins, and nobody both eats and gets eaten in one round."
2. "I will write one function for a round and one loop that repeats it until nothing changes."
3. "Inside a round I use a busy flag and do not delete. An eater is out of play until the next round, so old positions are safe."
4. "I will trace `A1 B3 C5`. B eats A, so C has to wait, and C wins with 9 in the second round."
5. "Each pass is linear and there are at most $n$ passes, so the total is $O(n^2)$, which is tiny for 20 organisms."
6. "If the row were very long, I would keep a linked list and revisit only the eaters and their neighbors, which makes the whole run linear."

**Notes on the source:** The page gives no examples, so there was no expected output to check against. The quoted one-line statement mentions the largest family, and the detailed rules ask for the largest organism. The base solution follows the detailed rules, and Variant 2 covers the other reading.
