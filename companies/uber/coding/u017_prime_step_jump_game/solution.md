# u017: solution

**Clarifying questions:**

- Must I finish exactly on the last index? The report says yes.
- Do the start and the end both count? Yes.
- Is 1 a legal step even though it is not prime? Yes in the base problem. It is not legal in V1.
- Which language and time limit apply? The answer decides whether the plain recurrence is fast enough.

**Brute force:** Trying every walk takes exponential time. The first real solution is the recurrence below with every earlier index tested as a source. It checks about $n^2/2$ pairs, which is $5 \times 10^9$ at $n = 10^5$, and that is too slow.

**Optimal approach:** Let $best[i]$ be the best score of a walk that ends on index $i$. The last move into $i$ had some legal length $s$, so

$$best[i] = arr[i] + \max_{s \text{ legal},\ s \le i} best[i - s].$$

1. **Plain version:** Sieve the primes below $n$, keep those that end in 3, and add the length 1. Then fill `best` from left to right. This is `max_jump_score_direct`.
2. **Count the work:** There are 2,402 primes ending in 3 below $10^5$. They give 126,707,094 transitions at $n = 10^5$, plus one step of length 1 per index. The source page says that the step set has only dozens of members, and that is wrong.
3. **Consequence:** The plain version is fine in a compiled language. A C++ build with `-O2` took about 0.13 to 0.16 seconds on most test inputs on a laptop, and that includes reading the input. Pure Python took about 4.1 seconds, which may exceed a judge's limit.
4. **Faster search for Python:** A prime step ends in 3, so its source $j$ satisfies $j \equiv i - 3 \pmod{10}$. Keep ten lists, one per last digit of the index, each sorted by `best`. For index $i$, read the one matching list from the highest score down. The first entry whose distance is prime is the best prime source, because every later entry has a score that is no higher.
5. **Early stop:** The step of length 1 already gives $best[i-1]$. The scan stops as soon as the next entry is not larger than that.
6. **Safety cap:** The scan may meet many composite distances on an unlucky input. After as many probes as there are legal primes, the code gives up and runs the plain maximum for that index.

About one in four numbers ending in 3 below $10^5$ is prime, so the scan usually ends after a few probes. This is an observation about typical inputs and not a proof. On most test shapes with $n = 10^5$ (random, all equal, mostly negative and sparse), it took well under half a second in Python.

A hard input exists. Give every multiple of 3 the value -1 and every other index the value $-10^4$. Good sources then lie at distances that are multiples of 3, and only the distance 3 is prime, so the scan reads long runs of composite distances. On a busy machine this input took 2.6 seconds, and the plain Python version took 8.2 seconds in the same run. Both gave -10,003.

**Why it is optimal:** The recurrence is correct by induction. Every walk to $i > 0$ has a last move of some legal length $s$. The part before that move ends on $i - s$ and scores at most $best[i - s]$, and any best walk to $i - s$ can be extended by the same move. We make no claim that the running time is the best possible. Any correct method must read all $n$ values when every value is positive, because the best walk then visits every index and the answer depends on each value. This gives a lower bound of $\Omega(n)$ only.

**Complexity:** Let $P$ be the number of legal primes below $n$.

| Version | Time | Space |
|---|---|---|
| Plain recurrence | $O(n \log\log n + nP)$ | $O(n)$ |
| Ranked lists, worst case | $O(nP)$ probes, plus the sorted insertions | $O(n)$ |
| V1 with integer bit sets | $O(n^2 / w)$ for machine digits of $w$ bits | $O(n)$ |

Each sorted insertion uses $O(\log n)$ comparisons and then shifts up to $n/10$ list slots. The shift is one fast memory move, so it does not dominate at $n = 10^5$.

**The plain version in C++:** This is the core that was compiled with `c++ -std=c++17 -O2 -Wall -Wextra` for the timings above. It is not part of the unit tests.

```cpp
long long maxJumpScore(const vector<int>& arr) {
    int n = arr.size();
    vector<char> composite(n + 1, 0);
    vector<int> steps{1};
    for (int p = 2; p < n; ++p) {
        if (composite[p]) continue;
        if (p % 10 == 3) steps.push_back(p);
        for (long long m = 1LL * p * p; m <= n; m += p) composite[m] = 1;
    }
    vector<long long> best(n);
    best[0] = arr[0];
    for (int i = 1; i < n; ++i) {
        long long top = best[i - 1];
        for (int s : steps) {
            if (s > i) break;
            top = max(top, best[i - s]);
        }
        best[i] = top + arr[i];
    }
    return best[n - 1];
}
```

**Variants:**

- **V1, capped prime jumps:** Call index $i$ good when it can reach the end. Work from right to left. Index $i$ is good exactly when some prime $d \le nums[i]$ lands on a good index, so only the smallest prime $d$ with $i + d$ good matters.
- **V1 data layout:** Keep one big integer whose bit $d$ says whether $i + d$ is good. Moving one index to the left is a shift by one. An AND with the bit set of primes leaves the usable distances, and the lowest set bit is the smallest one. The answer is whether index 0 is good.
- **V1 cost:** Python handled $n = 2 \times 10^5$ in about 1 to 2.5 seconds, depending on the input shape and on how busy the machine was. The search shown in the source tries every prime up to `nums[i]` from every reached index. There are 17,984 primes up to $2 \times 10^5$, and that loop also tries jumps past the end. Its bound is therefore about 3.6 billion probes. Stopping at the end of the array lowers the bound to about 1.9 billion, which can still time out.

**Follow-ups:**

1. **Return the path:** Store the chosen source of every index, then walk back from the end and reverse. `best_jump_path` does this with $O(n)$ extra space.
2. **Number of steps:** There are 2,403 legal lengths below $10^5$ when the length 1 is included. A shorter estimate is $n / \ln n$ primes, of which about a quarter end in 3, because primes above 5 end in 1, 3, 7 or 9 in nearly equal shares.
3. **Sliding-window maximum:** It does not work here. In Jump Game VI every length from 1 to $k$ is legal, so the sources form one contiguous window. Here the sources have gaps. For `[1, -5, 2]` a prefix maximum would use index 0 for the last index and return 3, but the correct answer is -2.
4. **No step of length 1:** Some indices become unreachable, for example index 1. Mark them with negative infinity, never extend them, and agree on a return value for an unreachable end.
5. **Arbitrary step list:** The plain recurrence works unchanged with $O(n \cdot |S|)$ time for a step set $S$. The ranked lists lose the last-digit filter, so use one list and a set test for the distance. The cap still protects the worst case.

**Pitfalls:**

- Do not treat 33, 63 and 93 as prime.
- Do not trust the claim that only dozens of steps exist. Count them, or time a random array with $n = 10^5$.
- Do not start `best` at 0, because the answer can be negative.
- Do not be greedy about positive values. The recurrence already weighs a jump against the cells that it skips.
- In C++ and Java, the sum reaches at most $10^9$ in size here, which fits in 32 bits. A 64-bit type is still safer if the limits grow.
- In V1, remember that 1 is not prime, so a list of length 2 is never solvable.

**How to say it in the interview:**

1. "The score of an index depends only on earlier indices, so I define the best score that ends on each index."
2. "The last move has length 1 or a prime ending in 3, so I sieve those lengths once and take the maximum over them."
3. "Below one hundred thousand there are about 2,400 such lengths, which gives about 127 million transitions. That is fine in C++ and slow in Python."
4. "In Python I group the earlier indices by last digit and sort each group by score, so I can test the best candidates first and stop at the first legal one."
5. "I cap that scan, so a bad input falls back to the plain search and the number of probes at most doubles."
6. "I test the samples, one element, negative answers and a gap of 33, and then I time a random array of full size."
