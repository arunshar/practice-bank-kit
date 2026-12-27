# a096: Version with the closest release date

**Kind:** coding | **Topic:** binary search on index and on answer | **Roles:** SWE | **Level:** not stated | **Round:** coding, 45 minutes (the stage is not stated) | **Reported:** month not stated | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Amazon interview (month not stated). Only a short summary with one example was available. The interface, the limits, the variants, the follow-ups and everything in `solution.md` were written for this bank.

## Problem

A product names each version by its release date, such as `2025-04-01`. You receive one target date and the list of dates on which versions were released.

Find the release that is the fewest days away from the target, and return its date. That release can fall before the target, after it, or on the same day.

```python
def closest_version(target: str, versions: Sequence[str]) -> str: ...
```

## Examples

**From the source:**

```text
target:   2026-04-01
versions: 2023-04-01, 2025-04-01, 2026-05-03
result:   2026-05-03
```

The distances are 1096, 365 and 32 days, so the last version wins. The source gives only the result, and the distances were computed for this bank.

**Written for this bank:**

```text
target:   2026-01-01
versions: 2026-01-20, 2025-12-31
result:   2025-12-31
```

The distances are 19 days and 1 day.

```text
target:   2024-02-29
versions: 2024-03-01, 2024-02-27
result:   2024-03-01
```

The distances are 1 day and 2 days.

## Constraints

The source states no limits. This entry uses the following ones.

- The list holds between 1 and 100,000 dates, in any order, and it may repeat a date.
- Every date is a string in the form `YYYY-MM-DD`.
- The source does not say what to return on a tie or for an empty list. Ask the interviewer about both.

## Variants

The source shows no variants. These were written for this bank.

1. **Ordered input:** The list is already in ascending order. Write `closest_version_in_order(target, versions)`.
2. **Many targets:** The same list serves many targets. Write `closest_versions(targets, versions)`, which returns one answer per target in the order of the targets.

## Follow-ups

The source shows no follow-ups. These were written for this bank.

1. New versions are released while queries keep arriving. Design a `VersionCatalog` with `add` and `closest`.
2. A client pins a date and must never receive a version released after it. Add `latest_on_or_before` to the catalog.
3. How would the answer change if the releases had times and time zones?
4. How would you serve this lookup for many products at a high request rate?

## Assumptions

- **Distance:** The distance between two dates is the absolute number of calendar days between them.
- **Tie rule:** When an earlier and a later version are equally close, the earlier version is returned. It already existed on the target date.
- **Exact match:** A version released on the target date has distance 0, so it is the answer.
- **Return value:** The function returns the date string itself, because the example does. Repeated dates give the same string, so they need no further rule.
- **Empty list:** There is no valid answer, so the function raises `ValueError`. An empty list of targets returns an empty list when versions exist.
- **Date format:** A date has four, two and two ASCII digits joined by hyphens, and it must exist in the calendar. Years run from 0001 to 9999. Anything else raises `ValueError`.
- **Ordered input:** The caller promises ascending order, and repeats are allowed. The function does not check the whole list, so its answer for an unordered list is unspecified. It raises `ValueError` for a malformed date only when it reads that date.
- **Catalog:** Adding a date that is already present changes nothing. An empty catalog may be created, but `closest` raises `ValueError` until a version exists.
- **Pinned lookup:** A version released on the pinned date is allowed. The method returns `None` when every version is later than that date.
