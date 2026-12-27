# x001 AI review answers

The candidate has 3 planted bugs. The existing tests catch two of them, and the third is silent. With all bugs in place, 28 of the 32 tests pass.

**Bug 1:** `smallest_order`, line 174 (`ready.extend(sorted(released))`), together with the `deque` on line 164.

- **What is wrong:** The code sorts only the tasks that one step releases, and then it puts them at the back of a first-in, first-out queue. The queue as a whole is not sorted. A small label that is released late waits behind larger labels that were ready earlier. The result is a valid order, but it is not always the smallest one.
- **Minimal input:** `smallest_order(3, [[1, 0]])`
- **Wrong output:** `[1, 2, 0]`
- **Right output:** `[1, 0, 2]`
- **Caught by:** `OtherVariants.test_smallest_order`, `AgainstBruteForce.test_every_graph_on_three_tasks` and `AgainstBruteForce.test_random_graphs`.
- **Fix:** Use a min-heap for the ready tasks. The starting list is already sorted, so it is a valid heap.

```diff
+import heapq
 ...
-    ready = deque(v for v in range(n) if indegree[v] == 0)
+    ready = [v for v in range(n) if indegree[v] == 0]
 ...
-        u = ready.popleft()
+        u = heapq.heappop(ready)
         order.append(u)
-        released: list[int] = []
         for v in graph[u]:
             indegree[v] -= 1
             if indegree[v] == 0:
-                released.append(v)
-        ready.extend(sorted(released))
+                heapq.heappush(ready, v)
```

- **Why an LLM makes this mistake:** The queue version of Kahn's algorithm is by far the most common one, and sorting the neighbors looks like a natural way to add a tie rule. It also gives the right answer on the source example, so a quick check does not show the error.

**Bug 2:** `find_cycle`, line 223 (`path.reverse()` followed by `return path`).

- **What is wrong:** The backward walk can start at a task that only depends on the cycle and is not on it. The code returns the whole walk, so it includes the tasks that were visited before the cycle was reached. The returned list is then not a cycle.
- **Minimal input:** `find_cycle(2, [[1, 1], [1, 0]])`
- **Wrong output:** `[1, 0]`. This is wrong because no edge goes from 0 to 1.
- **Right output:** `[1]`
- **Caught by:** `AgainstBruteForce.test_every_graph_on_three_tasks`, `AgainstBruteForce.test_random_graphs` and `Adversarial.test_cycle_that_waits_behind_a_long_chain`. The direct test `OtherVariants.test_find_cycle` passes, because its walk happens to start on the cycle.
- **Fix:** Keep only the part of the walk from the first visit of the repeated task. After the loop, `task` holds that repeated task.

```diff
-    path.reverse()
-    return path
+    return path[path.index(task):][::-1]
```

- **Why an LLM makes this mistake:** The argument that the walk must repeat a task is correct, and the code follows it. The next step is easy to skip, because the repeated task does not have to be the first one. Typical examples start on the cycle, so they hide the error.

**Bug 3:** `parallel_rounds`, line 188 (`current = [v for v in range(n) if indegree[v] == 0 and not done[v]]`).

- **What is wrong:** The code scans all `n` tasks again in every round. With `R` rounds, the time is $O(n \cdot R + m)$. A chain has `n` rounds, so the time becomes $O(n^2)$. The statement allows a chain of $2 \times 10^5$ tasks, which needs about $4 \times 10^{10}$ checks. The returned value is right, but it comes far too late.
- **Minimal input:** A chain shows the problem: `parallel_rounds(n, [(v, v + 1) for v in range(n - 1)])` with `n = 20_000`.
- **Wrong output:** The rounds are correct, but the call took about 4.6 seconds on the machine that built this card. Doubling `n` makes the time about four times as long.
- **Right output:** The same rounds should come back in linear time for a chain. The fixed code took about 0.01 seconds for `n = 20_000` and about 0.1 seconds for `n = 200_000`.
- **Caught by:** silent: no existing test catches it. The tests in `Large` never call `parallel_rounds`, and the large test in `Adversarial` that does call it has only two tasks.
- **Fix:** Build the next round from the tasks that the current round releases, and sort that list. The `done` list is no longer needed.

```diff
-    done = [False] * n
+    current = [v for v in range(n) if indegree[v] == 0]
     rounds: list[list[int]] = []
     placed = 0
-    while placed < n:
-        current = [v for v in range(n) if indegree[v] == 0 and not done[v]]
-        if not current:
-            return None
+    while current:
+        rounds.append(current)
+        placed += len(current)
+        following: list[int] = []
         for u in current:
-            done[u] = True
             for v in graph[u]:
                 indegree[v] -= 1
-        rounds.append(current)
-        placed += len(current)
-    return rounds
+                if indegree[v] == 0:
+                    following.append(v)
+        current = sorted(following)
+    return rounds if placed == n else None
```

- **Why an LLM makes this mistake:** The scan is short, and it gives the increasing label order inside a round for free. The code reads like the definition of a round. The cost shows only when there are many rounds, and small examples have few.

This test method catches the silent bug. Add it to the class `Large` in `test_solution.py`, and add `import time` at the top.

```python
    def test_parallel_rounds_on_a_chain_is_linear(self):
        n = 20_000
        edges = [(v, v + 1) for v in range(n - 1)]
        start = time.perf_counter()
        rounds = parallel_rounds(n, edges)
        elapsed = time.perf_counter() - start
        self.assertEqual(rounds, [[v] for v in range(n)])
        self.assertLess(elapsed, 1.0)
```

**Scoring:** Give each bug up to 3 points, for a total of 9.

- Give 1 point for naming the function and the faulty line.
- Give 1 point for a concrete failing input with the wrong and the right result. For Bug 3, a large chain with a measured time or a clear cost argument counts.
- Give 1 point for a correct fix that keeps the other tests green.

A score of 8 or 9 is a strong result. A score of 6 or 7 is a pass, and it usually means that the two bugs with failing tests were fixed but the silent one was missed. A score of 5 or less means that you should practice this card again. Take off 1 point for each reported problem that is not a real one. As a tie-breaker, check whether the candidate proposed a large test for each variant and a cycle test that starts outside the cycle.
