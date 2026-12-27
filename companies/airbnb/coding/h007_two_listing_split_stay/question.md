# h007: Split stay covered by two listings

**Metadata:** kind: coding. Topic: arrays, hashing and prefix sums. Roles: SWE. Level: untagged. Round: 45 minutes, stage not shown. Reported month: not shown, before May 2026. Mentions: 4.

**Source:** a reported Airbnb interview (month not shown, before May 2026). Only a short summary was available. The summary gives the task, and it shows no example, constraint or follow-up. The function signatures, examples, constraints, variants and follow-ups below were written for this bank.

## Problem

A guest wants to stay for a range of days, and no single home has to host the whole trip. Each listing comes with the days on which it is free. Find every pair of two different listings that can share the stay.

The first listing hosts an unbroken block of days that begins on the first requested day. The second listing hosts all the days that are left. Every requested day is hosted by exactly one of the two listings, so the guest moves once.

Write this function:

```python
def split_stay_pairs(
    availability: Mapping[str, Iterable[int]], start: int, end: int
) -> list[tuple[str, str]]
```

`availability` maps a listing id to its free days. `start` and `end` are the first and last requested days, and both are included. Each answer is a tuple `(first host, second host)`.

## Examples

These examples are not from the source.

**Example 1:**

```text
availability = {"A": [2, 3, 5, 8], "B": [4, 5, 6, 7, 9], "C": [8, 9, 10]}
start = 4, end = 10
result = [("B", "C")]
```

B hosts days 4 to 7, and C hosts days 8 to 10.

**Example 2:**

```text
availability = {"P": [1, 2, 3, 4], "Q": [1, 2, 3, 4]}
start = 1, end = 4
result = [("P", "Q"), ("Q", "P")]
```

Either listing can go first, so both directions are answers.

**Example 3:**

```text
availability = {"P": [1, 2], "Q": [4, 5]}
start = 1, end = 5
result = []
```

Nobody can host day 3.

## Constraints

The source states no constraints. This bank uses the following ones.

- There are 0 to 20,000 listings, and all lists together hold up to about 1,000,000 days.
- Days are integers of at least 1. The requested range can be as long as 1,000,000,000 days.
- A list of days can be unsorted and can repeat a day.
- `split_stay_pairs` and `disjoint_split_pairs` are called only when the answer holds up to about 1,000,000 pairs. The count in Variant 1 can be as large as about 400,000,000.

## Variants

The source shows no variants. These are likely ones, written for this bank.

1. **Count only:** Write `count_split_stay_pairs(availability, start, end)`. It returns the number of pairs, and it must stay fast when that number is very large.
2. **No shared free day:** Write `disjoint_split_pairs(availability, start, end)`. It reads "no overlap" more strictly. A pair counts only when no requested day is free in both listings.
3. **Moving days:** Write `handover_days(availability, first, second, start, end)`. It returns, in ascending order, each day that can be the last one hosted by `first`.

## Follow-ups

The source shows no follow-ups. These are likely ones, written for this bank.

1. The guest accepts any number of moves. Write `fewest_stays(availability, start, end)`, which returns the smallest number of consecutive stays that fills the range, or `None` when no plan exists. A listing may host more than one stay.
2. Each listing has a price for each night. How do you find the cheapest split stay?
3. Many guests search the same listings with different ranges, and bookings keep changing the free days. What do you store?
4. Hosts set a minimum number of nights, and the input holds real calendar dates. What changes?
5. A city has millions of listings. How do you serve this in a search page?

## Assumptions

- **Direction:** `(A, B)` and `(B, A)` are different answers, because the first id is the listing that hosts the earlier days. Both appear when both work.
- **Meaning of no overlap:** The hosted days do not overlap. The two listings may both be free on the same day. Variant 2 covers the stricter reading.
- **Listing that covers everything:** It may appear in a pair, because it can host only part of the range. The other listing must still host at least one day.
- **Each host gets a day:** Both hosts take at least one day, so a range of one day has no pair.
- **Touching rule:** The second host starts on the day right after the first host's last day. A gap of even one day is not allowed.
- **Output order:** Pairs are sorted by the first id and then by the second id, with normal string comparison. Each pair appears once.
- **Extra days:** Free days outside the range are ignored, and repeated days count once.
- **Bad input:** A day, `start` or `end` that is not an integer of at least 1 raises `ValueError`, and so does `start > end`. A boolean is not a day. `handover_days` also raises `ValueError` for an unknown id or for two equal ids, and it checks only the days of its two listings.
