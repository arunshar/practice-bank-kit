# s070: Most visited position on a numbered track

- **Kind:** coding
- **Topic:** arrays, hashing and prefix sums
- **Roles:** Software Engineer
- **Level:** new graduate
- **Round:** online assessment on HackerRank with two problems, where this was the second and s069 was the first
- **Reported month:** Sep 2026
- **Mentions:** 1
- **Difficulty:** untagged
- **Source:** a reported Microsoft interview (Sep 2026). A full problem statement was available.

## Problem

The positions on a straight track are numbered from 1 to `n`. A runner receives a list `sprints` of `k` positions and makes one run for each neighboring pair in the list. Run number `i` starts at `sprints[i]` and ends at `sprints[i + 1]`.

A run gives one visit to its start, one visit to its end, and one visit to every position between them. The runner may move up or down the track, and the direction does not change which positions are visited.

Add up the visits from all runs. Return the position that has the most visits. When several positions share the highest total, return the smallest of them.

The assessment reads two lines from standard input. The first line holds `n` and `k`, and the second line holds the `k` values of `sprints`. The program prints one integer.

Implement these functions:

- `most_visited(n, sprints)` returns the answer as an integer.
- `answer_from_text(text)` takes the whole input as one string and returns the same answer.

## Examples

This example comes from the source:

| n | sprints | answer | reason |
|---|---|---|---|
| 5 | [2, 4, 1, 3] | 2 | The runs cover [2, 4], [1, 4] and [1, 3]. Positions 2 and 3 have three visits each, and 2 is smaller. |

The rule for one value is also from the source: with `k = 1` there are no runs, every total is zero, and the answer is 1.

These examples are mine:

| n | sprints | answer | reason |
|---|---|---|---|
| 5 | [4] | 1 | There are no runs, so all five positions tie at zero visits. |
| 5 | [5, 3] | 3 | Positions 3, 4 and 5 have one visit each. |
| 6 | [1, 3, 5] | 3 | Position 3 ends one run and starts the next, so it has two visits. |
| 4 | [3, 3] | 3 | A run from 3 to 3 visits position 3 once. |

## Constraints

- `1 <= n <= 200000`
- `1 <= k <= 200000`, where `k` is the length of `sprints`
- `1 <= sprints[i] <= n`

## Variants

The source shows no variants. I added these two for practice:

1. **Very long track:** `n` can be as large as $10^{18}$, while `k` stays at most 200000. Implement `most_visited_long_track(n, sprints)` with the same rules and the same answer.
2. **One unbroken trip:** the runs form one continuous trip, so a stop between two runs counts as one visit and not two. The first position of the trip counts once. A run from a position to itself adds no visit after the trip has begun. Implement `most_visited_single_trip(n, sprints)`. For `n = 3` and `sprints = [1, 3, 1, 3]` the totals are 2, 3 and 2, so the answer is 2. The base rules give 1 on the same input.

## Follow-ups

The source shows no follow-ups. I added these for practice:

1. Runs arrive one at a time, and the current answer is needed after each run. How would you support that?
2. The track is a circle, and the runner always moves toward higher numbers, passing from `n` to 1. What changes?
3. How large can a visit total become, and does it fit in a 32-bit integer?

## Assumptions

- **Tie rule:** the smallest position with the highest total wins. The source states this.
- **Shared stops:** in the base problem, the end of one run and the start of the next are separate visits. The source states that every run includes both ends, and its example agrees.
- **Zero-length run:** two equal neighbors make a run that visits that one position once. The source does not mention this case, and I follow the rule for ranges.
- **One value:** no run happens, so the answer is 1 for any `sprints[0]`. I keep this rule in both variants, including the unbroken trip.
- **Empty list:** `k` is at least 1, so an empty `sprints` raises `ValueError`.
- **Bad values:** a value that is not an integer, or lies outside 1 to `n`, raises `ValueError`. The same holds for `n` below 1. Booleans are rejected too.
- **Upper limits:** the code does not reject inputs above 200000, because the limits only describe the size of the tests.
- **Text input:** any whitespace may separate the numbers. Every token must use only the ten ASCII digits, and the number of values must equal `k`. Otherwise `answer_from_text` raises `ValueError`.
