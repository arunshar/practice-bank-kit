# a068: solution

Here $n$ is the length of the list and $t$ is the target.

**Clarifying questions:**

- Do you want positions or values? For the movies, do you want titles or positions?
- Is a valid pair guaranteed, and is it the only one? What should I return otherwise?
- Can values repeat, and can they be negative?
- Is the list sorted?
- For the flight, must the two runtimes fill it exactly, or is "as long as possible without going over" acceptable?

**Brute force:** Try every pair of positions $i < j$ and compare the sum with $t$. There are $n(n-1)/2$ pairs, so this takes $O(n^2)$ time and $O(1)$ space. For $n = 10^5$ that is about $5 \times 10^9$ checks, which is too slow.

**Optimal approach:** The key insight is that the first value fixes the second one. If one value is $x$, its partner must be $t - x$. The inner loop of the brute force only searches for that one number, and a hash map does that search in $O(1)$ expected time.

1. Keep a map from each value seen so far to its position.
2. At position $j$ with value $x$, look up $t - x$ in the map.
3. If it is there, return the stored position and $j$.
4. If it is not there, store $x$ with position $j$ and move on.

The lookup comes before the insert. The map therefore holds only positions before $j$, and an element cannot pair with itself. For any valid pair $(i, j)$ with $i < j$, position $i$ is already in the map when the scan reaches $j$, so one pass is enough.

For `[2, 7, 11, 15]` and target 9, the scan stores 2 at position 0. At position 1 it needs $9 - 7 = 2$, finds it, and returns `(0, 1)`.

The flight version is the same function with $t = 12 \times 60 = 720$ minutes. It returns `None` when nothing fits.

**Why it is optimal:** For $n \ge 3$, any deterministic algorithm must read all $n$ values in the worst case. Suppose the values it reads are $1, 2, 3, \ldots$ and the target is $10n$, so no two read values form a pair. If one position is still unread after $n - 1$ reads, its value could be $t - p$ for any of the $n - 1 \ge 2$ read values $p$. Each choice gives a valid input with exactly one pair, but the pairs differ. The algorithm cannot name the pair without reading the last value. The time is therefore $\Omega(n)$, and the scan meets that bound in expectation. This argument covers time only. The $O(n)$ memory is a trade for speed, as follow-up 2 shows.

**Complexity:** The scan takes $O(n)$ expected time and $O(n)$ space. The word "expected" matters, because a hash map can slow down to $O(n)$ per lookup when many keys collide.

**Variants:**

1. **Sorted input, `two_sum_sorted`:** Put one pointer at each end. If the sum is too small, the left value is too small even with the largest remaining partner, so move the left pointer right. If the sum is too large, move the right pointer left by the same argument. This takes $O(n)$ time and $O(1)$ extra space. The function also checks the order first, which costs one more pass.
2. **Count the pairs, `count_pairs`:** Store how many times each value has occurred. At each value $x$, add the count of $t - x$, and then add $x$ to the map. This takes $O(n)$ expected time, even when the answer is as large as $n(n-1)/2$.
3. **Distinct pairs, `distinct_value_pairs`:** Keep a set of seen values and a set of pairs written `(smaller, larger)`. The pair set removes the repeats. The scan takes $O(n)$ expected time, and sorting the $p$ output pairs adds $O(p \log p)$.
4. **Best fill, `longest_pair_within`:** A hash map only answers exact questions, so sort the runtimes and use two pointers. If the total is over the limit, drop the longer movie. Otherwise record the total and move the left pointer, because the shorter movie has already met its longest allowed partner. The right pointer only moves toward shorter movies, so the first pair found at a given total has the longest single movie. A strict `>` keeps that pair. Sorting dominates, so the cost is $O(n \log n)$ time and $O(n)$ space.

The report does not say which variation the interviewer used. These four are practice choices.

**Follow-ups:**

1. **Live data:** `PairStore` keeps a count per value. An add costs $O(1)$ expected time, and a query scans the $m$ distinct values in $O(m)$ expected time. When $t - x = x$, the count must be at least 2. If queries are far more common than adds, store every pair sum in a set instead. Queries then cost $O(1)$, but each add costs $O(m)$ and memory grows to $O(m^2)$.
2. **Less memory:** Sort the list in place and use the two pointers from variant 1. The time rises to $O(n \log n)$. With heapsort the extra memory is $O(1)$, while Python's own sort may use $O(n)$. Sorting also loses the original positions. Once the two values are known, one more pass over an untouched copy of the input, such as the file on disk, recovers the positions. If no copy exists, the function can return only the values.
3. **Three movies:** Sort the list, fix each movie in turn, and run the two pointers on the movies after it with target $t - x$. This takes $O(n^2)$ time and $O(1)$ extra space beyond the sort. No known algorithm for the general problem is faster by a polynomial factor such as $n^{0.1}$.
4. **Too big for one machine:** Send each value $x$ to a machine chosen by hashing $\min(x, t - x)$, together with its position. The two halves of a valid pair have the same minimum, so they land on the same machine. Each machine then runs the one-pass scan. A value that repeats very often can overload one machine, so first keep at most two positions per value on each sender. Two are enough, because only a pair of equal values needs a second copy.

**Pitfalls:**

- Inserting before the lookup lets an element pair with itself. For example, `[3, 2, 4]` with target 6 would return `(0, 0)`.
- Writing `if index:` after the lookup fails when the partner is at position 0. Compare with `None`, or test membership.
- Filling the whole map first and then scanning also works, but it needs an extra check that the two positions differ.
- Sorting first loses the original positions.
- Floating-point hours can break an exact comparison. Convert the runtimes to whole minutes.
- In C++ or Java, check the range of $t - x$. Here its size is at most $2 \times 10^9$, which fits in a signed 32-bit integer (maximum $2{,}147{,}483{,}647$). Larger limits would need 64 bits.

**How to say it in the interview:**

1. "I will restate the problem. I need two different positions whose values add up to the target, and exactly one pair exists."
2. "The simple method checks every pair in quadratic time. With a hundred thousand values, that is about five billion checks."
3. "Once I fix one value, its partner is known. So I will scan once and keep a map from each earlier value to its position."
4. "I look up the partner before I store the current value, so an element cannot pair with itself." Then write the code.
5. "I will trace 2, 7, 11, 15 with target 9, and then 3, 3 with target 6 to check repeated values."
6. "This is linear expected time and linear space. If the list were sorted, two pointers would remove the extra space. If the flight only needed the best fill, I would sort and use two pointers as well."
