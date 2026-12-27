# d015 solution: Open restaurants within range of a city

**Clarifying questions:**

1. Is each check a local method or a remote call? This decides whether the number of calls matters more than the loop.
2. What should happen to a restaurant when a check fails? I would propose leaving it out and reporting it.
3. Which exceptions do the supplied classes raise for a timeout?
4. Does a distance equal to the range count? The supplied class answers this, and I would confirm it with the PDF example.
5. Can a city be missing, and can the same restaurant appear twice? If it can, which field identifies it?
6. Do many restaurants share a city, and is there a batch endpoint?

**Brute force:** Make both calls for every restaurant and keep those with two `True` answers. This takes $O(n)$ local work and exactly $2n$ calls. It is correct, but it pays for range checks on closed restaurants.

**Optimal approach:** Go through the list once. Skip a record that has no city. Call `is_open()` first, and call `is_within_range` only when the restaurant is open. Append the restaurant when both answers are `True`. Appending during one pass keeps the input order. A `try` block around the calls catches only `TimeoutError` and `ConnectionError`, so one failed call removes one record and real bugs still show up.

The local loop is trivial, so the remote calls are the real cost. The solution should therefore be judged by the number of calls and by how long they wait.

**Why it is optimal:** Assume that each restaurant has its own city, so no answer can be reused.

- A returned restaurant needs two `True` answers. If the code skips one check, that check could have been `False`, and the output would be wrong. So $k$ results need $2k$ calls.
- A rejected restaurant needs at least one `False` answer, which is one call. Every correct method therefore makes at least $2k + (n - k) = n + k$ calls when no call fails.
- Our method makes $n + m$ calls, where $m$ is the number of open restaurants. It meets the bound when every open restaurant is in range. The extra cost is one call for each open restaurant that is out of range.
- No deterministic method has a better worst case than $2n$ calls. For any order of checks, an input exists where the first answer for each restaurant is `True` and the second is `False`.

The bound changes when restaurants share cities, because one range answer then serves many records. The concurrent version uses this.

**Complexity:** The base makes at most $2n$ calls and does $O(n)$ local work. The output takes $O(k)$ space. The concurrent version makes $u + r$ calls, where $u$ is the number of distinct cities and $r$ is the number of restaurants in range. It uses $O(n)$ extra space, and sorting the indexes costs at most $O(n \log n)$.

**Variants:**

1. **Report the failures:** `find_eligible_with_report` runs the same loop with an index. It remembers which check was running, so a caught error gets the right reason. The caller can then see whether an empty list means "nothing is open" or "the service is down".
2. **Repeated records:** `remove_repeated_restaurants` keeps a set of keys and the first record for each key. It runs before the search, so a repeat costs no remote calls. The first copy might be the one whose check fails, and the caller accepts that risk. The source raises the topic, but its code does not remove repeats.
3. **Slow checks:** `find_eligible_concurrently` groups the restaurants by city and works in two phases on one pool with a fixed number of workers. Phase 1 asks for the range once per city. Phase 2 calls `is_open` only for restaurants in cities that are within range. Results are matched by input index, so the finishing order has no effect.

The range check goes first in the concurrent version, and this reverses the order in the base. One range answer covers a whole city, and distance does not change from minute to minute. The open state does change, so asking for it last also gives a fresher answer. When every restaurant has its own city, the reuse is gone and the order depends on the pass rates.

**Follow-ups:**

1. **Edge cases:** Empty or `None` input gives an empty list. A record with no city is left out, because its distance cannot be checked. A timeout removes only that record, and the report version names it. Repeats stay unless the caller supplies a key. The important step is to state each rule aloud before coding.
2. **Latency:** I would first remove calls, and then run the remaining ones in parallel.
   - Share the range answer between restaurants in the same city. Cache it across requests too, because it rarely changes.
   - Use a batch endpoint if one exists, since one call for 500 restaurants removes most of the round trips.
   - Use a bounded worker pool or an async semaphore. One request per restaurant with no limit could overload the service.
   - Give the whole request a deadline, and pass the remaining time to each call.

   With $10^5$ restaurants, 50 ms per call and two calls each, one worker needs about 10,000 seconds. A pool of 100 workers still needs about 100 seconds. Suppose instead that there are 500 cities and 5,000 restaurants in range. Then 5,500 calls on 100 workers take about 2.75 seconds. These figures are arithmetic with assumed inputs, and they show that removing calls matters more than adding workers.
3. **Order of checks:** Let check $i$ cost $c_i$ and answer `True` with probability $p_i$, independently. Running check 1 first costs $c_1 + p_1 c_2$ on average. This is at most $c_2 + p_2 c_1$ exactly when $c_1 / (1 - p_1) \le c_2 / (1 - p_2)$. So the cheap check that often says `False` goes first. If the range check is local and most restaurants are far away, it should go first.
4. **Errors and retries:** Leaving out one restaurant is fine for a browse page. It is wrong when most calls fail, because the customer then sees an empty page and thinks that nothing is open. I would return the failures, count them in a metric, and show an error above some failure rate. Both checks only read data, so one retry with a short random delay is safe. It must fit inside the deadline, and a circuit breaker should stop calls to a service that is down.
5. **Redesign for heavy traffic:** The work should not start from all restaurants. I would keep an index from area to restaurants, such as a geohash or grid cell, and look up only nearby cells. The open state would live in a fast store that is updated when a store opens, closes or pauses. A request then reads a small candidate set and applies an exact final check. The cost is slightly old data, so checkout must check the open state again.
6. **Testing:** I would pass in small stand-in classes that record calls and can raise errors. The tests check the results, the order, the number of calls and the error rules. For threads, a barrier proves that calls overlap, and a counter proves that the limit holds. Neither one relies on exact timing.

**Pitfalls:**

- The parameter `range` hides Python's builtin `range()` inside the function. Use `enumerate` or iterate directly.
- A bare `except Exception` hides real bugs, such as a misspelled attribute.
- Client libraries can raise their own timeout types. For example, the timeout class in `requests` is not a subclass of the builtin `TimeoutError`, so the real supplied code must be checked.
- Collecting results as threads finish loses the input order.
- A Python thread cannot be stopped from outside. After the deadline, our function returns, but a stuck call keeps its thread until the call ends. The Python process also waits for that thread when it exits. The client therefore needs its own timeout.
- Equal city names do not prove that two cities are the same. The key should be a city ID.
- The supplied call may not be symmetric. Call it on the target city, as the interface says.

**How to say it in the interview:**

1. "I will read the supplied classes and the example first, because this task depends on using them correctly."
2. "A restaurant is returned when it is open and in range, in input order. I will leave out records that I cannot verify. Is that the right policy?"
3. "One pass is enough. I check the open state first, so a closed restaurant costs one call."
4. "I catch only timeouts and connection errors. I will now run the normal case, the boundary, a missing city and a timeout."
5. "For latency, I would first remove calls by sharing range answers per city and batching. Then I would run the rest on a bounded pool with a deadline."
6. "In production I would report failures to the caller, so an outage does not look like an empty city."
