# s060: Solution

The source gave only a short summary, so this answer follows the rules that `question.md` fixes under Assumptions. The listing tags the question as algorithm design, hash map and deduplication, and the solution below agrees with those tags. Everything here was written from scratch.

**Clarifying questions:**

- How close must two points be to count as a match? I propose 100 m with "less than or equal", and I make it a parameter.
- Do many rows share an address? The saving depends on this.
- When are two addresses the same? I propose a cautious cleaning rule and ask who owns a stronger one.
- What should happen when the service does not know an address, or when it fails?
- Does the service charge per address or per request, and does it accept batches?
- Do the different addresses fit in memory? Must the output keep the input order?
- Is this a single run or a nightly job? Do the service terms allow us to store answers?

**Brute force:** Call the service once for each row and compare the points. This makes $n$ calls for $n$ rows. With 10 million rows and an assumed 50 ms per call, a sequential run takes about 139 hours, and we pay for every repeated address.

**Optimal approach:** The service's answer depends only on the address. It does not depend on the store id or on the stored point. So one answer can settle every row that has the same address.

1. Read the rows one at a time.
2. Check the row locally first. A blank address or an out-of-range point is a `bad_row`, and it costs nothing.
3. Clean the address into a key. The cleaning ignores letter case, extra white space and white space around commas.
4. Look the key up in a dictionary. Call the service only when the key is absent, and store the answer, including the answer "not found".
5. Compute the great-circle distance and compare it with the tolerance.

The key holds only the address. A key made of the address and the stored point would call the service again whenever two rows disagree about the same store.

**Why it is optimal:** Let $D$ be the number of different cleaned addresses that have at least one usable row. The program makes exactly $D$ calls. The claim is that no correct program can make fewer.

Suppose a program finishes without asking about address $k$, which has a usable row with stored point $p$. Two services are consistent with everything the program saw. One answers $p$ for $k$, so the row is a match. The other answers "not found" for $k$, so the row is `not_found`. The program sees the same data in both cases and gives the same status, so it is wrong in one of them. Therefore every one of the $D$ addresses needs its own call.

The argument rests on three conditions. An answer for one address says nothing about another address, there is no earlier data to reuse, and the cleaning rule decides which addresses are the same. A stronger cleaning rule can lower $D$ itself.

**Complexity:** Let $L$ be the total length of the input text.

| Function | Service use | Local time | Memory beyond input and output |
|---|---|---|---|
| `validate_rows` | $D$ calls | $O(L)$ expected | $O(D)$ addresses |
| `validate_rows_in_batches` | $\lceil D/B \rceil$ requests | $O(L)$ expected | $O(n)$ keys |
| `validate_with_budget` | $\min(K, D)$ calls | $O(L + D \log D)$ expected | $O(n)$ keys |
| `validate_with_retries` | at most $D \cdot A$ tries | $O(L)$ expected | $O(D)$ addresses |
| `validate_low_memory` | $D$ calls | $O(L)$ expected | the addresses of the largest partition, plus disk |

Here $B$ is the batch size, $K$ is the budget and $A$ is the number of attempts.

**Variants:**

1. **Batch requests:** Collect the $D$ addresses first, cut the list into groups of $B$, and then judge the rows. Each request covers at most $B$ addresses and all $D$ are needed, so $\lceil D/B \rceil$ requests is the minimum. If the service charges per address, batching saves time and does not save money. The code makes two passes over a sequence. A file version would read the file twice.
2. **Call budget:** Count the usable rows of each address and call the $K$ most common ones. A call for address $k$ settles exactly its own $c_k$ rows, so any plan settles a sum of at most $K$ different counts. The $K$ largest counts give the largest such sum.
3. **Unreliable service:** Remember a complete failure as well as a success. Otherwise one broken address on a million rows causes millions of failing calls. The status `unverified` is separate from `mismatch`, because an outage says nothing about the stored data. Production code would wait between tries, with a longer random wait after each failure.
4. **Small memory:** Hash each cleaned address into one of $P$ temporary files, where $P$ is `max_files`. Equal addresses go to the same file, so no address is asked about twice. Then run the base method on one file at a time and drop its dictionary. The hash must be stable, so the code uses `zlib.crc32`. If one partition holds too many different addresses, split it again with a second hash. A sort by cleaned address on disk also works, and it needs only the latest answer in memory.

**Follow-ups:**

1. **Why no program makes fewer calls:** Give the two-services argument above. State the three conditions with it, because an interviewer may attack them.
2. **How far to clean addresses:** The two kinds of error have different costs. A missed merge costs one extra call. A wrong merge gives a wrong status to a real store, and nobody notices. So the default merges only safe differences. "St" can mean "Street" or "Saint", so a blind replacement is risky. The next step is an address parser with postal rules, tested on a labeled sample. A free or cheap address-standardizing service may also exist, and its canonical id would be a good key.
3. **How to choose the tolerance:** Geocoders often return a rooftop, a parcel center or a point on the street. Take a labeled sample of known good stores, plot the distances, and choose a high percentile. If the service returns a precision level, use a wider tolerance for coarse answers. A city-level answer cannot confirm a storefront, so it deserves its own status.
4. **Nightly runs:** Keep a table from cleaned address to answer, with the time of the call and the version of the cleaning rule. Each night, call only for new addresses and for expired answers. A changed latitude or longitude needs no call, because only the comparison changes. Give "not found" a shorter lifetime, since new streets get added. Check the service terms before storing answers.
5. **Many workers:** Split the rows by a hash of the cleaned address, so that one worker owns each address. This is the same idea as the small memory variant. If workers must share a cache, a worker claims a key before it calls, and the others wait for that result. A crash after the call and before the save can still cause a second call, so claims need an expiry time. A shared rate limiter protects the service.
6. **Free checks before spending:** Check the range, look for the point (0, 0), and test the point against a rough box for the stated country or state. Test the swapped pair too, since swapped columns are a common error. If two rows share an address and their points are more than twice the tolerance apart, the triangle inequality says that at most one can match. That finds a problem, but it does not say which row is wrong. These checks rank rows for review and do not replace a call.
7. **One percent budget:** The goal decides the plan. To settle the most rows, call the most common addresses. To estimate the error rate of the file, draw a random sample of rows and report a confidence interval, because common addresses are not a fair sample. To find errors, start with the rows that fail the free checks.

**Pitfalls:**

- Testing `answers.get(key) is None` calls the service again for every row whose address is unknown. Test `key not in answers`.
- Comparing floats with `==` marks nearly every row as wrong. Comparing raw degrees is also wrong, because one degree of longitude shrinks toward the poles and jumps at the 180 degree meridian.
- Checking the row after the call pays for rows that could never pass.
- NFKC normalization turns `10½` into a text that equals `101⁄2`, so two house numbers merge. NFC does not do this.
- Splitting a CSV line on commas breaks quoted addresses. Use the `csv` module, and open the file with `newline=""`.
- `float()` accepts `nan`, `4_0` and non-ASCII digits, so the parser checks the text first.
- Each partition holds one open file, and operating systems limit the number of open files. Hundreds of partitions may need a higher limit or a second round of splitting.
- A CSV file saved by Excel may start with a byte order mark. Open it with `encoding="utf-8-sig"`, or the first column name will not match.
- A generator does not run until its first item is read. The public function checks its arguments before it returns the generator, so a bad tolerance fails at once.

**How to say it in the interview:**

1. "I will first fix what a match means. I propose a distance of at most 100 meters, and separate statuses for unknown addresses and bad rows."
2. "One call per row costs $n$ calls. The answer depends only on the address, so one call per different address is enough."
3. "I stream the file, reject bad rows locally, clean the address, and look it up in a dictionary before I call. I store 'not found' as well."
4. "This is the minimum. If I skip an address, the service could still answer the stored point or nothing, and I could not tell which."
5. "I clean addresses cautiously, because an extra call costs a little and a wrong merge gives a wrong result."
6. "To scale, I partition by a hash of the address, use batch requests, and keep answers between runs."
