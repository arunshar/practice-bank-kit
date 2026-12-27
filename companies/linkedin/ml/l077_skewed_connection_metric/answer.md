# l077 answer bank: one simple metric for skewed connection counts

The Gini and top-share numbers for Tables A and B match the source. All other numbers, tables and follow-ups here are practice material, and the numbers were computed for this bank.

## Choices made in this answer

- **Metric:** The headline is the share of all connection counts held by the top 1% of members. The Gini coefficient is the supporting metric.
- **Population:** All registered members count, including those with zero connections. An active-members version is reported separately.
- **Cutoff inside a row:** Only the needed number of members is taken from that row. This is fair because every member in the row has the same count.
- **Fractional cutoff:** When 1% of the members is not a whole number, a fraction of one member is counted by linear interpolation.
- **Unit of counting:** The total adds up each member's own count, so a connection between two members in the table is counted twice.
- **Empty table:** The output is "no data".
- **All counts are zero:** The output says that every member has zero connections. The share is undefined, and Gini is marked unavailable.

## The 60-second answer

"By skewed, I take it you mean that a few members hold most of the connections. I would show leadership one number, which is the share of all connection counts held by the top 1% of members. If everyone were equal, that number would be 1%. In the example table it is 50.5%, so the top 1% holds about 50 times its equal share. I compute it by sorting the grouped rows from the highest count down and adding connections until I cover 1% of members. It hides how the rest is split among the other 99%, so I would keep the Gini coefficient and a Lorenz curve as backup."

**Suggested order for the round:**

1. Confirm the meaning of "skewed" and who counts as a member.
2. Name the metric and give its equal-share baseline.
3. Compute it on the example table.
4. State what it hides, and add the supporting metric.
5. Finish with the edge cases.

**Slide text for leadership:**

```text
The top 1% of members hold 50.5% of all connection counts.
If connections were spread equally, they would hold 1%.
```

Put the trend over time next to this number, because one snapshot does not show whether concentration is rising.

## Concept 1: Clarify what "skewed" means

**One breath:** Skew here means concentration, so I need a metric that says how much of the total sits with a few members.

**Math:** The statistical skewness is the third standardized moment.

$$
\gamma_1 = \frac{\frac{1}{N}\sum_{m}(x_m - \mu)^3}{\sigma^3}
$$

Table A has $\gamma_1 \approx 9.85$. Table B has $\sigma = 0$, so its skewness is undefined.

**Intuition:** The value 9.85 has no unit and no natural reading for a leader. The sentence "the top 1% holds half" needs no training. Skewness also depends on cubed distances, so a few extreme members can control it.

**Next follow-up:** Why not show the mean and the median?

**Answer:** The mean is 2 in both tables, so it cannot separate them. The mean-to-median ratio does separate them, because it is 2 for Table A and 1 for Table B. It is a fair simple option, but it fails when the median is zero, and it does not say who holds the connections.

## Concept 2: Headline metric, the top-1% share

**One breath:** It is the fraction of all connection counts that belongs to the 1% of members with the most connections.

**Math:** Row $i$ has $n_i$ members with $c_i$ connections each.

$$
N = \sum_i n_i, \qquad S = \sum_i n_i c_i
$$

Sort the rows by $c_i$ from high to low. Let $B_i$ be the number of members in the rows before row $i$. For a top fraction $p$, row $i$ gives $t_i$ members.

$$
t_i = \min\bigl(n_i,\ \max(0,\ pN - B_i)\bigr), \qquad
\text{TopShare}(p) = \frac{\sum_i t_i c_i}{S}
$$

**Range:** With interpolation, the value lies between $p$ and 1, so the top-1% share lies between 1% and 100%. The lowest value occurs only when all members have the same count. A higher value means more concentration at this cutoff. The value can reach 100% only when the cutoff covers at least one whole member. With 50 members, the cutoff is half a member, so the share cannot pass 50%.

**Intuition:** Line up all members from the most connected to the least connected. Walk past the first 1% and ask how much of the total you have already seen.

**Next follow-up:** Why is the lowest value 1% and not 0?

**Answer:** The top 1% is chosen by highest count, so its average is at least the overall average. Its share of the total is therefore at least its share of the members.

## Concept 3: Work the examples

**Table A:** $N = 100$ and $S = 99 \cdot 1 + 1 \cdot 101 = 200$. The top 1% is one member with 101 connections.

$$
\text{TopShare}(0.01) = \frac{101}{200} = 50.5\%
$$

**Table B:** $N = 100$ and $S = 200$. The top 1% is any one member with 2 connections.

$$
\text{TopShare}(0.01) = \frac{2}{200} = 1\%
$$

**Intuition:** The two tables have the same members, the same total and the same mean. Only the way the total is divided has changed, and the metric sees that change.

**Next follow-up:** What happens when the cutoff falls inside a row?

**Answer:** Take only part of that row. This practice table shows it:

| users | connections | row total |
|---:|---:|---:|
| 5 | 2,000 | 10,000 |
| 15 | 500 | 7,500 |
| 80 | 100 | 8,000 |
| 900 | 10 | 9,000 |

Here $N = 1000$ and $S = 34{,}500$, so the cutoff is 10 members. The first row gives 5 members, and the second row gives 5 of its 15.

$$
\text{TopShare}(0.01) = \frac{5 \cdot 2000 + 5 \cdot 500}{34{,}500} = \frac{12{,}500}{34{,}500} \approx 36.2\%
$$

Taking the whole second row would cover 2% of members and give about 50.7%, which is the wrong answer for a 1% cutoff.

## Concept 4: Compute it from the grouped table

**One breath:** Sort the rows by connection count, scan once with a running member count, and never expand the table to one row per member.

**Math:** Sorting $k$ rows costs $O(k \log k)$, and the scan costs $O(k)$. The cost does not depend on $N$.

**Intuition:** All members in one row are identical, so the row can be handled as one block.

```python
from fractions import Fraction

def concentration(rows, p=Fraction(1, 100)):
    """rows holds (users, connections) pairs."""
    rows = [(n, c) for n, c in rows if n > 0]
    N = sum(n for n, _ in rows)
    S = sum(n * c for n, c in rows)
    if N == 0:
        return {"status": "no data"}
    if S == 0:
        return {"status": "all zero", "N": N}

    left, held = p * N, 0
    for n, c in sorted(rows, key=lambda r: -r[1]):
        take = min(n, left)
        held += take * c
        left -= take
        if left == 0:
            break

    below = num = 0
    for n, c in sorted(rows, key=lambda r: r[1]):
        num += n * c * (2 * below + n - N)
        below += n
    return {"status": "ok", "share": held / S, "gini": Fraction(num, N * S)}
```

**Next follow-up:** How would you write it in SQL?

**Answer:** Use a window sum for the members above each row, then clip each row at the cutoff. The query assumes one row per connection count. The `NULLIF` call makes the share null when the total is zero.

```sql
WITH r AS (
  SELECT users, connections,
         SUM(users) OVER () AS n_all,
         COALESCE(SUM(users) OVER (
           ORDER BY connections DESC
           ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING), 0) AS above
  FROM connection_stats
)
SELECT SUM(connections * LEAST(users, GREATEST(0, 0.01 * n_all - above)))
       / NULLIF(SUM(1.0 * users * connections), 0) AS top_1pct_share
FROM r;
```

## Concept 5: Fractional cutoffs and ties

**One breath:** If 1% of the members is not a whole number, I either interpolate or round to a whole member and print the real percentage.

**Math:** With $N = 250$, the cutoff is $0.01 \cdot 250 = 2.5$ members. Interpolation counts two members fully and half of the third. Rounding up uses 3 members, which is really the top 1.2%.

**Intuition:** The choice matters for a small group, such as one country or one new cohort. It has almost no effect across a very large population.

**Next follow-up:** Do ties at the cutoff change the answer?

**Answer:** No. Tied members have the same count, so any choice among them gives the same sum.

## Concept 6: Supporting metric, the Gini coefficient

**One breath:** Gini is one number for inequality across the whole population, where 0 means equal and values near 1 mean that very few members hold almost everything.

**Math:** The definition uses the average gap between all pairs of members.

$$
G = \frac{\sum_{a}\sum_{b} |x_a - x_b|}{2 N S}
$$

For grouped rows sorted by $c_i$ from low to high, the same value is

$$
G = \frac{\sum_i n_i c_i \left(2\sum_{j<i} n_j + n_i - N\right)}{N S}, \qquad N > 0,\ S > 0
$$

**Why the grouped form works:** In sorted order, the member at rank $r$ has weight $2r - N - 1$. The ranks in row $i$ run from $B+1$ to $B+n_i$, where $B = \sum_{j<i} n_j$. The average weight in the row is $2B + n_i - N$, and multiplying by $n_i c_i$ gives the row's term.

**Table A check:** The first row gives $99 \cdot 1 \cdot (0 + 99 - 100) = -99$. The second row gives $1 \cdot 101 \cdot (198 + 1 - 100) = 9999$.

$$
G = \frac{-99 + 9999}{100 \cdot 200} = \frac{9900}{20{,}000} = 0.495
$$

Table B has one row with weight $0 + 100 - 100 = 0$, so $G = 0$.

**Range:** The minimum is 0. The maximum for $N$ members is $1 - 1/N$, and it occurs when one member holds everything.

**Intuition:** Pick two members at random and compare their counts. Gini is the average gap divided by twice the mean, when the two picks may be the same member.

**Next follow-up:** Why is Gini not the headline?

**Answer:** A leader cannot turn 0.495 into a sentence about members. The top share already is a sentence about members. Gini works well as a check that covers everyone.

## Concept 7: Lorenz curve, the chart that joins both metrics

**One breath:** The Lorenz curve plots the share of connections held by the least connected members, and both metrics can be read from it.

**Math:** Let $L(q)$ be the share of connections held by the bottom fraction $q$ of members.

$$
\text{TopShare}(p) = 1 - L(1-p), \qquad G = 1 - 2\int_0^1 L(q)\,dq
$$

The curve is convex, which gives a useful bound.

$$
G \ge \text{TopShare}(p) - p
$$

Table A has $0.505 - 0.01 = 0.495$, which equals its Gini. The bound is tight there because the population has only two groups and the cutoff falls exactly between them.

**Intuition:** Perfect equality is a straight diagonal line. The further the curve sags below the diagonal, the more uneven the distribution is.

**Next follow-up:** Which chart would you put on the slide?

**Answer:** I would show one large number and its trend line. The Lorenz curve belongs in the appendix. For an audience of analysts, I would add a plot of the fraction of members with at least $x$ connections, with both axes on a log scale.

## Concept 8: What each metric hides

**One breath:** A top share does not show how the rest is split among the other 99%, and Gini can give the same value to very different shapes.

**The top share misses this change:** Keep the member with 101 connections in Table A. Change the other 99 members to 66 with 0 connections and 33 with 3 connections. The total is still 200 and the top-1% share is still 50.5%. Gini rises from 0.495 to 0.822.

**Gini misses this difference:** Take 495 members with 0 connections and 505 members with 2 connections. Gini is 0.495, the same as Table A. The top-1% share is only about 2.0%, because no small group dominates.

**Intuition:** Each metric compresses a full curve into one number, so some information must be lost. The two metrics lose different parts, and this is why they work well as a pair.

**What neither one measures:** They say nothing about who is connected to whom, how strong a connection is, or how much value a member gets.

**Next follow-up:** How would you cover the typical member?

**Answer:** I would add the median connection count and the share of members with fewer than a chosen number of connections. Those numbers show whether ordinary members have a useful network.

## Concept 9: Business meaning and how to read it

**One breath:** A high share means that the network depends on a small group of members, but the number alone does not say whether that is good or bad.

**Math:** The ratio to equal share is easy to quote.

$$
\text{Lift} = \frac{\text{TopShare}(p)}{p}
$$

Table A gives $0.505 / 0.01 = 50.5$, so the top 1% has 50.5 times its equal share.

**Intuition:** A hub such as a recruiter can be healthy for the network. A new member with no connections is a separate problem, and it needs its own number.

**How leadership should read a change:**

- A rising share with a steady median means that the top is growing faster than the rest.
- A rising share with a falling median may mean that many new members joined with few connections.
- A falling share is good only if ordinary members gained connections. It can also fall because top accounts were removed.

**Next follow-up:** Would you set a target for this metric?

**Answer:** No. A team could lower it by limiting hubs, which helps nobody. I would use it to describe the network, and I would set targets on outcomes such as new members reaching a useful number of connections.

## Concept 10: Population choice and trends over time

**One breath:** The member definition must stay fixed, because adding members with zero connections raises the share even when no connection changes.

**Math:** Add 100 members with zero connections to Table A. Now $N = 200$ and the top 1% is two members.

$$
\text{TopShare}(0.01) = \frac{101 + 1}{200} = 51\%
$$

Gini moves much more, from 0.495 to 0.7475.

**Intuition:** The cutoff is a percentage of members. More empty accounts push the cutoff deeper into the list of real networkers.

**Next follow-up:** How do you make a trend fair?

**Answer:** I would fix the snapshot day and the population rule, then show all members and active members as separate lines. I would also track one signup cohort over time. This separates true changes from a change in the mix of members.

## Concept 11: Connection counts and unique connections

**One breath:** The total adds up member counts, so a mutual connection between two members in the table is counted twice.

**Math:** If every connection joins two members in the table and $E$ is the number of unique connections, then

$$
S = \sum_m \deg(m) = 2E
$$

If the top group holds a share $s$ of the counts, the fraction $f$ of unique connections that touch the group satisfies $s \le f \le \min(1, 2s)$.

**Intuition:** A connection has two ends. The metric gives the share of the ends that belong to the top group.

**Next follow-up:** Can I say that the top 1% is involved in 50.5% of connections?

**Answer:** No. The correct wording is that they hold 50.5% of all connection counts. The fraction of unique connections that involve them could be higher, and it needs the edge list.

## Concept 12: Edge cases

**One breath:** Equal counts give the lowest value, an empty table gives no data, and an all-zero table has no defined share.

| Case | Top-1% share | Gini | Message to show |
|---|---|---|---|
| All members have the same positive count | 1% | 0 | Connections are spread equally |
| All counts are zero | undefined | unavailable | All members have zero connections |
| No members | undefined | undefined | No data |
| One member with a positive count | 1% with interpolation | 0 | The group is too small to report |

**Math:** When $S = 0$, the share is $0/0$. Returning 0% would be wrong, because the lowest valid value is 1%.

**Intuition:** An all-zero table is equal, but it has nothing to divide. A missing value with a clear message is safer than a number that looks good.

**Next follow-up:** Could you set Gini to 0 for an all-zero table?

**Answer:** Yes, if the rule is written down, because everyone is equal. I prefer "unavailable", because a dashboard reader could mistake 0 for a healthy network.

## Concept 13: Other simple metrics and why they come second

| Metric | Table A | Table B | Strength | Weakness |
|---|---:|---:|---|---|
| Top-1% share | 50.5% | 1% | It reads as a sentence | It uses one cutoff |
| Gini | 0.495 | 0 | It covers everyone | It is hard to explain |
| Fraction of members that hold half | about 0.99% | 50% | It is also a sentence | Lower means more uneven, which can confuse |
| Mean divided by median | 2 | 1 | It is very easy to compute | It fails when the median is 0 |
| Coefficient of variation $\sigma/\mu$ | about 4.97 | 0 | It is standard | A few extreme members dominate it |

**One breath:** "Half of all connection counts belong to x% of members" is the closest rival, and I would accept it if leadership prefers that form.

**Math:** In Table A, half the total is 100. The top member alone has 101, so the group needed is $100/101 \approx 0.99$ of one member out of 100.

**Intuition:** The top share fixes the group and reports the total. This rival fixes the total and reports the group.

**Next follow-up:** Why 1% and not 10% or 0.1%?

**Answer:** The report set no cutoff, so 1% is my choice. It is familiar, and it isolates the extreme tail. I would check that the story also holds at 0.1% and 10%, then keep one cutoff fixed. In the practice table from Concept 3, the shares are about 5.8%, 36.2% and 73.9% for the top 0.1%, 1% and 10%.

## Concept 14: Heavy tails

**One breath:** If the counts follow a Pareto law, one tail parameter fixes both the top share and Gini.

**Math:** For a Pareto distribution with tail parameter $\alpha > 1$,

$$
\text{TopShare}(p) = p^{\,1 - 1/\alpha}, \qquad G = \frac{1}{2\alpha - 1}
$$

At $\alpha = 1.16$, the top 20% holds about 80%, the top 1% holds about 53%, and Gini is about 0.76. At $\alpha = 2$, the top 1% holds 10% and Gini is about 0.33.

**Intuition:** A smaller $\alpha$ means a heavier tail, so more of the total sits with fewer members.

**Next follow-up:** Would you report $\alpha$ to leadership?

**Answer:** No. It needs a fitted model and a chosen starting point for the tail. Real counts may not follow a Pareto law, and any product limit on connections cuts the tail. The top share needs no model.

## Concept 15: Sampling, grouping and uncertainty

**One breath:** The full table gives an exact snapshot, but a sample can miss the largest members and make the share look too low.

**Math:** To get an interval from a random sample of members, draw bootstrap row counts from a multinomial distribution with probabilities $n_i/N$. Recompute the share each time, and take the 2.5% and 97.5% quantiles.

**Intuition:** A few members carry much of the total. A small sample often leaves them out, and the bootstrap cannot recover members that it never saw. The interval can therefore be too narrow.

**Next follow-up:** What if each row is a range, such as 500 to 999 connections?

**Answer:** Then the exact counts are unknown. I would ask for the total connections in each range, which fixes $S$. If the cutoff falls inside a range, I would report lower and upper bounds for the share.

## Rapid fire

1. **What is the metric in one sentence?** It is the share of all connection counts held by the top 1% of members.
2. **What does it equal when everyone is equal?** It equals 1%.
3. **What is its largest value?** It is 100%, which happens when all connections belong to the top 1%. This needs at least 100 members under interpolation.
4. **Which direction means more uneven?** A higher value means more uneven at that cutoff.
5. **What is it for Table A?** It is $101/200$, or 50.5%.
6. **What is it for Table B?** It is $2/200$, or 1%.
7. **Why is the mean not enough?** Both tables have a mean of 2, so the mean cannot tell them apart.
8. **What is Gini for Table A?** It is 0.495.
9. **What is the largest Gini for $N$ members?** It is $1 - 1/N$.
10. **What does the computation cost for $k$ rows?** Sorting costs $O(k \log k)$, and the scan costs $O(k)$.
11. **Can you avoid the sort?** Yes. If counts are integers up to a known limit $C$, counting buckets give $O(k + C)$.
12. **What do you do when the cutoff falls inside a row?** Take only the members that are still needed from that row.
13. **What do you return when every count is zero?** Say that all members have zero connections, and leave the share undefined.
14. **What does the top share hide?** It hides how the remaining connections are split among the other 99% of members. A change in their total does move the share.
15. **What does Gini hide?** It hides the shape, because different distributions can share one value.
16. **Does doubling every count change the metrics?** No. Both metrics depend only on relative shares.
17. **Does giving every member 5 more connections change them?** Yes. The distribution becomes relatively more equal, so an unequal table gets a lower share and a lower Gini.
18. **Does adding zero-connection members change them?** Yes. Gini rises, and the top share rises or stays the same.
19. **Is the total equal to the number of unique connections?** No. If all connections stay inside the table, the total is twice that number.
20. **How do Gini and the top share relate?** Gini is at least the top share minus the cutoff $p$.
21. **Which chart supports the headline?** A trend line goes with the headline, and a Lorenz curve goes in the appendix.
22. **Can you average the top share across countries?** No. Each country has its own cutoff, so combine the tables and compute the share again.
23. **Does a high share prove a problem?** No. It describes concentration, and outcome metrics must show whether members are harmed.

## Mistakes to avoid

- Do not open with Gini or with the third moment. The task asks for something a leader understands at a glance.
- Do not treat each row as one member. Every sum must be weighted by `users`.
- Do not include a whole row when the cutoff falls inside it.
- Do not quote the share without the 1% baseline, because the baseline gives it meaning.
- Do not claim that the top 1% makes 50.5% of unique connections.
- Do not skip the limits of the metric. The problem asks for them directly.

## Self-check before you stop

- The definition, the range and the direction were stated.
- Table A and Table B were both computed.
- One limit and one supporting metric were named.
- The all-zero table and the empty table were handled.
- The answer ended with the exact sentence for the slide.
