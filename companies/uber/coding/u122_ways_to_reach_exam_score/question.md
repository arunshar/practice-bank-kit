# u122: Number of ways to reach an exact exam score

**Metadata:** kind: coding | topic: dynamic programming on sequences, knapsack and intervals | roles: MLE | level: untagged | round: phone screen | reported month: Jan 2026 (last asked 5 Jan 2026) | mentions: 1 | difficulty: medium | listed frequency: single report

**Source:** a reported Uber interview (Jan 2026).

## Problem

An exam has several types of questions. The list `types` describes them, and entry `i` is a pair `[count, marks]`. It says that the exam holds `count` questions of type `i`, and that each of them is worth `marks` points. A question gives all of its points or none.

Count the ways in which a score of exactly `target` points can come about. The count can be very large, so return its remainder after division by `10^9 + 7`.

Questions of the same type look the same. A way is therefore fixed by how many questions of each type you solve.

```python
def count_ways(target: int, types: list[list[int]]) -> int: ...
```

## Examples

The first example comes from the source. The others are mine.

| `target` | `types` | Answer | Why |
|---|---|---|---|
| 6 | `[[6,1],[3,2],[2,3]]` | 7 | The seven ways are listed below. |
| 4 | `[[1,1],[2,2]]` | 1 | Only 2 + 2 works, because there is a single 1-point question. |
| 5 | `[[3,2]]` | 0 | Every reachable score is even. |
| 2 | `[[2,1],[2,1]]` | 3 | The two types give 2 + 0, 1 + 1 or 0 + 2 questions. |

The seven ways of the first example are these sums:

- 1+1+1+1+1+1
- 1+1+1+1+2
- 1+1+2+2
- 2+2+2
- 1+1+1+3
- 1+2+3
- 3+3

## Constraints

These limits come from the source.

- `1 <= target <= 1000`
- `1 <= len(types) <= 50`
- `1 <= count, marks <= 50`

## Variants

The source shows no variant. This one is mine, for practice.

1. **Every question is different:** Questions of the same type can now be told apart, so it matters which ones you solve. Write `count_ways_distinct_questions(target, types)`, which returns the number of sets of questions worth exactly `target`, modulo `10^9 + 7`. With `target = 2` and `types = [[3,1]]` the answer is 3. With the first example above it is 169.

## Follow-ups

The source shows no follow-up from an interviewer. Its study notes suggest making the work for each type depend on `target` alone. Follow-up 1 is that idea, and the other four are mine.

1. Can the work for one type be independent of its `count`?
2. Return the answers for every score from 0 to `target` at once. Write `count_ways_up_to(target, types)`. For the first example it returns `[1, 1, 2, 3, 4, 5, 7]`.
3. What changes if `target` can be as large as `10^18` while `types` keeps its limits?
4. Return the smallest number of questions that gives exactly `target`. Discuss it without code.
5. Why must the modulus be applied during the work and not only at the end?

## Assumptions

- **Same marks, different types:** Two entries of `types` with equal marks are still two types, as in the last example.
- **Order:** The order in which you solve questions does not matter.
- **Score 0:** `target = 0` is outside the source limits. The functions accept it and return 1, because solving nothing is one way.
- **No types:** An empty `types` list is outside the source limits. It gives 1 for `target = 0` and 0 for any other target.
- **Bad input:** A negative target, a `count` or `marks` below 1, a value that is not an integer, a boolean, or an entry that does not hold exactly two values raises `ValueError`.
- **Upper limits:** The code does not enforce the upper limits. `count_ways_up_to` returns `target + 1` numbers, so its memory grows with `target`.
