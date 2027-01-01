# s025: Largest valid team from overlapping work shifts

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** not tagged (the round is for new graduates) | **Round:** Core AI new graduate online assessment | **Reported month:** Nov 2026 | **Difficulty:** medium | **Mentions:** 1 (the page is labeled as a single report)

**Source:** a reported Microsoft interview (Nov 2026). The page gives the full statement: the signature, the limits and three examples. It lists no variants and no follow-ups, so those parts are mine, and so are the other function names.

## Problem

A company has `n` employees, numbered from 0, and each one works a single shift. The lists `startTime` and `endTime` hold the first and the last moment of each shift, and both moments belong to it. The text below also calls a shift a window. A team is valid when at least one of its members, called the core here, has a shift that overlaps the shift of every other member. Return the number of people in the largest valid team.

Two members who are not the core do not need to overlap each other. The core counts as a member of the team. Two shifts that meet at a single moment do overlap, because the endpoints are inclusive.

The report asks for `getMaximumTeamSize(startTime, endTime)`, which takes two parallel lists and returns an integer. Write these functions:

| Function | Purpose |
|---|---|
| `getMaximumTeamSize(startTime, endTime)` | the base problem, with the reported name |
| `largest_team(start_times, end_times)` | variant 1 |
| `largest_team_size_min_shared(start_times, end_times, min_shared)` | variant 2 |
| `largest_common_moment_team_size(start_times, end_times)` | variant 3 |

## Examples

The first three rows come from the source, and the rows below them are mine. The tests check each one.

| Name | `startTime` | `endTime` | `getMaximumTeamSize` | Reason |
|---|---|---|---|---|
| Source 1 | `[1, 6, 4, 3, 1]` | `[2, 7, 5, 8, 2]` | 3 | The shift `[3, 8]` contains `[4, 5]` and `[6, 7]`. Both copies of `[1, 2]` end before it starts. |
| Source 2 | `[2, 5, 6, 8]` | `[5, 6, 10, 9]` | 3 | The shift `[5, 6]` touches `[2, 5]` at time 5 and `[6, 10]` at time 6. It misses `[8, 9]`. |
| Source 3 | `[1, 2, 8, 8, 10]` | `[4, 8, 12, 9, 11]` | 4 | The shift `[2, 8]` meets `[1, 4]`, `[8, 12]` and `[8, 9]`, but it ends before `[10, 11]` starts. A team of 5 has no possible core. |
| Chain | `[1, 3, 6, 10]` | `[4, 7, 11, 13]` | 3 | Employee 1 overlaps employees 0 and 2, although 0 and 2 never meet. |
| Touching | `[1, 3, 5]` | `[3, 5, 8]` | 3 | Employee 1 meets employee 0 at time 3 and employee 2 at time 5. |
| Long day | `[1, 1, 4, 7, 10]` | `[20, 2, 5, 8, 11]` | 5 | Employee 0 overlaps everybody. |
| Apart | `[1, 4, 7]` | `[2, 5, 8]` | 1 | No two windows overlap, so a team is one person. |
| Nobody | `[]` | `[]` | 0 | There is no employee. |

## Constraints

The source gives the first two limits.

- `1 <= n <= 200,000`, and both lists have length `n`.
- `1 <= startTime[i] <= endTime[i] <= 1,000,000,000`. Every time in the examples is an integer, and I take that as a rule.
- The solution must finish within a few seconds at the largest `n`. The source gives no time limit, so this one is mine.

The functions in this entry also accept an empty list, zero, negative times and larger times. That wider input is mine, and the assessment does not promise or need it.

## Variants

The source lists no variants. These three are mine.

1. **Name the team:** `largest_team` returns a pair. The first item is the index of the core employee, and the second is the ascending list of all member indices, core included. When several cores reach the largest size, choose the smallest core index. Return `None` when there is no employee. The chain example gives `(1, [0, 1, 2])`.
2. **Minimum shared time:** `largest_team_size_min_shared` asks the core to share at least `min_shared` units of time with every other member. For starts `[0, 8, 9, 2]` and ends `[10, 14, 20, 5]`, the answers for `min_shared` equal to 0, 2, 3 and 12 are 4, 3, 2 and 1. The touching example gives 1 when `min_shared` is 1.
3. **One common moment:** `largest_common_moment_team_size` asks for one moment at which every member is in the office. The chain, touching, long day and apart examples give 2, 2, 2 and 1. The three source examples give 2, 2 and 3.

## Follow-ups

The source lists no follow-ups. These are mine.

1. How does the base answer compare with the answer to variant 3?
2. What changes when all times are small integers, such as minutes of one day?
3. What changes when every pair of members must overlap?
4. New employees arrive one at a time. How do you report the team size for one given core, and how do you report the largest team, after each arrival?
5. The employee list does not fit in memory. What do you do?

## Assumptions

- **Touching windows:** The source says that shifts with a shared endpoint overlap, so `[1, 3]` and `[3, 5]` overlap. Setting `min_shared` to 1 in variant 2 gives the other rule for integer times.
- **Zero-length windows:** A window such as `[4, 4]` is legal and covers one moment. It overlaps `[4, 9]` and `[2, 6]` in the base problem. It shares 0 units of time with each window that it overlaps.
- **Meaning of a team:** The source says that only one member must overlap all the others, and that the others need not overlap each other. Its examples count the core as a member. Variant 3 is a different question.
- **Times outside the limits:** The code does not reject a time below 1 or above 1,000,000,000, because nothing in the method depends on those limits.
- **Team of one:** One person is a valid team, because there is no other member to check. This holds in variant 2 even when that person's window is shorter than `min_shared`.
- **No employee:** The reported limits rule this case out. Here the size is 0, and `largest_team` returns `None`.
- **Duplicate windows:** Employees with equal windows are different people, and each one counts.
- **Bad input:** The functions raise `ValueError` for lists of different lengths, a time that is not an integer (a Boolean included), a start after its end, or a `min_shared` that is negative or not an integer.
