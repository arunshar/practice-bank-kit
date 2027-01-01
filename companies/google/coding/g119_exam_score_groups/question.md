# g119: Count exam scores that fail, pass, or pass with honors

**Metadata:** kind coding, topic arrays, hashing and prefix sums, roles SWE, level summer 2027 intern, round online assessment (problem 1 of 2), last asked November 2026, mentions 2, difficulty easy.

**Source:** a reported Google interview (Nov 2026). The mention count is the number of related discussions listed on the page. One dates from October 2026 and the other from November 2026. The page rates the frequency as low and marks the question as new. It shows no time limit. Problem 2 of the same assessment is g117.

## Problem

You get a list `results` with $N$ exam scores, which are percentages. Put each score in one of three groups.

- A score below 50 is a fail.
- A score from 50 to 80 is a pass without honors. Both 50 and 80 belong here.
- A score above 80 is a pass with honors.

Return a list with the three counts in this order: fails, passes without honors, passes with honors.

The function to write is `count_exam_groups(results: Iterable[int]) -> list[int]`. The name is mine.

## Examples

All four examples come from the source.

| # | results | output |
|---|---|---|
| 1 | `[50, 80, 81, 99, 30, 77, 67]` | `[1, 4, 2]` |
| 2 | `[30, 30, 49]` | `[3, 0, 0]` |
| 3 | `[0, 100]` | `[1, 0, 1]` |
| 4 | `[81, 90, 23, 44, 51, 50, 80, 49]` | `[3, 3, 2]` |

## Constraints

- $1 \le N \le 100$.

## Variants

The source shows no variants. These two are mine, for practice.

1. **Any number of bands:** You get the lowest score of each band in increasing order, such as `[60, 70, 80, 90]` for the grades D, C, B and A. Scores below the first value form one extra band at the front. Write `count_grade_bands(results, starts)`, which returns the counts from the lowest band up. For `[59, 60, 69, 70, 80, 89, 90, 100, 0]`, the answer is `[2, 2, 1, 2, 2]`.
2. **Many pairs of limits:** The scores stay the same, and the caller tries many pairs of limits. Write the class `ScoreReport(results)` with the method `groups(pass_from=50, honors_above=80)`. A score equal to either limit is a pass without honors. For the scores `[0, 49, 50, 80, 81, 100]`, `groups()` gives `[2, 2, 2]` and `groups(50, 50)` gives `[2, 1, 3]`.

## Follow-ups

The source shows no follow-ups. These are mine, for practice.

1. How do you choose test values for this function?
2. Scores can now have fractions, such as 49.5 and 80.5. What changes?
3. The scores are spread over many files on many machines. How do you count them?

## Assumptions

- **Scores:** Each score is an integer from 0 to 100. The source calls them percentages and shows only integers.
- **Empty list:** The answer is `[0, 0, 0]`. This is outside the source limits.
- **Limits in `groups`:** Both are integers from 0 to 100, and `pass_from` is not above `honors_above`.
- **Band starts:** They are integers from 0 to 100 that increase strictly. An empty list of starts gives one band. If the first start is 0, the extra band at the front has a count of 0.
- **Bad input:** A value outside these rules raises `ValueError`. The limit on $N$ is not checked.
