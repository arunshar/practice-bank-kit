# b079: Count photo groups by similarity

**Metadata:** kind coding, topic graph traversal, topological order and union-find, roles SWE, level untagged, round 60 minute slot, reported month not shown, difficulty medium, mentions 1.

**Source:** a reported ByteDance interview (month not shown). Only a short summary on a listing card was available. The summary gives the matrix, its symmetry, the chain rule and the task. The full question page was not available, so the exact input form and the size limits are our choices.

## Problem

You have $n$ photos, numbered $0$ to $n - 1$. A tool has compared every pair and stored the results in an $n \times n$ table called `is_similar`. The entry `is_similar[i][j]` is 1 when photos $i$ and $j$ look alike directly, and it is 0 otherwise. The table is symmetric, so entry $(i, j)$ equals entry $(j, i)$.

Similarity carries over when you form groups. If photo $a$ looks like $b$, and $b$ looks like $c$, then all three belong together, even when the entry for $a$ and $c$ is 0. Two photos share a group exactly when a chain of directly similar photos leads from one to the other.

Write `count_photo_groups(is_similar)`, which returns the number of groups. A photo that looks like no other photo forms a group by itself.

## Examples

The source gives no example. The second one is also a common example of the standard problem, and we wrote the others. The tests check each one.

| `is_similar` (rows from top to bottom) | Answer | Reason |
|---|---|---|
| `10010`, `01100`, `01100`, `10011`, `00011` | 2 | The groups are {0, 3, 4} and {1, 2}. Photos 0 and 4 are joined only through photo 3. |
| `100`, `010`, `001` | 3 | No two photos look alike. |
| `111`, `111`, `111` | 1 | Every pair looks alike. |
| `01`, `10` | 1 | The diagonal holds 0, and this does not matter. |
| `0` | 1 | One photo is one group. |
| an empty table | 0 | There are no photos. |

## Constraints

- The table is square and symmetric.
- The source gives no size limits. Ask the interviewer for the range of $n$.

## Variants

The source shows no variant. These four are our own, and they are natural next steps for this problem.

1. **Union-find:** Solve the base problem again with a disjoint-set structure. The function is `count_photo_groups_union_find(is_similar)`. The class `PhotoGroups` also accepts new photos and new links over time, with `add_photo()`, `mark_similar(a, b)`, `same_group(a, b)`, `group_size(photo)` and `count`.
   - Example: start with 3 photos and link 0 and 1. Add photo 3 and link it to 1. The count goes 3, 2, 3, 2.
2. **Return the groups:** List the photos of each group with `list_photo_groups(is_similar)`.
   - Example: the first table above gives `[[0, 3, 4], [1, 2]]`.
3. **Pairs in place of a table:** The input is the number of photos and a stream of similar pairs. The function is `count_groups_from_pairs(photo_count, pairs)`.
   - Example: 5 photos with the pairs (0, 3), (2, 1) and (4, 3) give 2.
4. **Scores and thresholds:** Each pair has a similarity score, and two photos look alike when the score is at least a threshold $t$. Return the group count for each of many thresholds with `group_counts_at_thresholds(scores, thresholds)`.
   - Example: take 4 photos with scores 0.9 for (0, 1), 0.6 for (1, 2), 0.8 for (2, 3), 0.2 for (0, 2), 0.1 for (0, 3) and 0.3 for (1, 3). The thresholds 0.95, 0.9, 0.7, 0.6 and 0 give 4, 3, 2, 1 and 1.

## Follow-ups

The source shows no follow-up. Its tags name graphs, union-find and DFS, and question 1 comes from those tags. The other questions are our own.

1. When would you choose a graph search, and when would you choose union-find?
2. Can you use the symmetry to read only half of the table?
3. Can you make the search faster without changing the input format?
4. What do you do for ten million photos, when the full table cannot be stored?
5. A link is removed, for example because a user says that two photos are not alike. How do you update the count?
6. What does the answer mean if the table is not symmetric?
7. A long chain can put two very different photos in one group. How would you handle that in a product?

## Assumptions

- **Diagonal:** The source does not say that it is always 1. We ignore it, because a photo is always in its own group. A diagonal cell may hold 0 or 1.
- **Cell encoding:** Each cell is the integer 0 or 1. Any other value raises `ValueError`, including `True`, `1.0` and the string `"1"`.
- **Bad shape:** A table that is not square or not symmetric raises `ValueError`. The code does not guess which of the two cells is right.
- **No photos:** An empty table has 0 groups.
- **Input safety:** No function changes its input.
- **Group order:** Photos inside a group are in increasing order. Groups are ordered by their smallest photo.
- **Pairs:** The order inside a pair does not matter. Repeated pairs and a pair of a photo with itself are allowed and change nothing. An index that is negative, too large or not an integer raises `ValueError`, and so does a negative photo count.
- **Tie at the threshold:** A score equal to the threshold counts as similar. Scores and thresholds may be any integers or floats except NaN, and infinite values are allowed. The diagonal scores are never read.
- **Deep chains:** All searches are iterative, so a chain of any length that fits in memory is safe from the recursion limit.
