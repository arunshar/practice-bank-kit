# p025: Multithreaded web crawler, solution

The report gives only one line about this question. This answer follows the standard form of the problem and the Assumptions list in `question.md`.

**Clarifying questions:**

- Does "same site" mean the same hostname, and do subdomains count as different sites?
- Are URLs compared as exact strings, or should I clean them first?
- Is the helper safe to call from many threads, and how long does one call take?
- What should happen when a download fails: stop, skip or retry?
- Is there a limit on workers, on depth, or on the request rate per site?
- May I use a thread pool from the library, or do you want to see the threads and the lock?

**Brute force:** One thread keeps a queue and a set of seen pages, and it downloads one page at a time. It is correct. With $n$ pages and $L$ seconds per download it takes $nL$ seconds, plus $O(n + E)$ work for the $E$ links. For 1,000 pages at 15 ms each, that is 15 seconds of mostly waiting.

**Optimal approach:** The key insight is that only the downloads are slow, so only the downloads need to run in worker threads.

1. The calling thread is the coordinator. It owns the `seen` set and a count of pages in flight.
2. The coordinator submits the start page to a pool of `max_workers` threads.
3. Each worker downloads one page. The finished result goes into a thread-safe queue.
4. The coordinator takes one result at a time. It marks each new link on the same hostname as seen, submits it, and adds one to the count.
5. The crawl is finished when the count of pages in flight is zero.

The coordinator is the only thread that touches `seen`, so the set needs no lock and no page can be claimed twice. The coordinator also reacts to each page as soon as it ends, so one slow page never blocks the rest of the frontier while a worker is free.

**Why it is optimal:**

- **Download count:** Each reachable page needs at least one download. If a crawler skipped a page, that page could hold a link to a page that the crawler has not seen, and the crawler could not tell. This crawler makes exactly one download per page, so it meets that bound.
- **Lower bound on time:** Suppose each download takes $L$ seconds, there are $W$ workers, and other work takes no time. Any crawler needs at least $nL/W$ seconds, because $W$ workers finish at most $W$ downloads per $L$ seconds. Let $D$ be the number of pages on the shortest path to the farthest page. Any crawler also needs at least $DL$ seconds, because a page is unknown until a page that links to it has been downloaded.
- **Upper bound for this crawler:** Take the last page that finishes and a shortest path to it. At any moment before the end, look at the first unfinished page on that path. It is already known, because the page before it is done. If some worker is idle, no known page is waiting, so that page is being downloaded at that moment. Idle moments therefore last at most $DL$ seconds in total. Moments with all workers busy last at most $nL/W$ seconds in total. The sum is $nL/W + DL$, which is at most twice the larger lower bound.

**Complexity:** The CPU work is $O(n + E)$ set and queue operations, plus $O(n \log n)$ comparisons for the sorted output. The download time is at most $nL/W + DL$ under the model above. The memory is $O(n)$ for the seen set and the queue, plus the link lists that wait for the coordinator. With one worker the time is the brute-force time.

**Variants:**

1. **Your own threads:** `crawl_with_own_threads` uses a deque, a seen set and one condition variable. A worker sleeps while the deque is empty and some page is still unfinished. It leaves when `unfinished` is zero. A worker adds the new links to the count before it subtracts its own page, so the count cannot reach zero too early. The download itself runs outside the lock.
2. **Depth limit:** `crawl_to_depth` finishes one depth before it starts the next. The base crawler with a depth stored per page would be wrong here. A page can be found first over a long, fast path and later over a short, slow path, and the first depth would be too large. The cost of the simple method is that each depth waits for its slowest page. The other option updates a page's depth when a shorter path appears and then updates its known links again.
3. **Failing pages:** `crawl_with_retries` wraps the download, so the crawler itself does not change. A page that fails every time gives no links and goes into the `failed` list. The report matters because pages behind a failed page are missing from the answer.
4. **Same page, different spelling:** `crawl_distinct_pages` cleans each URL before the seen check. It does not merge `/a` and `/a/`, because a server may give different pages for them. It also does not detect equal content behind different URLs. A hash of the page body handles exact copies.

**Follow-ups:**

1. **How does the crawler know that it is finished?** An empty queue is not enough, because a running download may still add pages. I count the pages that are known but not fully processed. I add the children before I subtract the parent, so zero means that nothing is waiting and nothing is running.
2. **Why do threads help in Python?** A thread releases the global interpreter lock while it waits for the network, so other threads can run. A crawler mostly waits, so threads fit. I would use `asyncio` with a semaphore for many thousands of open connections, because a task is cheaper than a thread. That needs an asynchronous HTTP client. I would use processes for heavy parsing, because parsing holds the lock in standard builds.
3. **How do you pick the number of workers?** The number of busy downloads is about the page rate times the time per page (Little's law). For 200 pages per second at 50 ms each, I need about 10 workers. I then raise the count in a test until the throughput stops growing or the site slows down. The site's rate limit is often the real cap.
4. **How do you avoid overloading the site?** I obey `robots.txt`, set a small number of connections per host, and keep a minimum gap between requests to one host. In code, a shared limiter holds the next allowed time under a lock. Each worker reserves a slot under the lock and sleeps outside it. I also slow down on status 429 or 503 and respect a `Retry-After` header.
5. **What if one download hangs forever?** The crawl never ends, because the count never reaches zero. Python has no safe way to kill a thread, so the timeout must be inside the download call, for connecting and for reading. A read timeout covers each wait and not the total, so I also set a total time limit and a size limit per page. A page that times out goes through the retry path with growing waits and some random jitter.
6. **How would you crawl billions of pages?** I assign each hostname to a machine with a consistent hash, so one machine owns the politeness rules and the seen set for that host. A very large host may need to be split further. Machines send each other links in batches. The frontier and the seen set live on disk, with a Bloom filter in front. A filter hit must be checked on disk, because a false positive would lose a page. Work items use leases, so another machine can take over after a crash. A page may then be downloaded twice, so the page store must accept repeated writes. A real crawl usually runs without an end and picks pages by priority and age.
7. **How do you test it?** I use a fake site held in a dictionary, and I compare random sites with a one-thread search. I count calls per page to prove that no page is downloaded twice. A barrier that needs four downloads at once proves that they overlap, and it needs no timing. Each call also has a time limit in the test, so a deadlock shows up as a failure.

**Pitfalls:**

- A page must be marked as seen when it is found. Marking it after the download lets two workers download it.
- In the version with your own threads, the check and the insert into `seen` must happen under one lock hold.
- Holding the lock during the download makes the crawler run one page at a time.
- Workers that exit when the queue is empty leave too early, and most of the pool can be gone after the first page.
- A `startswith` test on the URL accepts `http://shop.example.evil/`. Compare parsed hostnames.
- An exception in a worker thread can vanish. The pool version must call `result()`, and the manual version must pass the error back and wake the sleeping workers.
- Waiting for a full batch before the next one is simple, but one slow page then holds up every worker.

**How to say it in the interview:**

1. "I will confirm the rules first: same hostname only, each page once, and a helper that blocks."
2. "One thread with a queue and a seen set is correct, but it spends nearly all its time waiting for the network."
3. "I will put only the downloads in a thread pool. One coordinator owns the seen set, so I need no lock around it."
4. "The hard part is knowing when to stop. I count pages in flight, and I add the children before I drop the parent."
5. "I will write it now with a fake site in a dictionary, run it, and then compare one worker with eight." The demo at the bottom of `solution.py` does this.
6. "It downloads each page once. The time is at most $nL/W + DL$. Next I would add timeouts, retries and a rate limit per host."
