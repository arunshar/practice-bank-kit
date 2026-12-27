# f007 AI review answers

This is the answer key for `ai_candidate.py`. Finish the review before you read it. The line numbers refer to the original file.

The unchanged candidate passes 32 of the 34 tests. Bugs 1 and 2 cause one failing test each, and Bug 3 is silent.

## The bugs

**Bug 1:** `shortest_clicks`, lines 57 and 58, checks for the target when a page leaves the queue. The check belongs at the moment when a link is discovered.

- **What is wrong:** The click count is correct, but the function makes helper calls that it does not need. It asks for every page that was queued before the target, and some of those pages are as far from the start as the target is. Assumption 7 in `question.md` allows calls only for pages that are fewer clicks away than the target. An extra call can also fail, and then the search raises an error although the answer was already known.
- **Minimal input:** Page `A` links to `["B", "T"]`, and the call is `shortest_clicks("A", "T", helper)`. The helper raises `RuntimeError` for page `B`.
- **Wrong output:** The call raises `RuntimeError`. With a helper that does not fail, the result is `1`, but the pages asked for are `A` and `B`.
- **Right output:** The result is `1`, and the only page asked for is `A`.
- **Caught by:** `ClickCountTest.test_random_wikis_against_brute_force`, which compares the pages asked for with the allowed set.
- **Fix:**

```diff
+    if start_uri == target_uri:
+        return 0
     visited = {start_uri}
     queue = deque([(start_uri, 0)])
     while queue:
         uri, clicks = queue.popleft()
-        if uri == target_uri:
-            return clicks
         for link in get_linked_pages(uri):
+            if link == target_uri:
+                return clicks + 1
             if link not in visited:
```

- **Why an LLM makes this mistake:** The check after `popleft` is the standard textbook form of breadth-first search. It also handles start equal to target without a special case, so it looks cleaner. In a normal graph problem the extra work is harmless, and the model does not connect it to the rule about expensive calls.

**Bug 2:** `crawl_all_parallel`, inner function `worker`, lines 142 and 143, ends a worker as soon as the frontier is empty.

- **What is wrong:** An empty frontier does not mean that the crawl is over, because a running call may still return new pages. At the start, the frontier holds one page. One worker takes it, and the other workers find nothing and quit. The crawl then runs with a single thread. The returned set is still correct, because the worker that adds pages always goes back for them. The loss is in the overlap, which is the whole purpose of this function.
- **Minimal input:** Page `S` links to `["a", "b", "c", "d"]`, and each helper call takes 0.05 seconds. Call `crawl_all_parallel("S", helper, 4)` and record the largest number of calls that run at once.
- **Wrong output:** The peak is `1`, and the crawl takes about 0.25 seconds.
- **Right output:** The peak is `4`, and the crawl takes about 0.1 seconds.
- **Caught by:** `OverlapTest.test_all_workers_are_used`, which fails with `BrokenBarrierError` after a wait of 3 seconds. `OverlapTest.test_slow_page_does_not_hold_up_the_crawl` targets the same weakness, but its first page answers at once. It passed in our runs, and its result depends on thread timing.
- **Fix:** Count the running calls. An idle worker waits while the frontier is empty and a call is still running.

```diff
-    lock = threading.Lock()
+    active = 0
+    changed = threading.Condition()
 
     def worker() -> None:
-        nonlocal error
+        nonlocal error, active
         while True:
-            with lock:
+            with changed:
+                while not frontier and active and error is None:
+                    changed.wait()
                 if error is not None or not frontier:
                     return
                 uri = frontier.popleft()
+                active += 1
             try:
                 links = list(get_linked_pages(uri))
             except BaseException as caught:
-                with lock:
+                with changed:
                     if error is None:
                         error = caught
+                    changed.notify_all()
                 return
-            with lock:
+            with changed:
                 for link in links:
                     if link not in visited:
                         visited.add(link)
                         frontier.append(link)
+                active -= 1
+                changed.notify_all()
```

- **Why an LLM makes this mistake:** "Stop when the queue is empty" is the correct rule for a loop with one thread, and the model copies it into each worker. The locking around the shared data is correct, which makes the function look finished. A test that checks only the returned set passes.

**Bug 3:** `shortest_click_path`, lines 94 to 104, stores a full copy of the route in every queue entry.

- **What is wrong:** Each new page copies the whole route that leads to it. The search then needs up to $O(V \cdot L)$ time and space for $V$ pages and routes of $L$ pages. Variant 2 in `question.md` asks for a space-optimal approach that walks back from the target, and the constraints allow 100,000 pages and routes of tens of thousands of clicks. The returned route is correct, so only a memory or time check shows the problem.
- **Minimal input:** Build a chain of 1,000 clicks whose last page links to 2,000 leaf pages. Search for a page that does not exist, and measure the peak memory with `tracemalloc`.
- **Wrong output:** The result is `[]`, and the peak is about 16.3 MB.
- **Right output:** The result is `[]`, and the peak is about 0.2 MB.
- **Caught by:** silent: no existing test catches it. `test_long_chain` has a route of 20,000 clicks, but its queue never holds more than one route, and the copies finish quickly enough.
- **Fix:** Store one predecessor for each page, and build the route once at the end.

```diff
-    visited = {start_uri}
-    queue = deque([[start_uri]])
+    came_from: dict[str, str | None] = {start_uri: None}
+    queue = deque([start_uri])
     while queue:
-        path = queue.popleft()
-        for link in get_linked_pages(path[-1]):
-            if link in visited:
+        uri = queue.popleft()
+        for link in get_linked_pages(uri):
+            if link in came_from:
                 continue
+            came_from[link] = uri
             if link == target_uri:
-                return path + [link]
-            visited.add(link)
-            queue.append(path + [link])
+                path = [link]
+                while (previous := came_from[path[-1]]) is not None:
+                    path.append(previous)
+                return path[::-1]
+            queue.append(link)
     return []
```

- **Why an LLM makes this mistake:** A queue of paths is the shortest way to return a route, and many published examples use it. The cost is hidden inside `path + [link]`, which looks like a constant-time step.

This test catches Bug 3. Add it to `ClickCountTest` in `test_solution.py`, and add `import tracemalloc` at the top of the file.

```python
def test_path_search_does_not_store_whole_routes(self):
    depth, width = 1000, 2000
    links = {str(i): [str(i + 1)] for i in range(depth)}
    links[str(depth)] = [f"leaf{i}" for i in range(width)]
    wiki = make_get_linked_pages(links)
    tracemalloc.start()
    try:
        self.assertEqual(shortest_click_path("0", "missing", wiki), [])
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    self.assertLess(peak, 2_000_000)
```

## Code that looks wrong but is correct

- `with_rate_limit` sleeps while it holds the lock. Every other caller has to wait for a later turn anyway, so this is safe.
- `with_cache` can fetch the same new page twice when two threads ask for it at the same moment. The answer stays correct, and the rules do not forbid it.
- `_search_by_level` returns before it has read the rest of a level. All pages found in one level have the same distance, so the answer cannot change.
- `with_retries` raises inside the `except` block on the last attempt. It therefore does not sleep after the final failure.

**Scoring:**

Give up to 3 points for each of the 3 bugs, for a total of 9.

- **Find:** 1 point for naming the right function and the reason.
- **Prove:** 1 point for a concrete failing input with the expected output.
- **Fix:** 1 point for a small fix that keeps all other tests green.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. The silent bug was found and proved. |
| 5 to 7 | This is a solid review. The usual gap is the silent bug or a missing proof. |
| 0 to 4 | Practice again. Start from the failing tests, and then compare each function with the assumptions in `question.md`. |

Take away 1 point for each reported problem that is not real.
