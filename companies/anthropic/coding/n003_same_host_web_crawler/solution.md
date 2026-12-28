# n003: Crawl every page on one hostname, first serially and then concurrently, solution

The source's own solution was collapsed, so this answer is mine. It follows the visible rules and the Assumptions list in `question.md`.

**Clarifying questions:**

- Are `http://x.com/p#section` and `http://x.com/p#section2` one page or two?
- Is any other URL normalization in scope, such as a final slash or letter case?
- Does a subdomain count as the same site? The word "exactly" suggests that it does not.
- May I call `getUrls` from several threads at once, and how long does one call take?
- What should happen when a fetch fails: stop, skip or retry?
- Does the order of the result matter?
- How many fetches may run at once?

**Brute force:** Part 1 is a breadth-first search with one thread. A queue holds the known pages, and a `seen` set holds every URL found so far. With $n$ pages, $E$ links and $L$ seconds per fetch, it takes $nL$ seconds of waiting plus $O(n + E)$ expected set and queue work. It is correct, and it already makes the smallest number of fetches. Its weakness is that it waits for one page at a time.

**Optimal approach:** The key insight is that only the fetches are slow, so only the fetches need to run in other threads. The bookkeeping can stay in one thread.

1. The calling thread is the coordinator. It owns the `seen` set and a count of pages in flight.
2. It submits the start page to a `ThreadPoolExecutor` with `max_workers` threads.
3. A worker runs `getUrls` for one page. The finished result goes into a thread-safe queue.
4. The coordinator takes one result at a time. It adds each new link on the hostname to `seen`, submits it, and raises the count.
5. The crawl ends when the count of pages in flight is zero.

Only the coordinator touches `seen`, so no lock is needed and no URL can be claimed twice. The source's advice is a set guarded by a lock. `crawl_with_own_threads` shows that form, and either one is a good answer. The interviewer may ask for the lock, so practice both.

**Why it is optimal:**

- **Fetch count:** A crawler must fetch each reachable page at least once. If it skipped one, that page could hold a link to a page that no other page shows, and the crawler could not tell. This crawler fetches each page exactly once.
- **Lower bound on time:** Assume that each fetch takes $L$ seconds, that there are $W$ workers, and that other work takes no time. Any crawler needs at least $nL/W$ seconds, because $W$ workers finish at most $W$ fetches in each $L$ seconds. Let $D$ be the number of pages on a shortest path to the farthest page. Any crawler also needs $DL$ seconds, because a page is unknown until a page that links to it has been fetched.
- **Upper bound for this crawler:** Take the last page to finish and a shortest path to it. At any earlier moment, look at the first unfinished page on that path. That page is known, because the page before it is done. If a worker is idle, no known page is waiting, so that page is being fetched right then. So the moments with an idle worker last at most $DL$ seconds in total. The moments with all workers busy last at most $nL/W$ seconds. The sum $nL/W + DL$ is at most twice the larger lower bound.

**Complexity:** The CPU work is $O(n + E)$ expected set and queue operations. The fetch time is at most $nL/W + DL$ under the model above. The memory is $O(n)$ for `seen` and the queue, plus the link lists that wait for the coordinator.

**Variants:**

1. **Ignore fragments:** `crawl_ignoring_fragments` cuts the start URL and every link at the first `#`, and the crawler itself does not change. The cut must happen before the `seen` check. A plausible reason for the bound of 100 is that a test site has few pages but many fragment links. The tests include such a site of mine, where 20 pages turn into 201 URLs without the cut. The source does not confirm this reason. The library function `urldefrag` is close, but it rebuilds the URL when there is a fragment. So `HTTP://x.com/p#a` becomes `http://x.com/p`, while `HTTP://x.com/p` stays as it is, and one page keeps two spellings.
2. **Coroutines:** `crawl_async` starts one task per page and uses a semaphore to limit the fetches. A `TaskGroup` waits for all tasks, including those added later, and it cancels the rest after an error. It needs Python 3.11 or later. In an older version, loop over rounds and call `await asyncio.gather(*(fetch(u) for u in frontier))` for each round. That is shorter, but one slow page then holds up the whole round.
3. **Your own threads:** `crawl_with_own_threads` uses a deque, a set and one condition variable. A worker sleeps while the deque is empty and some page is unfinished. In one lock hold, a worker adds the new pages to the count and removes its own page. No other worker can then see a zero that is too early.

**Follow-ups:**

1. **Concurrent version:** There are two dangers. The first is the race on `seen`: if the check and the insert are separate steps, a second worker can run its check before the first worker has inserted the URL. Both then download that page. I put both steps under one lock, or I let one thread own the set. The second is the end of the crawl. An empty queue is not enough, because a running fetch may still add pages. I stop only when the queue is empty and nothing is in flight.
2. **CPU bound versus IO bound:** This crawler waits for the network, so it is IO bound. A Python thread gives up the global interpreter lock while it waits, so threads work well and they accept the blocking `getUrls` as it is. I would choose `asyncio` for many thousands of open connections, because a task costs less than a thread, but it needs an asynchronous client. If parsing became the slow part, threads would stop helping in the standard build of Python, because parsing holds the lock. Then I would keep the fetches in threads and send the page text to a `ProcessPoolExecutor` with about one process per core. The cost is copying the text between processes.
3. **Distributed crawler:** I need a shared frontier, one owner per URL, and politeness for each host.
   - **Frontier:** A durable queue such as SQS or Redis Streams holds the work. A worker takes a page under a lease, so another worker gets the page if the first one crashes. A page may then be fetched twice, so saving a page must be safe to repeat.
   - **Sharding:** For a crawl of many sites, consistent hashing on the hostname gives each host one owner. That machine keeps the host's `seen` set and rate limit locally. For this problem all pages share one hostname, so that hash would send all the work to one machine. I would hash the full URL instead and share one rate limit for the host.
   - **Duplicates:** A Redis set with an atomic add (`SADD` returns 1 for a new member) is exact. A Bloom filter is much smaller, but a false positive drops a page that was never fetched. I would use the filter as a first check and confirm its hits in an exact store, or accept a small known loss.
   - **Politeness:** A token bucket per host limits the request rate. I also obey `robots.txt` and slow down after status 429 or 503.
   - **End of the crawl:** A shared count of unfinished pages does the job of `in_flight`. It must be updated in the same transaction as the queue, and it must tolerate repeated messages.
4. **Coroutine semantics:** Calling a coroutine function only creates a coroutine object. It runs when it is awaited or wrapped in a task. One event loop runs in one thread, and a task gives up control only at an `await` that really has to wait. My check and insert have no `await` between them, so they are atomic for the other tasks and need no lock. If I put an `await` between them, the race would come back, and I would need an `asyncio.Lock` or a different order. A blocking call inside a coroutine stops the whole loop, so the fetches would run one after another. The supplied blocking `getUrls` has to go through `asyncio.to_thread`, and then threads do the work anyway. The default thread pool behind `to_thread` also has its own size limit. Cancelling a task does not stop a thread that `to_thread` started, so `crawl_async` can raise while such a fetch is still running. A plain `gather` raises the first error but leaves the other tasks running, while a `TaskGroup` cancels them.
5. **A fetch that fails or never returns:** My base version passes the error to the caller. For a real crawl I would retry a few times with growing waits and some random jitter, and then report the page as failed, because pages behind it may be missing. A fetch that hangs keeps the count above zero, so the crawl never ends. Python has no safe way to kill a thread, so the timeout belongs inside the HTTP call. With coroutines, `asyncio.timeout` around the `await` works.
6. **Tests:** I use a fake parser over a dictionary and count the calls per URL. I compare random cyclic sites with a brute force. A barrier that needs four fetches at once proves that they overlap. Links with a slow hash widen the gap between check and insert, so a missing lock shows up. Every call has a time limit, so a deadlock becomes a failed test.

**Pitfalls:**

- Marking a page as seen after the fetch lets two workers fetch it. Mark it when it is found.
- Workers that quit on an empty queue leave during the first fetch, and the crawl then runs with one thread.
- Holding the lock during `getUrls` makes the crawl serial again.
- `url.startswith("http://shop.example")` also accepts `http://shop.example.evil/`. Compare parsed hostnames.
- An exception in a pool worker stays hidden until somebody calls `result()`.
- Time can go into a custom asynchronous HTML parser. Stay with the supplied `getUrls`.
- CodeSignal shows no lint errors before a run, so run a tiny example early to catch missing imports.

**Practice targets from the source:** Write the serial search and a thread pool version with a locked set in under 15 minutes. Run the concurrent version on a site with a cycle, and check that it neither hangs nor stops early. Then rewrite it with `asyncio.Semaphore` and `asyncio.gather`.

**How to say it in the interview:**

1. "Before I code, are two URLs that differ only after the `#` the same page, and is other normalization in scope?"
2. "I will write a breadth-first search first. I mark a URL when I find it, so cycles cannot cause a second fetch."
3. "It is correct, but it spends nearly all its time waiting for the network. That is IO-bound work, so I choose threads, and they work with the blocking parser as it is."
4. "Two parts can go wrong. The check and the insert on the set must be one step, and the crawl ends only when nothing is queued and nothing is in flight."
5. "I will run it on a small site with a cycle, a foreign host and fragments, and compare it with the serial version." The demo at the bottom of `solution.py` compares the times.
6. "For many machines I would use a shared queue with leases and an exact seen set. Hashing by hostname does not spread a crawl of one host, so here I would hash the full URL."
