# g076 solution: Find the edge cases a given code snippet misses

**Clarifying questions:**

- What is the exact contract? Ask for the input domain, the output for each input, and what should happen on invalid input (raise, return a sentinel, or clamp).
- Can weights be zero, negative or floats? Can the list be empty?
- Who produces `r`, and is its range inclusive or exclusive at the top?
- Is this function on a hot path, so that validation cost matters, or is it called once per request?
- Which language does production use? Overflow matters in Java and C++ but not in Python.

**Brute force:**

Read the code once and try a few typical inputs by hand, such as `[1, 2, 3]` with a middle `r`. This finds almost nothing, because each bug here lives on a boundary. Exhaustive testing against a reference is the systematic version. For weight lists up to length $L$ with values in a range of size $V$, it runs $O(V^L \cdot T)$ cases, where $T$ is the largest total. That cost is fine for $L \le 3$ and small $V$, and it finds every bug in the snippet within milliseconds.

**Optimal approach:**

The key insight is that bugs cluster at boundaries, so you walk the input space by its boundaries and check each one against the contract. Use this checklist for every snippet.

1. **Empty and single inputs:** `[]` makes `hi = -1`, the loop never runs, and the code returns 0, which is not a valid index.
2. **Equality at a boundary:** The contract says index `i` owns `[prefix[i] - w[i], prefix[i])`. When `r == prefix[mid]`, `r` belongs to a later index, but the test `prefix[mid] < r` is false and the search moves left. The fix is `prefix[mid] <= r`, which is exactly `bisect_right(prefix, r)`. The input `[1, 3]` with `r = 1` shows it.
3. **Zero weights:** A zero weight repeats the previous prefix value. With the wrong comparison, `[0, 5]` and `r = 0` return index 0, which has probability zero. With `bisect_right`, ties always resolve past the zero weight block, so the fix for item 2 also fixes this one.
4. **Degenerate totals:** `[0, 0]` has total 0, so no `r` is valid and the function must refuse.
5. **Invalid values:** A negative weight makes the prefix array unsorted, so binary search is meaningless. `[3, -1, 2]` with `r = 2` shows it.
6. **Range of the random draw:** `random.randint(0, total)` includes `total`, so the caller draws an invalid `r` with probability $1/(total+1)$. The snippet hides this by returning the last index. For `[1, 1]`, the buggy pair gives index 0 a probability of $2/3$ instead of $1/2$. The fix is `randrange(total)`.
7. **Type and size limits:** In Java or C++, an `int` prefix overflows when the total passes $2^{31} - 1$, and `(lo + hi) / 2` can also overflow. Python integers do not overflow.

After the checklist, confirm with a differential tester. `first_disagreement` in `solution.py` runs the candidate and a trusted brute force over all small inputs in order of size, and it returns the smallest disagreement. It treats an exception as an outcome, so "returns 0" and "raises `ValueError`" count as different.

The corrected function validates the weights, builds the prefix array, checks `0 <= r < total`, and returns `bisect_right(prefix, r)`. The class `WeightedPicker` builds once and picks many times with an injected random source.

**Why it is optimal:**

The corrected pick is $O(n)$ to build and $O(\log n)$ per query. Any comparison-based search over $n$ sorted blocks needs $\Omega(\log n)$ comparisons, because there are $n$ possible answers and each comparison splits them at most in two. Validation must read every weight once to rule out a negative value, so the build is $\Omega(n)$. For the review itself, exhaustive small-input testing is complete for these bugs. Each bug depends only on order and equality between a few values, so a counterexample of length 1 or 2 always exists when the bug exists.

**Complexity:**

- Corrected `pick`: $O(n)$ time and $O(n)$ space per call. `WeightedPicker` gives $O(n)$ build and $O(\log n)$ per pick.
- Corrected `range_sum`: $O(n)$ per call, and `RangeSum` gives $O(n)$ build and $O(1)$ per query.
- Bug finder: $O(K \cdot c)$, where $K$ is the number of enumerated inputs and $c$ is the cost of one call to each function.

**Variants:**

- **Range sum snippet:** The snippet keeps a length-n prefix array and returns `prefix[right] - prefix[left - 1]`. When `left = 0`, Python reads `prefix[-1]`, which is the whole total, so `[5, 1, 2]` with bounds `(0, 1)` returns `6 - 8 = -2` instead of 6. In Java the same line throws an index error, which is louder but still a bug. Other edge cases are `left > right`, `right >= n` and an empty list. The fix uses a length n + 1 prefix array with `prefix[0] = 0` and returns `prefix[right + 1] - prefix[left]` after validating the bounds.
- **AI-generated snippet:** The method is the same. Generated code tends to look idiomatic and to handle the typical case, so spend your time on contract edges such as inclusive versus exclusive bounds, empty input, and silent clamping. State each claim with a concrete input, because an interviewer judging AI output wants evidence.
- **Write the bug finder:** `first_disagreement` and `all_disagreements` implement it. Enumerate inputs by length and then by size, so the first hit is a smallest counterexample. Include values just outside the valid range, such as `r = -1` and `r = total`.

**Follow-ups:**

1. **Completeness:** I cannot prove completeness by reading alone, so I use two layers. The checklist covers each structural boundary (empty, single, equality, zero, negative, overflow, range of the inputs). Then exhaustive testing on small inputs against a brute-force reference catches anything the checklist missed. For this snippet, every bug appears on inputs of length at most 2.
2. **Missed by typical tests:** Typical tests use positive weights and a random `r`. The boundary bug fires only when `r` equals a prefix sum, which happens for about $n/total$ of the draws, so a test that checks only that the result is a valid index passes. The skewed distribution also passes any test that checks only the returned type.
3. **Java or C++:** Use `long` for the prefix sums, or reject a total above the limit. Compute `mid` as `lo + (hi - lo) / 2`. An empty array makes `hi = -1`, and the code returns 0, so the caller may index out of bounds later and far from the cause.
4. **Testing randomness:** Separate the random draw from the mapping. Test `pick_with(r)` deterministically for every `r` in `[0, total)`, and assert that the counts equal the weights exactly. Then test the sampler with a seeded random source and a chi-square check at a loose threshold, or simply check that `randrange` is used so `r < total`.
5. **Float weights:** New cases appear. A total may not be exactly the sum because of rounding, a draw `r = random() * total` can land on or beyond `prefix[-1]`, and tiny positive weights can vanish. Clamp the final index to the last positive weight, or normalize to integers when the precision allows.
6. **Where fixes belong:** The comparison fix and the inclusive upper bound belong inside the code, because they are logic errors. Validation of empty, negative and zero-total input belongs at the API boundary, in the constructor, so the hot path stays $O(\log n)$ without repeated checks.

**Pitfalls:**

- Fixing only the comparison and missing the `randint` caller bug.
- Treating "returns a valid index" as correct. The returned index must match the contract for each `r`.
- Clamping an invalid `r` silently. That hides caller bugs, so raise instead.
- Forgetting that a zero weight shares its prefix value with the index before it.
- Claiming a bug without a concrete input. Every claim needs an input, the actual output and the expected output.
- In the range sum variant, missing that Python negative indexing turns a crash into a silent wrong answer.

**Failing inputs:**

| Input | Snippet returns | Contract requires | Why |
| --- | --- | --- | --- |
| weights `[1, 3]`, r `1` | 0 | 1 | `r` equals a prefix sum, and the comparison `<` should be `<=` |
| weights `[0, 5]`, r `0` | 0 | 1 | a zero weight index gets picked |
| weights `[2, 0, 0, 3]`, r `2` | 0 | 3 | the boundary bug sends `r` left past both zero weight indexes to index 0 |
| weights `[]`, any r | 0 | error | there is no valid index to return |
| weights `[0, 0]`, r `0` | 0 | error | total is zero, so no index can be chosen fairly |
| weights `[3, -1, 2]`, r `2` | 0 | error | a negative weight breaks the sorted order of the prefix sums |
| weights `[4]`, r `4` | 0 | error | `r` is out of range, and `pick_random` produces it because `randint` is inclusive |
| weights `[1, 1]` through `pick_random` | index 0 with probability 2/3 | 1/2 each | the inclusive upper bound and the boundary bug skew the distribution |

**Source check:** I checked every failing input above by running the snippet. The report itself gave no snippet, so no reference example from the source needed correction.

**How to say it in the interview:**

1. Restate the contract in one sentence and ask what invalid input should do. Write the half-open block rule `[prefix[i] - w[i], prefix[i])` on the board.
2. Trace the code on one normal input to show you understand it, and then announce that you will walk the boundaries.
3. Go through the checklist aloud (empty, single, equality, zero weight, zero total, negative, out-of-range `r`, the caller's `randint`, overflow). Give each bug an input, the actual output and the expected output.
4. Rank the bugs by impact. The silent ones (wrong index, skewed distribution) matter more than the loud ones (a crash on empty input).
5. Write the fix with `bisect_right` and validation in the constructor, and explain why it also fixes the zero-weight case.
6. Describe the tests: a deterministic check of every `r` against expected counts, the edge-case table, and a small exhaustive differential test against a brute force.
