# c026 solution: Sort more numbers than memory can hold

The source's practice statement names the method: sort pieces of at most `m` integers, then merge them with a min-heap. The code follows it. The real-file variant and all follow-ups are mine.

**Clarifying questions:**

- Is this a simulation, or do you want real files? I start with the simulation and then show what changes on disk.
- Does `m` count only integers, or also file buffers and heap entries? I count integers, and I say where real buffers go.
- Can `n` be 0, and can values repeat? The constraints allow `n = 0`, and repeated values are all kept.
- How many files can I have open at once? This limits how many pieces I can merge in one pass.
- Do I need a stable sort? Plain integers do not need one, but records sorted by a key might.

**Brute force:** Scan the stored input once for each output position and find the next value to write. This needs only a few integers in memory, but it takes $O(n^2)$ time and up to $n$ full scans. A better scan-based version collects the next `m` smallest values in each scan. It still needs $\lceil n/m \rceil$ scans of the whole input.

**Optimal approach:** This is external merge sort, and it has two phases.

1. Read at most `m` integers, sort them in memory and store them as one sorted run. Repeat until the input ends. This gives $r = \lceil n/m \rceil$ runs.
2. Put the first value of every run into a min-heap. Take the smallest entry, write its value, and replace it with the next value from the same run. Remove the entry when that run has ended.

The key insight is that a sorted run shows its smallest unused value at the front. The smallest value left overall must therefore be one of the `r` fronts. The merge needs only one value per run in memory, so the full runs can stay on disk.

The source example has `n = 8` and `m = 3`:

| Step | Heap, as value and run | Output so far |
|---|---|---|
| Runs are `[1 5 9]`, `[2 3 8]`, `[4 7]` | (1, A), (2, B), (4, C) | empty |
| Take 1, load 5 from A | (2, B), (4, C), (5, A) | 1 |
| Take 2, load 3 from B | (3, B), (4, C), (5, A) | 1 2 |
| Take 3, load 8 from B | (4, C), (5, A), (8, B) | 1 2 3 |
| Take 4, load 7 from C | (5, A), (7, C), (8, B) | 1 2 3 4 |
| The rest comes out the same way | empty at the end | 1 2 3 4 5 7 8 9 |

**Why it is optimal:** The two bounds below cover comparisons and merge passes.

- **Comparisons:** The two phases cost $O(n \log m + n \log r)$. When `m` divides `n`, $\log m + \log(n/m) = \log n$, so the total is $O(n \log n)$. Rounding `r` up adds at most a constant factor for $n \ge 2$. A comparison sort must tell $n!$ input orders apart, and each comparison has two outcomes. It therefore needs at least $\log_2(n!) \ge n \log_2 n - n \log_2 e$ comparisons in the worst case, which is $\Omega(n \log n)$. The method matches this bound up to a constant.
- **Merge passes:** Suppose each merge step combines at most $f$ files. The steps form a tree with the $r$ runs as leaves. A tree of depth $d$ in which every node has at most $f$ children has at most $f^d$ leaves, so some run goes through at least $\lceil \log_f r \rceil$ merges. Merging level by level uses exactly that many passes.

**Complexity:** Let $r = \lceil n/m \rceil$, and let $f = \min(m, \text{max\_open} - 1)$ be the number of runs merged at once.

| Version | Time | Integers in memory | Passes over the data |
|---|---|---|---|
| `sort_with_limit` | $O(n \log m + n \log r)$ | $O(n)$, because lists stand in for the disk | not applicable |
| `sort_file` | $O(n \log n)$ | at most `m` | 1 to make runs, then $\lceil \log_f r \rceil$ to merge |

The file version costs $O(n \log f)$ for each of its $\lceil \log_f r \rceil$ merge passes. The product is $O(n \log r + n \log f)$, which stays within $O(n \log n)$. These bounds treat reading or writing one integer as constant work.

**Variants:**

- **Real files (`sort_file`):** One merge of all runs needs one value per run in memory, so it needs $r \le m$. This holds exactly when $n \le m^2$. For `n = 200000`, `m = 448` gives 447 runs and passes. However, `m = 447` gives 448 runs, which is one too many. The code therefore merges at most $f$ runs at a time and repeats until one run is left.
- **Level by level:** I first considered a queue that takes the oldest $f$ runs and puts the merged run at the back. That can be worse. With 8 runs and $f = 3$, the first run goes through 3 merges, while the level version needs 2.
- **Temporary files:** They live in a folder beside the output. The final step is then a rename, so a reader never sees a half-sorted file. The folder is removed on success and on error.
- **C++:** The role was C++, so `external_sort.hpp` holds C++ versions of `sort_with_limit` and `sort_file`, and `test_external_sort.cpp` tests them. I compiled it with `c++ -std=c++17 -Wall -Wextra`, and its checks pass. The file version reads numbers differently from Python. It accepts any whitespace between integers, it accepts a leading plus sign, and it reads `5-3` as the two integers 5 and -3. It also rejects values that do not fit in `long long`. Its work folder has a fixed name, which is the output path followed by `.work`, and it throws if that folder already exists. A folder left by a killed process must therefore be removed before the next run on the same output.
- **Library shortcut:** Python's `heapq.merge` does the merge phase lazily. Offer it after you have written the heap by hand, because the heap is the point of the question.

**Follow-ups:**

1. **Very large `n`:** When $n > m^2$, there are more runs than one merge can hold. Merge them in groups of $f$, and repeat on the results. This takes $\lceil \log_f r \rceil$ passes. For example, 1000 runs with $f = 100$ need two merge passes. A larger `m` helps twice, because it gives fewer runs and allows a wider merge.
2. **Disk time and buffers:** Disk transfer usually dominates, so I count passes first. Reading one integer at a time from many files would cause many small reads, so each run gets a large buffer. Sorting 1 TB with 8 GB of memory gives 125 runs. A 32 MB buffer per run uses about 4 GB, so one merge pass is enough. All data is then read twice and written twice, which moves 4 TB in total. If memory holds $M$ bytes and one buffer has $B$ bytes, the merge width is about $M/B - 1$.
3. **Several cores or machines:** Runs are independent, so cores can sort them in parallel. A single final merge then becomes the bottleneck. To avoid that, sample the data, choose splitting values, and send each value range to one worker. Each worker sorts its own range, and the outputs are joined in range order. A value that repeats very often can overload one worker. For plain integers, that worker can store a count for the value.
4. **Known range:** The range has $2 \cdot 10^9 + 1$ possible values. If all integers are distinct, one bit per value takes about 250 MB, and one scan plus one walk over the bits sorts them. With repeats, a counter per value costs far more memory. You can also split the range into parts and make one scan per part. For only 200000 integers the merge sort is the better choice, because walking two billion bits would dominate.
5. **Only the smallest k:** If $k \le m$, keep a max-heap of `k` values during one scan. Replace its top when a smaller value arrives. This takes $O(n \log k)$ time and writes no runs. If $k > m$, build the runs as before and stop the final merge after `k` outputs. Each run can also be cut to its first `k` values.
6. **Records with equal keys:** Sort each run with a stable sort, which means `std::stable_sort` in C++. Number the runs in input order, and order the heap by key and then by run number. Equal keys then leave in input order. Merge only neighboring runs, so that this order survives several passes. The run number also stops the heap from comparing the records themselves.
7. **A crash:** The rename is the last step, so the user sees the old output or none at all. A killed process can leave its work folder behind, so a cleanup job should remove old folders. To resume, write a small log that lists each finished run and the part of the input it covers. Flush a run to disk before you log it, and flush the final file before the rename if you must survive a power loss.

**Pitfalls:**

- Forgetting the last short run loses up to `m - 1` integers.
- An empty input must give an empty output file. Code that expects at least one run fails here.
- `std::priority_queue` is a max-heap by default, so C++ needs `std::greater`.
- Loading every run back into memory for the merge breaks the limit that the question is about.
- With `m = 1`, every run has one value and the heap holds all of them. The simulation is still correct, but it becomes a plain heap sort of the whole input.
- Buffers can be larger than the integers. Python 3.14, which I used here, has a default file buffer of 128 KB, so 100 open files cost far more than 100 integers.
- The tests catch a program that loads the whole file, or that opens one file too many. They cannot see a run that holds one integer too many, so check that line by reading it.
- `list.sort` uses extra working memory of up to about half the list's pointers. A strict byte budget needs an in-place sort or a smaller run.
- `int()` in Python accepts `1_0`, `+1` and digits from other alphabets, so the parser checks for ASCII digits first.
- A full disk can show up only when the file is closed. The C++ code checks the stream after `close()`.

**How to say it in the interview:**

1. "Memory holds only `m` integers, so I will sort what fits, store it, and combine the sorted pieces afterwards."
2. "Each piece is sorted, so the next output is always at the front of some piece. A min-heap over the fronts finds it in logarithmic time."
3. "I will write the simulation first and trace your example with `m = 3`." Then write both phases, and point out the last short run and the empty input.
4. "The CPU cost is $n \log m$ for the runs plus $n \log r$ for the merge, which adds up to $n \log n$."
5. "On real files, one merge pass needs one value per run, so it works when $n \le m^2$. Beyond that, or when the open-file limit is lower, I merge in groups and repeat."
6. "On a real disk I would count passes and give each run a large read buffer. I would write to a temporary file and rename it at the end."
