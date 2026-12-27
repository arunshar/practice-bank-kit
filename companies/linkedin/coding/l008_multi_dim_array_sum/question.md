# l008: Sum of an array with an unknown number of dimensions

**Kind:** coding | **Topic:** backtracking and recursion | **Roles:** MLE, Infra Eng | **Level:** Staff MLE in one report, otherwise untagged | **Round:** phone screen, coding part listed as 30 minutes | **Reported month:** Oct 2026 | **Mentions:** 3 related discussions on the listing page, 2 of them counted in the trends report

**Source:** a reported LinkedIn interview (Oct 2026). A full problem statement was available for the version that takes a dimension list. The other version came with a short statement and no input and output pair.

## Problem

You are given an object that stores a rectangular array of integers. The number of dimensions, $k$, is not known until the program runs. It may be 1, 3 or 12.

The object offers two methods, and you may use nothing else:

- `getDims()` returns a list with the size of each dimension.
- `get(indices)` returns one element. The argument holds exactly one index per dimension, and each index starts at 0 and stays below the size of its dimension.

Write `arraySum(m)`, which returns the sum of every element. You may not look at how the object stores its data. You also may not write a fixed number of nested loops, because $k$ differs between inputs.

## Examples

Example 1 comes from the source.

```text
dimensions = [2, 3]
values     = [1, 2, 3, 4, 5, 6]
answer     = 21
```

The rows are `[1, 2, 3]` and `[4, 5, 6]`. The `values` list is in row-major order, which means that the last index changes fastest. Only the test driver sees this list, and it uses the list to build the array object.

Example 2 has its shape from the source. The values and the answer are mine.

```text
dimensions    = [2, 2, 3]
values        = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]
get([0, 1, 2]) = 6
answer        = 78
```

Examples 3 to 5 are mine.

```text
dimensions = [3, 0, 2]    values = []            answer = 0
dimensions = [1, 1, 1]    values = [-7]          answer = -7
dimensions = [4]          values = [5, -5, 9, 1] answer = 10
```

## Constraints

The original report gave no limits. The source page added the limits below to make the exercise runnable, so treat them as unconfirmed.

- $1 \le k \le 15$.
- $0 \le$ `dimensions[d]` $\le 200000$.
- The number of elements $N$ is the product of all sizes, and $0 \le N \le 200000$.
- Each element is an integer in $[-10^9, 10^9]$.
- If any size is 0, the array has no elements and the answer is 0.

## Variants

1. **Sizes as an argument (source, Staff MLE):** The object has only `get(indices)`, and the sizes arrive in a separate list. Write `sum_kd_array(array, dimensions)`.
2. **Two styles (source advice):** The source suggests practicing two different ways to write the solution. Write the second one as `sum_kd_array_alternative(array, dimensions)`. It returns the same value.

## Follow-ups

The sources report no follow-ups. The source does advise asking whether `get` is expensive. These follow-ups are mine, and they are ones an interviewer could plausibly ask.

1. Each `get` is a slow network call. How do you finish sooner? Write `sum_positions(array, dimensions, start, stop)`, which sums only the elements at row-major positions `start` to `stop - 1`. Then write `sum_with_workers(array, dimensions, workers)`, which returns the full sum with up to `workers` calls to `get` in progress at once.
2. Can you use fewer than $N$ calls to `get`?
3. What changes in Java or C++, where integers have a fixed width?
4. What changes if the elements are floating point numbers?
5. What happens when $k$ is in the thousands and most sizes are 1?
6. How would you change the interface if you owned it?

## Assumptions

- **Empty dimension list:** An array with zero dimensions holds one element, so the answer is `get([])`. The source limits start at $k = 1$, so this case is my choice.
- **Size 0:** The answer is 0, and `get` is not called.
- **Invalid sizes:** A negative size, or a size that is not an integer, raises `ValueError`. This check comes first, so `[0, -1]` raises an error.
- **Shape:** The array is rectangular, and the given sizes match the object.
- **Calls to get:** Each element is read exactly once, because `get` may be expensive.
- **Index argument:** `get` accepts a list, reads it during the call, and neither changes it nor keeps it.
- **Position range:** `sum_positions` includes `start` and excludes `stop`. If they are equal, the answer is 0. Unless $0 \le$ `start` $\le$ `stop` $\le N$, it raises `ValueError`.
- **Workers:** `workers` must be an integer of at least 1, or the function raises `ValueError`. The object must allow `get` calls from several threads.
- **No changes during the sum:** Nobody changes the array while the function runs.
