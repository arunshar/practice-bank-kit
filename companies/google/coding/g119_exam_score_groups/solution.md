# g119: Count exam scores that fail, pass, or pass with honors

**Clarifying questions:**

- Which group gets a score of exactly 50, and which gets exactly 80? Both are passes without honors.
- In which order do you want the counts? The middle group comes second.
- Are the scores always integers from 0 to 100? I assume yes and reject other values.

**Brute force:** Go through the list three times and count one group each time. This is also linear, because three passes cost about $3N$ steps. It repeats the limits in several places, so a mistake at 50 or 80 is easier to make.

**Optimal approach:** Go through the list once with three counters. Test `score < 50` first, then `score > 80`, and put everything else in the middle group. With this order, the two exact limits need no test of their own. They fall into the last branch.

**Why it is optimal:** Take a list of fails. If any one of them becomes a pass with honors, the answer changes. A correct method must therefore read all $N$ scores, which takes $\Omega(N)$ time. One pass reaches this bound.

**Complexity:** Time is $O(N)$ and extra space is $O(1)$.

**Variants:**

1. **Any number of bands:** For each score, a binary search over the $K$ starts finds its band. `bisect_right` returns the number of starts that are at most the score, and this is the index of the band. Time is $O(K + N \log (K + 1))$, and space is $O(K)$ for the counts. For integer scores, the base problem is `count_grade_bands(results, [50, 81])`.
2. **Many pairs of limits:** There are only 101 possible scores. Count each one, and store for every value the number of scores below it. Setup takes $O(N + V)$ time and $O(V)$ space for $V = 101$ values. Each query then needs three lookups and takes $O(1)$ time. The fails are the scores below `pass_from`, and the scores below `honors_above + 1` are the ones without honors.

**Follow-ups:**

1. **Test values:** I take both sides of each limit, which gives 49, 50, 80 and 81. I add the ends 0 and 100, a list where all scores are in one group, and the four examples. The function looks at one score at a time, so testing each of the 101 scores alone covers every branch.
2. **Fractions:** The base comparisons stay correct. A score of 49.5 is a fail, and 80.5 is a pass with honors. The input check must change, and the other two methods break. A band that starts at 81 would put 80.5 in the middle group, and a table with one entry per integer has no place for 80.5. I would sort the scores once and use two binary searches for each pair of limits.
3. **Many machines:** Each machine returns its three counts, and one machine adds them up. Addition does not depend on the order, so the files can be read in any order. A repeated attempt must replace the earlier result for the same file, or the scores are counted twice.

**Pitfalls:**

- **Using `<=` at 50 or `>=` at 80:** Example 1 catches both errors, because it contains 50 and 80.
- **Returning the honors count second:** The name of the middle group is long, and the order is easy to mix up. Example 1 would give `[1, 2, 4]`.
- **Writing `if score > 50`, `elif score > 80`:** The second test can then never be true. Put the two outer groups first.
- **Spending too long here:** This problem is the small one of the pair.

**How to say it in the interview:**

1. "I will confirm the limits first. Both 50 and 80 are passes without honors."
2. "I use one pass and three counters. I test below 50, then above 80, and the rest is the middle group."
3. "The time is linear, and the extra space is constant."
4. "I will check 49, 50, 80 and 81, and then run the given examples."

**Time plan:** The page advises finishing this in less than 5 minutes and saving the rest for the second, longer problem. Use those minutes to write the pass and to check all four examples by hand.
