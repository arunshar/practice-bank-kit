# j062: solution notes

**Clarifying questions:**

- Are both ends of a range inside the range? The source says yes.
- Can ranges overlap? The source says to assume that they cannot. I would ask whether to reject overlap anyway.
- Do neighbors with one brand become one line? The rules keep one line per input range.
- Is each offset always written with 10 digits? The input format on the source page says so.
- Can `N` be 0? The source starts `N` at 1.

**Brute force:** Make an owner slot for every offset, paint each range into its slots, then copy owners into the empty slots. A BIN has $10^{10}$ offsets, so this costs $O(10^{10} + N)$ time and too much memory. A second simple method scans all ranges to find the next higher start for each range. It costs $O(N^2)$, which is $10^{10}$ steps at $N = 10^5$.

**Optimal approach:** Sort the ranges by start. After that, the answer depends only on the starts and the brands.

- The first output range starts at offset 0.
- Every other output range keeps its own start.
- Every output range except the last ends one before the next start.
- The last output range ends at $10^{10} - 1$.

The input ends matter only for validation, such as the overlap check. Then each line is printed as the BIN followed by the offset padded to 10 digits.

**Why it is optimal:** Each of the $N$ ranges must be read and printed, so $\Omega(N)$ time is needed. The output is ordered by start. You can turn any list of distinct numbers $x_i$ into ranges $[x_i, x_i]$ and label each with its index. The brands of the output then list the indices in the sorted order of the numbers. So a method that only compares starts needs $\Omega(N \log N)$ comparisons. The offsets have a fixed width of 10 digits, so a radix sort (sorting digit by digit) can do the job in $O(N)$. In an interview, the built-in sort is the sensible choice.

**Complexity:** The time is $O(N \log N)$ for the sort plus $O(N)$ for one pass. The extra memory is $O(N)$. Python integers have no 32-bit limit. In Java or C++ you need a 64-bit type for offsets.

**Variants:**

- **Join equal neighbors:** Walk the output in order. Extend the previous line when the brand matches and the two lines touch. The cost is $O(N)$. The function is `join_same_brand`.
- **Brand lookup:** Keep the ordered starts and brands. A binary search finds the last start that is not above the query. Building costs $O(N \log N)$ and each query costs $O(\log N)$. The class is `CardTable`.

**Follow-ups:**

1. **Overlap:** I would reject the input and report the offset where it happens. After sorting, it is enough to compare neighbors. If every earlier pair is disjoint, the ends rise in order, so the previous end is the largest end so far. A business rule such as "the narrower range wins" would need a different sweep, so I would ask first.
2. **Ordered input:** The sort is not needed, and one pass costs $O(N)$. The pass needs only the previous range, because a line can be printed once the next start is known. Python's `sorted` also runs in linear time on ordered input.
3. **Too large for memory:** I would use an external merge sort. It sorts chunks on disk and then merges them as streams. The stretching step keeps one range in memory. Splitting the data into files by offset prefix also works, if the starts are spread well enough that each file fits in memory.
4. **Ranges arriving one at a time:** I would store the original ranges in an ordered map keyed by start, such as a balanced tree. A lookup takes the last start at or below the query, or the first range if none exists. An insert then costs $O(\log N)$, and no stretched range needs rewriting. In Python, `bisect.insort` on a list is simple, but each insert costs $O(N)$.
5. **8-digit BIN:** The offset shrinks to 8 digits and the last offset becomes $10^8 - 1$. I would make both widths parameters. The method stays the same.

**Pitfalls:**

- You can lose leading zeros by printing the offset as a plain integer.
- You can use the input end of a range as the output end, which leaves gaps.
- You can stretch the later range into a middle gap. The rule says to stretch the earlier one.
- You can forget to move the first start to 0.
- You can write `next start` where the end must be `next start - 1`.
- A 32-bit integer overflows on these offsets.
- `str.isdigit` accepts digits outside ASCII, so the code compares against the ten ASCII digits.

**How to say it in the interview:**

1. "I will restate the rules: inclusive ends, a middle gap goes to the earlier range, and the first range also covers the front."
2. "Once the ranges are ordered, each end is just the next start minus one. The last end is the top of the BIN."
3. "I will sort by start, check neighbors for overlap, and then build the lines in one pass."
4. "I will pad each offset to 10 digits so that zeros are kept."
5. "The cost is O(N log N) time and O(N) memory."
6. "I will test one range, touching ranges, a one-number gap and unsorted input."
