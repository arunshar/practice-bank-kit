# b016: Split people into two groups with no disliked pair

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** SWE (TikTok LIVE) | **Level:** untagged | **Round:** phone screen on HackerRank, 60 min | **Reported month:** Oct 2026 | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported ByteDance interview (Oct 2026). The question page was available without its approach and solution sections. The listing card gave only a short summary. The problem statement itself is complete, and the report says that it matches LeetCode 886 without changes.

## Problem

A room holds `n` people with the labels 1 to `n`. You also get a list `dislikes`. Each entry `[a, b]` names two people who refuse to be in the same group.

Write `possible_bipartition(n, dislikes) -> bool`. Return `True` when you can put every person into one of two groups so that no listed pair shares a group. Return `False` when no such split exists. The two groups can have any sizes.

The reported editor came without tests. The code had to compile, and the candidate wrote the examples in `main` and printed the results.

**Round notes from the source:** The round opened with a self-introduction and a behavioral question about a challenge. Prepare a short STAR story (situation, task, action, result) for it.

## Examples

The pair list and the answer of this example come from the source. The source does not state `n`, so the value 4 is mine.

| n | dislikes | result |
|---|---|---|
| 4 | `[[1,3],[2,4],[3,4]]` | `True` |

The round supplied two more examples, but the source does not show them. The examples below are mine.

| n | dislikes | result |
|---|---|---|
| 4 | `[[1,2],[1,3],[2,4]]` | `True` |
| 3 | `[[1,2],[1,3],[2,3]]` | `False` |
| 5 | `[[1,2],[2,3],[3,4],[4,5],[1,5]]` | `False` |
| 5 | `[]` | `True` |

## Constraints

- People are labelled 1 to `n`.
- The source gives no size limits. Aim for a method that handles $10^5$ people and $10^5$ pairs.

## Variants

The source reports no variant. These three extensions are mine.

1. **Return the groups:** `split_into_groups(n, dislikes)` returns the two groups, or `None` when no split exists.
2. **Prove that no split exists:** `find_odd_cycle(n, dislikes) -> list[int]` returns a small set of people whose dislikes already rule out a split. It returns `[]` when a split exists.
3. **Pairs arrive one at a time:** `PairStream(n).add(a, b) -> bool` accepts a pair when a split is still possible, and refuses it otherwise.

## Follow-ups

1. Can you optimize your solution? In the report, the interviewer asked this again and again about a greedy method that made one pass over the pairs. What would you check first?
2. Can you solve it with DFS and with union-find as well? The source tags all three methods and suggests writing each one in less than 10 minutes. It names LeetCode 785 and 886 as practice. The tests call these versions `possible_bipartition_dfs` and `possible_bipartition_dsu`.
3. Is there a correct method that makes only one pass over the pairs?
4. How would you convince a user that the answer `False` is right?
5. What changes when three groups are allowed?

Follow-up 1 comes from the interview. Follow-up 2 is my wording of the source's practice advice. Follow-ups 3 to 5 are mine.

## Assumptions

1. **Empty group:** A group may be empty, because the source allows any sizes. One person with no pairs gives `True`.
2. **Self pair:** A pair `[a, a]` cannot be satisfied, because a person is in the same group as themselves. The answer is `False`.
3. **Repeated pairs:** A repeated pair, or the same pair in reverse order, has the same effect as one copy.
4. **Zero people:** `possible_bipartition(0, [])` is `True`.
5. **People without pairs:** They can go into either group and never change the answer.
6. **Bad input:** These inputs raise `ValueError`: a negative or non-integer count, a label that is not an integer from 1 to `n`, and a pair that is not a sequence of exactly two people. The whole list is checked, so an earlier conflict does not hide a bad label.
7. **Which groups:** `split_into_groups` puts the smallest person of each connected component into the first group. Both lists are in increasing order, so the output is unique.
8. **Which cycle:** `find_odd_cycle` returns distinct people. Each one dislikes the next, and the last dislikes the first. Any odd cycle is accepted, and a self pair gives a cycle of one person.
9. **Refused pairs:** `PairStream` forgets a refused pair, so later answers depend only on the accepted pairs.
