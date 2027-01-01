# o079 solution: Earliest version that supports a feature

**Clarifying questions:**

- Are the parts integers, and can they have leading zeros?
- Is the list sorted by version, or only as text?
- After support starts, can it break? If it can, can it break inside one minor group?
- What should I return when no version works?
- Is the cost the number of calls or the total waiting time? Parallel calls change the answer.

**Brute force:** Check every version and keep the smallest one that works. This makes $N$ calls for $N$ versions. It needs no sorting and it is right for any pattern of support.

**Optimal approach:** Parse each version into a tuple of three integers and sort by the tuple. Tuples compare from left to right, which is the order of versions.

*Parts 1 and 2.* Go through the sorted list from the oldest version and return the first one that works. One function solves both parts, because every older version was already checked and failed. A later break cannot matter. Some solutions keep a running minimum over all versions that work. They need it only when the list is not in numeric order. After a numeric sort, the first hit is already the minimum, so stopping there is safe.

*Part 3.* Rule 1 says that the latest version of a group works whenever any version in the group works. So one call to the latest version answers the question "does this group contain support?". Rule 2 says that these answers go from no to yes only once at every level. That is exactly what a binary search needs.

1. Search the majors. The test for a major is a call to its latest version.
2. Search the minor groups inside the major that was found. The test is a call to the latest patch of the group.
3. Search the patches inside that minor group.

The same helper serves all three levels. It returns the first index whose test is true. After a hit it keeps the index as a candidate and continues to the left, because an earlier index may be true as well.

The key insight is the choice of the version that stands for a group. The first version of a group can fail although a later one works, so it says nothing about the group.

Two calls can be saved. When a major was found, its latest version works. So the last minor group is known to contain support, and the search runs only over the others. The same holds for the last patch.

*Trace of example 3:*

| Level | Call | Answer | What is left |
|---|---|---|---|
| majors 1, 2, 3 | `2.1.1` | yes | major 1 or 2 |
| | `1.1.1` | no | major 2 |
| minor groups 2.0, 2.1 | `2.0.1` | no | group 2.1 |
| patches 2.1.0, 2.1.1 | `2.1.0` | yes | `2.1.0` |

These are 4 calls. The source reports about 5 for its example, and the scan of Parts 1 and 2 makes 7 calls here.

**Why it is optimal:** In Part 2, the only promise is that a later version works whenever some version does. An algorithm must then check every version that is older than the answer, because support there would change the result. When an answer exists, the scan checks those versions and the answer, and nothing else. In Part 1 the scan is not the best method. Support never breaks there, so one binary search over the whole sorted list needs at most $b(N)$ calls, with $b$ as defined below. The source says that a scan is enough for Part 1.

In Part 3, every version and also `None` can be the right answer, which gives $N + 1$ possible results. A call has two outcomes, so $c$ calls separate at most $2^c$ results. Every algorithm therefore needs at least $\lceil \log_2 (N+1) \rceil$ calls in the worst case. Let $b(k)$ be the number of binary digits of $k$. The code makes at most $b(M) + b(I-1) + b(P-1)$ calls for $M$ majors, $I$ minor groups in the chosen major and $P$ patches in the chosen group. Each term is at most $b(N)$, so the total is $O(\log N)$ and matches the bound up to a constant factor. For 16 majors with 8 groups of 8 patches, both numbers are 11.

**Complexity:** $N$ is the number of versions, and $L$ is the total length of their texts.

| Function | Calls in the worst case | Other time | Space |
|---|---|---|---|
| `find_earliest_supported_version` | $N$ | $O(L + N \log N)$ | $O(N)$ |
| `find_earliest_with_few_calls` | $b(M) + b(I-1) + b(P-1)$ | $O(L + N \log N)$ | $O(N)$ |
| `find_earliest_with_gaps` | $M + I + P - 2$ for non-empty input | $O(L + N \log N)$ | $O(N)$ |
| `find_all_supported` | $N$ | $O(L + N \log N)$ | $O(N)$ |

The table assumes that each part of a version fits in a machine word. $I$ and $P$ belong to the group with the answer. When no version works, the two functions with groups make only the calls for the majors.

**Variants:**

1. **Only the first rule:** The latest version still answers for its group, but the answers can go yes, no, yes. A binary search can then miss the first yes. For majors with support in 1 and 3 but not in 2, it calls major 2 first, gets a no and returns an answer from major 3. So I scan the majors from the oldest, then the groups of the first major with support, and then the patches. A cache avoids a second call for the latest version.
2. **Every supported version:** The structure does not help when support may break anywhere, so each version needs its own call. Under the promise of Part 1, one search for the start is enough, and everything newer is supported.
3. **Pre-release versions:** The key has the three numbers, then 0 for a pre-release or 1 for a release, and then the parts of the suffix. A number becomes `(0, value, "")` and a word becomes `(1, 0, word)`, so Python never compares a number with a word. That puts `beta.2` before `beta.11`.
4. **Timeouts:** The wrapper keeps the search code free of error handling. It tries again only after a `TimeoutError`, because a permission error will not go away.

**Follow-ups:**

1. **Repeated calls:** Store each answer in a dictionary with the version text as the key. In one search, the index ranges above already avoid repeats. The cache helps when several searches run or when the levels share a version, as in Variant 1. The answer for a released version should not change, so the cache can also live in a file.
2. **Parallel calls:** With $W$ calls at the same time, split the range into $W + 1$ pieces and call the version at each border. Each round then divides the range by $W + 1$, so about $\log_{W+1} N$ rounds are enough. When the number of majors is at most $W$, one round settles the majors. This uses more calls in total and less waiting time, so check the rate limit first.
3. **Suffixes:** Only the sort key changes, as in Variant 3. I also ask whether a pre-release may be the answer. Often it should be left out, and then I filter the list before the search.
4. **Errors:** A timeout is not a "no". If the code treats it as a "no", the search goes to the wrong half and returns a version that is too new. So I try again with growing waits, and in production I add a random part to each wait. After the last attempt I raise the error, or I return the range that is still open.
5. **All versions:** See Variant 2. A full scan is needed without more rules, and parallel calls shorten the wait.
6. **Nothing works:** Under the promise of Part 2, the newest version works whenever any version does. One call to the newest version therefore tells whether the answer is `None`. The scan in Parts 1 and 2 does not do this, so it makes $N$ calls in that case. I would add this check first if `None` is common.
7. **Which part is it?** On a small sample, print each sorted version next to its answer. If a yes is followed by a no, Part 1 does not apply. If that happens between patches of one minor group, rule 2 of Part 3 does not hold either. The source says that interviewers like this check of the data.

**Pitfalls:**

- Sorting the texts puts `1.10.0` before `1.9.0`, and then the first hit is the wrong version.
- Returning at the first hit of a binary search gives some version that works, and it may not be the earliest one.
- Calling the first patch of a group gives a "no" for a group whose later patches work.
- A binary search on a pattern that can break gives a wrong answer without any error. State the rule that you rely on.
- `int("\u0663")` works in Python, because `int` accepts digits of other scripts. The pattern uses `[0-9]`.
- Group the versions by major and minor together. Minor 1 of major 1 and minor 1 of major 2 are different groups.

**How to say it in the interview:**

1. "The list is sorted as text, so I parse each version into three integers and sort again."
2. "For the first two parts I scan from the oldest version and stop at the first hit. That is right even when support breaks later."
3. "To save calls I need a rule about the pattern. Can support break inside a minor group?"
4. "The latest version of a group answers for the whole group. So I search the majors, then the minors, then the patches, with one helper that finds the first yes."
5. "That is at most about the sum of three logarithms. I will count the calls in my test."
6. Write a fake check that records its calls. Use it for both the result and the number of calls.
7. The source says that 75 minutes is short and that candidates should keep writing code. So finish the scan first, and then add Part 3.
