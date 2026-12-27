# c044: Largest team that overlaps one core member

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** campus | **Round:** online assessment on HackerRank, 75 min in total | **Reported month:** Dec 2025 | **Mentions:** 1

**Source:** a reported Citadel interview (Dec 2025). A full question page was available. It gives the task, the names of the two input lists, one example and a note on speed. The function names, the other examples, the size limits, the variants and the follow-ups are mine.

## Problem

A company has `n` employees. Employee `i` is in the office from `start_times[i]` to `end_times[i]`. A valid team contains at least one core employee, and the core employee's window overlaps the window of every other team member. Return the number of people in the largest valid team.

The source calls the two input lists `startTime` and `endTime`. This bank writes them as `start_times` and `end_times`.

Two members who are not the core do not need to overlap each other. The core employee counts as a member of the team. Two windows that meet at a single moment do overlap.

Write these functions:

| Function | Purpose |
|---|---|
| `largest_team_size(start_times, end_times)` | the base problem |
| `largest_team(start_times, end_times)` | variant 1 |
| `largest_team_size_min_shared(start_times, end_times, min_shared)` | variant 2 |
| `largest_common_moment_team_size(start_times, end_times)` | variant 3 |

## Examples

The first row comes from the source. The other rows are mine, and the tests check every row.

| Name | `start_times` | `end_times` | `largest_team_size` | Reason |
|---|---|---|---|---|
| Source | `[2, 5, 6, 8]` | `[5, 6, 10, 9]` | 3 | Employee 1 meets employee 0 at time 5 and employee 2 at time 6. |
| Chain | `[1, 3, 6, 10]` | `[4, 7, 11, 13]` | 3 | Employee 1 overlaps employees 0 and 2, although 0 and 2 never meet. |
| Touching | `[1, 3, 5]` | `[3, 5, 8]` | 3 | Employee 1 meets employee 0 at time 3 and employee 2 at time 5. |
| Long day | `[0, 1, 4, 7, 10]` | `[20, 2, 5, 8, 11]` | 5 | Employee 0 overlaps everybody. |
| Apart | `[1, 4, 7]` | `[2, 5, 8]` | 1 | No two windows overlap, so a team is one person. |
| Nobody | `[]` | `[]` | 0 | There is no employee. |

## Constraints

The source says that an $O(n^2)$ solution runs out of time on the hidden tests. It gives no limits on `n` or on the times. These limits are my choice for practice.

- `n` is between 0 and 200,000, and both lists have the same length.
- Times are integers. They may be negative or very large.
- `start_times[i] <= end_times[i]` for every employee.
- The solution must finish within a few seconds at the largest `n`.

## Variants

The source lists no variants. These three are mine.

1. **Name the team:** `largest_team` returns a pair. The first item is the index of the core employee, and the second is the ascending list of all member indices, core included. When several cores reach the largest size, choose the smallest core index. Return `None` when there is no employee. The chain example gives `(1, [0, 1, 2])`.
2. **Minimum shared time:** `largest_team_size_min_shared` asks the core to share at least `min_shared` units of time with every other member. For starts `[0, 8, 9, 2]` and ends `[10, 14, 20, 5]`, the answers for `min_shared` equal to 0, 2, 3 and 12 are 4, 3, 2 and 1. The touching example gives 1 when `min_shared` is 1.
3. **One common moment:** `largest_common_moment_team_size` asks for one moment at which every member is in the office. The original title can be read this way. The chain, touching, long day and apart examples give 2, 2, 2 and 1.

## Follow-ups

The source page lists no follow-up questions. Follow-ups 1 to 5 are mine. Follow-ups 6 and 7 come from points in the notes on the page.

1. How does the base answer compare with the answer to variant 3?
2. What changes when all times are small integers, such as minutes of one day?
3. What changes when every pair of members must overlap?
4. New employees arrive one at a time. How do you report the team size for one given core, and how do you report the largest team, after each arrival?
5. The employee list does not fit in memory. What do you do?
6. What changes when each window is half-open, so that it includes its start and excludes its end?
7. A colleague says that the answer is the largest number of people in the office at one moment. Do you agree?

## Assumptions

- **Touching windows:** The source does not state the rule in words, but its example needs it. Windows are closed at both ends, so `[1, 3]` and `[3, 5]` overlap. Without this rule the source example gives 2 and not 3. Setting `min_shared` to 1 gives the other rule for integer times.
- **Zero-length windows:** A window such as `[4, 4]` is legal and covers one moment. It overlaps `[4, 9]` and `[2, 6]` in the base problem. It shares 0 units of time with each window that it overlaps.
- **Meaning of a team:** The source conflicts with itself. Its title and notes speak of one moment that all members share. Its requirement and its example define the team through one core employee. The source example gives 3, although no moment has more than two people. The base problem follows the requirement and the example, and variant 3 follows the title.
- **Team of one:** One person is a valid team, because there is no other member to check. This holds in variant 2 even when that person's window is shorter than `min_shared`.
- **No employee:** The size is 0, and `largest_team` returns `None`.
- **Duplicate windows:** Employees with equal windows are different people, and each one counts.
- **Bad input:** The functions raise `ValueError` for lists of different lengths, a time that is not an integer (a Boolean included), a start after its end, or a `min_shared` that is negative or not an integer.
- **Value limits:** The source gives none, so the functions accept integers of any size.
