# s025: Largest valid team from overlapping work shifts

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** not tagged (the round is for new graduates) | **Round:** Core AI new graduate online assessment | **Reported month:** not stated | **Difficulty:** medium | **Mentions:** 1

**Source:** a reported Microsoft interview (month not stated). Only a short listing summary was available, and it was cut off where the function signature began. The summary gives the task, the inclusive endpoints and the upper limits. The function names, examples, variants and follow-ups are mine.

## Problem

There are `n` employees. Employee `i` works one shift from `start_times[i]` to `end_times[i]`, and both endpoints belong to the shift. The text below also calls a shift a window. A team is valid when at least one of its members, called the core here, has a shift that overlaps the shift of every other member. Return the number of people in the largest valid team.

Two members who are not the core do not need to overlap each other. The core counts as a member of the team. Two shifts that meet at a single moment do overlap, because the endpoints are inclusive.

Write these functions:

| Function | Purpose |
|---|---|
| `largest_team_size(start_times, end_times)` | the base problem |
| `largest_team(start_times, end_times)` | variant 1 |
| `largest_team_size_min_shared(start_times, end_times, min_shared)` | variant 2 |
| `largest_common_moment_team_size(start_times, end_times)` | variant 3 |

## Examples

The source shows no examples. All of these are mine, and the tests check each one.

| Name | `start_times` | `end_times` | `largest_team_size` | Reason |
|---|---|---|---|---|
| Chain | `[1, 3, 6, 10]` | `[4, 7, 11, 13]` | 3 | Employee 1 overlaps employees 0 and 2, although 0 and 2 never meet. |
| Touching | `[1, 3, 5]` | `[3, 5, 8]` | 3 | Employee 1 meets employee 0 at time 3 and employee 2 at time 5. |
| Long day | `[0, 1, 4, 7, 10]` | `[20, 2, 5, 8, 11]` | 5 | Employee 0 overlaps everybody. |
| Apart | `[1, 4, 7]` | `[2, 5, 8]` | 1 | No two windows overlap, so a team is one person. |
| Nobody | `[]` | `[]` | 0 | There is no employee. |

## Constraints

The source states the two upper limits. The other rules are my choice for practice.

- `n` is at most 200,000 (source), and it may be 0 (mine). Both lists have the same length.
- Each time is at most 1,000,000,000 (source). Times are integers, and they may be negative (mine).
- `start_times[i] <= end_times[i]` for every employee (mine).
- The solution must finish within a few seconds at the largest `n` (mine).

## Variants

The source lists no variants. These three are mine.

1. **Name the team:** `largest_team` returns a pair. The first item is the index of the core employee, and the second is the ascending list of all member indices, core included. When several cores reach the largest size, choose the smallest core index. Return `None` when there is no employee. The chain example gives `(1, [0, 1, 2])`.
2. **Minimum shared time:** `largest_team_size_min_shared` asks the core to share at least `min_shared` units of time with every other member. For starts `[0, 8, 9, 2]` and ends `[10, 14, 20, 5]`, the answers for `min_shared` equal to 0, 2, 3 and 12 are 4, 3, 2 and 1. The touching example gives 1 when `min_shared` is 1.
3. **One common moment:** `largest_common_moment_team_size` asks for one moment at which every member is in the office. The chain, touching, long day and apart examples give 2, 2, 2 and 1.

## Follow-ups

The source lists no follow-ups. These are mine.

1. How does the base answer compare with the answer to variant 3?
2. What changes when all times are small integers, such as minutes of one day?
3. What changes when every pair of members must overlap?
4. New employees arrive one at a time. How do you report the team size for one given core, and how do you report the largest team, after each arrival?
5. The employee list does not fit in memory. What do you do?

## Assumptions

- **Touching windows:** The source says that endpoints are inclusive, so `[1, 3]` and `[3, 5]` overlap. Setting `min_shared` to 1 in variant 2 gives the other rule for integer times.
- **Zero-length windows:** A window such as `[4, 4]` is legal and covers one moment. It overlaps `[4, 9]` and `[2, 6]` in the base problem. It shares 0 units of time with each window that it overlaps.
- **Meaning of a team:** The source also gives an equivalent form: take the largest value, over all shifts, of 1 plus the number of other shifts that overlap it. The core therefore counts, and the other members are free of each other. Variant 3 is a different question.
- **Signature:** The source signature was cut off, so I chose two parallel lists. A list of pairs would change only how the input is read.
- **Large times:** The code does not reject a time above the source limit, because nothing in the method depends on it.
- **Team of one:** One person is a valid team, because there is no other member to check. This holds in variant 2 even when that person's window is shorter than `min_shared`.
- **No employee:** The size is 0, and `largest_team` returns `None`.
- **Duplicate windows:** Employees with equal windows are different people, and each one counts.
- **Bad input:** The functions raise `ValueError` for lists of different lengths, a time that is not an integer (a Boolean included), a start after its end, or a `min_shared` that is negative or not an integer.
- **Cut-off text:** The end of the source summary is missing, so it may have held a rule that this entry does not cover.
