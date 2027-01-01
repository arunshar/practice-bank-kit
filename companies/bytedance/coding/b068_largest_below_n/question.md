# b068: Largest number below N from allowed digits

**Metadata:** kind coding | topic backtracking and recursion | role SWE | level untagged | round phone screen, 60 minutes, with less than 20 minutes for this problem | reported month Jul 2026 | mentions 1 (a single report) | difficulty hard

**Source:** This is a reported ByteDance interview (Jul 2026). The full question page was available. It gives the task and one example. It says that the rule for leading zeros and the return value for the case with no answer were never stated. It also lists zero as an answer among the points to ask about. The source found no standard problem that matches, so the Assumptions section fills each gap with a stated choice.

**Time in the round:** The first 40 minutes or so went to resume projects and their technical details. Less than 20 minutes were left for this problem, so practice it in 20 minutes, including the questions.

## Problem

The input is an integer `N` together with a set `A` of digits from 0 to 9. You can use each digit of `A` as many times as you like, and you do not have to use all of them.

Build the largest integer that is strictly smaller than `N` and whose decimal digits all belong to `A`. The answer can have fewer digits than `N`.

The task leaves three points open. Ask about all three before you code:

1. Can a number start with 0?
2. Is 0 itself a valid answer?
3. What do you return when no such number exists?

The Assumptions section gives the choices of this bank. For example, the base function returns `-1` when there is no answer.

## Examples

The first example comes from the source. All of the others were written for this bank.

| `N` | `A` | Answer | Reason |
|---|---|---|---|
| `23415` | `{2, 4, 9}` | `22999` | Source example. No valid number lies between `22999` and `23415`. |
| `4429` | `{2, 4, 9}` | `4424` | No valid number lies between `4424` and `4429`. |
| `4422` | `{2, 4, 9}` | `4299` | No valid number lies between `4299` and `4422`. |
| `2212` | `{2, 4, 9}` | `999` | No four-digit answer exists, so the answer is shorter. |
| `999` | `{9}` | `99` | The answer must be strictly smaller than `N`. |
| `100` | `{0, 1}` | `11` | A leading zero is not allowed. |
| `1000` | `{0}` | `0` | Zero is the only number that can be written. |
| `7` | `{7}` | `-1` | No valid number is below 7. |

## Constraints

The source says only that each entry of `A` is a digit from 0 to 9. The other limits were chosen for this bank.

- `N` is a non-negative integer.
- `A` holds from 0 to 10 digits, and each one is from 0 to 9.
- Aim for time linear in the number of digits of `N`. A loop that counts down from `N` is too slow for large values.

## Variants

The source listed no variant. These six are natural changes to the problem and were added for this bank. The second method in follow-up 6 comes from the source.

1. **Digit string:** `N` arrives as a string with up to hundreds of thousands of digits. Return a string, or `None` when no answer exists.
2. **At most N:** The answer can also be equal to `N`.
3. **Smallest number above N:** Return the smallest valid number that is strictly larger than `N`.
4. **Limited digits:** `A` becomes a list of digit tiles, and each tile can be used at most once. Repeated digits are separate tiles.
5. **Signed numbers:** Both `N` and the answer can be negative, and a minus sign is free to use.
6. **Count them:** Return how many valid non-negative numbers are strictly smaller than `N`.

## Follow-ups

The source listed no follow-up question. An interviewer could reasonably ask the first five, which were written for this bank. The sixth one comes from the notes of the source.

1. The problem looks like it needs backtracking. Why is one pass enough?
2. How would you list the `k` largest valid numbers below `N`, or jump straight to the `k`-th one?
3. What changes if the numbers are written in base `B`?
4. What would you change to answer many queries with the same digit set?
5. How would you test this function?
6. **From the source:** The source names two methods that give the same answer. After your first solution, write a second one that works in a different way, and compare the time and the memory of the two. Write `largest_below_second_way(bound, digits)`, which takes the same digit string as variant 1 and returns the same result.

## Assumptions

- **No answer (not stated by the source):** The base function returns `-1`. Variant 1, variant 5 and follow-up 6 return `None`. Variant 5 needs this, because `-1` can be a real answer there.
- **Strictness:** A number equal to `N` does not count in the base problem. It counts only in variant 2.
- **Leading zeros (not stated by the source):** A number with two or more digits cannot start with 0.
- **Zero as an answer (not stated by the source):** The number zero is written as the single digit `0`, so it is a valid answer when 0 is in `A` and `N` is at least 1.
- **Range of N:** `N = 0` is allowed and has the answer `-1`. A negative `N` raises `ValueError`, except in variant 5. The answer is non-negative, except in variant 5.
- **Type of N:** `N` is an integer in the base problem and a digit string in variant 1 and follow-up 6.
- **Digit string format:** The string holds ASCII digits only and has no leading zero, except for `"0"` itself. Any other string raises `ValueError`.
- **Digit set:** The order and repeats of `A` do not matter, except in variant 4. An empty set is allowed and gives no answer. An entry that is not an integer from 0 to 9 raises `ValueError`.
- **Booleans:** `True` and `False` are rejected as digits and as `N`, although Python treats them as integers.
- **Variant 3:** The answer is `-1` only when `A` has no nonzero digit.
- **Variant 5:** Zero has no sign, so `-0` is the same number as `0`.
- **Variant 6:** The count covers the range from 0 to `N - 1`, and it includes 0 only when 0 is in `A`.
