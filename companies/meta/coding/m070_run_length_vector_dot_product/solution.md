# Solution for m070: Dot product of run-length encoded vectors

The source gives only two titles, so there is no source example to check. The problem statement and every example are my reconstruction.

**Clarifying questions:**

1. Is a run stored as `(count, value)` or `(value, count)`? I use the count first.
2. Can the two vectors have different lengths? I raise `ValueError`. Padding the shorter one with zeros is another possible contract.
3. Can a count be zero, and can neighboring runs hold the same value? I reject zero counts and accept equal neighbors.
4. Are the values integers? I assume so, because integer results are exact in Python.
5. Is one vector reused against many others? If so, some preparation can pay off.

**Brute force:** Expand both run lists into full vectors, then multiply position by position. For vectors of length $L$, this takes $O(L)$ time and $O(L)$ space. It fails when one count is $10^{12}$.

**Optimal approach:** Walk both run lists with one pointer each, and keep the number of unused entries in each current run. The key insight is that both values stay fixed until one of the two current runs ends. Let `overlap` be the smaller of the two unused counts. The whole stretch then adds `overlap * a * b` in one step. Subtract `overlap` from both unused counts, and load the next run on each side that reached zero.

Here is the trace for `[(3, 1), (2, 2), (1, 3)]` and `[(2, 4), (3, 5), (1, 0)]`:

| Overlap | Values | Added | Total |
|---|---|---|---|
| 2 | 1 and 4 | 8 | 8 |
| 1 | 1 and 5 | 5 | 13 |
| 2 | 2 and 5 | 20 | 33 |
| 1 | 3 and 0 | 0 | 33 |

**Why it is optimal:** Let the lists hold $m$ and $n$ runs. Consider inputs where every value is positive. Suppose an algorithm never reads the value of some run. That run overlaps only positive entries of the other vector, so raising its value would change the answer. The algorithm would still return the old answer, so it would be wrong on one of the two inputs. It must therefore read all $m + n$ values, which gives a worst-case lower bound of $\Omega(m + n)$. The two-pointer walk matches this bound. The bound covers a single query on raw run lists, and variant 4 avoids it by reading the large vector once in advance.

**Complexity:** Every step finishes at least one run, and the last step finishes one run on each side. For nonempty vectors there are at most $m + n - 1$ steps. The time is $O(m + n)$, counting each arithmetic operation as one step. The extra space is $O(1)$. My code first makes one pass over each list to check the runs and the lengths, which does not change these bounds.

**Variants:**

1. **Encoded vector class:** The constructor reads the plain list once and extends the last run when the value repeats. This takes $O(L)$ time and stores one pair per run. `dot` uses the same walk as the base problem. I expose `length()` as a method, because Python's `len` raises `OverflowError` for values above `sys.maxsize`.
2. **One plain vector:** Move through the plain list one run at a time, and multiply the run's value by the sum of that slice. My version takes $O(m + L)$ time, because it also checks every entry.
3. **Encoded product:** Use the same walk, but append `(overlap, a * b)` to the output. Two different pairs can have the same product, such as $2 \cdot 3$ and $3 \cdot 2$, so merge each new run with the last one when the values match. The time is $O(m + n)$.
4. **One large vector, many small queries:** Store the start position of each run and the sum of all entries before it. A binary search then finds the run that holds any position, so `range_sum` takes $O(\log n)$ time. A query run with value $v$ over $[s, e)$ adds $v$ times `range_sum(s, e)`. A query with $m$ runs takes $O(m \log n)$ time after $O(n)$ preparation. The plain walk is the better choice when $m$ is close to $n$.

**Follow-ups:**

1. **When the encoding costs more:** Each run stores two numbers. A vector with $r$ runs and $L$ entries needs $2r$ numbers, so the encoding saves space only when $r < L/2$. An alternating vector such as `[1, 2, 1, 2]` doubles the space. I would measure the average run length before choosing the format.
2. **Mostly zeros:** Store only the nonzero entries as `(index, value)` pairs, or the nonzero runs as `(start, count, value)`. Two sorted lists can be walked together, and unmatched positions are skipped. If one list is much shorter, search for its positions in the longer list with binary search. This format wins when nonzero entries are rare and do not repeat in long runs.
3. **Number sizes:** In C++ or Java, `overlap * a * b` can overflow 32 bits even when all three inputs fit. I would convert to 64 bits before the first multiplication. I would also bound the total by $L \cdot \max|a| \cdot \max|b|$ and use a 128-bit or big integer type when that bound exceeds 64 bits. For floats, `overlap * a * b` rounds differently from repeated addition, so tests need a tolerance. The prefix sums in variant 4 can also lose digits when two large sums are subtracted.
4. **Streams:** The walk needs only the current run from each side, so it works on two iterators with $O(1)$ memory. The length check moves to the end, where both streams must finish together. The caller learns about a mismatch only after the whole pass, so a partial total must not be published early.
5. **Several machines:** Choose cut positions in the full index space, and split any run that crosses a cut. Each machine computes the dot product of its own range, and the partial results are added. Finding a cut needs the start positions of the runs, which come from a prefix sum over the counts. I would place the cuts by the number of runs, because the work depends on runs and not on entries.

**Pitfalls:**

- Advancing only one pointer when both runs end together leaves an unused count of zero on the other side.
- Changing the counts inside the caller's lists breaks the next call on the same data.
- Checking the runs first and then walking them reads each list twice. A generator would be empty on the second pass and could give a silent 0, so the code accepts only lists and tuples.
- Looping `count` times over an overlap brings back the $O(L)$ cost.
- Using `zip` on the two run lists pairs runs by index, which is wrong when the runs split at different positions.
- Stopping when the shorter vector ends hides a length mismatch.
- A negative `start` would silently read from the end of a Python list, so `range_sum` rejects it.

**How to say it in the interview:**

1. "I will confirm that a run is a count followed by a value, and that both vectors have the same length."
2. "Expanding the vectors works, but the cost depends on the full length, which may be huge."
3. "Both values stay constant until one run ends, so I can add the smaller remaining count times the two values in one step."
4. "I keep one pointer and one remaining count per side, and I load a new run when a count reaches zero."
5. "Each step finishes at least one run, so the time is $O(m + n)$ and the extra space is constant."
6. "I will trace a small case where the runs split at different positions, then test empty input, a length mismatch and one huge count. If one vector is reused, I can add prefix sums and binary search."
