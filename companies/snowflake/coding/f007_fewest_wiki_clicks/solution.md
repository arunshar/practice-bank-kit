# f007 solution: Shortest click path between wiki pages

**Clarifying questions:**

- What should I return when the target cannot be reached, `-1` or `None`? I use `-1`.
- Is the answer `0` when the start and the target are the same page? I assume yes, without any API call.
- Is the call to `get_linked_pages` the expensive part? The source says yes, so I count calls first and local work second.
- Can the helper fail, and is it safe to call from several threads?
- Are two URIs the same page only when the strings match? Real wikis have redirects and fragments, so I would ask about them.

**Brute force:** Try every route from the start that does not repeat a page, and keep the shortest one that reaches the target. With $V$ reachable pages that all link to each other, the number of such routes grows at least like $(V-2)!$. Without a cache, the same page is also fetched again on every route. This only works for a handful of pages.

**Optimal approach:** Use breadth-first search. Keep a queue of `(uri, clicks)` pairs and a set of visited URIs. Take the oldest page from the queue, ask for its links, and add each link that is new.

The key insight is that the queue hands out pages in order of distance. All pages at 1 click come out before any page at 2 clicks, and so on. The first time a page is seen is therefore along a shortest route, and later sightings can be ignored.

Two details save API calls:

- A page is marked as visited when it is discovered. It can then enter the queue only once.
- The target check runs when a link is discovered. The common version checks when the target leaves the queue, and that is also correct. It can waste calls on pages that sit at the same distance and were queued earlier.

In the source example, the search asks for A, then for B, and finds D in the links of B. It returns 2 after two calls. The version that waits for D to leave the queue would also ask for C.

**Why it is optimal:** Let $d$ be the true distance to the target, with $d \ge 1$.

- **Pages at distance $d-2$ or less:** Every correct algorithm must ask for all of them. Suppose it skipped a page $u$ at distance $k \le d-2$. The links of $u$ could include the target, and the answer would then be at most $k+1 < d$. The algorithm could not tell these two cases apart.
- **Pages at distance $d-1$:** The algorithm must read at least one page that links to the target. An opponent who picks the wiki can put that link on the last page of this level that the algorithm asks for. In the worst case, a deterministic algorithm asks for the whole level.
- **Unreachable target:** Every reachable page must be read, because any unread page could link to the target.

This search asks only for pages at distance $d-1$ or less, and it asks for each one once. Its worst-case number of calls matches this bound.

**Complexity:** Let $V$ be the number of pages discovered and $E$ the number of links read.

- The search makes at most $V$ API calls, one per page. This normally dominates the running time.
- Local work is $O(V + E)$ expected time with hash sets, if hashing and comparing a URI count as constant time.
- Extra space is $O(V)$ for the queue and the visited set, plus the one API answer being read.

**Variants:**

- **Toy helper:** `make_get_linked_pages` wraps a dictionary. It returns a new list each time, and it returns an empty list for an unknown page. That second rule matters in the source example, because E is linked but has no entry.
- **Return the route:** Store one predecessor for each page when it is first discovered. When the target appears, walk back from it to the start and reverse the list. The word "backtracking" here means this walk. It does not mean trying all routes with depth-first search. The dictionary of predecessors also serves as the visited set, so the space stays $O(V)$. The walk takes $O(L)$ time for a route of $L$ pages. Storing a full route in each queue entry can need $O(V \cdot L)$ space.
- **How far "space-optimal" goes:** Predecessors save space compared with copied routes. I would not claim that they use the least memory possible. Iterative deepening keeps only the current route and its link lists, but it repeats many API calls, and calls are the expensive resource here.
- **Crawl everything:** `crawl_all` is the same search without a target.
- **Depth-first compared with breadth-first:** Both visit the same set when they run to the end on a finite wiki. Depth-first has four weak points here:
  - Recursive code hits Python's default limit of 1000 frames on a long chain.
  - It can follow one endless branch, such as generated calendar pages, and never return to useful pages near the start.
  - The first route that it finds may not be the shortest one.
  - With a depth limit and a visited set, it can miss pages. It may first reach a page through a long route, stop there, and later skip the short route.

  Breadth-first also has a cost. Its queue can hold a very wide level.
- **Crawl with threads:** `crawl_all_parallel` runs a fixed number of workers on one shared queue. A single lock guards the queue, the visited set and a counter of unfinished pages. Workers call the API without holding the lock.
- **Click count with threads:** A free-running crawl does not give shortest distances, because a fast long route can reach a page before a slow short one. `shortest_clicks_parallel` finishes one level before it starts the next. The order inside a level does not matter, because every page found there has the same distance. The cost is that one slow page delays its whole level.

**Follow-ups:**

1. **The API can fail:** I separate temporary errors (timeouts, throttling, server errors) from permanent ones (page not found).
   - **Temporary errors:** Retry a limited number of times, double the wait each time, and add a random part so that clients do not retry together. If the server sends a wait time, obey it. `with_retries` shows the core.
   - **Slow calls:** Set a timeout on every call and run several calls at once. Without a timeout, one hung call can block the whole search.
   - **Network bandwidth:** Ask for links only and not for page bodies, use compression, reuse connections, and cap the number of open calls.
   - **Pages that keep failing:** The caller must know about them. If a page was skipped, the count found is only an upper bound, and "unreachable" is no longer proven. I would return the failed pages next to the answer.
   - **Long jobs:** Save the visited set and the queue from time to time, so that a crash does not restart the crawl.
2. **The API has a rate limit:** The number of calls now sets the running time, so more threads do not help once the limit is reached.
   - Put one shared limiter in front of the API. `with_rate_limit` spaces calls evenly, and a token bucket would also allow short bursts.
   - Ask for many pages in one call if the API allows it. `shortest_clicks_batched` groups the pages of one level, which keeps the distances correct.
   - Cache answers across searches with an expiry time, because pages change. Inside one search the visited set already prevents repeated calls, so a cache helps only between searches.
3. **Split across threads:** Workers share the queue and the visited set. The check "is this page new?" and the insert must be one step under a lock. If they are two steps, two workers can both see the page as new and fetch it twice. In Python, threads help because a thread that waits for the network releases the global interpreter lock.
4. **Know when the work is done:** An empty queue is not enough, because a running call may still return new links. I count the pages that are queued or being fetched. A worker adds the new pages to the count first and then subtracts its own page. The crawl is over when the count is zero, and then all waiting workers are woken. `queue.Queue` offers the same idea through `task_done` and `join`.
5. **Search from both ends:** With about $b$ links per page and distance $d$, this can cut the pages discovered from about $b^d$ to about $2b^{d/2}$. The backward half needs a call that lists the pages linking to a given page. The given helper has no such call. If the API offered it, I would grow the smaller side one full level at a time. The two sides can meet in more than one place within a level, so I would take the smallest total before returning.
6. **The wiki is too large:** Add a limit on clicks or on pages read. The answer then has three cases: found, proven unreachable, and stopped early. The third case must not look like the second. For one very large crawl, I would split URIs across machines by hash, so that one machine owns the visited check for each URI.
7. **Testing:** I use a hand-made wiki of six pages with a cycle, a self-link and two routes to one page. I add start equal to target, an unreachable target and a long chain. Random small wikis are compared with a simple brute force. For threads, a barrier proves that calls overlap, and a call counter proves that each page is fetched once.

**Pitfalls:**

- Marking a page as visited when it leaves the queue lets the same page enter the queue many times.
- Without the check for start equal to target, a page on a cycle gets a wrong count, or `-1` if nothing links back to it.
- A route has one more page than its number of clicks.
- A rate limiter must read the clock again after a sleep. A thread can wake up late, and the planned time would then make the next gap too short.
- `list.pop(0)` is linear in the queue length. Use `collections.deque`.
- Holding the lock during the API call makes the threads run one after another.
- Letting workers quit on an empty queue can leave one worker to do all the work, or lose the parallel speedup without any error.

**How to say it in the interview:**

1. "Pages are nodes and links are directed edges. I can only see edges through the API, so I want few calls."
2. "I will agree on two cases first: start equal to target gives 0, and an unreachable target gives -1."
3. "Every click costs the same, so breadth-first search finds pages in order of distance. The first time I see the target is the answer."
4. "I write a toy helper from a dictionary, and I run the example, a cycle and an unreachable target."
5. "For the route, I store one predecessor per page and walk back from the target. That is linear space, while a full route in each queue entry can cost much more."
6. "For production, I add timeouts, retries with growing waits, a shared rate limiter and a bounded pool of workers. I count queued and running pages to know when to stop."
