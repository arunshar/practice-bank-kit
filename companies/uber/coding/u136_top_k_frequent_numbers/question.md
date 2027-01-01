# u136: The k most frequent numbers in an array

**Metadata:** kind: coding | topic: heaps, top-k, intervals and sweep line | roles: SWE | level: not given | round: phone screen | reported month: Jan 2026 (last asked 2026-01-10) | mentions: 1 | difficulty: medium | listed frequency: single report

**Source:** a reported Uber interview (Jan 2026). The source gives a full statement, two examples and the limits. It also asks for more than one method and a comparison between them. This entry started from the same question in the Apple bank (p046), and its text, code and tests were rewritten for this page.

## Problem

The input is an integer array `nums` together with a number `k`. Find the `k` different values that occur most often in `nums`, and return them in any order.

The inputs are chosen so that exactly one set of `k` values is correct.

Implement `top_k_frequent(nums, k)`.

## Examples

The first two examples come from the source. The others are mine.

| `nums` | `k` | Answer | Reason |
|---|---|---|---|
| `[1, 2, 2, 3, 3, 3]` | 2 | `[2, 3]` | 3 appears three times and 2 appears twice. |
| `[7, 7]` | 1 | `[7]` | There is only one value. |
| `[-5, -5, -5, 4, 4, 0]` | 2 | `[-5, 4]` | Values can be negative. |
| `[6, -2, 6, 9]` | 3 | `[6, -2, 9]` | `k` equals the number of different values, so all of them are returned. |
| `[4, 4, 9, 9]` | 1 | `[4]` | This input breaks the promise of a unique answer. The tie rule under Assumptions settles it. |

## Constraints

These limits come from the source.

- `1 <= len(nums) <= 10^4`
- `-1000 <= nums[i] <= 1000`
- `k` is at least 1 and at most the number of different values in `nums`.

## Variants

The source has no variant. These two are mine. Both return their results with the most frequent value first, and they return everything when there are fewer than `k` different values.

1. **Stream:** The numbers arrive one at a time, and the current answer can be requested at any moment. Write a class `TopKStream(k)` with `add(num)` and `top_k()`.
2. **Several servers:** Each server holds its own part of the numbers. Return the exact answer for all parts together. Write `top_k_from_servers(server_values, k)`, where `server_values` holds one list per server. For `[[1, 1, 1, 9, 9], [2, 2, 2, 9, 9]]` and `k = 1`, the answer is `[9]`.

## Follow-ups

The first one comes from the source. The others are mine.

1. Solve the problem in two more ways, and say when you would choose each method. The coding forms are `top_k_frequent_second_method(nums, k)` and `top_k_frequent_third_method(nums, k)`. They follow the same rules as the base function.
2. All values lie between -1000 and 1000. Does that help?
3. Each server sends only its own `k` most frequent values. Is it enough to merge those lists?
4. Only the last 10,000 numbers of a stream should count. What changes?
5. The counts of all different values do not fit in memory. What can you do?

## Assumptions

- **Order:** The base function and the two other methods may return the values in any order.
- **Ties:** If several values tie for the last place, the smaller values are returned. The source promises that this does not happen. The rule makes every result testable. The two variants also use it to order equal counts.
- **Range of `k`:** `k` must be an integer of at least 1, and a Boolean does not count as an integer. Any other value raises `ValueError`. The base function and the two other methods also raise it when `k` is larger than the number of different values, so an empty array raises it for every `k`.
- **Empty variants:** An empty stream, an empty list of servers and servers without numbers give an empty result.
- **Not checked:** The code does not check the length of `nums`, the range of its values or their types.
- **Side effects:** No function changes its input.
