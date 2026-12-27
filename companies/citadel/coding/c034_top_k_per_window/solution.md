# c034 solution: Largest K elements of every window

**Clarifying questions:**

- Does the window move by one element, and do you want full windows only? This bank says yes to both.
- Do you want the `K` elements in order, largest first? This bank returns them in that order.
- Do equal values count separately? They do here, and variant 3 covers distinct values.
- How large are `W` and `K`? A small `W` changes which option I would ship.
- Is the whole array available, or do the numbers arrive one at a time?
- Do you want working code, or a discussion of the store and its operations?

**Brute force:** Copy each window, sort it and take the first $K$ elements. There are $n - W + 1$ windows, so the time is $O(n W \log W)$. It uses $O(W)$ extra memory. It repeats almost all of its work, because two neighbouring windows differ by one element that leaves and one that enters.

**Optimal approach:** Keep the window's elements in a store that stays in order, and change it by two elements per step. The store must do three things:

1. It inserts one value.
2. It erases one copy of a given value, because the leaving element can sit anywhere in the order.
3. It walks from the largest value downward, without changing anything.

An ordered multiset offers all three. A balanced binary search tree is the usual way to build one. Insert and erase take $O(\log W)$, and the walk from the high end reads $K$ elements.

The invariant is short. After each step, the store holds exactly the elements of the current window. The first $K$ elements of the walk are therefore the answer.

Python has no ordered multiset in its standard library, so `ValueBag` builds one as a skip list. A skip list is a sorted linked list with extra levels of links that jump ahead. It is kept in descending order here, so `largest(k)` reads the first `k` nodes. Its $O(\log W)$ cost is an expected cost, because node heights are random. A balanced tree gives the same bound in the worst case.

**Why it is optimal:** The answer itself has $(n - W + 1) K$ numbers. When $W \le n/2$, that is more than $nK/2$ numbers, so every method that writes them out needs $\Omega(nK)$ time. The ordered store takes $O(n \log W + nK)$. The two bounds match when $K$ is at least about $\log W$.

For a smaller $K$, the $\log W$ term is extra cost. Variant 5 removes it and reaches $O(nK)$, which matches the output bound for every $K$ when $W \le n/2$. The ordered store is still the answer that the source points to. It works on a live stream, and it also handles windows whose size changes.

**Complexity:** Building and updating take $O(n \log W)$ expected time, and the walks take $O(nK)$. Extra memory is $O(W)$ expected, not counting the output.

**Variants:**

1. **Only the maximum:** Use a monotonic queue of indices whose values fall from front to back. A new element removes every candidate at the back that is not larger, because the new one is at least as large and leaves later. The front is the maximum. Each index enters once and leaves at most once, so the total time is $O(n)$ with $O(W)$ memory.
2. **The store:** `ValueBag` is the skip list above. The call `erase` first finds the last node above the value on every level. The next node on level 0 is then the first copy, if one exists. The check happens before any link changes, so a missing value leaves the bag as it was.
3. **Distinct values:** Keep a count for each value next to the ordered store. Insert a value into the store when its count goes from 0 to 1. Erase it when the count returns to 0. In C++, a `std::map` from value to count does both jobs.
4. **Only the sum:** Split the window into two stores. `top` holds the $K$ largest elements and `rest` holds the others. The boundary between them moves by at most one element per step, so a running total needs $O(\log W)$ expected time per step. The cost does not depend on $K$. Integers keep the total exact. Floats would collect rounding error after many additions and subtractions.
5. **A second method:** Cut the array into blocks of length $W$. A window that starts inside a block is a tail of that block plus a beginning of the next one. Compute the best $K$ of every tail by scanning the block from right to left. Grow the best $K$ of the beginning as the window moves. Merging the two short sorted lists gives the answer in $O(K)$. The total time is $O(nK)$. The tails of one block need $O(WK)$ memory, and a full block must arrive before its tails can be computed.

**Follow-ups:**

1. **Which operations and which structure:** The store needs insert, erase by value and ordered traversal from the high end. That contract is an ordered multiset. A balanced tree, a skip list or a sorted array can implement it, and only the costs differ. Repeats matter here, so a plain set needs either a count per value or a pair of value and index as its key.
2. **The queue for larger K:** The queue for the maximum does not carry over directly. Take `[5, 3, 8, 1, 6]` with `W = 3` and `K = 2`. When 8 arrives, the queue drops 5 and 3. The second largest element of `[5, 3, 8]` is 5, and it is gone. The safe rule for general $K$ drops an element only after $K$ later elements are at least as large. The queue would then need a counter per element, and its contents would no longer be in sorted order.
3. **One heap:** A heap shows only its top. Reading $K$ elements by popping costs $O(K \log W)$, and every live element must be pushed back. The leaving element can be anywhere in the heap, so the heap must keep expired entries and skip them later. A second small heap over positions can read the top $K$ in $O(K \log K)$ without popping. It does not solve the expired entries, because they must be skipped during that walk.
4. **Comparison:** This table lists the cost per step.

| Option | Update | Read the top K | Main weakness |
|---|---|---|---|
| Monotonic queue | $O(1)$ amortized | maximum only | it drops values that a larger $K$ needs |
| Heap with lazy deletion | $O(\log n)$ amortized | pop and push back | expired entries can grow to $O(n)$ unless you rebuild the heap |
| Sorted array | $O(\log W)$ search plus $O(W)$ shifting | $O(K)$ | shifting hurts when $W$ is large |
| Balanced tree or ordered multiset | $O(\log W)$ | $O(\log W + K)$ | pointers make poor use of the cache |
| Two heaps, top K and rest | $O(\log n)$ amortized | sum or K-th value directly | the K elements are not in order, and lazy deletion is still needed |

5. **Code or argument:** I would ask this directly. For an argument, I name the missing operation. A heap interface with only push, pop and top has no erase by value and no ordered walk. For an implementation, I state the contract first and then pick a structure for the given `W`.
6. **Live stream:** The ordered store already works. Keep the last $W$ values in a ring buffer, so that you know which value leaves. Each new number needs one erase, one insert and one walk. If readers ask only sometimes, walk only when they ask.
7. **Window of T seconds:** Keep a queue of (time, value) pairs. Before each insert, erase every element at the front that is too old. One step may erase many elements, but each element is erased once, so the amortized cost stays $O(\log M)$ for $M$ live elements. A window may now hold fewer than $K$ elements, so the output rule must say what to return. The rule must also say whether an element exactly $T$ seconds old still counts.
8. **Small window:** I would ship the sorted array. For `W = 50`, the shift touches a few hundred bytes that sit next to each other in memory. In Python it is short:

```python
from bisect import bisect_left, insort

def top_k_sorted_list(values, window, k):
    ordered = sorted(values[:window - 1])
    result = []
    for right in range(window - 1, len(values)):
        insort(ordered, values[right])
        result.append(ordered[-k:][::-1])
        del ordered[bisect_left(ordered, values[right - window + 1])]
    return result
```

This snippet matched `top_k_per_window` on 3,000 random inputs. One timing run used 200,000 random floats, `K = 5` and Python 3.14 on a laptop:

| W | Sorted list | Skip list | Second method |
|---|---|---|---|
| 50 | 0.07 s | 0.52 s | 0.22 s |
| 1,000 | 0.22 s | 0.88 s | 0.16 s |
| 50,000 | 3.75 s | 1.99 s | 0.22 s |

The sorted list won at the smallest size, and its shifting cost showed at the largest one. These numbers come from a single run, so read them as a rough guide.

**Pitfalls:**

- Do not commit to one implementation too early. The report says that the interviewer steers away from single-use tricks and toward the operations that the store must offer.
- Erase one copy, not all copies. In C++, `multiset.erase(value)` removes every equal element, so use `multiset.erase(multiset.find(value))`.
- Erase the element at index `right - window`. An error of one here keeps the window one element too long or too short.
- Do not report windows before `W` elements have arrived.
- Reject `K = 0`, a negative `K` and `K > W` at the start. In the sorted list, `ordered[-0:]` returns the whole window instead of nothing.
- A NaN compares false with everything, so it silently breaks the order of the store.
- Do not claim that the $\log W$ factor is required for every $K$. The case `K = 1` runs in $O(n)$.

**How to say it in the interview:**

1. "I will assume that the window moves by one, that equal values count separately, and that you want the largest first."
2. "The baseline sorts every window, which costs $O(nW \log W)$. Neighbouring windows differ by only two elements, so I want to update a store."
3. "The store needs insert, erase by value and an ordered walk from the top. That is an ordered multiset."
4. "A monotonic queue is enough for the maximum, but it throws away the 5 in `[5, 3, 8]`, which is the second largest. A heap has no erase by value and no ordered walk."
5. "With a balanced tree, each step costs $O(\log W + K)$. My invariant is that the store equals the current window after each step."
6. "For a small window I would use a sorted array, because the shift is cheap. If only the sum matters, I would split the window into the top `K` and the rest."
