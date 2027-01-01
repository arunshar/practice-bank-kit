# w023: Nearby indices with nearby values, solution

**Clarifying questions:**

- Are both limits inclusive? The source says yes.
- Must the two positions be different? Yes, so an index limit of 0 can never match.
- Can the values be negative, and are they integers? They can be negative, and the base problem uses integers.
- Do you want a yes or no answer, or the pair itself?
- How large can the two limits be? This matters for overflow in C++.

Below, $n$ is the array length, $k$ is `index_diff` and $t$ is `value_diff`.

**Brute force:** For each position $j$, compare its value with the previous $k$ values. This takes $O(n \cdot \min(n, k))$ time and $O(1)$ extra space. With $n = k = 10^5$ it needs about $5 \times 10^9$ comparisons, which is too slow.

**Optimal approach:** Slide a window over the last $k$ positions, and group the values in the window into buckets of width $t + 1$. The bucket id of a value $v$ is $\lfloor v / (t+1) \rfloor$.

The key insight is that the bucket id tells you where a match can be:

- Two integers in the same bucket differ by at most $t$, so they match at once.
- Two integers in neighboring buckets may or may not match, so you compare them.
- Two integers whose ids differ by 2 or more differ by at least $t + 2$, so they cannot match.

Each bucket holds at most one value from the window. A second value in the same bucket would already have ended the search. Each new value therefore needs at most three lookups.

The loop does these steps for each position $j$:

1. If $j > k$, it removes the bucket of `nums[j - k - 1]`, because that position is now too far away.
2. It computes the bucket id of the new value and looks at that bucket and its two neighbors.
3. It returns when a stored value is within $t$.
4. Otherwise it stores the new position in its bucket.

Here is a trace of Example 1, where $k = 2$, $t = 2$ and the width is 3.

| $j$ | Value | Removed | Bucket id | Window before the check (id: value) | Result |
|---|---|---|---|---|---|
| 0 | 10 | none | 3 | empty | store |
| 1 | 4 | none | 1 | 3: 10 | store |
| 2 | 17 | none | 5 | 3: 10, 1: 4 | store |
| 3 | 6 | 10 | 2 | 1: 4, 5: 17 | bucket 1 holds 4, and 6 - 4 = 2, so return `True` |

**Why it is optimal:** Take $n \ge 2$ and $k \ge 1$, and take an array whose values are all more than $t$ apart. The correct answer is `False`. Suppose an algorithm answers without reading some element. Changing that element to equal its neighbor makes the correct answer `True`, but the algorithm still says `False`. It must therefore read all $n$ elements in the worst case, so the time is $\Omega(n)$. The bucket method matches this bound in expectation. This argument does not cover space.

**Complexity:** The time is $O(n)$ in expectation, because each position costs a constant number of hash map operations. The map never holds more than $\min(n, k + 1)$ entries, so the space is $O(\min(n, k))$ for $k \ge 1$. Many hash collisions can make the time worse.

**Variants:**

- **No assumptions about the values:** `has_nearby_similar_reals` keeps the last $k$ values in sorted order. For each new value it checks only the closest value on each side. If the closest one is too far, the others on that side are too far as well. A balanced search tree with floor and ceiling lookups, such as `TreeSet` in Java or `std::set` in C++, gives $O(n \log \min(n, k))$ time in the worst case. The Python standard library has no such tree, so the code uses `bisect` on a list. Each search takes $O(\log k)$ steps, but an insertion or removal can shift $O(k)$ entries. The worst case is $O(nk)$ element moves, although each move is a fast memory copy. Say this openly in the interview. The source notes that the ordered window is easier to explain and slower in practice than the buckets.
- **Why the integer buckets fail for real numbers:** With $t = 0.5$ the width would be 1.5, so 0.0 and 0.75 share a bucket. They differ by 0.75, so the "same bucket means match" rule is false. A width of exactly $t$ repairs the logic for $t > 0$, but rounding in the division then needs care.
- **Return the pair:** `find_nearby_similar_pair` stores positions in the buckets. The first $j$ with a match is the smallest one by construction. Before that moment, all values in the window are more than $t$ apart, so each bucket holds one position and three lookups see every candidate. The code takes the largest $i$ among them.
- **No index limit:** `has_similar_pair` sorts a copy and compares neighbors. The smallest difference in the array appears between two neighbors in sorted order. This takes $O(n \log n)$ time and $O(n)$ space for the copy. The bucket method with no removals also works in $O(n)$ expected time.

**Follow-ups:**

1. **What limits the memory?** The index limit does. Only the last $k$ positions can match, so older entries are removed and the map holds at most $k + 1$ entries. Without the index limit nothing expires, and the map can grow to $n$ entries. The source suggests that the bucket method does not apply without the window. That is too strong, because the method stays correct and only loses its $O(k)$ memory bound. If the value range $R = \max - \min$ is known, it gives another limit of about $R/(t+1) + 2$ buckets.
2. **What changes in C++?** Integer division in C++ rounds toward zero, so `(-1) / 3` is 0, while `(-1) // 3` in Python is -1. With truncation, bucket 0 covers the values from $-t$ to $t$. In Example 3, -1 and 1 would share bucket 0, so code that trusts a shared bucket would wrongly return `True`. The code below still compares the two values, but one value can then overwrite the other in the bucket, and a later pair can be missed. For `[-1, 1, -2]` with $k = 2$ and $t = 1$, truncation would give `False` although -1 and -2 match. Use a true floor division. Also use 64-bit integers, because $t + 1$ and the difference of two values can overflow 32 bits.
3. **Do extreme limits work?** With $t = 0$ the width is 1, so each bucket holds one exact value and the method becomes a duplicate check. With a very large $t$, almost all values fall in one or two buckets, and any two values in the window match quickly. No special case is needed.
4. **What changes for a stream?** The window already works online with $O(k)$ memory. After the first match, however, a bucket may need to hold several values, so one slot per bucket is not enough. I would keep an ordered multiset of the last $k$ values and a queue of their arrival order. Each new number then costs $O(\log k)$ with a balanced tree.
5. **How would you test it?** I would test pairs that sit exactly on each limit and one step past it. I would add negative values around zero, $k = 0$, $t = 0$, and arrays with zero or one element. Then I would compare the code with the brute force on many small random arrays.

**Pitfalls:**

- A bucket width of $t$ fails for $t = 0$ with a division by zero, and it misses the point that integers from 0 to $t$ make $t + 1$ values.
- Checking only the same bucket misses pairs such as 4 and 6 in Example 1.
- Treating any value in a neighboring bucket as a match is wrong, because the two values can differ by up to $2t + 1$.
- Removing the old value after the check lets a pair at distance $k + 1$ match.
- Calling `sort` on the window for every element is slow. Keep the window sorted and insert into it.

**The C++ version:** This code was compiled with `c++ -std=c++17 -Wall -Wextra` and checked on the five examples and on random small arrays against a brute force. It is not part of the unit tests.

```cpp
#include <cstdint>
#include <cstdlib>
#include <set>
#include <unordered_map>
#include <vector>

// Floor division for a positive divisor.
std::int64_t floorDiv(std::int64_t a, std::int64_t b) {
    std::int64_t q = a / b;
    return (a % b < 0) ? q - 1 : q;
}

// Requires k >= 0 and t >= 0.
bool hasNearbySimilarPair(const std::vector<int>& nums, int k, int t) {
    const std::int64_t width = static_cast<std::int64_t>(t) + 1;
    const std::size_t limit = static_cast<std::size_t>(k);
    std::unordered_map<std::int64_t, std::int64_t> buckets;
    for (std::size_t j = 0; j < nums.size(); ++j) {
        if (j > limit) buckets.erase(floorDiv(nums[j - limit - 1], width));
        const std::int64_t value = nums[j];
        const std::int64_t id = floorDiv(value, width);
        for (std::int64_t b = id - 1; b <= id + 1; ++b) {
            auto it = buckets.find(b);
            if (it != buckets.end() && std::llabs(it->second - value) <= t) return true;
        }
        buckets[id] = value;
    }
    return false;
}

// The same contract with an ordered set, O(n log min(n, k)) in the worst case.
bool hasNearbySimilarOrdered(const std::vector<int>& nums, int k, int t) {
    const std::size_t limit = static_cast<std::size_t>(k);
    std::set<std::int64_t> window;  // no repeats: a repeat returns first
    for (std::size_t j = 0; j < nums.size(); ++j) {
        if (j > limit) window.erase(nums[j - limit - 1]);
        const std::int64_t value = nums[j];
        // The first stored value >= value - t matches if it is <= value + t.
        auto it = window.lower_bound(value - t);
        if (it != window.end() && *it <= value + t) return true;
        window.insert(value);
    }
    return false;
}
```

**How to say it in the interview:**

1. "Both limits are inclusive and the positions must differ. I will assume integers that can be negative."
2. "The direct method compares each value with the previous k values, which costs n times k. I want constant work for each new value."
3. "I keep only the last k values and group them into buckets of width t plus 1. Two integers in the same bucket always match, and buckets two or more apart never match."
4. "So I check three buckets for each value. Each bucket holds one value, because a second one would have ended the search."
5. "I remove the expired value before I check. The time is linear in expectation, and the memory is at most k plus 1 entries."
6. "In C++ I would write a real floor division and use 64-bit integers. If the values can be real numbers, I would switch to an ordered set and check the closest value on each side."
