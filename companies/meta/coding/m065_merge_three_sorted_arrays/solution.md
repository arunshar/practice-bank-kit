# m065 solution: Merge three sorted arrays without duplicates

**Clarifying questions:**

- Can one list repeat a value, or do repeats occur only across lists? I assume both can happen, and the source example shows both.
- Can a list be empty? I assume yes.
- Is the input guaranteed to be sorted? I check it and raise `ValueError`. In an interview I would offer to drop the check.
- Does the output count as extra memory? The source asks for memory proportional to the output, so I count it and keep the rest constant.

**Brute force:** Scan all three lists for the smallest value that is larger than the last output, and repeat until none is left. With $N = n_1 + n_2 + n_3$ values and $u$ distinct values, this takes $O(N(u + 1))$ time and $O(u)$ memory. Joining the lists and sorting takes $O(N \log N)$ time with a general comparison sort, but the question forbids it.

**Optimal approach:** I keep one pointer in each list.

1. Look at the current value of each list that is not finished, and take the smallest one.
2. Append it to the output.
3. In every list, move the pointer past all copies of that value.
4. Repeat until all three lists are finished.

The key insight is that each list is sorted, so its current value is the smallest value that it still holds. The smallest of the three current values is therefore the smallest unread value overall. Step 3 removes every copy of it, so the next minimum is strictly larger. The output is then increasing and has no repeats, and no comparison with the last output is needed.

The source describes a close alternative. It moves each matching pointer by one step and appends the minimum only if it differs from the last output. Both versions are correct and have the same complexity.

**Why it is optimal:** Take inputs whose $N$ values are distinct multiples of 3. Suppose that an algorithm skips one element $x$. Changing $x$ to $x + 1$ keeps its list sorted and changes the correct output, but the algorithm would give the same answer for both inputs. So it must read all $N$ elements on such inputs, and the worst case is $\Omega(N)$. The output itself needs $u$ cells. This argument does not cover inputs with long runs of equal values, and the third variant uses that gap.

**Complexity:** Here $k$ is the number of lists.

| Function | Time | Memory, including the output |
|---|---|---|
| `merge_three_unique` | $O(N)$ | $O(u)$ |
| `merge_many_unique` | $O(k + N \log k)$ for $k \ge 2$ | $O(k + u)$ |
| `merge_unique_streams` | $O(\log k)$ for each value read | $O(k)$ |
| `merge_three_unique_long_runs` | $O(u \log N)$ for $N \ge 2$ | $O(u)$ |
| `solve` | $O(N)$ for 32-bit values | $O(N)$, because it stores the parsed input |

**Variants:**

- **Any number of lists:** Looking at every current value costs $O(k)$ for each output. A min-heap of pairs (current value, list number) finds the smallest one in $O(\log k)$. I compare each value with the last output, because copies leave the heap one at a time.
- **Streams:** The same heap works on iterators. The code yields a value before it refills from that stream, so the first result needs only one value from each stream. The order check happens on each read, because the future of a stream is unknown. An endless stream that repeats one value forever will block the merge, since no later value can be proved to be next.
- **Few distinct values:** From the start of a run, I look 1, 2, 4, 8 and more steps ahead until the value changes. A binary search in the last gap then finds the end of the run. A run of length $r$ costs $O(1 + \log r)$ reads, and there are at most $3u$ runs. When all values are distinct, each run costs $O(1)$, so the method still takes $O(N)$ time. The same interview report also asks for the number of distinct values in a sorted array, and this idea fits that question too.

**Follow-ups:**

1. **Running time:** The code has loops inside a loop, but the time is linear. Each inner loop step moves a pointer forward, and pointers never move back. All inner loops together take exactly $N$ steps. The outer loop runs $u \le N$ times and does constant work each time.
2. **Two rounds of merging:** This works. Merging `a` with `b` and then the result with `c` takes $O(N)$ time, because each value takes part in at most two merges. The temporary list holds at most $u$ values, so memory stays $O(u)$. It reuses a simple two-list helper. For $k$ lists, merging one after another can cost $O(kN)$, so I would merge in pairs or use the heap.
3. **Free space at the end of `a`:** I would merge from the back, take the largest current value each time, and write it at the last free cell. If the buffer has $n_1 + n_2 + n_3$ cells, the number of writes never exceeds the number of values consumed. The write position therefore never reaches an unread value of `a`. Removed duplicates leave a gap at the front, so I finish by shifting the result left. This needs $O(1)$ extra memory.
4. **Values in at least two lists:** I use the same loop and count how many of the lists have the minimum as their current value. I append the value only when the count is at least 2. Skipping all copies inside each list matters here, because repeats inside one list must count once.
5. **Files that do not fit in memory:** I would use the stream version with a buffered reader for each file and a buffered writer for the output. Memory is one block per file. With thousands of files, I would merge in several passes so that each pass opens a limited number of files.

**Pitfalls:**

- A pointer that has reached the end must not be read. Check the bounds first in every condition.
- Infinity as a filler for finished lists works for integers in Python. In C++ or Java, `INT_MAX` is a legal value here, so it cannot mark a finished list.
- Starting the last output at 0 or -1 loses a real first value of 0 or -1. Use a flag or check for an empty output.
- Moving only one pointer when several lists hold the minimum creates repeats, unless you also compare with the last output.
- `set(a) | set(b) | set(c)` followed by a sort ignores the given order, and it is likely to break the rule against sorting.

**How to say it in the interview:**

1. "I will confirm that repeats can occur inside one list and across lists, and that lists may be empty."
2. "Joining and sorting is ruled out, and it would waste the order that I already have."
3. "I keep one pointer per list. The smallest of the three current values is the smallest value left overall."
4. "I append it once and then move every pointer past all copies, so the output is strictly increasing."
5. "Each pointer only moves forward, so the time is linear in the total length. The only memory that grows is the output."
6. "I will trace the example: 0, then 1 from two lists, then 2, 3, 8 and 9. After that I will test empty lists and a list with one repeated value."
