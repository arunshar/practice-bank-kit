# g137: Compact storage for a repetitive vector, and its dot product

**Clarifying questions:**

- Do repeats sit next to each other, or are they spread over the vector? Runs help only when they are next to each other.
- Is one value, such as 0, far more common than the others?
- Are the full lengths always equal? The source says yes, and I still check.
- Is the vector fixed after it is stored, or do entries change?
- Will one vector be used in many dot products? Then some preparation can pay off.
- How large can the values and the full length be? This decides the number type in C++ or Java.

Below, $L$ is the full length, and the two stored lists have $m$ and $n$ pairs.

**Brute force:** Write out both vectors and multiply position by position. This takes $O(L)$ time and $O(L)$ space. It fails when one run has $10^{12}$ entries.

**Optimal approach:** Store `(value, run length)` pairs. For the dot product, walk over both lists at the same time, with one index per list and the number of unused entries in each current run.

Both values stay the same until one of the two current runs ends. So one step handles a whole stretch:

1. Let `overlap` be the smaller of the two unused counts.
2. Add `value_a * value_b * overlap` to the total.
3. Subtract `overlap` from both counts, and load the next run on each side whose count is now 0.

Here is the trace for the example of the source.

| Values | Overlap | Added | Total | Runs that end |
|---|---|---|---|---|
| 3 and 1 | 3 | 9 | 9 | first |
| 0 and 1 | 1 | 0 | 9 | second |
| 0 and 2 | 2 | 0 | 9 | first |
| 4 and 2 | 2 | 16 | 25 | both |

The source writes the same sum with one extra term, which is a second zero product for the value 3. The total is the same.

This is the short version to write first. It trusts its input.

```python
def dot_product(a, b):
    a, b = [list(run) for run in a], [list(run) for run in b]
    total = i = j = 0
    while i < len(a) and j < len(b):
        overlap = min(a[i][1], b[j][1])
        total += a[i][0] * b[j][0] * overlap
        a[i][1] -= overlap
        b[j][1] -= overlap
        i += a[i][1] == 0
        j += b[j][1] == 0
    return total
```

The same walk over two lists of ranges also finds the overlaps of two interval lists, so the page advises knowing it by heart.

The short version copies the pairs so that the input of the caller does not change. `solution.py` keeps two counters in place of the copies, and it checks the pairs and the lengths first.

**Why it is optimal:** Take two inputs in which all values are positive. Suppose a program never reads the value of some run. That run meets only positive entries on the other side, so a larger value there would change the answer. The program would not notice, so it is wrong on one of the two inputs. It must therefore read all $m + n$ values in the worst case, and the walk does $O(m + n)$ work. This bound is for one query on plain lists. Variant 3 prepares the large vector once and then answers small queries faster.

**Complexity:** These bounds count one arithmetic operation as one step.

| Function | Time | Extra space |
|---|---|---|
| `encode_runs` | $O(L)$ | $O(r)$ for $r$ runs in the output |
| `dot_product` | $O(m + n)$ | $O(1)$ |
| `encode_sparse`, `dot_product_sparse` | $O(L)$ and $O(\min(x, y))$ expected, for $x$ and $y$ stored entries | $O(x)$ and $O(1)$ |
| `DefaultVector(values)` and its `dot` | $O(L)$ and $O(\min(x, y))$ expected, for $x$ and $y$ exceptions | $O(L)$ while building, then $O(1)$ |
| `dot_with_few_runs` with $q$ pairs, on a vector of $n$ runs | $O(q \log n)$ after $O(n)$ preparation | $O(1)$ |

For nonempty vectors, each step of the walk ends at least one run, and the last step ends one run on both sides. So there are at most $m + n - 1$ steps.

**Variants:**

1. **Mostly zeros:** A product with a missing entry is 0. Go through the smaller dictionary and look up each index in the larger one.
2. **Mostly one other value:** Write each entry as default plus change, $a_i = d_a + x_i$ and $b_i = d_b + y_i$. Then
   $$\sum_i a_i b_i = L d_a d_b + d_a \sum_i y_i + d_b \sum_i x_i + \sum_i x_i y_i.$$
   The first three terms take constant time when each vector stores the sum of its changes. The last term is the sparse case. For `[7, 7, 1, 7, 9]` and `[2, 2, 2, 2, 3]` this gives $70 + 7 - 8 + 2 = 71$.
3. **One large vector, many small queries:** Store where each run starts, and the sum of all entries before it. A binary search finds the run that holds a position, which gives the sum of any range in $O(\log n)$ time. A query run with value $v$ adds $v$ times the sum of the range that it covers. When the query has almost as many runs as the large vector, the plain walk is better.

**Follow-ups:**

1. **Which format wins:** Count the stored numbers.

   | Format | Numbers stored | Good case | Bad case |
   |---|---|---|---|
   | Value and run length | $2r$ for $r$ runs | long runs of any values | `[1, 2, 1, 2]`, which needs twice the plain size |
   | Index and value | $2z$ for $z$ nonzero entries | few nonzero entries, in any positions | long runs of a nonzero value |
   | Default and changes | $2e$ for $e$ exceptions, plus the length, the default and one sum | one common value, in any positions | long runs of several values |

   Runs save space only when $r < L/2$. When nonzero entries are rare and single, each one also splits a run of zeros. The run list then needs up to $2z + 1$ pairs, and the sparse form needs $z$. I would measure the average run length on real data before I choose. A dictionary also costs more memory per entry than a pair of sorted arrays.
2. **Number sizes:** `value_a * value_b * overlap` can overflow 32 bits even when each factor fits. I would convert to 64 bits before the first multiplication. The total is at most $L \cdot \max|a| \cdot \max|b|$ in size, and I would use 128 bits when this bound does not fit in 64. With floating-point values, one multiplication by `overlap` rounds differently from many additions, so tests need a tolerance.
3. **Streams:** The walk needs only the current pair from each side, so it works on two iterators with $O(1)$ memory. The length check moves to the end, where both streams must finish together. A partial total must not be used before that.
4. **Several machines:** Cut the index range into parts, and split a run that crosses a cut. Each machine computes the dot product of its part, and the results are added. To place the cuts I need the start position of each run, which a running sum of the run lengths gives. I would balance the number of pairs per machine, because the work depends on pairs and not on entries.
5. **Changing one entry:** The change can split one run into up to three, or join neighbors. In a plain list this takes $O(r)$ time, because later pairs move. A balanced tree keyed by start position finds and changes the run in $O(\log r)$ time. If changes are common and dot products are rare, a dictionary of changes on top of the fixed runs is simpler.

**Pitfalls:**

- Pairing the runs by their place in the lists with `zip` is wrong, because the runs of the two vectors end at different positions.
- Both indexes must move when both runs end together. Otherwise one side has an unused count of 0.
- A loop over the `overlap` entries brings back the $O(L)$ cost.
- The order inside a pair is easy to confuse. Some versions of this question put the run length first, so say the order aloud.
- Code that lowers the counts inside the input of the caller makes the next dot product fail.
- The walk can end when one list is finished although the other is not. The short version above hides such an error, and `solution.py` checks the lengths first.

**How to say it in the interview:**

1. "Repeats sit next to each other, so I will store pairs of value and run length. If almost all entries were 0, I would store index and value."
2. "Writing out the vectors costs the full length, and that is what we want to avoid."
3. "I walk over both lists. Until one run ends, both values are fixed, so one step covers the whole overlap."
4. "I add value times value times overlap, subtract the overlap from both sides, and move on where a run is used up."
5. "Let me trace your example. I get 9, 0, 0 and 16, which is 25."
6. "The time is linear in the number of runs on both sides, and the extra space is constant. I would test runs that end together, an empty vector, and lengths that differ."
