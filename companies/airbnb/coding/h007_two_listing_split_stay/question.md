# h007: Split stay covered by two listings

**Metadata:** kind: coding. Topic: arrays, hashing and prefix sums. Roles: SWE. Level: untagged. Round: tech screen, phone screen and onsite coding, 45 minutes. Reported: Feb 2026 (last asked), Jan 2026 and Dec 2025. Mentions: 4. Frequency: medium. Difficulty: medium.

**Source:** a reported Airbnb interview (Feb 2026). The source gives the input, the output, the split rule, one worked example, several follow-ups and two wordings of the result. The function names, the error rules, the limits, Examples 2 to 5 and the parts marked as ours come from this bank. The source calls this one of the most reused prompts. It expects a simple first solution in under 10 minutes, then a talk about complexity and at least one follow-up. It pairs the question with the job question (h023) and the menu question (h010).

## Problem

A guest wants to stay for a range of days, and no single home has to host the whole trip. Each listing comes with the days on which it is free. Find every pair of two different listings that can share the stay.

One listing hosts an unbroken block of days that begins on the first requested day. The other listing hosts all the days that are left. Every requested day is hosted by exactly one of the two listings, so the guest moves once. Either listing may be the one that goes first.

The source describes an API endpoint that takes a map from listing name to a list of days, a start date and an end date, all as integers. Write this function:

```python
def split_stay_pairs(
    listings: Mapping[str, Iterable[int]], start: int, end: int, include_full: bool = False
) -> list[tuple[str, str]]
```

`start` and `end` are the first and last requested days, and both are included. Return unordered pairs of listing names, and return each pair once, even when several moving days work.

A listing that is free for the whole range needs no partner. The source calls this a special case and wants you to ask about it. Its own example code leaves out every pair that contains such a listing, and that is the default here. Some interviewers count these pairs, and `include_full=True` does so.

## Examples

Example 1 comes from the source. The others are ours.

**Example 1 (source):**

```text
listings = {"A": [1, 2, 3, 6, 7, 10, 11], "B": [3, 4, 5, 6, 8, 9, 10, 13], "C": [7, 8, 9, 10, 11]}
start = 3, end = 11
result = [("B", "C")]
```

B hosts days 3 to 6, and C hosts days 7 to 11.

**Example 2:**

```text
listings = {"P": [3, 4], "Q": [1, 2]}
start = 1, end = 4
result = [("P", "Q")]
```

Q hosts the first days, but the pair is unordered, so the smaller name comes first.

**Example 3:**

```text
listings = {"P": [1, 2, 3, 4], "Q": [2, 3, 4, 5]}
start = 1, end = 5
result = [("P", "Q")]
```

The guest can move after day 1, 2, 3 or 4. The pair still appears once.

**Example 4:**

```text
listings = {"P": [1, 2, 3, 4], "Q": [1, 2, 3, 4], "R": [4]}
start = 1, end = 4
result = []                                            by default
result = [("P", "Q"), ("P", "R"), ("Q", "R")]          with include_full=True
```

**Example 5:**

```text
listings = {"P": [1, 2], "Q": [4, 5]}
start = 1, end = 5
result = []
```

Nobody can host day 3.

## Constraints

The source states no limits. This bank uses the following ones.

- There are 0 to 20,000 listings, and all lists together hold up to about 1,000,000 days.
- Days are integers of at least 1. The requested range can be as long as 1,000,000,000 days.
- A list of days can be unsorted and can repeat a day.
- The functions that return lists of pairs or triples are called only when the answer holds up to about 1,000,000 entries. The count in Variant 3 can be as large as about 200,000,000.

## Variants

The source reports the first two wordings of the result. The others were written for this bank.

1. **Return the split day too (source):** Write `split_stay_plans(listings, start, end)`. It returns one `(first host, second host, split day)` for each pair of the base problem. The split day is the last day of the first host, and the earliest possible one is returned. Example 1 gives `[("B", "C", 6)]`.
2. **First stay and second stay (source wording, this bank's older main version):** Write `ordered_split_pairs(listings, start, end)`. The first name is the listing that hosts the earlier days, so `(A, B)` and `(B, A)` are different answers. A listing that is free for the whole range may take part. Example 4 gives `[("P", "Q"), ("P", "R"), ("Q", "P"), ("Q", "R")]`.
3. **Count only (ours):** Write `count_split_stay_pairs(listings, start, end, include_full=False)`. It returns the number of pairs of the base problem, and it must stay fast when that number is very large.
4. **No shared free day (ours):** Write `disjoint_split_pairs(listings, start, end)`. It reads "no overlap" more strictly. A pair counts only when no requested day is free in both listings.
5. **All moving days (ours):** Write `handover_days(listings, first, second, start, end)`. It returns, in ascending order, each day that can be the last one hosted by `first`.

## Follow-ups

The first four are reported. The others were written for this bank.

1. Solve the base problem with one integer for each listing and one bit for each requested day. This earns bonus credit. Write `split_stay_pairs_bits(listings, start, end)`, which accepts at most 10,000 requested days. Is it enough that the two listings together are free on every day?
2. What changes with more listings?
   - **Three listings:** Write `split_stay_triples(listings, start, end)`. It returns every set of three different listings that can share the stay, where each one hosts one block of at least one day.
   - **As many different listings as possible:** Write `most_distinct_listings(listings, start, end)`. It returns the largest number of different listings that can host the range together, or `None` when some day is free in no listing.
3. What is the API contract? Give the request, the response, the error cases, and the paging for a large set of listings. The source says that interviewers now ask for this in the short phone screen too.
4. What is the running time of your first solution, and how do you improve it?
5. The guest accepts any number of moves. Write `fewest_stays(listings, start, end)`, which returns the smallest number of consecutive stays that fills the range, or `None` when no plan exists. A listing may host more than one stay.
6. Each listing has a price for each night. How do you find the cheapest split stay?
7. Many guests search the same listings with different ranges, and bookings keep changing the free days. What do you store?
8. Hosts set a minimum number of nights, and the input holds real calendar dates. What changes?
9. A city has millions of listings. How do you serve this in a search page?

The source also suggests three tests: no valid pair, one pair, and a pair with several moving days.

## Assumptions

- **Meaning of no overlap:** The hosted days do not overlap. The two listings may both be free on the same day. Variant 4 covers the stricter reading.
- **Listing that covers everything:** The base problem, Variants 1, 3 and 4, and `split_stay_pairs_bits` leave it out. Only the base function and the count of Variant 3 take `include_full`. With `include_full=True`, they keep it, and the other listing must still host at least one day. `split_stay_triples` keeps such a listing, because the source gives no rule there.
- **Each host gets a day:** Every host takes at least one day, so a range of one day has no pair, and a range of two days has no triple.
- **Touching rule:** The second host starts on the day right after the first host's last day. A gap of even one day is not allowed.
- **Output order:** The source leaves the order open. Here the names inside an unordered pair or triple are ascending, and the list is ascending, with normal string comparison. In Variants 1 and 2 the first host comes first inside an entry, and the list is ascending.
- **Coming back:** In `most_distinct_listings` a listing may host days that are not next to each other, so the guest may return to it.
- **Extra days:** Free days outside the range are ignored, and repeated days count once.
- **Bad input:** A day, `start` or `end` that is not an integer of at least 1 raises `ValueError`, and so does `start > end`. A boolean is not a day. `split_stay_pairs_bits` also raises `ValueError` for more than 10,000 requested days. `handover_days` raises it for an unknown name or for two equal names, and it checks only the days of its two listings.
