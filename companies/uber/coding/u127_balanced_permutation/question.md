# u127: Which prefixes 1 to k sit together in a permutation

**Metadata:** kind: coding | topic: arrays, hashing and prefix sums | roles: SWE | level: not given | round: online assessment, 90 minutes | reported month: Feb 2026 (last asked 2026-02-02) | mentions: 3 | difficulty: medium | listed frequency: low

**Source:** a reported Uber interview (Feb 2026). The full question page was available, with limits and two worked examples. It gave no function name, so the names below are mine. The answer starts from the Microsoft bank (s017), which has the same base problem.

## Problem

You receive a permutation `p` of the integers 1 to `n`. This means that each of those integers appears in `p` exactly once.

For every `k` from 1 to `n`, decide whether `p` has a contiguous subarray whose contents are exactly the values 1, 2, ..., `k`. The values may appear in any order inside the subarray, but nothing may be missing and nothing extra may be present.

Return a string of `n` characters. Character number `k`, counting from 1, is `1` when such a subarray exists and `0` when it does not.

Implement `balanced_prefix_string(p)`.

## Examples

The first two examples come from the source. The last two are mine.

| `p` | Result | Reason | Origin |
|---|---|---|---|
| `[5, 3, 1, 2, 4]` | `"11111"` | Every group of values 1 to `k` sits together. | source |
| `[2, 4, 1, 3]` | `"1001"` | Only the single value 1 and the whole array work. | source |
| `[3, 1, 4, 2, 5]` | `"10011"` | The values 1 and 2 are separated by 4, so `k = 2` and `k = 3` fail. The first four entries hold 1 to 4. | bank |
| `[1]` | `"1"` | The one-element subarray holds exactly the value 1. | bank |

## Constraints

Both limits come from the source.

- `1 <= n <= 200000`, so checking every subarray is too slow.
- `p` holds each of 1 to `n` exactly once.

## Variants

The source lists no variant. The first three are my practice additions. The fourth is my version of a related problem that the source suggests as a drill.

1. **Report the subarrays:** `balanced_prefix_windows(p)` returns a list of `n` entries. Entry `k - 1` is the pair `(left, right)` of 0-based inclusive indices of the subarray that holds exactly 1 to `k`, or `None` when no such subarray exists.
2. **Tight memory:** `balanced_prefix_string_low_memory(p)` returns the same string as the base problem. Apart from the output, it may use only a constant amount of extra memory. The caller promises that the values are distinct.
3. **Repeated values:** An interviewer may drop the permutation promise. `balanced_prefix_string_with_repeats(a)` takes any list of positive integers. Character `k` is `1` when some contiguous subarray has length `k` and holds each of 1 to `k` once. For example, `[2, 1, 2, 1, 3]` gives `"11100"`, and `[2, 2]` gives `"00"`.
4. **Lights in a row (related drill):** Lights 1 to `n` stand in a row, and all are off. At step `t` you switch on light `order[t - 1]`, and each light is switched on once. Return the number of steps after which the lit lights are exactly the lights 1 to `t`. Write `count_aligned_steps(order)`. For example, `[2, 1, 3, 5, 4]` gives 3, because steps 2, 3 and 5 qualify.

## Follow-ups

The source lists no follow-up. Its notes settle the first question below, and I added the other four.

1. Which characters of the answer are the same for every permutation?
2. Suppose the input reaches you piece by piece. In which order must it arrive so that you can print the answer one character at a time?
3. Someone swaps two entries of `p`. Can you repair the answer without redoing all the work?
4. How is the lights variant related to the base problem, and which of the two is easier?
5. How would you count every subarray that holds some run of consecutive values `a` to `b`, where `a` need not be 1?

## Assumptions

- **Output order:** The leftmost character is for `k = 1`.
- **Empty input:** The source rules it out. An empty list returns `""`, the windows variant returns `[]`, and the lights variant returns 0.
- **Exact match rule:** The subarray length must equal `k`. A longer subarray that also holds a larger value does not count.
- **Touching and zero-length rule:** A one-element subarray is allowed and an empty one is never used. Values at neighboring indices touch, so they belong to one block.
- **Invalid permutation:** The base function, the windows variant and the lights variant raise `ValueError` for a repeated value, a value outside 1 to `n`, or an entry that is not an `int`. A `bool` counts as invalid.
- **Low memory variant:** It raises `ValueError` for an entry that is not an `int`, a value outside 1 to `n`, or a list without the value 1. It does not detect other repeats, because the caller promises distinct values.
- **Repeats variant:** It raises `ValueError` for zero, a negative value or an entry that is not an `int`. Values above the list length are allowed.
- **Upper limit:** The code does not enforce the limit of 200,000.
- **Input safety:** No function changes its input.
