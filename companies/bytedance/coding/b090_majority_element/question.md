# b090: Majority element in linear time without sorting

**Kind:** coding. **Topic:** arrays, hashing and prefix sums. **Roles:** untagged. **Level:** untagged. **Round:** untagged. **Reported month:** not shown. **Mentions:** 1. **Difficulty:** untagged.

**Source:** a reported ByteDance interview (month not shown). Only two titles were available. One names the majority element problem, and the other names a variant in linear time without sorting. The source shows no statement, example, limit or follow-up. The rest of this page uses the standard form of the problem.

## Problem

You receive a list `nums` of $n$ integers. One value fills more than half of the positions, so it occurs more than $n/2$ times. This value is called the majority element.

Return the majority element. Your solution must run in linear time, and it may not sort the list.

## Examples

The source shows no example. The first two are the usual examples of the standard problem, and I wrote the others:

| Input | Output | Reason |
|---|---|---|
| `[3,2,3]` | `3` | The value 3 occurs 2 times, and 2 is more than 1.5. |
| `[2,2,1,1,1,2,2]` | `2` | The value 2 occurs 4 times, and 4 is more than 3.5. |
| `[7]` | `7` | One item out of one is more than half. |
| `[-1,-1,-1,5,6]` | `-1` | Negative values are allowed, and 3 is more than 2.5. |
| `[4,9,9,4,4]` | `4` | The value 4 occurs 3 times, and 3 is more than 2.5. |

## Constraints

- The source asks for linear time and no sorting. It gives no limit on $n$ or on the values.
- The base problem promises that a majority element exists, as the standard form does.
- The usual next request is $O(1)$ extra space, so aim for it.

## Variants

The source calls the problem a variant, but it does not say what changed. These four variants are my additions:

1. **No promise (`majority_or_none`):** A majority may not exist. Return the majority element, or `None` when there is none.
2. **More than n/k times (`frequent_elements`):** You also receive an integer `k` that is at least 2. Return every value that occurs more than $n/k$ times, in the order of first appearance. Aim for $O(k)$ extra space.
3. **Fixed-width integers (`majority_fixed_width`):** Every value is a signed integer of `bits` bits, with 32 as the default. A majority is promised. Solve the base problem by looking only at the binary digits of the values.
4. **Data in chunks (`majority_from_chunks`):** The list is split into chunks that sit on different machines. Return the majority of all the data together, or `None`. Each machine may send only a constant amount of data per round.

## Follow-ups

The source shows no follow-up. These are the ones I would expect:

1. **Correctness:** Why does the constant-space method work? Give a short proof.
2. **One pass over a stream:** The data can be read only once, and a majority is not promised. Can you still give a certain answer in constant space?
3. **Sorted input:** The list is already sorted. Can you beat linear time?
4. **At least half:** What changes if the value must fill at least half of the positions, and not more than half?
5. **Random choice:** Can random sampling solve the base problem in constant space?
6. **Many range queries:** The list is fixed, and each query asks for the majority of `nums[left..right]`. How do you answer fast?

## Assumptions

1. **Tie rule:** The count must be strictly greater than $n/2$. In `[1,1,2,2]` each value fills exactly half, so there is no majority. The same strict rule holds for $n/k$.
2. A majority is unique when it exists, because two values cannot both fill more than half of the positions.
3. **Broken promise:** `majority_element` and `majority_fixed_width` raise `ValueError` when no majority exists. This includes an empty list.
4. **Empty input:** `majority_or_none` and `majority_from_chunks` return `None` for empty data. `frequent_elements` returns an empty list. Empty chunks are allowed.
5. **Bad arguments:** `frequent_elements` raises `ValueError` when `k` is below 2. `majority_fixed_width` raises `ValueError` when `bits` is below 1 or when a value does not fit in `bits` signed bits.
6. The list is in memory and can be read more than once. The one-pass case is a follow-up.
7. No function changes its input.
8. Extra space is counted in machine words, and one word holds one value or one count.
