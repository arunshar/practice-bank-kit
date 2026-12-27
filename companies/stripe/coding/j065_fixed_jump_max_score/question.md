# j065: Maximum game score with fixed jumps

**Metadata:** kind coding, topic dynamic programming on 1-D arrays and grids, roles Software Engineer, level untagged, round online assessment, reported Nov 2026, mentions 1.

**Source:** a reported Stripe interview (Nov 2026). The source gave a full statement and one example. It gave no limits, variants or follow-ups.

## Problem

You get a list of integers `game_val` of length `n` and a positive integer `k`. A player picks any index as the start. From index `i`, the player moves forward to index `i + k`. The player keeps moving while the target is inside the list, and the run ends only when `i + k` falls outside it.

The score of a run is the sum of every value the player lands on, including the value at the start. Return the largest score over all possible starting indices.

**Input format:** The first line holds `n` and `k`. The second line holds `n` integers.

**Output format:** Print one integer, the largest score.

## Examples

The first example comes from the source. The others are mine.

| Origin | game_val | k | answer | reason |
|---|---|---|---|---|
| Source | `[2,-3,4,6,1]` | 2 | 7 | Start at index 0 and visit indices 0, 2 and 4, which gives 2 + 4 + 1. |
| Mine | `[-5,-2,-9]` | 1 | -9 | Every run ends at index 2. The three scores are -16, -11 and -9. |
| Mine | `[10,-20]` | 1 | -10 | The player cannot stop after the 10, so the best run starts at index 0. |
| Mine | `[4,9,1]` | 3 | 9 | No jump fits, so each score is a single value. |

The source example as text input:

```text
5 2
2 -3 4 6 1
```

The expected output is `7`.

**Signatures used by the tests (my naming):**

- `max_game_score(game_val, k) -> int` returns the largest score.
- `solve_input(text: str) -> str` takes the two-line text input and returns the answer as text.
- `max_game_score_with_stop(game_val, k) -> int` is variant 1, and `best_start(game_val, k) -> (score, start)` is variant 2.
- Variant 4 is a class `ScoreStream(k)` with `add(value)` and `best()`.
- `max_game_score_constant_space(game_val, k) -> int` is follow-up 1.

## Constraints

The source says the original report gave no limits. The source page assumes the following, so treat them as assumptions.

- `1 <= n <= 100000`.
- `1 <= k <= n`.
- Values may be negative, and each has absolute value at most `10^9`.
- A run time that is linear in `n` is expected.

## Variants

The source showed no variants. All of these are mine, for practice.

1. **Stop early:** The player may end the run after any landing, but must land on at least one value. For `[10,-20]` and `k = 1` the answer is 10.
2. **Report the start:** Return the largest score together with the smallest starting index that reaches it. For the source example the answer is `(7, 0)`.
3. **Text input and output:** Read the two-line input format as one string and return the answer as a string.
4. **Values arrive one at a time:** You know `k` in advance but not `n`. After any value, report the answer for the list seen so far. Keep memory proportional to `k`, not to the number of values.

## Follow-ups

The source showed no follow-ups. All of these are mine.

1. Can you solve the base problem with constant extra memory?
2. How large can the score become, and what does that mean in a language with fixed-size integers?
3. One value changes at a time and you must report the new answer after each change. What would you do?
4. The jump may be any distance from 1 to `k`, and the player must still finish at the last index. How does the problem change?

## Assumptions

- **Forced run:** The player cannot stop early in the base problem. The source says the run stops when the next index is out of range.
- **Large k:** The code accepts any `k >= 1`. When `k >= n`, no jump fits and the answer is the largest single value.
- **Invalid arguments:** An empty list or `k < 1` raises `ValueError`.
- **Ties:** When several starts reach the best score, variant 2 returns the smallest index.
- **Text input:** Tokens may be separated by any whitespace. A number is an optional ASCII minus sign followed by ASCII digits. A missing value, an extra value or a bad token raises `ValueError`.
- **Empty stream:** Asking for the answer before any value arrives raises `ValueError`.
