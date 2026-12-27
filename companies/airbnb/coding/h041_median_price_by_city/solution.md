# h041: Median listing price per city, solution

**Clarifying questions:**

- Does the data come as pairs, as dictionaries, or as one dictionary of lists? I would write one core function and convert the other shapes to pairs.
- Is an even-count median the average of the two middle prices? The source says yes.
- Should a whole median print without a decimal part? The source says yes.
- Do repeated listings count, and does letter case matter in city names? I assume that both do.
- Can a price be missing or invalid? I assume that the limits hold, and I raise an error when they do not.

**Brute force:** For each city, scan all records to collect its prices. Then remove one minimum and one maximum at a time until one or two prices remain. With $C$ cities, the scans cost $O(Cn)$. The removals cost $O(k^2)$ for a city with $k$ prices. The worst case is $O(n^2)$ time.

**Optimal approach:** Read the records once and append each price to the list of its city in a dictionary. Then visit the cities in sorted order and sort each list.

The key insight is that one pair of index formulas covers both parities. In a sorted list of $k$ prices, the middle positions are $(k-1)//2$ and $k//2$. They are equal when $k$ is odd, so averaging them returns the middle value. When $k$ is even, they are the two middle values.

The integer rule needs care, because Python's `/` returns a float even for a whole result. The code tests whether the sum is even. It uses `//` in that case and `/` only for an odd sum, so the output is `225` and never `225.0`. The code shown on the source page skips this step for even counts, so it would print `225.0`.

**Why it is optimal:** Every price must be read, because an unread price could change its city's median. That gives $\Omega(n)$. The output lists the cities in sorted order, so a comparison-based method needs $\Omega(C \log C)$ comparisons of names when the cities are distinct. When every record has its own city, $C = n$ and the bound is $\Omega(n \log n)$, which the solution meets.

The sort-based solution is not optimal for every input shape. With one large city, it spends $O(n \log n)$ on prices, and follow-up 1 brings that to expected $O(n)$. At $n = 200{,}000$ the built-in sort is fast and simple, so I would submit the sort-based version.

**Complexity:** Time is $O(n \log n)$. The price sorts cost $\sum_i k_i \log k_i \le n \log n$, and the name sort costs $C \log C \le n \log n$. Space is $O(n)$. These bounds treat a name comparison as constant time.

**Variants:**

1. **Other input shapes:** `median_from_rows` and `median_from_price_lists` turn their input into pairs and call the core function. The dictionary of lists needs one extra check, because a city with an empty list has no median.
2. **SQL:** `median_by_city_sql` runs this query in SQLite.

```sql
WITH ranked AS (
    SELECT city,
           price,
           ROW_NUMBER() OVER (PARTITION BY city ORDER BY price) AS position,
           COUNT(*) OVER (PARTITION BY city) AS total
    FROM listings
)
SELECT city, AVG(price) AS median_price
FROM ranked
WHERE position IN ((total + 1) / 2, (total + 2) / 2)
GROUP BY city
ORDER BY city;
```

SQL positions start at 1, so the two middle rows are $(c+1)/2$ and $(c+2)/2$ with integer division. An odd count gives the same row twice, and `IN` keeps it once.

PostgreSQL has a built-in aggregate for this. I did not run this version.

```sql
SELECT city,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY price) AS median_price
FROM listings
GROUP BY city
ORDER BY city COLLATE "C";
```

Three details differ there. `percentile_cont` returns a double, and `percentile_disc` would return an existing price and skip the averaging. The default sort order may follow a language's rules, so `COLLATE "C"` restores plain code point order. The window query above should also work in PostgreSQL, where `AVG` of integers returns `numeric`. In MySQL, `/` does not truncate, so that query needs `DIV`.

**Follow-ups:**

1. **No full sort of prices:** Use quickselect. Pick a random pivot and split the prices into smaller, equal and larger. Then continue only in the part that holds the wanted position. The expected cost is linear in the size of the city, so the total is expected $O(n + C \log C)$. The worst case for one city is $O(k^2)$, and a random pivot makes that unlikely. The split keeps equal prices together, so a city with one repeated price finishes in one step. The code uses a loop, so it has no recursion limit.
2. **New listings keep arriving:** Keep two heaps per city. A max-heap holds the lower half of the prices, and a min-heap holds the upper half. Their sizes differ by at most one. An insert costs $O(\log k)$, and a median query reads the heap tops in $O(1)$. If listings can also be removed or repriced, I would use a balanced tree with subtree counts, or heaps with delayed deletion.
3. **Billions of rows on many machines:** A median cannot be built from the medians of the parts. For example, parts $[1, 2, 3]$ and $[10]$ have medians 2 and 10, and the full median is 2.5. Parts $[2]$ and $[10]$ have the same two medians, but the full median is 6. One exact method first sends each city to one machine and sorts there. A very large city may not fit, so I would first count its prices per price range on every machine. The summed counts show which range holds the middle, and only that range needs a second pass. When a small error is fine, a mergeable sketch such as t-digest is much cheaper. I would state the error to whoever reads the number.
4. **Median or mean:** A few very expensive homes pull the mean up, but they barely move the median. The median describes a typical listing better when prices are skewed. I would report the listing count next to it, because the median of two listings says little.

**Pitfalls:**

- Printing `225.0` for a whole median breaks an exact output check.
- Using only `prices[k // 2]` is wrong for an even count.
- Sorting prices as strings puts `1000` before `200`, so convert them first.
- Printing cities in dictionary order gives first-seen order, not sorted order.
- Rounding down with `//` for every even count loses the `.5`.
- `statistics.median` returns a float for even counts, so it needs the same integer fix.

**How to say it in the interview:**

1. "I will confirm the input shape, the even-count rule and the output format first."
2. "I will group the prices by city in a dictionary, which takes one pass."
3. "For each city in sorted order, I sort its prices and average positions $(k-1)//2$ and $k//2$. That covers odd and even counts."
4. "I keep the sum as an integer and divide with a decimal only when the sum is odd, so whole medians print as integers."
5. "The time is $O(n \log n)$ and the space is $O(n)$. Quickselect would make the price work linear on average if one city is very large."
6. "I will test one listing, an even count with a `.5` result, an even count with a whole result, and repeated prices."
