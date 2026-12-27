# d015: Open restaurants within range of a city

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** new grad | **Round:** interactive coding round, reported as a phone screen | **Reported month:** Aug 2026 | **Mentions:** 1 | **Difficulty:** untagged

The source is a reported DoorDash interview (Aug 2026). The candidate's own report is one short paragraph. The function signature and the three supplied calls come from a written-up version of the question on the same page, and the report does not confirm those names. The real round also gave out a PDF with an example, which was not available here.

## Problem

An app wants to show the restaurants that can serve a customer right now. You get a list of `Restaurant` objects, a target `City` and a range. Return each restaurant that passes both of these checks:

1. The restaurant is open at this moment.
2. The restaurant's city is within the given range of the target city.

The result keeps the order of the input list.

The interviewer supplies the `City` and `Restaurant` classes. You do not write distance math or opening hours. You use only these calls:

- `restaurant.is_open()` returns a `bool`.
- `restaurant.city` gives the restaurant's `City`.
- `target_city.is_within_range(other_city, range)` returns a `bool`.

Either check may be a slow call to a remote service. Some records may be incomplete, and a call may fail.

**Base problem:** Write this function.

- `find_eligible_restaurants(restaurants, target_city, range)` returns a list. It leaves out any record that it cannot verify. If `restaurants` or `target_city` is `None`, it returns an empty list.

**Extra parts (ours, built from the source's discussion points):** Write these functions after the base works.

- `find_eligible_with_report(restaurants, target_city, range)` returns an `EligibilityReport(eligible, failures)`. Each unverified record gives one `Failure(index, reason)`.
- `remove_repeated_restaurants(restaurants, record_key)` keeps only the first record for each key.
- `find_eligible_concurrently(restaurants, target_city, range, max_workers=16, city_key=None, deadline_seconds=None)` returns an `EligibilityReport` and is meant for slow checks.

The reasons are the constants `MISSING_RECORD`, `MISSING_CITY`, `OPEN_CHECK_FAILED`, `RANGE_CHECK_FAILED` and `DEADLINE_PASSED`.

## Examples

The source shows no examples, because its test panel was closed. All examples below are ours. They place each city on a line, and the stand-in `City` class counts a distance equal to the range as within range.

**Example 1 (ours):** The target is Home at position 0, and the range is 10.

```text
A: city at 10, open
B: city at 3,  closed
C: city at 11, open
D: city at 3,  open
E: city at 0,  open
result = [A, D, E]
```

**Example 2 (ours):** Some records cannot be verified. The target and range are the same.

```text
index 0  A: city at 3, open
index 1  None
index 2  B: city is None
index 3  C: city at 3, is_open() raises TimeoutError
index 4  D: city at 4, the range check raises ConnectionError
index 5  E: city at 3, open
result   = [A, E]
failures = [(1, missing_record), (2, missing_city),
            (3, open_check_failed), (4, range_check_failed)]
```

**Example 3 (ours):** The same record appears twice, and both records are eligible.

```text
input  = [A, B, A]
result = [A, B, A]
after remove_repeated_restaurants by name, the input is [A, B]
```

## Constraints

- There are at most $10^5$ restaurants. This limit comes from the source.
- Each check may be remote and slow. This also comes from the source.
- Make at most two remote calls per restaurant. Once one check has answered `False` for a restaurant, do not make the other one for it.
- `TimeoutError` and `ConnectionError` mean that a service did not answer. Every other exception must reach the caller.
- The two functions that return a report raise `ValueError` when `target_city` is `None`.
- `find_eligible_concurrently` never has more than `max_workers` checks in flight. Cities with equal `city_key(city)` values share one range check. Without `city_key`, only the same `City` object shares one.
- `max_workers` is a positive `int`. `deadline_seconds` is `None` or a finite `int` or `float` above 0, and a very large value is allowed. Anything else raises `ValueError`.
- After `deadline_seconds`, the function returns what it has. Every record that still lacks an answer is a failure with the reason `DEADLINE_PASSED`.

## Variants

The source shows no separate variants. These three are ours, and each one turns a discussion point into code.

1. **Report the failures:** The caller must be able to tell "nothing is open" from "the service is down".
2. **Repeated records:** The feed can hold the same restaurant more than once, and the caller wants one copy.
3. **Slow checks:** Lower the total waiting time without flooding the services, and keep the order.

## Follow-ups

1. (From the source) How do you handle empty input, a missing city, an API error or timeout, and repeated records?
2. (From the source) How do you lower the latency?
3. (Ours) Which of the two checks should run first?
4. (Ours) When is it wrong to leave out a restaurant silently after an error? Would you retry?
5. (Ours) How would you redesign this if every customer request ran this search over $10^5$ restaurants?
6. (Ours) How do you test code that calls services you do not own?

## Assumptions

1. **Boundary:** The supplied `is_within_range` decides whether a distance equal to the range counts. Our function trusts its answer. The stand-in class in the tests counts it as within range.
2. **Range value:** The unit is unknown, so the range is passed on unchanged. A range of 0 is valid. A negative range is also passed on, and the supplied class decides what it means.
3. **Call direction:** The call is made on the target city, and the restaurant's city is the argument.
4. **Missing data:** A `None` record or a `None` city is left out. A city that cannot be read because of a service error counts as missing.
5. **Failed calls:** A record is left out when a check raises `TimeoutError` or `ConnectionError`. The code does not retry.
6. **Missing target:** The base function returns an empty list, as the source does. The report functions raise `ValueError`, because their purpose is to show problems.
7. **Repeated records:** The search functions keep repeats. Removing them is a separate step, because only the caller knows what makes two records the same.
8. **Repeat rule:** The first record for a key wins, even if a later copy is better. A `None` record or a `None` key is kept. Keys such as 0 and the empty string are real keys.
9. **Overlapping reasons:** A record may have one check that fails and one that answers `False`. Such a record is never eligible. It may or may not appear in the failures, and this depends on which check ran first.
10. **Order:** Eligible restaurants follow the input order, and failures are sorted by index.
11. **Time of the answer:** "Open now" means open when the call is made. Two restaurants can be checked at slightly different moments.
12. **Threads:** The supplied objects are safe to call from several threads. Reading `restaurant.city` is a fast local step.
13. **Other iterables:** Any iterable works as input, and the input is never changed.
