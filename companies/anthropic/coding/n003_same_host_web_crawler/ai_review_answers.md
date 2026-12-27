# n003 AI review answers

The candidate has three planted bugs. The existing tests catch two of them, and one is silent. The functions `crawl` and `crawl_with_own_threads` are correct. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `crawl_concurrent`, lines 83 to 91, crawls in waves.

- **What is wrong:** The loop submits one whole frontier and then reads every result of that wave before it submits the next one. New links wait in `frontier` until the slowest page of the wave ends, even when workers are free. This breaks assumption 9 in `question.md`. The set of URLs is still correct, so only a timing check shows the problem. `crawl_ignoring_fragments` calls this function, so it has the same problem.
- **Minimal input:** Use `max_workers=2`. The home page links to `/a` and `/b`, and `/b` links to `/b1`. The fetch of `/a` takes 1 second and the other fetches take no time.
- **Wrong behavior:** The fetch of `/b1` starts after about 1.0 second.
- **Right behavior:** The fetch of `/b1` starts after about 0.0 seconds, because one worker is free.
- **Caught by:** `ConcurrencyTest.test_slow_page_does_not_hold_up_others`. The report also shows a `GeneratorExit` entry for `crawl_with_own_threads`. That entry comes from the way the test loops over functions, and that function is correct.
- **Fix:** Submit each link as soon as it is found, and count the pages in flight. `Future` comes from `concurrent.futures` and `SimpleQueue` comes from `queue`.

```diff
-    frontier = [startUrl]
+    finished: SimpleQueue[Future[list[str]]] = SimpleQueue()
 
     with ThreadPoolExecutor(max_workers=max_workers) as pool:
+        def submit(url: str) -> None:
+            pool.submit(htmlParser.getUrls, url).add_done_callback(finished.put)
+
+        submit(startUrl)
+        in_flight = 1
         try:
-            while frontier:
-                futures = [pool.submit(htmlParser.getUrls, url) for url in frontier]
-                frontier = []
-                for future in as_completed(futures):
-                    for link in future.result():
-                        if link not in seen and _get_host(link) == host:
-                            seen.add(link)
-                            frontier.append(link)
+            while in_flight:
+                links = finished.get().result()
+                in_flight -= 1
+                for link in links:
+                    if link not in seen and _get_host(link) == host:
+                        seen.add(link)
+                        submit(link)
+                        in_flight += 1
```

- **Why an LLM makes this mistake:** Breadth-first search by level is a very common pattern, and it turns into pool code with almost no change. The call to `as_completed` makes the loop look fully concurrent, although the wave still ends with a barrier.

**Bug 2:** `crawl_ignoring_fragments`, line 118, does not clean the start URL.

- **What is wrong:** The wrapper strips the fragment from every link that the parser returns, but `startUrl` goes in unchanged. A start URL with a fragment is fetched and returned with that fragment. When a page links back to the start page, the same page is fetched a second time under its clean name. This breaks assumption 3.
- **Minimal input:** `crawl_ignoring_fragments("http://x.com/p#section", parser, 2)`, where the page has no links.
- **Wrong output:** `["http://x.com/p#section"]`
- **Right output:** `["http://x.com/p"]`
- **Caught by:** `FragmentTest.test_source_pair_is_one_page` and `FragmentTest.test_random_sites_with_fragments`.
- **Fix:**

```diff
     return crawl_concurrent(
-        startUrl, _FragmentStrippingParser(htmlParser), max_workers
+        _strip_fragment(startUrl), _FragmentStrippingParser(htmlParser), max_workers
     )
```

- **Why an LLM makes this mistake:** The wrapper is a neat way to reuse earlier code, and it covers every URL that comes out of the parser. The start URL is the only URL that enters by another path, and typical examples use a start URL without a fragment.

**Bug 3:** `crawl_async`, lines 154 to 156, cancels its tasks but does not wait for them.

- **What is wrong:** `task.cancel()` only asks a task to stop. The task receives `CancelledError` the next time the event loop runs it. The function raises before that happens, so other fetches are still open when the caller gets the error. This breaks assumption 12, which says that every version returns only after all of its fetches have ended. A caller that closes its network session in an `except` block would close it under a live fetch. The same thing happens when the caller cancels `crawl_async`.
- **Minimal input:** Use `max_in_flight=2`. The home page links to `/a` and `/b`. The fetch of `/a` raises `OSError` after 0.01 seconds, and the fetch of `/b` sleeps for 60 seconds. The caller awaits `crawl_async` directly, catches the error inside the same event loop and looks at the set of running fetches at once. If the caller wraps the call in `asyncio.create_task`, the event loop gets one extra step. Simple fetches then end before the caller looks, and only a fetch whose own cleanup awaits something is still visible.
- **Wrong output:** `{"http://shop.example/b"}`
- **Right output:** `set()`
- **Caught by:** silent: no existing test catches it. The existing async tests look at the state only after `asyncio.run` has returned. `asyncio.run` cancels leftover tasks and waits for them, so it hides the leak.
- **Fix:**

```diff
     finally:
         for task in tasks:
             task.cancel()
+        await asyncio.gather(*tasks, return_exceptions=True)
```

- **Why an LLM makes this mistake:** The loop that cancels every task looks like complete cleanup, and many code samples stop there. The missing wait has no visible effect in a script that ends right after the error.

This test method catches Bug 3. Add it to `AsyncTest` in `test_solution.py`. It fails on the candidate, and it passes on the fixed candidate and on `solution.py`.

```python
    def test_async_error_leaves_no_fetch_running(self):
        running = set()

        class Parser:
            async def getUrls(self, url):
                running.add(url)
                try:
                    if url == HOME:
                        return [A, B]
                    if url == A:
                        await asyncio.sleep(0.01)
                        raise OSError("down")
                    await asyncio.sleep(60)
                    return []
                finally:
                    running.discard(url)

        async def scenario():
            with self.assertRaisesRegex(OSError, "down"):
                await crawl_async(HOME, Parser(), 2)
            return set(running)  # Look before asyncio.run cleans up.

        self.assertEqual(within(5, lambda: asyncio.run(scenario())), set())
```

**Scoring:** Give each bug up to 3 points, for a total of 9.

- Give 1 point for naming the right function and the rule that it breaks.
- Give 1 point for a concrete failing input with the expected and the actual result.
- Give 1 point for a small fix that keeps the other tests green.

A score of 8 or 9 is strong, and it needs the silent bug. A score of 5 to 7 is a pass when both Bug 1 and Bug 2 are fixed. A score below 5 means that you should repeat the card in a week. Take away 1 point for each correct piece of code that you report as a bug, such as `crawl_with_own_threads`. Take away 1 point if you rewrite a whole function without saying why.
