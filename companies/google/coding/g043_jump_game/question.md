# g043: Jump Game (reach the last index)

**Metadata:** kind coding, topic dynamic programming on 1-D arrays and grids, roles SWE (useful for Research Scientist / Engineer coding rounds), level L4, round Onsite Coding 2 (R2), reported Sep 2026, mentions 1.

**Source:** a reported Google interview (Sep 2026). The same loop used Meeting Rooms II (g001) in Coding 1 and g085 in the design round.

## Problem

You get an array `nums` of non-negative integers and you stand on index 0. The value `nums[i]` is the largest number of steps you may move forward from index `i`. You may move any whole number of steps from 1 up to that value. Decide whether you can land on the last index, and return `True` or `False`.

## Examples

| nums | answer | reason |
|---|---|---|
| `[2,3,1,1,4]` | `True` | Move 1 step to index 1, then 3 steps to index 4. |
| `[3,2,1,0,4]` | `False` | Every path stops at index 3, whose value is 0. |
| `[0]` | `True` | You already stand on the last index. |

## Constraints

- The array has between 1 and 10^4 elements.
- Each value lies between 0 and 10^5.

## Variants

The report did not say which version of Jump Game the interviewer used, so the bank covers the common family.

1. **Base (V0):** Return whether the last index is reachable.
2. **Minimum jumps (V1):** Return the fewest jumps needed to reach the last index, or -1 when it cannot be reached. For `[2,3,1,1,4]` the answer is 2. For `[2,3,0,1,4]` the answer is also 2.
3. **Both directions, reach a zero (V2):** From index `i` you may jump to exactly `i + arr[i]` or `i - arr[i]` when that index is inside the array. Starting from a given index, decide whether you can reach any index whose value is 0. For `arr = [4,2,3,0,3,1,2]` and start 5 the answer is `True`. For `arr = [3,0,2,1,2]` and start 2 the answer is `False`.
4. **Teleport between equal values (V3):** From index `i` you may move to `i - 1`, to `i + 1`, or to any index `j` with `arr[j] == arr[i]`. Return the fewest moves from index 0 to the last index. For `[100,-23,-23,404,100,23,23,23,3,404]` the answer is 3. For `[7,6,9,6,9,6,9,7]` the answer is 1.
5. **Binary string with a jump window (V4):** You get a string `s` of `'0'` and `'1'` with `s[0] == '0'`, plus integers `minJump` and `maxJump` with `1 <= minJump <= maxJump`. From index `i` you may jump to `j` when `i + minJump <= j <= i + maxJump` and `s[j] == '0'`. Decide whether the last index is reachable. For `s = "011010"`, `minJump = 2`, `maxJump = 3` the answer is `True`. For `s = "01101110"`, `minJump = 2`, `maxJump = 3` the answer is `False`.

## Follow-ups

1. Can you solve the base problem in one pass with $O(1)$ extra space?
2. Prove that the greedy method is correct.
3. For the minimum-jumps variant, return one actual shortest path of indices.
4. What changes if the array arrives as a stream and you must answer as each value arrives?
5. What changes if some jumps have a cost, so you want the cheapest path instead of the fewest jumps?

## Assumptions

**Assumptions:**

- The input always has at least one element, as the constraints say. The code still returns `True` for an empty base input, and the bank states that choice as a convention.
- A single-element array is already at the goal, so V0 returns `True` and V1 returns 0.
- Values are non-negative in V0, V1 and V2. V3 allows any integers, because it only compares values for equality.
- In V1 the bank returns -1 for an unreachable goal. The classic version guarantees reachability, so the interviewer may drop that case.
- In V2 a jump that would leave the array is not allowed. The start index is valid.
- In V4 the last character may be `'1'`, and then the answer is `False`.
- Since the report called the variant unspecified, the bank prepares V0 and V1 in full and the others as likely follow-ups.
