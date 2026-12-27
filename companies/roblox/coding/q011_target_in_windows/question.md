# q011: Fixed-size windows that contain a target, then the window with the most copies

**Metadata:** kind: coding | topic: two pointers and sliding window | roles: MLE | level: untagged | round: phone screen and onsite coding, 45 minutes | reported month: May 2026 | mentions: 1 | difficulty: medium

**Source:** This is a reported Roblox interview (May 2026). The source gives a full statement, both signatures, examples and edge cases.

## Problem

You are given an array of integers `nums`, a window size `k` and an integer `target`. A window is a run of exactly `k` neighboring elements, and its start is the 0-based index of its first element.

**Part 1:** Find every window that holds `target` at least once. Return the starts of those windows in increasing order.

`windows_containing_target(nums: List[int], k: int, target: int) -> List[int]`

**Part 2:** Find the window that holds the most copies of `target`, and return its start. When several windows share the highest count, return the smallest start. Return `-1` when `nums` has fewer than `k` elements.

`best_window_start(nums: List[int], k: int, target: int) -> int`

## Examples

Every example in the first two tables comes from the source.

**Part 1:**

| `nums` | `k` | `target` | Answer | Reason |
|---|---|---|---|---|
| `[1, 3, 2, 3, 4, 3, 5]` | 3 | 3 | `[0, 1, 2, 3, 4]` | All five windows hold a 3. |
| `[1, 2, 4, 5, 3, 6, 7, 8]` | 3 | 3 | `[2, 3, 4]` | The only 3 is at index 4. |
| `[1, 2, 4, 5]` | 2 | 3 | `[]` | The target is absent. |
| `[1, 3]` | 5 | 3 | `[]` | No window of length 5 fits. |

**Part 2:**

| `nums` | `k` | `target` | Answer | Reason |
|---|---|---|---|---|
| `[3, 1, 3, 2, 3, 3, 4, 3]` | 4 | 3 | `2` | The counts for starts 0 to 4 are 2, 2, 3, 2 and 3. |
| `[3, 1, 1, 3, 1, 1]` | 3 | 3 | `0` | Every window has one 3, so the smallest start wins. |
| `[1, 2, 4, 5]` | 2 | 3 | `0` | Every window has zero copies, so all of them tie. |
| `[1, 3]` | 5 | 3 | `-1` | No window of length 5 fits. |
| `[3, 1, 3]` | 3 | 3 | `0` | There is only one window. |

**Variants:** These three examples were written for this bank.

| Call | Answer |
|---|---|
| `window_contents_with_target([1, 2, 4, 5, 3, 6], 3, 3)` | `[[4, 5, 3], [5, 3, 6]]` |
| `best_window_starts([5, 7, 7, 5, 5], 2, [5, 7, 9])` | `{5: 3, 7: 1, 9: 0}` |
| `most_repeated_window([4, 1, 2, 2, 1, 1, 1], 3)` | `(4, 1)`, because the window at start 4 is `[1, 1, 1]` |

## Constraints

The source gives no size limits. This bank uses the following working limits.

- The array length is between 0 and 200,000.
- The values and the target are integers of any sign.
- `k` can be larger than the array length.
- Aim for a solution that stays fast when `k` is about half of the array length.

## Variants

The first variant comes from the source. The second one covers a wording of the source that leaves the output open. The other two were added for this bank.

1. **Warm-up only:** Some phone screens asked only Part 1.
2. **Windows as lists:** `window_contents_with_target(nums, k, target)` returns the elements of each window that holds the target, in order of start. The short summary of the question says to return the windows, while the full statement asks for starts.
3. **Many targets:** `best_window_starts(nums, k, targets)` returns a dictionary that maps each requested target to its Part 2 answer.
4. **No target given:** `most_repeated_window(nums, k)` finds the window in which some single value appears the most times. It returns the pair `(start, value)`, or `None` when no window fits.

## Follow-ups

The first follow-up comes from the source. The others were added for this bank.

1. You can list every qualifying window. How do you change the code to return the single best window?
2. Could you store counts for every prefix of the array? What does that cost, and when would you prefer it?
3. The numbers arrive one at a time and you may read them only once. Write `best_window_start_from_stream(values, k, target)` with the Part 2 contract.
4. Suppose that `k` is almost as long as the array. Does Part 2 need to look at every element?
5. The array no longer fits on one machine. How would you split the work?

## Assumptions

- **Output of Part 1:** It returns starts, as the reported signature shows. Ask the interviewer, because the short summary can be read either way.
- **Window too long:** When `k > len(nums)`, Part 1 returns `[]` and Part 2 returns `-1`. An empty array follows this rule for every positive `k`.
- **Window size of zero or less:** Part 1 returns `[]` and Part 2 returns `-1`. The reported code does this, so this bank keeps it and raises no error. The same rule holds in the variants.
- **Absent target:** Part 1 returns `[]`. Part 2 returns `0` when a window fits, because all windows tie at zero copies.
- **Ties in Part 2:** The smallest start wins. When every element is the target, Part 1 returns every start and Part 2 returns `0`.
- **Window size of one:** Part 1 returns each index that holds the target. Part 2 returns the first such index, or `0` when the target is absent.
- **Ties in `most_repeated_window`:** The smallest start wins, and then the smallest value within that window.
- **Partial windows:** A window that would run past the end of the array does not count.
- **Many targets:** A repeated target appears once in the dictionary. Every target maps to `-1` when no window fits.
- **Stream:** Its length is unknown until it ends. The result is `-1` when it ends before `k` values arrive.
- **Input:** The functions do not change `nums`.
