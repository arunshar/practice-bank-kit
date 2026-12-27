# w029: Visible people in a queue

**Metadata:** kind: coding | topic: stacks, queues and monotonic structures | roles: SWE | level: not stated | round: virtual onsite coding | reported month: Jul 2026 | mentions: 1 | difficulty: hard

**Source:** This is a reported Waymo interview (Jul 2026). The source page gives a full but short statement, two examples and no size limits. It says that the problem is LeetCode 1944 and that no Waymo change was reported. It was one of two hard coding rounds in that onsite. The Q4 2026 trend guide says that one July 2026 onsite ran it back to back with w006 and w026.

## Problem

People stand in a line, and `heights[i]` is the height of person `i`. Index `0` is the front of the line, and the last index is the back. All heights are different positive integers.

Take two people `i` and `j` with `i < j`. Person `i` can see person `j` when every person standing between them is shorter than person `i` and also shorter than person `j`. Two neighbors have nobody between them, so person `i` can see person `i + 1`.

**Base task:** Return a list `answer` of the same length. The value `answer[i]` is the number of people behind person `i`, at larger indices, whom person `i` can see.

**Function to write:** `visible_counts(heights) -> list[int]`

## Examples

Examples 1 and 2 come from the source. The other examples were written for this bank.

| Example | heights | answer | Reason |
|---|---|---|---|
| 1 (source) | `[10, 6, 8, 5, 11, 9]` | `[3, 1, 2, 1, 1, 0]` | Person 0 sees heights 6, 8 and 11. Height 8 hides 5, and height 11 hides 9. |
| 2 (source) | `[5, 1, 2, 3, 10]` | `[4, 1, 1, 1, 0]` | Person 0 sees everyone, because each next person is taller than the ones before. |
| 3 | `[1, 2, 3, 4]` | `[1, 1, 1, 0]` | In a rising line, the next person blocks the rest. |
| 4 | `[4, 3, 2, 1]` | `[1, 1, 1, 0]` | In a falling line, the next person hides everyone shorter behind them. |
| 5 | `[2, 5, 1, 6, 3, 4]` | `[1, 2, 1, 2, 1, 0]` | Heights go up and down. Person 1 sees heights 1 and 6. |
| 6 | `[7]` | `[0]` | Nobody stands behind the only person. |

## Constraints

- The source states that the heights are distinct and positive.
- The source shows no limit on the length or on the heights. This bank uses a target of 200,000 people in about one second, so a solution that compares all pairs is too slow.

## Variants

The source only remarks that equal heights would need a stated tie rule. The rule in variant 1 and the other three variants were written for this bank as practice.

1. **Equal heights:** Heights may repeat, and the visibility rule stays exactly as written. A person between `i` and `j` who is as tall as either one blocks the view. Write `visible_counts_with_ties(heights) -> list[int]`. For `[3, 1, 1, 5]` the answer is `[2, 1, 1, 0]`, and for `[5, 5, 5]` it is `[1, 1, 0]`.
2. **Both directions:** Each person looks toward the front and toward the back. Return the total number of people each one can see. Heights may repeat, with the rule of variant 1. Write `visible_counts_both_sides(heights) -> list[int]`. For example 1, the answer is `[3, 2, 4, 2, 4, 1]`.
3. **People join over time:** New people join at the back, one at a time, and heights may repeat. Write a class `GrowingQueue` with `join(height) -> int`, which returns how many people already in line can see the newcomer. Its method `counts() -> list[int]` returns the current answer for everyone.
4. **Pair questions:** You get one line and many index pairs. Say for each pair whether the two people can see each other. Heights may repeat. Write `can_see_pairs(heights, pairs) -> list[bool]`. For example 1, the pairs `(0, 2)`, `(0, 3)` and `(4, 0)` give `[True, False, True]`.

## Follow-ups

The source reports no follow-ups. It does advise arguing correctness and complexity aloud, which leads to the first two. All five were written for this bank.

1. Prove that your method is correct.
2. What is the running time in the worst case, and how do you prove it?
3. How large can the sum of all answers be for `n` people?
4. What changes if the person at the front leaves the line?
5. Can you answer without extra memory beyond the output and a few variables?

## Assumptions

- **Direction:** In the base task, people look only toward larger indices.
- **Between:** The people between `i` and `j` have indices strictly between the two. Neighbors can always see each other.
- **Shorter:** Shorter means strictly shorter. A person of equal height blocks the view.
- **Equal heights in the base task:** The source rules them out, so `visible_counts` raises `ValueError` when a height repeats. The variants accept repeats.
- **Equal neighbors in the variants:** Two neighbors of equal height see each other, because nobody stands between them.
- **Empty line:** An empty list is allowed, and the answer is an empty list.
- **Invalid heights:** Zero, negative values and values that are not integers raise `ValueError`. A Boolean does not count as an integer.
- **Failed join:** `join` raises `ValueError` for an invalid height, and the line stays as it was.
- **Returned list:** Changing the list from `counts()` does not change the line.
- **Pairs:** The two indices of a pair may come in either order. An index outside `0` to `n - 1`, an index that is not an integer, or two equal indices raise `ValueError`.
- **Input lists:** The functions do not change their input.
