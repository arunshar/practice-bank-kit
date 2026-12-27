# a096 solution: Version with the closest release date

The source gave only a short summary and one example. That example is correct: the distances are 1096, 365 and 32 days, so `2026-05-03` wins.

**Clarifying questions:**

- Does "closest" mean the absolute number of calendar days, and may the answer be later than the target? The example returns a later date, so it may.
- Which version wins a tie? I return the earlier one.
- Is the list sorted, and may it contain repeats?
- Will there be one target or many targets against the same list? The answer decides whether sorting pays off.
- What should happen with an empty list or an invalid date? I raise an error.

**Brute force:**

One approach sorts all versions by their distance to the target and takes the first. It costs $O(n \log n)$ time and $O(n)$ space, and it must sort again for every new target because the distances change.

**Optimal approach:**

For one target and an unsorted list, a single pass is enough. The steps are:

1. Convert each date to a day number, which is a count of days from a fixed start. The distance is then a plain subtraction, and the calendar library handles month lengths and leap years.
2. Keep the version with the smallest pair (distance, day number). The second part of the pair applies the tie rule.

The key insight for a sorted list is that only two versions can win. The first is the last version before the target, and the second is the first version on or after it. Every other version is at least as far away on the same side. Binary search finds the boundary between them, and one comparison decides.

**Why it is optimal:**

- **Unsorted list:** Take an input where no version equals the target. If an algorithm skips one date, that date could be changed to the target itself, and the answer would change. The algorithm must therefore read all $n$ dates, so $O(n)$ cannot be improved in the worst case.
- **Sorted list:** Take $n$ distinct dates. Setting the target to each date in turn gives $n$ different answers. An algorithm that learns only from comparisons with a fixed number of outcomes needs $\Omega(\log n)$ of them to separate $n$ answers. Binary search meets this bound. The bound does not cover methods that use the day number as an array index.

**Complexity:**

Let $n$ be the number of versions and $q$ the number of targets.

| Function | Time | Extra space |
|---|---|---|
| `closest_version` | $O(n)$ | $O(1)$ |
| `closest_version_in_order` | $O(\log n)$ | $O(1)$ |
| `closest_versions` | $O((n + q) \log n)$ | $O(n)$, plus the output |
| `VersionCatalog.closest` and `latest_on_or_before` | $O(\log n)$ | $O(1)$ |
| `VersionCatalog.add` | $O(\log n)$ comparisons, then $O(n)$ element moves | $O(1)$ amortized |

**Variants:**

- **Ordered input:** `closest_version_in_order` runs a binary search and parses only the dates that it reads. Checking the whole order would cost $O(n)$ and remove the benefit, so the caller has to guarantee it.
- **Many targets:** `closest_versions` sorts once and runs one binary search per target. For a single target, sorting costs more than the linear pass. Sorting starts to pay off when the number of targets is roughly above $\log n$.

**Follow-ups:**

1. **New versions keep arriving:** `VersionCatalog` keeps a sorted list. A lookup is a binary search, and an insert shifts the later elements. The shift is one fast memory move, and releases are rare compared with lookups, so this suits a normal product. A balanced search tree gives $O(\log n)$ for both operations when inserts are frequent.
2. **Never return a later version:** This is a floor search. `latest_on_or_before` finds the first date after the pin and steps back one place, so a release on the pinned day counts. It returns `None` when no version is old enough. The closest version would be wrong here, because in the source example it was released 32 days after the target.
3. **Times and time zones:** I would convert every release to a UTC instant when it is stored and compare instants. The algorithm stays the same. A bare date has no single instant, so the team must first choose which zone defines the day.
4. **Many products at a high request rate:** I would keep one sorted array per product in the memory of each server, because the arrays are small and change rarely. A release would build a new array and swap the reference, so readers would never see a partial update. A durable table keyed by product and release date would hold the source of truth. A short refresh interval would bound how old a server's copy can be.

**Pitfalls:**

- Subtracting dates as numbers such as 20260101 gives wrong distances. That number is 8870 away from 20251231, although the dates are one day apart.
- Treating each month as 30 days fails near month ends and leap days.
- After the binary search, returning the first version on or after the target ignores the one before it. Both neighbors need a check.
- A target before the first version or after the last one has only one neighbor. In Python, index -1 silently reads the last element.
- The tie rule depends on using `<=` in the comparison. A strict `<` returns the later version.
- Date strings in this format sort correctly as text, so text comparison is safe for order. It cannot give a distance.
- `date.fromisoformat` accepts more formats in newer Python versions, so the code checks the shape itself.

**How to say it in the interview:**

1. "I will measure distance in calendar days, and the answer may be before or after the target. Which version should win a tie?"
2. "I will convert each date to a day number, so that distance is a subtraction and the library handles leap years."
3. "For one target and an unsorted list, one pass that keeps the best pair of distance and date takes linear time. I have to read every date, so I cannot do better."
4. "If the list is sorted, only the two neighbors of the target can win. Binary search finds them in logarithmic time."
5. "I will trace the example. The gaps are 365 days before and 32 days after, so I return 2026-05-03."
6. "I will test a tie, an exact match, a target outside the range, a single version and an empty list. If many targets share the list, I will sort it once."
