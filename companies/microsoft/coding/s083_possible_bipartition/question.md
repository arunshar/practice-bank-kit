# s083: Split people into two groups with no disliking pair (variation)

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** Software Engineer | **Level:** SDE2 | **Round:** hiring event, third part, paired with standard behavioral questions | **Reported month:** Jul 2026 (interview held Apr to Jun 2026) | **Mentions:** 1 | **Difficulty:** untagged

**Source:** a reported Microsoft interview (Jul 2026). The candidate wrote only that the round used a variation of the classic problem, and did not say what changed. The source adds a full statement of the classic problem, and that statement is restated below. The trend guide lists the same report by title and keywords only.

**Reuse:** The answer is adapted from an entry in the ByteDance bank (b016), which asks the same task.

## Problem

You have `n` people with the labels 1 to `n`. You also get a list `dislikes`. Each entry `[a, b]` names two people who refuse to be in the same group.

Write `possible_bipartition(n, dislikes) -> bool`. Return `True` when you can put every person into one of two groups so that no listed pair shares a group. Return `False` when no such split exists.

The source also gives a text format, and `solve_text(text) -> str` covers it. The first line holds `n` and `m`. Each of the next `m` lines holds one pair `a b`. The result is the word `true` or `false`.

## Examples

This example comes from the source.

```
Input:
4 3
1 2
1 3
2 4
Output:
true
```

The examples below are mine.

| n | dislikes | result |
|---|---|---|
| 4 | `[[1,3],[2,4],[3,4]]` | `True` |
| 3 | `[[1,2],[1,3],[2,3]]` | `False` |
| 5 | `[[1,2],[2,3],[3,4],[4,5],[1,5]]` | `False` |
| 5 | `[]` | `True` |

## Constraints

These limits come from the source. The candidate did not confirm them for the real round.

- $1 \le n \le 2000$
- $0 \le m \le 10^4$
- $1 \le a, b \le n$ and $a \ne b$

## Variants

The report says that a variation was asked and does not describe it. The four extensions below are my own guesses at useful practice, and none of them is confirmed.

1. **Return the groups:** `split_into_groups(n, dislikes)` returns the two groups, or `None` when no split exists.
2. **Prove that no split exists:** `find_conflict_proof(n, dislikes) -> list[int]` returns people in an order that already rules out a split. It returns `[]` when a split exists. Assumption 8 gives the exact format.
3. **Pairs arrive one at a time:** `PairStream(n).add(a, b) -> bool` accepts a pair when a split is still possible, and refuses it otherwise.
4. **Fixed group size:** `can_split_with_size(n, dislikes, size) -> bool` says whether a valid split exists in which one group has exactly `size` people. With `size = n / 2` it asks for two equal teams.

## Follow-ups

The source shows no follow-up. These are mine.

1. Can you make your solution faster? What would you check first?
2. Can you solve the problem in a second way? The tests call this version `possible_bipartition_second`.
3. Is there a correct method that makes only one pass over the pairs and does not store them? The tests call it `possible_bipartition_one_pass`.
4. How would you convince a user that the answer `False` is right?
5. What changes when three groups are allowed?
6. What changes when some pairs of people must stay together?

## Assumptions

1. **The variation:** The change is unknown, so the base function solves the classic problem as the source states it. In a real round, ask what differs before you write code.
2. **Empty group:** A group may be empty, because the source sets no size rule. One person with no pairs gives `True`.
3. **Self pair:** The limits exclude `[a, a]`. The code still accepts it and returns `False`, because a person is in the same group as themselves.
4. **Repeated pairs:** A repeated pair, or the same pair in reverse order, has the same effect as one copy.
5. **Zero people:** The limits exclude `n = 0`. The code accepts it, and `possible_bipartition(0, [])` is `True`.
6. **Bad input:** These inputs raise `ValueError`: a negative or non-integer count, a label that is not an integer from 1 to `n`, and a pair that is not a sequence of exactly two people. The whole list is checked, so an earlier conflict does not hide a bad label. The upper limits of 2000 and $10^4$ are not enforced.
7. **Which groups:** `split_into_groups` puts person 1 into the first group. Pairs link people directly or through other people. In every linked set, the smallest person goes into the first group. Both lists are in increasing order, so the output is unique.
8. **Proof format:** `find_conflict_proof` returns distinct people, and their number is odd. Each one is in a listed pair with the next, and the last is in a listed pair with the first. Any such list is accepted, and a self pair `[a, a]` may give `[a]`.
9. **Refused pairs:** `PairStream` forgets a refused pair, so later answers depend only on the accepted pairs.
10. **Group size:** A `size` that is not an integer from 0 to `n` raises `ValueError`. Either group may be the one with `size` people.
11. **Text format:** Blank lines are ignored. Every other line must hold exactly two numbers written with the ASCII digits 0 to 9. A missing line, an extra line or any other token raises `ValueError`.
