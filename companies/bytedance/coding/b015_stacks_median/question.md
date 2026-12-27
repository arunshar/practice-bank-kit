# b015: Min stack, max stack and running median

**Metadata:** kind coding | topic heaps, top-k, intervals and sweep line | roles MLE, SWE | level untagged | round phone screen and onsite coding (60 min) | reported Aug to Oct 2026 | mentions 3 | difficulty hard

**Source:** This is a reported ByteDance interview (Aug to Oct 2026). The main question page was available in full. The listing card was only a short summary, and the onsite report covered only the running median with some sections missing.

## Problem

One round asks for three small data structures, and each part is harder than the one before it. All values are integers.

1. **MinStack:** Support `push(value)`, `pop()`, `top()` and `getMin()`. `getMin()` returns the smallest value that is in the stack now, and it must run in $O(1)$ time.
2. **MaxStack:** Support `push(value)`, `pop()`, `top()` and `getMax()`. `getMax()` returns the largest value that is in the stack now, and it must run in $O(1)$ time.
3. **MedianFinder:** Values arrive one at a time. `addNum(num)` records one value, and `findMedian()` returns a float, the median of every value recorded so far. The new median must be ready within $O(\log n)$ time after each insertion, so the program must not sort everything again.

The median is the middle value in sorted order when the count is odd. It is the mean of the two middle values when the count is even.

**Practice form of part 3:** The input is a JSON object `{"nums":[...]}` in arrival order. Print a JSON array that holds the median after each insertion. The source added this form and its limits for practice, and the original report gave only the problem name.

## Examples

**From the source:**

| Input | Output |
|---|---|
| `{"nums":[1,2,3]}` | `[1.0,1.5,2.0]` |

**Written for this bank:** The source shows no example for the two stacks, so the traces below are ours.

| Structure | Steps | Results |
|---|---|---|
| MinStack | push 5, 3, 7, 3, then `getMin`, `pop`, `top`, `getMin` | 3, 3, 7, 3 |
| MinStack | continue with `pop`, `pop`, `top`, `getMin` | 7, 3, 5, 5 |
| MaxStack | push 5, 1, 5, then `getMax`, `pop`, `top`, `getMax` | 5, 5, 1, 5 |
| MedianFinder | add 5, 2, 8, 2, -1 and read the median each time | 5.0, 3.5, 5.0, 3.5, 2.0 |

## Constraints

- `getMin` and `getMax` take $O(1)$ time. This bank asks the same of `push`, `pop` and `top` in the first two parts.
- `addNum` takes $O(\log n)$ time.
- The practice form uses `1 <= len(nums) <= 2 * 10^5` and `-10^9 <= nums[i] <= 10^9`.
- The onsite report promises that `findMedian` is never called on an empty collection.
- The source gives no size limits for the two stacks.

## Variants

1. **Two forms of MinStack:** Write it once with one stack of pairs, and once with a second stack that holds only the running minimums. The second class is `MinStackTwoStacks`. The source suggests practising both.
2. **MaxStack with popMax:** Add `peekMax()`, which reads the maximum, and `popMax()`, which removes it from wherever it sits. The source calls this the usual extended version, and it does not say whether the interviewer required it. The class is `PopMaxStack`.
3. **Batch medians:** Return the list of all running medians for a given array, with `running_medians(nums)`. The function `running_medians_json(text)` reads and returns the JSON text of the practice form.

## Follow-ups

1. How would `MaxStack` change if it also had to keep the running median?
2. Every value is an integer from 0 to 100. Which structure suits this fixed range better?
3. The stream does not fit in memory, and an approximate quantile is good enough. How does the design change?
4. How can values be removed while the median stays correct?
5. Many threads use the structure, and most of them only read. How would you synchronize it, and what goes wrong when the state is split into partitions?

The source lists all five follow-ups. The tests use these class names, which are choices of this bank:

- **Follow-up 1:** `MedianMaxStack` has `push`, `pop`, `popMax`, `top`, `getMax` and `findMedian`.
- **Follow-up 2:** `BoundedMedian(low=0, high=100)` has `add`, `remove` and `findMedian`.
- **Follow-up 3:** `ReservoirQuantile(capacity, seed=None)` has `add` and `quantile(fraction)`, and it keeps at most `capacity` values.
- **Follow-up 4:** `RemovableMedian` has `add`, `remove` and `findMedian`.
- **Follow-up 5:** `PublishedMedian` has `addNum`, `findMedian` and `snapshot()`. A snapshot is a matching pair `(count, median)`, and the median is `None` when the count is 0.

## Assumptions

Each item below settles a point that the source leaves open, apart from the median definition and the stated limits.

- **Empty stack:** `pop`, `top`, `getMin`, `getMax`, `peekMax` and `popMax` raise `IndexError`. This matches a Python list.
- **Empty median:** `findMedian` raises `ValueError`. This case cannot occur under the promise of the onsite report.
- **Return value of pop:** `pop` and `popMax` return the value that they remove.
- **popMax:** It is treated as an optional extension, so `MaxStack` does not have it and `PopMaxStack` does.
- **Ties in popMax:** When several copies of the maximum exist, `popMax` removes the copy nearest the top. The order of all other values does not change.
- **Duplicates:** Every copy counts separately in the stacks and in the median. Removing a value removes one copy.
- **Values:** Only integers are allowed. A bool, a float, a string or `None` raises `TypeError` and changes nothing.
- **Median type:** The result is a float, also for an odd count. It is exact for values within the stated limits.
- **Empty batch:** `running_medians([])` returns `[]`, although the practice form does not allow it.
- **Removing a missing value:** `remove` raises `ValueError` and changes nothing.
- **Fixed range:** Both ends, 0 and 100, are allowed. A value outside the range raises `ValueError`.
- **Median of the max stack:** In follow-up 1, the median covers the values that are in the stack now. Popped values no longer count.
- **Approximate quantile:** For a sample of size $k$, `quantile(q)` returns the value at rank $\max(1, \lceil qk \rceil)$. The code first rounds $qk$ to 9 decimals, so that a fraction such as 0.07 of 100 values gives rank 7. It does not average two values, so it can differ from the exact median on an even count. A capacity below 1, a fraction outside 0 to 1, and a query before the first value raise `ValueError`.
