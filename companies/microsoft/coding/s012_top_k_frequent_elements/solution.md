# Solution s012: Top K frequent elements

Symbols: $n$ is the number of elements and $u \le n$ is the number of distinct values. $R$ is the size of the allowed value range, which is 20,001 here.

**Clarifying questions:**

- Does the output order matter? I return ascending order, because the source uses it for checking.
- Is the answer set unique? If values can tie for the last place, which one wins? I let the smaller value win.
- Can $k$ be larger than the number of distinct values, or can the list be empty? I raise an error in both cases.
- How large are $n$ and the values? A small value range allows arrays in place of sorting.
- Is this one batch, or will the data keep arriving? A stream changes which build I choose.

**Brute force:** For each distinct value, scan the whole list to count it, and then sort the values by count. This costs $O(nu + u \log u)$ time, which is $O(n^2)$ when all values differ. A hash map reduces the counting to $O(n)$ expected time. The sort then leaves $O(n + u \log u)$, which can still be $O(n \log n)$.

**Optimal approach:** A count is a whole number between 1 and $n$. The count can therefore be an array index, and no comparison sort is needed.

1. Count every value with a hash map.
2. Create $n + 1$ empty buckets. Put each value into the bucket whose index is its count.
3. Read the buckets from index $n$ down to 1, and collect values until there are $k$ of them.
4. Walk from the smallest chosen value to the largest one, and output each number that was chosen. This gives ascending order without a comparison sort.

For `[1, 1, 1, 2, 2, 3]`, bucket 3 holds 1, bucket 2 holds 2 and bucket 1 holds 3. With $k = 2$, the walk stops after bucket 2 and returns `[1, 2]`.

When the uniqueness promise holds, the last bucket that is read is used completely. If the promise is broken, the code takes only the smallest values it needs from that bucket. That extra step costs $O(b \log k)$ for a bucket of $b$ values, and it does not run on valid input.

**Why it is optimal:** Any correct deterministic algorithm must read more than half of the list on some inputs. Take $m + 1$ copies of $a$, $m$ copies of $b$, and $k = 1$. The unique answer is $a$. Suppose the algorithm skips one position that holds $a$. Changing that position to $b$ makes $b$ the unique answer, but the algorithm sees no difference and still returns $a$. It must therefore read all $m + 1$ positions that hold $a$, so the time is $\Omega(n)$. The bucket build runs in $O(n + R)$ expected time, and $R$ is a constant in this problem, so it matches the bound. Hashing causes the word "expected". An array of 20,001 counters would remove it for this value range.

**Complexity:**

| Build | Time | Extra space |
|---|---|---|
| Buckets (`top_k_frequent`) | $O(n + R)$ expected | $O(n)$ |
| Min-heap of size $k$ (`top_k_frequent_alternative`) | $O(n + u \log(k + 1))$ expected | $O(u)$ |
| Quickselect on the counts (not coded) | $O(n)$ expected with random pivots, before ordering the output | $O(u)$ |

The heap build also sorts its $k$ results, which costs $O(k \log k)$. This fits inside the bound, because $k \le u$. The source states $O(n + R)$ space for the buckets, because it uses the range size there too. The range is only walked and never stored, so $O(n)$ is enough.

**Variants:**

1. **Second build:** Keep a min-heap with the $k$ best values so far, and keep the weakest one on top. A new value enters only if it beats the top. The entry is `(count, -value)`, so a larger value counts as weaker in a tie. This is the version to type in the short Azure slot.
2. **JSON form:** `answer_json` parses the text, checks its shape, calls the base function and writes the array. A real script adds only `print(answer_json(sys.stdin.read()))`.
3. **Words:** The keys are strings, so there is no value range to walk. `heapq.nsmallest` with the key `(-count, word)` keeps only $k$ candidates. It costs $O(n + u \log k)$ hash and heap steps for bounded word lengths.
4. **Growing stream:** `TopKStream` keeps all counts and the current $k$ best values. An addition raises only one count. The best set therefore stays the same, gains a free place, or swaps its weakest member for the new value.
   - A min-heap finds the weakest member. A member whose count rises gets a new entry, and its old entry becomes outdated. Outdated entries are popped when they reach the top.
   - Entries that never reach the top would pile up, so the heap is rebuilt from the members when it has more than $2k$ entries. A rebuild costs $O(k)$ and happens after at least $k$ additions. An addition therefore costs amortized $O(\log(k + 1))$, and a query costs $O(k \log(k + 1))$.
5. **Sliding window:** A queue holds the last $W$ numbers. An arrival adds one count and removes at most one, so it costs $O(1)$ expected. A query costs $O(u_W \log(k + 1))$, where $u_W$ is the number of distinct values in the window. The stream heap does not work here, because counts can fall and a value outside the heap can then deserve a place.
6. **Several servers:** Each server counts its own values and sends each partial count to the one owner of that value. The owner adds the parts, so its counts are final. Each owner reports its top $k$, and a last merge picks the winners. This is exact, because a value in the global top $k$ is also in the top $k$ of its owner.

**Follow-ups:**

1. **Costs, and the case k = 1:** Counting costs $O(n)$. Each of the $u$ distinct values then causes at most one heap operation on at most $k$ entries, which costs $O(\log(k + 1))$. The source writes $k + 1$ for a reason. With $k = 1$, $\log k$ is 0, and $u \log k$ would claim that $u$ comparisons are free. With $\log(k + 1)$ the bound becomes $O(n + u)$, which is $O(n)$. Both builds need $O(u)$ space for the counts, and the buckets need $O(n)$ more in total.
2. **Why linear time is possible:** Sorting by comparisons puts all $u$ values in full order and does not use what we know about counts. The buckets use the fact that a count is an integer from 1 to $n$. There are $n + 1$ buckets and at most $n$ values in them, so one pass over everything is $O(n)$.
3. **Testing both builds:** I write a slow reference that counts with `list.count` and sorts by count. Then I compare on many small random arrays. The cases must include one distinct value, negative values, ties, and $k$ equal to the number of distinct values. If any order is allowed, I compare the sorted results, and I check that there are $k$ different values. If any tie choice is allowed, I check the counts in place of the values: the sorted counts of the result must equal the $k$ largest counts.
4. **Which build to choose:** The buckets are simple and linear for one batch in memory. The heap needs less extra memory when $u$ is much smaller than $n$, works for any value type with an order, and leads naturally to the stream version. If $k$ is close to $u$, a plain sort of the counts costs about the same as the heap.
5. **Ties for the last place:** I ask first, because it is a product decision. The choices are any valid set, a fixed rule such as the smaller value, or all tied values. A fixed rule makes the output repeatable, which helps tests and caching.
6. **Merging only the top k of each server:** This is wrong in general. Let server A hold [1, 1, 1, 9, 9], let server B hold [2, 2, 2, 9, 9], and let $k = 1$. The servers report 1 and 2 with count 3 each, but 9 has count 4 in total. The repair is to send the partial counts of each value to one owner, as variant 6 does.
7. **Counts that do not fit in memory:** I first ask how many distinct values exist. With the stated range, 20,001 counters are enough for a file of any length.
   - If the counters really do not fit, I split the data into files by a hash of the value. All copies of a value land in one file, so I count each file alone, keep its top $k$, and merge. A file that is still too large is split again with a different hash.
   - If an approximate answer is acceptable, a Count-Min Sketch plus a heap of $k$ candidates uses a fixed amount of memory. Its estimates are never too low, but they can be too high. Two values whose counts are closer than the error can come out in the wrong order.
8. **Any integers, still ascending:** Walking the range is no longer possible, because the gap between the smallest and largest value can be huge. I would sort the $k$ chosen values, for $O(n + k \log k)$ in total. That is linear while $k \log k \le n$. When $k = n$ and all values differ, the task is the same as sorting $n$ integers, so a comparison method needs $\Omega(n \log n)$. I would then ask whether the ascending order is really needed.

The example in the source is correct, and the code reproduces it.

**Pitfalls:**

- Creating $n$ buckets in place of $n + 1$ fails when all elements are equal, because the count is $n$.
- The bucket index is the count. Values can be negative, and a negative index silently reads from the end of a Python list.
- With a min-heap of size $k$, the weakest value is on top. A max-heap of all values also works, but it holds $u$ entries.
- In a heap of `(count, value)`, the larger value wins a tie. Negate the value if the smaller one should win.
- Sorting the output by count fails the ascending check in this version of the problem.
- `True` and `1.0` are the same dictionary key as `1` in Python. The code checks each value before it counts it.
- In the Azure format, a long discussion of every build uses the coding time. State the plan in two sentences and start typing.

**How to say it in the interview:**

1. "I will confirm the contract first. Is the answer unique, does the order matter, and can k exceed the number of distinct values?"
2. "I count with a hash map in linear time. A full sort of the counts would cost u log u, and I can avoid it."
3. "One way is a min-heap of size k, which costs n plus u log k. The other way uses the count as a bucket index, which is linear."
4. Pick one and write it. In a short slot I type the heap version, because it is about ten lines. With more time I write the buckets and mention the heap.
5. Trace [1, 1, 1, 2, 2, 3] with k = 2 by hand. Then name the tests: one element, all elements equal, negative values, a tie, and k equal to the number of distinct values.
6. "For a stream I keep the counts and a heap of the current best k. Across servers, each value needs one owner, because merging local top k lists can miss the winner."
