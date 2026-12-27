# j063: Solution

## Clarifying questions

**Clarifying questions:**

- Does the maximum apply to each source or to the total? The source says each source.
- Where do we round to cents, and which way does a half cent go? I round the total once, half up.
- Can a source appear on two volume lines? If it can, I add the amounts before I apply the maximum.
- Can amounts or rates have decimals? I accept decimals and keep them exact.
- Can the volume hold a source with no policy? Yes, and it uses `default`.
- What happens with a repeated policy line or a missing `default`? I reject the input.

## Brute force

**Brute force:** For each volume line, scan the whole policy list for a matching name. Scan again for `default` when nothing matches. Then apply the rate and the maximum and add the result. This takes $O(nm)$ time, which is up to $10^{10}$ name comparisons at the stated limits. It also needs extra care if a source can repeat.

## Optimal approach

**Optimal approach:** Read the policies into a dictionary keyed by source name. Add up the volume per source in a second dictionary. For each source, look up its policy and fall back to `default`. Then compute

$$h_s = \min\left(a_s \cdot \frac{r_s}{100},\ c_s\right), \qquad \text{total} = \sum_s h_s$$

where $a_s$ is the amount, $r_s$ is the rate in percent and $c_s$ is the maximum. The key point is the order of operations. The $\min$ happens inside the sum, once per source.

The code keeps every value as an exact fraction and rounds only the printed total. Integer cents with rates in basis points also work when the input limits the number of decimals.

## Why it is optimal

**Why it is optimal:** Any correct program must read the whole input. Take an input where every rate is positive and every maximum is very large. A change to any one amount then changes the total, so a program cannot skip a volume line. A change to the rate of a used policy also changes the total. This gives a lower bound of $\Omega(n + m)$ on such inputs, and the solution matches it in expected time.

## Complexity

**Complexity:** Expected time is $O(n + m)$ because dictionary lookups take expected constant time. Space is $O(n + m)$. These bounds treat each number as having a bounded count of digits.

## Variants

**Variants:**

- **One volume value:** Return $\min(a \cdot r / 100,\ c)$, rounded to the cent. This is my reconstruction of part 1 (`single_reserve`).
- **Breakdown by source:** Return each $h_s$ rounded for display (`reserve_by_source`). Say that the shown values may not add up to the total.
- **Round each source:** Round every $h_s$ and then add (`reserve_rounded_per_source`). Two sources of 0.10 at 5% give 0.02 this way. Rounding once gives 0.01.
- **Running account:** Keep the volume and the held amount per source, plus their sum (`ReserveAccount`).

## Follow-ups

**Follow-ups:**

1. **Binary floating point:** Most decimal fractions have no exact binary form. An amount of 53.5 at 5% is exactly 2.675, so half up gives 2.68. The float result formats as 2.67. I would use integer minor units, `Decimal` or `Fraction`. I would also check how many decimals each currency has.
2. **Rounding point:** I round where the business moves or records money. If the ledger has one line per source, round each source and define the total as the sum of those lines. With $k$ sources, the two methods differ by at most $\lfloor k/2 \rfloor$ cents. Each rounding moves a value by at most half a cent, and an exact half goes up. So one source gives no difference, and two sources can differ by one cent.
3. **Streaming volume:** Keep the volume and the held amount for each source, and keep the running sum. For a new record, recompute that one source and adjust the sum by the difference. Each record then costs expected $O(1)$ time. A real stream also needs record ids, so that a repeated delivery is not counted twice.
4. **Default policy change:** Every source without its own policy must be updated. The simple method costs $O(k)$ for $k$ sources. If this is frequent, keep those sources' amounts in an ordered structure with subtree sums and counts. The reserve of those sources is then $r$ times the sum of the amounts below $c / r$, plus $c$ times the count of the other amounts. Here $r$ is the rate as a fraction. That query takes $O(\log k)$ time, and a zero rate is a special case that gives 0.
5. **Volume larger than memory:** I load the policies first. If each source appears once, I process one line at a time and keep only the sum. If sources repeat and there are too many to hold, I split the records into files by a hash of the source. Each file is then summed on its own. I cannot apply the maximum line by line.
6. **Refunds:** A refund lowers the source's volume, and the held amount is computed again from the new volume. I do not subtract rate times refund from the held amount. That is wrong when the source is above its maximum. I also decide with the interviewer what a refund larger than the volume means. My code rejects it.

## Pitfalls

**Pitfalls:**

- Applying one maximum to the total instead of one per source.
- Applying the maximum to each volume line when a source repeats.
- Treating a maximum of 0 as missing, for example with `cap or default_cap`.
- Treating the rate 3 as 3.0 instead of 3%.
- Using floats and then formatting with two decimals.
- Relying on Python's `round`, which rounds exact halves to the even digit.
- Forgetting the two decimals in the output, so that `300` prints instead of `300.00`.
- Reading the policies before the volume, although the input gives the volume first.

## How to say it in the interview

**How to say it in the interview:**

1. "I will restate it. Each source has a rate and a maximum, unknown sources use the default, and the maximum applies per source."
2. "Two points are open, which are rounding and repeated sources. I propose to round the total once, half up, and to add repeated sources first."
3. "I will keep the policies in a dictionary, so each lookup is expected constant time. The whole run is linear."
4. "I will not use floats for money. I will parse the text into exact decimals or fractions."
5. "I will write the parser, one small function for a single source, and the sum over sources. Then I run the given example and expect 300.00."
6. "I will test a source at its maximum, a source with no policy, the charity policy of zero and a half cent."
