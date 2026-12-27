# m129: Average watch time per user for AI and non-AI content

**Kind:** coding. **Topic:** arrays, hashing and prefix sums. **Roles:** Data Engineer. **Level:** not stated. **Round:** onsite. **Reported month:** Dec 2026. **Mentions:** 1. This is a reported Meta interview (Dec 2026).

## Problem

You receive two inputs.

- A list of view events. Each event is `(user_id, timestamp, content_id, duration)`, and the duration is in milliseconds.
- A flag for each `content_id` that says whether the content is AI-generated.

Return a dictionary with the keys `ai_content` and `non_ai_content`. Each value is the average total watch time per user for that kind of content.

1. Remove invalid events first. An event is invalid when its duration is negative, `NA` or blank, or above 200000. The durations 0 and 200000 are valid.
2. For each user, sum the durations on AI content and on non-AI content separately.
3. For each category, take the mean of those sums over the users who have at least one valid event in that category. The value is 0.00 when no user qualifies.

**Text form, input:** A line `N`, then `N` lines `user_id timestamp content_id duration`, where `NA` marks a missing duration. Then a line `M`, then `M` lines `content_id true` or `content_id false`.

**Text form, output:** Two lines with two decimals each: `ai_content: X` and `non_ai_content: Y`.

**Signatures for practice (my choice):**

- `average_watch_time(events, flags)` returns the dictionary with unrounded numbers. `events` is an iterable of 4-tuples, and `flags` maps `content_id` to `True` or `False`.
- `report_from_text(text)` reads the text form and returns the two output lines joined by a newline.

## Examples

**Example 1 (from the source):**

```
6
u1 1 c1 1000
u1 2 c2 3000
u2 3 c1 2000
u2 4 c2 5000
u3 5 c2 4000
u3 6 c1 1000
2
c1 true
c2 false
```

Output:

```
ai_content: 1333.33
non_ai_content: 4000.00
```

**Example 2 (mine):** It exercises the cleaning rules.

```
6
u1 1 c1 0
u2 2 c1 200000
u3 3 c1 200001
u4 4 c1 -1
u5 5 c1 NA
u1 6 c2 NA
1
c1 true
```

Output:

```
ai_content: 100000.00
non_ai_content: 0.00
```

The flag list has no entry for `c2`. The only `c2` event is invalid anyway.

## Constraints

- $1 \le N \le 10^6$
- $M \le 10^5$

## Variants

The source shows no variants.

## Follow-ups

The source shows no follow-ups. The ones below are my own practice questions.

1. What changes if the average is taken over every active user, including users who never watched that category? (`average_watch_time_all_users(events, flags)`)
2. The events arrive split across several machines. How do you get the same answer? (`tally_watch_time`, `combine_tallies`, `averages`)
3. How would you write this in SQL? (`sql_average_watch_time(events, flags)`)
4. What do you do when the events do not fit in memory?

## Assumptions

- **Source coverage:** The full statement, one example and the constraints were available. The source gave no hint and no solution.
- **Content with no flag:** The source does not say. The event is skipped, and it does not make its user count in either category.
- **Rounding:** The source does not state a tie rule. The text report rounds halves up, so an exact 0.125 prints as `0.13`.
- **Zero duration:** A valid event of 0 ms makes its user count in that category.
- **Qualification:** A user qualifies for a category by having one valid event there, whatever the sum is.
- **Duplicates:** Two identical events both count. The timestamp is not used.
- **Duration types:** A duration may be an integer, `None`, or a string. `None`, `NA` and a blank string are missing. A string of ASCII digits with an optional leading minus sign is a number.
- **Malformed durations:** Any other value, such as `abc`, `1.5`, `+5`, `na`, a float or a boolean, raises `ValueError`.
- **Flags:** A flag that is not a boolean raises `ValueError`. In the text form, only `true` and `false` are accepted, and two different flags for one id raise `ValueError`.
- **Text form:** A view line with only three fields has a blank duration. A wrong line count or field count raises `ValueError`. $N = 0$ is accepted and gives two zeros.
