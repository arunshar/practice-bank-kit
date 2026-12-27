# Solution p021: Authentication manager with expiring tokens (LC 1797 style)

**Clarifying questions:**

- Is a token still valid at the exact second when it expires? The standard problem says no, so expiry happens before any other action at that second.
- Do the times increase across all calls? This decides whether expired tokens can be thrown away for good.
- Do all tokens have the same lifetime? This decides how hard it is to find the next token to expire.
- Can `generate` receive an id that is already valid? The standard problem rules it out. I raise an error here.
- How often is the count called, and how many tokens can be alive? With 2000 calls in total, a scan is fine.

**Brute force:** Keep a map from token id to expiry time, and scan the whole map for each count. `generate` and `renew` cost $O(1)$ on average. A count costs $O(n)$, where $n$ is the number of different ids seen so far. Memory is also $O(n)$, because expired tokens stay in the map. `AuthenticationManagerSimple` is this build, and it is enough for 2000 calls.

**Optimal approach:** The key insight is that the lifetime is constant and time only moves forward. Each generated or renewed token therefore gets a later expiry than every token before it. If each such token goes to the end of the line, the line is sorted by expiry and needs no sorting work.

1. Keep an `OrderedDict` from token id to expiry time, with the earliest expiry at the front.
2. At the start of each valid call, remove tokens from the front while their expiry is at most the current time. Only valid tokens are left.
3. On `generate`, add the token at the end.
4. On `renew`, check whether the id is still in the map. If it is, write the new expiry and move the token to the end.
5. On a count, return the size of the map.

**Why it is optimal:** Each token is added once per `generate` and removed at most once, so $m$ calls do $O(m)$ expected work in total. Each call needs at least constant time, so this total cannot be improved by more than a constant factor.

Memory proportional to the number of valid tokens is also needed for large id spaces, up to the size of each entry. Let the lifetime be $L > k$. Choose any $k$ ids out of $U$ possible ids, and generate them in seconds 1 to $k$. Suppose two different choices of $k$ ids led to the same stored state. Some id $x$ is in one choice and not in the other. Call `renew(x, k+1)`, and then count at second $k + L$. The first token expires at $1 + L$, which is later than $k + 1$, so the renewal works if $x$ exists. All the other tokens have expired by second $k + L$, so the answer is 1 for the first choice and 0 for the second. The states must differ, so a deterministic solution needs at least $\log_2 \binom{U}{k} \ge k \log_2(U/k)$ bits.

**Complexity:** Let $n$ be the number of ids ever seen. In the time columns, $v$ is the largest number of tokens valid at one moment. In the memory column, $v$ is the number of tokens valid at the last call. Hash map costs are averages.

| Build | generate | renew | count | Memory |
|---|---|---|---|---|
| `AuthenticationManagerSimple` | $O(1)$ | $O(1)$ | $O(n)$ | $O(n)$ |
| `AuthenticationManager` | amortized $O(1)$ | amortized $O(1)$ | amortized $O(1)$ | $O(v)$ entries |
| `FlexibleAuthenticationManager` | amortized $O(\log v)$ | amortized $O(\log v)$ | amortized $O(\log v)$ | $O(v)$ entries |

One single call can still remove many tokens at once. Amortized means that the cost is small when it is averaged over all calls. The memory column counts entries that are kept. Python may hold on to a larger table for a while after many tokens expire together.

**Variants:**

- **Second build:** `AuthenticationManagerSimple` uses a plain map and compares the expiry with the current time in every method. It is the version to write first in a short round.
- **Lifetime per call:** A token made later can now expire earlier, so the order of arrival is no longer the order of expiry. `FlexibleAuthenticationManager` adds a min-heap of (expiry, id) pairs. The map holds the true expiry. A renewal pushes a new pair and leaves the old pair in the heap. When a pair reaches the top, the code compares it with the map and ignores it if they disagree. Many renewals of a long-lived token would fill the heap with old pairs. The code therefore rebuilds the heap from the map when the old pairs exceed the valid tokens by more than eight. The code makes this check after every cleanup too, because many tokens can expire at once and leave the old pairs in the majority. Each rebuild is paid for by the renewals that created the old pairs.

**Follow-ups:**

1. **Nobody calls count:** If cleanup happens only in the count, expired tokens pile up forever. My version cleans up in every method, so its entries match the valid tokens as of the last call. If all calls stop, old entries stay until the next call. A small background timer can remove them if that matters.
2. **Lifetime per token:** The line is no longer sorted, so I switch to the heap from the variant above. If there are only a few different lifetimes, one ordered map per lifetime also works. A count then adds the sizes, and each map keeps the cheap removal from the front.
3. **Many threads and a real clock:** Use one lock around each whole method, and read the clock after taking the lock. If a thread read the clock first, it could write an older expiry behind a newer one and break the order. Two calls can now share a second, so I would allow equal times. The order still holds, because equal expiry times can sit side by side. A monotonic clock avoids jumps within one process.
4. **Many servers:** Split the tokens by a hash of the id, so that one shard owns each token and the class runs unchanged inside it. A total count asks every shard and adds the answers, so it is slightly out of date. A shared store with per-key expiry is the usual alternative. There, "renew only if still valid" must be one atomic step. The servers should use the store's clock, because their own clocks differ. Signed tokens that carry their expiry can be checked without a lookup. They are harder to count and to cancel early.
5. **Revoke:** Check the time, clean up, and delete the id from the map. This takes $O(1)$ on average with the `OrderedDict`. In the heap version, delete only the map entry and let the old pair be ignored when it reaches the top.

**Pitfalls:**

- Writing `expiry >= currentTime` as the test for a valid token keeps it one second too long. The right test is `expiry > currentTime`.
- Renewing without checking the expiry brings a dead token back to life.
- Adding `timeToLive` to the old expiry is wrong. The new expiry starts from the current time.
- Writing a new value to an existing key in a Python dict keeps its old position. A renewed token must be moved to the end, or a stale order hides expired tokens behind it.
- Removing the first key of a plain dict again and again is slow in CPython, because each search for the first key walks over the deleted slots. On a laptop with Python 3.14.6, emptying 80,000 keys this way took 0.94 seconds in one run and 1.74 seconds in another. `OrderedDict.popitem(last=False)` took about 0.01 to 0.02 seconds.
- Deleting keys while looping over the same dict raises `RuntimeError`.

**How to say it in the interview:**

1. "Let me confirm the edge first. A token that expires at second 7 is already invalid at second 7, for a renewal and for a count."
2. "The simple version is a map from id to expiry with a scan for each count. It works for small inputs, and I can write it in a few minutes."
3. "The lifetime is constant and time increases, so each new or renewed token expires last. If I move it to the end, the map stays sorted by expiry."
4. "Every call first removes expired tokens from the front. Then a renewal is a lookup, and the count is the size of the map."
5. "Each token is removed at most once per creation, so the cost is constant per call on average, and memory follows the valid tokens."
6. "I will trace the example, with a renewal exactly at the expiry second. If lifetimes could differ, I would add a heap and skip old entries."
