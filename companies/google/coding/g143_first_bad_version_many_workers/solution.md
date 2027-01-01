# g143 solution: First bad version with many workers

**Clarifying questions:**

- Is there always a bad version? I return `None` when there is none.
- What is slow, the check or my own code? I assume the check, for example a build or a remote test.
- Should I reduce the waiting time or the total number of checks? The follow-up is about waiting time.
- Can I call the check from several threads? I assume yes.
- How many workers do I have? I take the number as a parameter.

**Brute force:** Check versions 1, 2, 3 and so on until one is bad. This takes up to $n$ checks. With $k$ workers, checking $k$ neighbors at a time still takes up to $\lceil n/k \rceil$ rounds.

**Optimal approach:**

*Warm-up:* Keep a range that must contain the answer, and let $n + 1$ stand for "no bad version". Check the middle version. A bad result keeps the left part, including the middle. A good result keeps the part after the middle. This takes at most $\lceil \log_2 (n+1) \rceil$ checks, which is 20 for $n = 10^6$.

*Graded part:*

1. Split the versions into $k$ buckets whose sizes differ by at most 1. Bucket $i$ ends at version $\lfloor i n / k \rfloor$, for $i$ from 1 to $k$.
2. Check the last version of every bucket at the same time with a thread pool. `pool.map` returns the results in bucket order, even when they finish in a different order.
3. Find the first bucket whose last version is bad. Its previous neighbor ends with a good version, so the first bad version is inside this bucket. If no last version is bad, version $n$ is good, and the answer is `None`.
4. Run the warm-up search inside that bucket. Its last version is already known to be bad, so that version is not checked again.

*Better use of the workers:* After the first round, the design above uses only one worker. `first_bad_version_rounds` repeats the parallel step. Every round cuts the remaining candidates into up to $k + 1$ parts with $k$ checks and keeps one part.

**Why it is correct:** The results in a round are good up to some point and bad after it, because versions never become good again. The first bad result is therefore at or after the first bad version, and the good result before it is strictly before the first bad version. Each step keeps exactly the candidates between these two, so the answer always stays in the range.

**Why it is optimal:** There are $n + 1$ possible answers, counting "none".

- *One worker:* Each check has two outcomes, so some case needs at least $\lceil \log_2 (n+1) \rceil$ checks. The warm-up reaches this number.
- *$k$ workers:* The results of one round are some good versions followed by some bad ones, so a round has at most $k + 1$ outcomes. Then $r$ rounds can separate at most $(k+1)^r$ answers, and some case needs at least $\lceil \log_{k+1} (n+1) \rceil$ rounds. `first_bad_version_rounds` reaches this number, because a round leaves at most $\lceil c / (k+1) \rceil$ of $c$ candidates.
- *The bucket version* does not reach that limit. It is easier to write, and it is the design that the source describes.

**Complexity:** Let $k \le n$ be the number of workers, and let $s = \lceil n/k \rceil$ be the largest bucket size. The last two columns show the limits for $n = 10^6$ and $k = 8$.

| Version | Waiting time in checks | Total checks at most | Waiting | Total |
|---|---|---|---|---|
| Warm-up | $\lceil \log_2 (n+1) \rceil$ | the same | 20 | 20 |
| Buckets | $1 + \lceil \log_2 s \rceil$ | $k + \lceil \log_2 s \rceil$ | 18 | 25 |
| One search in every bucket | $\lceil \log_2 (s+1) \rceil$ | $k \lceil \log_2 (s+1) \rceil$ | 17 | 136 |
| Rounds | $\lceil \log_{k+1} (n+1) \rceil$ | $k \lceil \log_{k+1} (n+1) \rceil$ | 7 | 56 |

The code outside the checks takes time proportional to the number of checks, plus the cost of starting $k$ threads. Extra space is $O(1)$ for the warm-up and $O(k)$ for the parallel versions.

The table shows an important fact. With 8 workers, the bucket version saves only 2 steps out of 20, because $k$ buckets save about $\log_2 k$ steps and the first round costs one. Keeping all workers busy in every round saves 13.

**Variants:**

1. **One search in every bucket:** Every worker runs the warm-up search on its own bucket, and the first bucket with a result gives the answer. It waits about as long as the bucket version and makes many more checks. Most checks in the other buckets are wasted.
2. **All workers busy in every round:** This is the better design when waiting time matters most. The last round can have fewer candidates than workers, so the code uses fewer checks there.

**Follow-ups:**

1. **What improves and what gets worse:** The waiting time falls and the total number of checks grows. If each check costs money or machine time, fewer workers can be the better choice. The table gives the numbers that I would show.
2. **Smallest number of rounds:** It is $\lceil \log_{k+1} (n+1) \rceil$, as shown above. Doubling the workers helps little once $k$ is large, because $k$ is only in the base of the logarithm. One round needs $k = n$ workers.
3. **One slow check:** Do not wait for results that no longer matter. A bad result at version $v$ makes every pending check after $v$ useless, and a good result makes every pending check before it useless. I would read results as they finish with `as_completed`, shrink the range at once, and start new checks inside the smaller range. A running thread cannot be stopped from outside, so the check itself needs a timeout.
4. **A failed check:** `pool.map` raises the error when the code reads that result, so the caller sees it. The `with` block still waits for the checks that are running. For short network errors, I would wrap the check in a few retries. I would never treat an error as "good" or "bad", because one wrong answer sends the search to the wrong range.
5. **Threads in Python:** They help when a check waits for a build, a network call or a subprocess, because a waiting thread releases the global interpreter lock. If the check is pure Python computation, standard CPython runs one thread at a time. I would then use `ProcessPoolExecutor`, which needs a check function that can be pickled. In Java, `ExecutorService.invokeAll` gives the same kind of round.

**Pitfalls:**

- **Mapping a bucket back to versions:** Bucket $i$ starts one version after the end of bucket $i - 1$. The tests place the change just before, on and just after every bucket edge.
- **Change exactly on an edge:** When the last version of a bucket is the first bad one, that bucket holds the answer. The inner search then finds every earlier version good and returns the edge.
- **Overflow:** In Java or C++, write `lo + (hi - lo) / 2`. The sum `lo + hi` can pass the largest 32-bit integer. My "none" value $n + 1$ has the same problem when $n = 2^{31} - 1$, so use a 64-bit type there.
- **Results in finishing order:** A list built from `as_completed` is not in bucket order. Use `map`, or keep the version next to each future.
- **Too many buckets:** With more workers than versions, some buckets are empty. The code limits the number of buckets to $n$.
- **Missing "none" case:** A search over 1 to $n$ alone returns $n$ when every version is good.
- **A fake parallel version:** Calling `submit(...).result()` in one loop runs the checks one after another. The tests use a barrier that opens only when all checks of a round are running together.

**How to say it in the interview:**

1. "The warm-up is a binary search for the first true value. I keep the middle when it is bad, and I return none when every version is good."
2. "For the parallel part, I assume that one check is slow, so I want fewer rounds of waiting."
3. "I split the range into $k$ buckets and check the last version of each one at the same time. The first bad end tells me the bucket, and I binary search inside it."
4. "I will write this fully first, with a thread pool and `map`, because `map` keeps the order."
5. "This makes $k + \log_2 (n/k)$ checks and waits about $1 + \log_2 (n/k)$ checks. To use the workers better, I can repeat the parallel step, which needs $\log_{k+1} n$ rounds."
6. "I will test one version, no bad version, more workers than versions, and a change right at a bucket edge."
