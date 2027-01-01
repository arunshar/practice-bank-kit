# x003: Detect duplicates, with distance and value limits, solution

**Clarifying questions:**

- Does case matter, and should I trim or normalize the names? I assume exact equality.
- Are the items strings or integers? The source reports both.
- Do you want a yes or no answer, or the repeated item or pair?
- For the later parts, are both limits inclusive? The standard form says yes.
- Must the two positions be different? Yes, so an index limit of 0 can never match.

Below, $n$ is the number of items, $k$ is `index_diff` and $t$ is `value_diff`. A hash of a name reads every character, so the costs assume that names have bounded length. If they do not, replace $n$ with the total number of characters.

**Brute force:** Compare every pair of names. This takes $O(n^2)$ time and $O(1)$ extra space. With $n = 2 \times 10^5$ it needs about $2 \times 10^{10}$ comparisons, which is too slow. Sorting a copy first and comparing neighbors takes $O(n \log n)$ time.

**Optimal approach:** Scan the list once and keep a set of the names seen so far. If the current name is already in the set, return `True`. Otherwise add it. If the scan ends, return `False`.

The key insight is that a repeat becomes visible at its second copy. At that moment you need only one fact about the past, which is whether this exact name appeared before. A set answers that question in constant expected time.

Here is the scan of Example 1.

| Name | Set before the check | Result |
|---|---|---|
| `A` | empty | add |
| `B` | `A` | add |
| `C` | `A, B` | add |
| `D` | `A, B, C` | add |
| `A` | `A, B, C, D` | found, so return `True` |

**Why it is optimal:** Take $n \ge 2$ and a list whose names are all different, so the correct answer is `False`. Suppose an algorithm answers without reading some item. Changing that item to equal another one makes the correct answer `True`, but the algorithm still says `False`. It must therefore read all $n$ items in the worst case, so the time is $\Omega(n)$. The set method matches this bound in expectation. This argument does not cover space.

The same argument works for Variants 1 and 2 when $k \ge 1$. Use an array whose values are all more than $t$ apart, and change the unread element to equal its neighbor.

**Complexity:**

| Version | Time | Extra space |
|---|---|---|
| Base problem | $O(n)$ expected | $O(n)$ |
| Distance limit | $O(n)$ expected | $O(\min(n, k + 1))$ |
| Distance and value limits | $O(n)$ expected | $O(\min(n, k + 1))$ |
| Value limit only | $O(n \log n)$ | $O(n)$ |

Many hash collisions can make the expected times worse. The type checks in the code add one more $O(n)$ pass.

**Variants:**

- **Distance limit:** `has_nearby_duplicate` keeps the same set, but the set holds only the previous $k$ items. At position $j$ it first removes the item at position $j - k - 1$, and then it checks and adds the new item. The items in the window are all different, because a repeat among them would already have returned `True`. Removing one copy therefore never removes a second copy by accident. Another method stores the last position of each item in a map and checks $j - \text{last} \le k$. It is just as fast, but its memory grows with the number of different items.
- **Distance and value limits:** `has_nearby_similar_pair` keeps the same window, but it groups the values into buckets of width $t + 1$. The bucket id of a value $v$ is $\lfloor v / (t+1) \rfloor$. The bucket id tells you where a match can be:
  - Two integers in the same bucket differ by at most $t$, so they match at once.
  - Two integers in neighboring buckets may or may not match, so you compare them.
  - Two integers whose ids differ by 2 or more differ by at least $t + 2$, so they cannot match.

  Each bucket holds at most one value from the window, because a second one would already have ended the search. Each new value needs at most three lookups. The trace below uses `[10, 4, 17, 6, 30]` with $k = 2$ and $t = 2$, so the width is 3.

| $j$ | Value | Removed | Bucket id | Window before the check (id: value) | Result |
|---|---|---|---|---|---|
| 0 | 10 | none | 3 | empty | store |
| 1 | 4 | none | 1 | 3: 10 | store |
| 2 | 17 | none | 5 | 3: 10, 1: 4 | store |
| 3 | 6 | 10 | 2 | 1: 4, 5: 17 | bucket 1 holds 4, and 6 - 4 = 2, so return `True` |

- **Return the pair:** `find_nearby_similar_pair` stores positions in the buckets. The first $j$ with a match is the smallest one, because the scan goes from left to right. Before that moment, all values in the window are more than $t$ apart, so each bucket holds one position and three lookups see every candidate. The code takes the largest $i$ among them.
- **Real numbers:** Integer buckets fail here. With $t = 0.5$ the width would be 1.5, so 0.0 and 0.75 share a bucket although they differ by 0.75. With exact arithmetic and $t > 0$, buckets of width $t$ would give $O(n)$ expected time again. Float division can round a value into the wrong bucket, and $t = 0$ needs the plain set. `has_nearby_similar_reals` keeps the last $k$ values in sorted order instead, and it checks only the closest value on each side. A balanced search tree, such as `TreeSet` in Java, gives $O(n \log \min(n, k))$ time in the worst case. The Python standard library has no such tree, so the code uses `bisect` on a list. Each search takes $O(\log k)$ steps, but an insertion or removal can shift $O(k)$ entries. The worst case is $O(nk)$ element moves, although each move is a fast memory copy. Say this openly in the interview.
- **Value limit only:** `has_similar_pair` sorts a copy and compares neighbors. The smallest difference in the array appears between two neighbors in sorted order. The bucket method with no removals also works in $O(n)$ expected time.

**Follow-ups:**

1. **How does the solution grow from part to part?** The scan stays the same, and only the memory of the past changes. The base problem remembers every item. The distance limit makes old items expire, so I remember only the last $k$. The value limit changes the lookup from "the same value" to "a close value", so I look up buckets. With $t = 0$ the width is 1, and the method becomes the distance version again.
2. **How much memory is needed?** The base version stores up to $n$ names, and the limited versions store at most $k + 1$ entries. For the base problem I can save memory by sorting in place when I may change the input. Heapsort then uses $O(1)$ extra space and $O(n \log n)$ time. Python's own sort can still use $O(n)$ temporary space.
3. **What changes in Java?** Integer division in Java rounds toward zero, so `-1 / 3` is 0, while `-1 // 3` in Python is -1. With truncation, bucket 0 covers the values from $-t$ to $t$. For `[-1, 1]` with $t = 1$, both values would share bucket 0, and the code would wrongly return `true`. I would use `Math.floorDiv`. I would also use `long`, because $t + 1$ and the difference of two values can overflow `int`. Names need `equals` or a `HashSet`, since `==` on strings compares references.
4. **What changes for a stream?** The window already works online with $O(k)$ memory. After the first match, however, the window can hold equal or close items. The plain set can then fail, because removing an expired copy also removes a newer equal copy. One position per bucket can also fail, because a newer value can hide an older one that is the only match. For equal items I would keep a map from item to its last position and drop entries as they expire. For close values I would keep an ordered multiset of the last $k$ values and a queue of their arrival order. Each number then costs $O(\log k)$ with a balanced tree.
5. **What if the list does not fit on one machine?** I would partition the names by hash, so all copies of a name reach the same worker, and each worker runs the base solution on its part. If one part is still too large, the worker sorts it on disk and compares neighbors. A Bloom filter can cut the traffic. It has no false negatives, so a name that it calls new is truly new. It has false positives, so every "maybe seen" name still needs an exact check.
6. **How would you test it?** I would test empty and single inputs, a repeat at each end, and pairs that sit exactly on each limit and one step past it. I would add negative values around zero, $k = 0$ and $t = 0$. Then I would compare the code with the brute force on many small random arrays.

**Pitfalls:**

- Writing `len(set(items)) < len(items)` is correct, but it cannot stop at the first repeat. Mention that when you use it.
- Adding the item before the check makes every item match itself.
- Removing the old item after the check lets a pair at distance $k + 1$ match.
- A bucket width of $t$ divides by zero when $t = 0$. The integers from 0 to $t$ make $t + 1$ values, so $t + 1$ is the natural width, and it needs no special case.
- Checking only the same bucket misses pairs such as 4 and 6 in the trace.
- Treating any value in a neighboring bucket as a match is wrong, because the two values can differ by up to $2t + 1$.
- An empty second line is normal when `N` is 0. In Python, `"".split(" ")` gives one empty name, so the parser must drop empty pieces.

**How to say it in the interview:**

1. "I want to confirm the rules first. Names match only when they are exactly equal, and an empty list has no duplicate."
2. "Comparing all pairs is quadratic. I can do one scan and remember the names that I have seen."
3. "If a name is already in my set, I return true at once. The time is linear in expectation, and the memory is linear."
4. "With a distance limit, I keep only the last k items in the set. I remove the expired item before I check the new one."
5. "With a value limit as well, I group the window into buckets of width t plus 1. The same bucket is always a match, the two neighbors need a comparison, and everything else is too far away."
6. "I will now run the examples, then an empty list, a pair exactly on the limit, a pair one step past it, and negative values."
