# i006: Policy violation record aggregation

**Metadata:** kind coding | topic arrays, hashing and prefix sums | difficulty medium | roles SWE and MLE | level untagged, SDE2 in one report | round phone screen and onsite coding | reported Jun, Sep and Nov 2026 | mentions 4

**Source:** a reported Pinterest interview (Jun, Sep and Nov 2026). One page gives the statement, the variants and notes. One onsite report gives only the task name, the staged format and the closing discussion, so its match to this statement is likely but not confirmed. The source gives no worked examples and no size limits.

## Problem

A trust and safety team keeps a log of policy violations. Each record is a triple `(pinId, policy, date)`. The pin id is an integer, and the policy and the date are strings. The log can hold several records for one pin, and it can hold the same record more than once.

Build a class `ViolationLog(records)` that answers three questions. Every answer counts different pins, so a pin that appears in several matching records still counts once.

1. `unique_pins_for_policy(policy)` returns how many different pins broke the given policy at any time.
2. `unique_pins_in_range(start_date, end_date)` returns how many different pins broke at least one policy in the date range.
3. `unique_pins_per_policy_in_range(start_date, end_date)` returns, for each policy, how many different pins broke it in the date range.

The interviewer leaves the return types and several edge rules open on purpose, and may stay quiet while you decide. Ask about them, or state your choice aloud, before you code.

## Examples

The source gives no examples. All of these are mine. The log has six records:

```
(101, "spam",      "2026-03-01")
(101, "spam",      "2026-03-01")   repeated row
(102, "spam",      "2026-03-02")
(101, "copyright", "2026-03-02")
(103, "copyright", "2026-03-05")
(101, "spam",      "2026-03-05")
```

| Call | Result | Reason |
|---|---|---|
| `unique_pins_for_policy("spam")` | 2 | Pins 101 and 102 broke it. Pin 101 has three spam rows. |
| `unique_pins_for_policy("nudity")` | 0 | No record names this policy. |
| `unique_pins_in_range("2026-03-01", "2026-03-02")` | 2 | Pin 101 broke two policies, and it counts once. |
| `unique_pins_per_policy_in_range("2026-03-01", "2026-03-02")` | `{"spam": 2, "copyright": 1}` | Pin 101 counts once under each policy. |
| `unique_pins_in_range("2026-03-05", "2026-03-05")` | 2 | A range of one day is valid, and both ends count. |
| `unique_pins_in_range("2026-03-03", "2026-03-04")` | 0 | No record is inside. |
| `unique_pins_per_policy_in_range("2026-03-03", "2026-03-04")` | `{}` | No record is inside. |

## Constraints

- The source gives no limits. It calls the input "moderate" for the first version.
- The interviewer may then ask about many date range queries over a large log.
- The code must run. The five-query screen in Variant 1 includes running test cases live.

## Variants

1. **Five timestamp queries:** The input is a list of `[postId, policy, timestamp]` records that is already sorted by timestamp. Build `PostViolationLog(records)` with these methods.
   - `unique_posts_for_policy(policy)` counts the different posts that broke a policy.
   - `policies_for_post(post_id)` returns the policies that one post broke.
   - `unique_posts_at(timestamp)` counts the different posts at one exact timestamp.
   - `unique_posts_in_range(start, end)` counts the different posts in a time range.
   - The last query counts violations by policy in a time range. Ask whether it counts records or different posts. The bank has both readings: `violation_records_per_policy_in_range(start, end)` and `unique_posts_per_policy_in_range(start, end)`.

   A candidate can run out of time here. The first three queries can use up the time that both range queries need.

   My example has the records `[1, "spam", 10]`, `[1, "spam", 10]`, `[2, "spam", 10]`, `[1, "hate", 12]`, `[2, "spam", 15]` and `[3, "hate", 15]`.

   | Call | Result |
   |---|---|
   | `unique_posts_for_policy("spam")` | 2 |
   | `policies_for_post(1)` | `["hate", "spam"]` |
   | `unique_posts_at(10)` | 2 |
   | `unique_posts_at(11)` | 0 |
   | `unique_posts_in_range(11, 15)` | 3 |
   | `violation_records_per_policy_in_range(10, 12)` | `{"spam": 3, "hate": 1}` |
   | `unique_posts_per_policy_in_range(10, 12)` | `{"spam": 2, "hate": 1}` |

2. **Staged onsite:** The interviewer shows one part at a time, and your tests must pass before the next part appears. In one report the coding stopped after three parts, and the rest of the round was discussion. The interviewer liked a small solution that stored only what each part needed.

3. **Many date range queries:** The same three questions arrive many times over one fixed log. Build `ManyQueryViolationLog(records)` with the same methods as `ViolationLog`, and make the range methods cheaper when the range is small.

4. **All ranges known in advance (my addition):** Write `count_unique_pins_for_ranges(records, ranges)`, which returns the answer to question 2 for each range, in the order of the input ranges.

## Follow-ups

1. What does each of the three sets do, and are they ever compared with each other?
2. How would you optimize further, for example for many date range queries?
3. Suppose this code reached you as a pull request. What would you ask the author to add?
4. How do these stored layouts compare in memory: policy to pins, date to records, and date to policy to pins?

## Assumptions

- **Return types:** Queries 1 and 2 return an integer. Query 3 returns a dictionary from policy to count.
- **Range ends:** Both ends belong to the range. A range with equal ends covers that one day or timestamp.
- **Reversed range:** A start after the end raises `ValueError`, because it is almost surely a caller mistake.
- **A pin with two policies:** It counts once in query 2, and once under each policy in query 3.
- **Empty results:** Counts are 0, the dictionary is empty, and `policies_for_post` returns an empty list. A policy with no match in the range is left out of the dictionary.
- **Unknown policy or post:** The answer is 0 or an empty list, and it is not an error.
- **Record shape:** A record is a list or a tuple with exactly three fields. Any other shape raises `ValueError`.
- **Policy names:** The match is exact and case-sensitive. An empty name or a value that is not a string raises `ValueError`.
- **Dates:** A date is a real calendar day written as `YYYY-MM-DD` with ASCII digits. Any other form raises `ValueError`. Records of the base problem may arrive in any order.
- **Ids and timestamps:** Any integer is valid, including zero and negative values. A value of another type, such as `True`, raises `ValueError`.
- **Timestamp order:** The five-query variant raises `ValueError` when the timestamps decrease. Equal timestamps are fine.
- **Record counts:** In the record reading of the last query, every row counts, including an exact repeat.
- **Order of policies for a post:** The list is in alphabetical order, so tests are stable.
- **Fixed log:** The log does not change after construction, and later edits to the caller's list have no effect.
