# d020 solution: Assign chefs to dishes for the most profit

The base problem has the same structure as LeetCode 826, "Most Profit Assigning Work". The source shows no examples, so every example here is mine.

**Clarifying questions:**

- Does `profits[j]` belong to dish `j`, or is `profits` looked up by difficulty? I match by position, and variant 1 covers the lookup.
- Can several chefs cook the same dish? The source says yes. This answer decides the whole method, so I confirm it.
- Is a skill equal to the difficulty enough? The source says yes.
- What does a chef add when no dish is reachable? I assume 0.
- Can a harder dish pay less than an easier one? I assume yes, so the best dish is not simply the hardest reachable one.
- How large can the difficulties be? The answer decides between a table and a sorted list in the follow-ups.

**Brute force:** For each chef, look at every dish and keep the best reachable profit. With $n$ chefs and $m$ dishes this takes $O(nm)$ time and $O(1)$ extra space. At 200,000 of each, that is $4 \times 10^{10}$ checks, which is too slow for an interview answer.

**Optimal approach:** The key insight is that a stronger chef can cook everything that a weaker chef can cook. If we visit the chefs from weakest to strongest, the set of reachable dishes only grows. We therefore need just one number, the best profit seen so far.

1. Pair each difficulty with its profit and sort the pairs by difficulty.
2. Sort the chefs by skill.
3. For each chef, move the dish pointer forward while the next difficulty is at most the skill, and update the best profit.
4. Add the best profit to the total. It starts at 0, so an idle chef adds nothing.

Here is a trace with chefs `[3, 7, 5]`, difficulties `[2, 5, 8]` and profits `[10, 40, 90]`.

| chef skill | dishes newly reached | best profit | total |
|---|---|---|---|
| 3 | difficulty 2, profit 10 | 10 | 10 |
| 5 | difficulty 5, profit 40 | 40 | 50 |
| 7 | none | 40 | 90 |

**Why it is optimal:** Dishes can be shared, so one chef's choice never limits another chef. No plan can earn more than the sum of each chef's own best profit. The sweep reaches exactly that sum. When it handles a chef, the pointer has passed every dish with difficulty at most the skill and no other dish, so the running best is that chef's own best.

Some inputs also force any method to read all the data. Take an input where every skill, difficulty and profit is 1. If a method skips one skill, that skill could be 0 and the total would be lower. If it skips one profit, that profit could be 2 and the total would be higher. The worst case therefore needs at least $n + m$ reads. I do not claim that the sorting term is needed, and follow-up 1 avoids it when the difficulties are small.

**Complexity:** The two sorts take $O(n \log n + m \log m)$ time, which is within the $O((n + m) \log(n + m))$ that the source states. The sweep takes $O(n + m)$ time, because each pointer only moves forward. The sorted copies use $O(n + m)$ space.

**Variants:**

1. **Profits looked up by difficulty:** Check that each difficulty is a valid index, replace it with its profit, and call the base function. A difficulty of -1 would silently read the last entry in Python, so the check matters. A list indexed only by difficulty can hold one profit per level.
2. **Ready-made table:** Each chef takes one lookup, `table[min(skill, last)]`. With $D$ levels in the table, the time is $O(n)$ for the lookups plus $O(D)$ to check the table, and no sort is needed.
3. **Return the assignment:** Sort the indices in place of the values, and carry the best dish index with the best profit. Write each result at the chef's original position. On an equal profit, keep the lower index. The time matches the base problem.
4. **Each dish cooked once:** Sweep the chefs from weakest to strongest and push each newly reachable profit into a max-heap. Each chef pops the largest one. The time is $O(n \log n + m \log m)$, and the space is $O(n + m)$.

An exchange argument shows that variant 4 is correct. Let $w$ be the weakest chef and $p$ the most profitable dish that $w$ can reach, with a positive profit. Take any best plan.

- If nobody cooks $p$, moving $w$ to $p$ loses nothing.
- If a stronger chef cooks $p$, swap the two choices. The stronger chef can cook whatever $w$ had, so the total stays the same.

Some best plan therefore gives $p$ to $w$. Remove both and repeat the argument for the remaining chefs. If $w$ can reach no dish with a positive profit, some best plan leaves $w$ idle.

**Follow-ups:**

1. **How do you generate the list indexed by difficulty?** Sort the dishes by difficulty and carry the largest profit forward. Entry `d` then holds the best profit among all dishes of difficulty at most `d`, so the values never fall. My code gets the same result without a sort. It stores the best profit at each exact level, and then makes one pass that carries the best value forward. With highest difficulty $D$, this takes $O(m + D)$ time and $O(D)$ space. The steps fill levels that have no dish and also handle several dishes at one level.
2. **What if difficulties reach $10^9$ and there are few dishes?** A full table would need about a billion entries. Keep only the levels where the best profit rises, which is at most $m$ entries, and find a skill by binary search. The base sweep is not affected, because it never uses a difficulty as an index.
3. **What if chefs arrive one at a time?** Use `ProfitLookup`. It sorts the menu once in $O(m \log m)$ time, and each chef then costs $O(\log m)$. The search must count an equal level as reachable, so I use `bisect_right`. With small difficulties, the table gives $O(1)$ per chef.
4. **What if the menu changes?** For a new dish, find its place in the sorted levels. Ignore it if an easier or equal level already pays as much. Otherwise insert it, and delete every equal or harder level that now pays no more. A plain Python list needs $O(m)$ time to shift entries, and a balanced tree does the work in amortized $O(\log m)$. A removed dish is harder, because it may have hidden dishes that we already dropped. In that case, keep all the dishes in a segment tree over the difficulties, with a multiset of profits at each level. An update and a prefix-maximum query then take $O(\log m)$ each, if all the levels are known in advance.
5. **How would you test it?** I compare the code with the brute force on small random inputs with many repeated levels. I add direct cases for equal skill, one less than the needed skill, an empty list, a hard dish that pays less, a negative profit and a negative level.

**Pitfalls:**

- Giving each chef the hardest reachable dish is wrong when an easier dish pays more. The second example in question.md shows this.
- Counting a dish that is too hard is the bug that the source warns about. The pointer must stop at the first difficulty above the skill.
- Using `<` where the rule needs `<=` loses the dish that exactly matches the skill.
- Resetting the pointer or the best profit for each chef returns the method to $O(nm)$ time or gives a wrong total.
- Sorting `difficulties` without `profits` breaks the pairs.
- Starting the best profit at the first dish gives money to a chef who can cook nothing.
- Popping from a heap in the base problem solves variant 4 by mistake.

**How to say it in the interview:**

1. "I will first confirm three rules. Chefs can share a dish, equal skill is enough, and a chef with no dish adds zero."
2. "The direct method checks every dish for every chef, which is $n$ times $m$ work."
3. "A stronger chef can cook everything a weaker chef can. So I sort both sides and keep one running best profit."
4. "I will write the sort and the sweep, and then trace a case where the easy dish pays more."
5. "The sorts dominate the time, and the sweep is linear. It is optimal because each chef gets their own best dish and chefs do not compete."
6. "For the list indexed by difficulty, I store the best profit at each level and carry the maximum forward. Each chef is then one lookup."

**Practice:** The source suggests repeating LeetCode 826 until it is routine. Aim to write the sort, the sweep and the running best in less than 15 minutes.
