# b062: Solution

Below, $n$ is the number of different values seen so far, $k$ is the current number of intervals, and $U$ is the number of possible values.

**Clarifying questions:**

- Do 3 and 4 join into one interval, even though they are different integers? The standard form says yes.
- Can values repeat, and can they be negative?
- How large can a value be, and how many calls of each kind should I expect?
- Does the number of intervals stay small compared with the number of values?
- May the caller change the list that I return?

**Brute force:** Store every value in a set. On each query, sort the set and scan it once, starting a new interval at each gap. An add takes expected $O(1)$ time, a query takes $O(n \log n)$ time, and the space is $O(n)$. The tests use this method as the reference.

**Optimal approach:** Store only the intervals, sorted by start. The key insight is that a new value can affect at most two intervals. These are the last one that starts at or before the value, and the first one that starts after it. Binary search finds both.

The code keeps two parallel lists, `starts` and `ends`. There are five cases for a new value $v$.

1. If the left interval already covers $v$, nothing changes.
2. If the left interval ends at $v - 1$ and the right one starts at $v + 1$, then $v$ fills the gap. The two intervals become one.
3. If only the left interval touches $v$, its end becomes $v$.
4. If only the right interval touches $v$, its start becomes $v$.
5. If neither touches $v$, a new interval $(v, v)$ goes between them.

A query pairs up the two lists and returns a copy.

**Why it is correct:** The code keeps one rule true after every call. The lists are sorted, they cover exactly the values seen, and at least one missing number lies between neighbours. Each case above keeps that rule. In case 5, for example, $v - 1$ and $v + 1$ are both missing, so the new interval has a gap on each side. Only one list of intervals can satisfy the rule for a given set of values, so the output is the required one.

**Dry run:** Suppose the intervals are $(4, 5)$ and $(7, 9)$, and 6 arrives. The search finds one start that is at most 6, so the left interval is $(4, 5)$ and the right one is $(7, 9)$. The left one ends at 5 and the right one starts at 7, so both touch 6. The left end becomes 9, the right interval is deleted, and the result is $(4, 9)$.

**Why it is optimal:**

- **Query:** The output holds $k$ intervals, so writing it takes $\Omega(k)$ time. The query matches this bound.
- **Add:** Take $n$ different even numbers in an unknown order and then ask one query. No two of them join, so the output lists them in sorted order. Any method that learns about the values only through comparisons needs $\Omega(n \log n)$ comparisons in the worst case for this. That is $\Omega(\log n)$ per value on average. Binary search uses $O(\log k)$ comparisons per add with $k \le n$, so its comparison count matches.
- **Limits of this claim:** The comparison bound does not cover hashing or arrays indexed by value. Variants 3 and 4 use those tools to make an add cheaper, and they pay for it in the query or in space.
- **Space:** Exactly $\binom{U+1}{2k}$ different sets of values form $k$ intervals, because a set is fixed by its $2k$ boundary positions. An exact summary must tell all of them apart, so it needs at least $2k \log_2\frac{U+1}{2k}$ bits. When $U$ is much larger than $k$, such as $U \ge k^2$ for large $k$, this is $\Omega(k)$ machine words of $\log_2 U$ bits. The interval list uses $O(k)$ words.

**Complexity:** An add uses $O(\log k)$ comparisons. When $k$ changes, a Python list also shifts up to $k$ entries, so the worst-case time is $O(k)$. A balanced search tree, such as `TreeMap` in Java or `std::map` in C++, gives $O(\log k)$ worst-case time. A query takes $O(k)$ time, and the space is $O(k)$.

The Python standard library has no balanced tree, so I use a list and say so. With values from 0 to $10^4$ there are at most 5001 intervals. One shift then moves at most about 40 KB of pointers per list, and that is one fast memory move.

**Variants:**

1. **Add a whole range:** Find every interval that overlaps or touches $[low, high]$. The first one is the first whose end is at least $low - 1$. The last one is the last whose start is at most $high + 1$. Replace this block with one interval that covers all of it. One call can delete many intervals, but each interval is deleted at most once and each call creates at most one. In a balanced tree the cost is therefore amortized $O(\log k)$. The list version takes $O(k)$ time.
2. **Remove a value:** Find the interval that covers the value and replace it with its left and right parts. Each part can be empty, so the count changes by $-1$, $0$ or $+1$. The search takes $O(\log k)$ time, and the list shift takes $O(k)$.
3. **Many adds and few queries:** Keep a map from each interval's start to its end, and another from each end to its start. A new value looks up $v - 1$ among the ends and $v + 1$ among the starts, and then writes the joined interval. An add takes expected $O(1)$ time. A query sorts the intervals in $O(k \log k)$ time. A set of all seen values is also needed, because the maps cannot recognize a repeat inside an interval. The space is therefore $O(n)$.
4. **Small fixed range of values:** Use one byte per possible value. An add takes $O(1)$ worst-case time, a query scans the array in $O(U)$ time, and the space is $O(U)$ bytes. One bit per value would use an eighth of that space.
5. **Merge two summaries:** Walk through both sorted lists together, as in merge sort. Join the next interval to the last output interval when its start is at most the last end plus 1. This takes $O(k_1 + k_2)$ time.

**Follow-ups:**

1. **Many merges and few intervals:** Store only the intervals and drop the raw values. Memory is $O(k)$ and does not depend on the stream length. An add costs $O(\log k)$ comparisons, a query costs $O(k)$, and the list shift is also cheap because $k$ is small. This is the case where the base solution is clearly better than a set of values.
2. **Different call balance:** For many adds and few queries, use the two boundary maps, or a plain set that is sorted at query time. For many queries between changes, keep the sorted intervals and also cache the returned list. Clear the cache only when an add really changes something. A shared cached list should be read-only, such as a tuple.
3. **Membership:** Find the last interval that starts at or before the value and compare the value with its end. This takes $O(\log k)$ time and needs no extra memory.
4. **Several machines:** Each machine keeps its own summary, and a coordinator merges them with `merge_summaries`. The union of sets does not depend on order, and repeats do no harm. Machines can therefore report in any order, and a report can safely be sent twice. For $m$ summaries with $K$ intervals in total, a heap merge takes $O(K \log m)$ time. Splitting by value range is another option. Then only the intervals at the borders between machines need a join check.
5. **Several threads:** An add reads two neighbours and then changes both lists, so all of it must happen under one lock. A reader without the lock could see `starts` already changed and `ends` not yet changed. The query copies the lists under the same lock, and the caller then works on its own copy. If reads dominate, the writer can build a new immutable snapshot and swap one reference.
6. **Last hour only:** Intervals alone are not enough, because they do not say when each value arrived. Keep a queue of (time, value) pairs and a count of live arrivals per value. When a pair expires, lower the count. Call `remove_num` only when the count reaches zero. Memory grows to the number of arrivals in the window. Another choice is to keep only the latest arrival time of each value, which limits memory to the number of different live values.

**Pitfalls:**

- Two closed integer intervals join when the gap between their ends is 1. The usual merge test `start <= last_end` misses this, and the correct test is `start <= last_end + 1`.
- The case that joins both sides must be checked before the one-sided cases. Otherwise the output holds two touching intervals.
- A repeat can fall anywhere inside an interval. A check of the endpoints alone would add a second interval on top of the first.
- `left` can be $-1$, and index $-1$ silently reads the last item of a Python list. The code checks `left >= 0` first.
- The two lists must change together. An insert or delete on only one of them breaks every later answer.
- Python's `bisect` finds the position in $O(\log k)$ time, but `list.insert` still shifts entries. Do not call the whole add $O(\log k)$.

**How to say it in the interview:**

1. "I will confirm the rule first. The intervals are closed, 3 and 4 join, 3 and 5 do not, and repeats change nothing."
2. "The simple version keeps a set and sorts it on each query. That costs $O(n \log n)$ per query and stores every value."
3. "A new value can touch at most two intervals, one on each side. So I keep only the intervals in sorted order and find those two with binary search."
4. "There are five cases: covered, joins both, joins left, joins right, or stands alone. I will code the joins-both case before the one-sided cases."
5. "An add takes $O(\log k)$ comparisons. My Python list also shifts entries, and a tree map would remove that cost. A query is $O(k)$, which matches the output size."
6. "I will test an empty stream, the value 0, a repeat inside an interval, and a value that closes a gap. If adds dominate, I would switch to two boundary hash maps."
