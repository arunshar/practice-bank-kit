# Solution for c033: Find all elements equal to K in a sorted array

**Clarifying questions:**

- Do you want the positions as a range, the count, or a copy of the elements? A copy costs time for every element that it returns.
- What should I return when K is missing?
- What does the search tool take and return? Can it take a comparison function or a sub-range of positions?
- Does "only one search" mean one kind of search, or one call in total?
- May I read elements by position and compare them myself?
- Does the element type have a next value? Is it a fixed-width integer?
- Do you want code, or an argument about what the tool can express?

**Brute force:** Scan the array and record the first and last match. This takes $O(n)$ time and $O(1)$ space. A tempting improvement finds one copy by binary search and then walks outward in both directions. That takes $O(\log n + m)$ time for $m$ copies, so it is still $O(n)$ when the whole array equals K.

**Optimal approach:** Search for the two ends separately. Neither search looks for K itself. Each one looks for the position where a yes/no question changes its answer.

- For the left end, ask "is this element less than K?". The answers are yes for a while and then no from there on. The first no is `lower_bound(K)`.
- For the right end, ask "is this element at most K?". The first no is `upper_bound(K)`.

The key insight is that both searches run over positions. They need the array to be sorted and they need comparisons with K. They need no arithmetic on values. The code puts the loop in `count_leading(length, holds)` and passes it a different question each time.

The loop keeps one invariant. The question is true at every position before `low`, and it is false at every position from `high` onward. Each step halves the gap, and the loop stops when `low == high`.

When K is missing, no element lies between the two questions, so both searches return the same insertion position. The empty range needs no special case.

**Why it is optimal:** Count the possible answers for an array of length $n$. There are $n(n+1)/2$ nonempty ranges and $n+1$ empty ones, so there are $(n+1)(n+2)/2$ answers, and each one can occur. A method that learns only from two-outcome comparisons must have a separate outcome path for each answer. It therefore needs at least $\log_2 \frac{(n+1)(n+2)}{2}$ comparisons in the worst case, which is $\Omega(\log n)$. The two searches use at most $2\lceil \log_2(n+1) \rceil$ comparisons. The lower bound is larger than $2\log_2(n+1) - 1$. So when $n+1$ is a power of two, the two searches match the bound exactly.

**Complexity:** The baseline takes $O(\log n)$ time and $O(1)$ extra space. Copying the $m$ matches adds $O(m)$ time and space.

**Variants:**

1. **Baseline:** `equal_range` runs the two searches above.
2. **One search tool, integers:** No integer lies strictly between $K$ and $K+1$. The first element greater than $K$ is therefore the first element that is at least $K+1$. The answer is `left = lower_bound(K)` and `right = lower_bound(K + 1)`. It works even when $K+1$ is not in the array. This is the answer that the source reports.
3. **Other types:** The integer trick needs a next value, meaning the smallest value greater than K. The types differ here, and the details are worth saying.
   - **Floats:** `K + 1` is wrong because many floats lie in between. A fixed-size float type still has a next value, and `math.nextafter(K, math.inf)` returns it. Infinity and NaN need care.
   - **Strings:** The source lists strings among the types without a successor. For unbounded strings in plain code point order, a next value does exist, and it is K followed by the zero character. It fails when strings have a fixed maximum length, or when the order comes from a locale or ignores case.
   - **Custom objects, fractions and decimals of any precision:** There may be no next value. Then I need `upper_bound`, or a search that accepts my own question. `equal_range_by_order` needs only a strict "comes before" function.
4. **One search call:** Call the tool once for `left`. If the element there is not K, the range is empty. Otherwise read positions `left + 1`, `left + 2`, `left + 4` and so on until one passes the last copy. Then run a binary search between the last two reads. The extra work is $O(\log m)$ for $m$ copies, on top of the one search call. If my own index search is allowed, a plain binary search on `[left, n)` is simpler and takes $O(\log n)$.
5. **A more general tool:** `count_leading(length, holds)` takes a yes/no question about a position. One such tool gives both ends. C++ calls this idea `std::partition_point`. `std::lower_bound` also accepts a comparison function, so it can act as `upper_bound` with no successor:

```cpp
// The same position as std::upper_bound(first, last, key).
auto right = std::lower_bound(first, last, key,
    [](const T& element, const T& k) { return !(k < element); });
```

   I compiled this comparison with `-std=c++17` and checked it against `std::upper_bound` on small string arrays.
6. **Settle the limit:** No finite number of calls is enough for fractions. Suppose the array has two elements and the first is K. Answer every call `search(v)` with 0 when $v \le K$, and with 2 when $v > K$. When the calls end, pick a fraction $x$ strictly between K and the smallest value above K that was tried. The arrays `[K, K]` and `[K, x]` both agree with every answer given. Their ranges are `(0, 2)` and `(0, 1)`, so any fixed output is wrong for one of them. The answers never depended on $x$, so choosing each call from earlier answers does not help. `same_answers_pair` builds the two arrays.

**Follow-ups:**

1. **Next value or both searches?** If the type has a next value that I can compute, `lower_bound` alone is enough. Otherwise I ask for `upper_bound`, a custom comparison, or element reads. Any one of these three restores $O(\log n)$.
2. **What does each search return?** `lower_bound(K)` returns the first position whose element is not less than K. `upper_bound(K)` returns the first position whose element is greater than K. Both return $n$ when there is no such element, so both return 0 on an empty array. Their difference is the number of copies, and it is 0 when K is missing.
3. **Implementation or argument?** I ask directly. If elements can be read and compared, I give an implementation. If the tool accepts only values and the type is dense like fractions, I give the two-array argument from variant 6.
4. **Largest fixed-width value:** `K + 1` overflows. In C++ this is undefined behavior for signed integers, and unsigned integers wrap to 0. Nothing can exceed the largest value, so the right end is $n$ and the second call is not needed.
5. **Sub-ranges without reads:** This does not help when the value searched is K. Every position from `left` onward holds an element that is at least K. So a search for K that starts at any `mid >= left` returns `mid`, whether that element equals K or not. Searches for larger values meet the same argument as variant 6. The arrays `[K, K]` and `[K, x]` also give equal answers on every sub-range.
6. **Disk or inserts:** On disk, each probe can cost a page read, so I would use a B-tree or a sparse index of page keys. The two ends are then two descents. For frequent inserts, a sorted array costs $O(n)$ for each insert. A balanced tree that stores subtree sizes gives the position of both ends in $O(\log n)$ and also supports $O(\log n)$ updates.

**Pitfalls:**

- Do not walk outward from one match. It is linear when K fills the array.
- Do not use `K + 1` for a float key. With the array `[3.5]` and K = 3, the range from 3 to 4 wrongly includes 3.5.
- Do not say that floats never have a next value. Say that `K + 1` is not that value.
- Do not mix loop styles. A half-open interval uses `high = n`, `low < high` and `high = middle`. Mixing it with a closed interval causes missed elements or an endless loop.
- In C++, write `low + (high - low) / 2`, because `low + high` can overflow.
- Do not read `values[left]` before checking `left < n`.
- Do not check that the array is sorted on every query. The check costs $O(n)$.
- Decide equality with the ordering, not with `==`, when objects compare on one field only.

**How to say it in the interview:**

1. "I will return a half-open range, so an empty range covers the missing case. Is that fine?"
2. "I search twice over positions. The first search finds where elements stop being less than K. The second finds where they stop being at most K. That is $O(\log n)$ even if every element is K."
3. "If I have only `lower_bound` and the elements are integers, I call it for K and for K plus one. I treat the largest integer separately because of overflow."
4. "That step used a fact about values, that nothing lies between K and K plus one. It is not true for every ordered type. Does this type have a next value?"
5. "If it does not, I would like `upper_bound`, a custom comparison, or permission to read elements. Any one of them keeps it logarithmic."
6. "If I get none of them and the type is dense, I can show that it cannot be done. Two arrays, K K and K x, give the same answers when x is closer to K than anything I tried."
