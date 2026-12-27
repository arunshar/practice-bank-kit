# p106: Solution

**Clarifying questions:**

- Should the first copy of a value survive, or should every repeated value become 0?
- Can the values be negative? What is the largest value?
- Should I change the list in place or return a new one?
- Is a hash set allowed for spotting repeats?

**Brute force:** For each position, scan the earlier positions to see whether the value already appeared. This costs $O(n^2)$ time. Then order the list by repeatedly picking the smallest remaining item, which also costs $O(n^2)$ time. The extra memory is $O(n)$ for the output.

**Optimal approach:** The work has two separate parts.

1. Walk the list once and remember the values seen so far in a set. A value that is already in the set becomes 0. This takes expected $O(n)$ time.
2. Order the result with heap sort. A heap is a tree stored inside the array, where each parent is at least as large as its children. The largest item is therefore at index 0. Swap it to the end, shrink the heap by one, and repair the heap. Repeat until one item is left.

The key insight is that the two parts do not depend on each other, and the second part is the real decision. Heap sort is not on the banned list, works for any integers and needs no extra array.

**Why it is optimal:** Suppose all $n$ values are distinct. Then nothing becomes 0, and the output is the input in sorted order. So this task is at least as hard as sorting. A sort that only compares items must tell apart $n!$ input orders. It needs at least $\log_2(n!) = \Theta(n \log n)$ comparisons in the worst case. This bound holds for comparison sorting only. A known small value range allows a faster method (variant 3).

**Complexity:** The time is $O(n \log n)$ in the worst case, plus expected $O(n)$ for the set. The extra memory is $O(n)$ for the set and the returned copy. The sort itself uses $O(1)$ extra memory.

**Variants:**

| Variant | Function | Method | Time | Extra memory |
|---|---|---|---|---|
| Keep first copy (base) | `zero_repeats_and_sort` | set, then heap sort | $O(n \log n)$ | $O(n)$ |
| Zero every repeated value | `zero_all_repeated_and_sort` | count, then heap sort | $O(n \log n)$ | $O(n)$ |
| Values in $0..K$ | `zero_repeats_and_sort_bounded` | presence table (counting sort idea) | $O(n + K)$ | $O(n + K)$ |
| Very small input | `zero_repeats_and_sort_small` | set, then insertion sort | $O(n^2)$ | $O(n)$ |
| Change the list itself | `zero_repeats_and_sort_in_place` | heap sort, then compact | $O(n \log n)$ | $O(1)$ |

In the bounded variant, a table records which values are present. Write each present non-zero value once, and leave every other slot as 0. All values are non-negative here, so the zeros go first. No set is needed.

In the in-place variant, sort first. Equal values are then neighbors. Keep one copy of each value at the front, in order. Move the non-negative ones to the end of the list, working from right to left. Fill the gap with zeros.

**Follow-ups:**

- **Which meaning do you want?** "I will keep the first copy, so each value survives once. If you want every repeated value removed, I count first and keep only the values with a count of 1."
- **What range can the values have?** "If they are in 0 to 1000, I use a table indexed by value and get $O(n + K)$ time. If the range is unknown, I use heap sort, because a table sized by the largest value could be huge."
- **Does the position of the zeros matter?** "Ascending order fixes it. With non-negative values the zeros are at the front. With negative values they sit in the middle." The source says the zeros go to the front, which holds only for non-negative values.
- **Can negative values appear?** "If so, a table indexed directly by the value breaks. I would offset by the minimum value or use heap sort."
- **How do the options compare?** "Insertion sort is short and makes at most $75 \cdot 74 / 2 = 2775$ comparisons here. It is also linear on sorted input. Heap sort scales better. The table method is faster when the range is small."
- **What if a hash set is banned?** "I sort first and compare neighbors, which is the in-place variant."

**Pitfalls:**

- Coding one meaning of "duplicate" without asking.
- Calling `sorted` or `list.sort` out of habit, or using a library heap to get around the ban.
- Using a negative value as a list index. Python reads it from the end of the list and raises no error.
- Taking the maximum of an empty list in a counting version.
- Assuming the zeros are always at the front.
- Sorting first and zeroing later, then forgetting that the new zeros break the order.
- Letting the sift-down step read past the current end of the heap.

**How to say it in the interview:**

1. "Let me confirm the meaning. For `[1,2,2,3,3,3]`, do you want `[0,0,0,1,2,3]` or `[0,0,0,0,0,1]`?"
2. "What range do the values have, and can they be negative?"
3. "Finding repeats takes one pass with a set. The sort is the real choice."
4. "With only 75 items, insertion sort is fine. With general integers at scale, I would write heap sort. With a small range, I would use a table."
5. "I will write heap sort with an iterative sift-down, then trace a short example."
6. "I will test an empty list, all equal values, negatives and zeros in the input."
