# j005: Data center request router, solution

**Clarifying questions:**

1. Do ties compare the rounded distance or the exact one? The answer changes both the candidate order and the chosen data center.
2. What should `ROUTE` print when no data center is healthy?
3. Are bad words, missing arguments and extra arguments all `ERROR`?
4. Does a request ever finish? In the base task the load only grows.
5. How many data centers and commands should I expect?
6. Can a name contain a comma or be the word `None`?

**Brute force:** Keep a plain list of data centers. `REGISTER` and `SET_HEALTHY` scan the list for the name, so each takes $O(N)$ time for $N$ data centers. `ROUTE` finds the best remaining candidate, removes it and repeats, which takes $O(N^2)$ time. This version is correct, and the random tests use it as the reference. It also computes distance from 3D vectors, so it shares no formula with the solution.

**Optimal approach:** Keep a dictionary from name to data center, and store the load on the data center object. The key insight is that `ROUTE` needs the complete ordered list for its output anyway. One sort therefore gives both the printed list and the order in which to look for free capacity.

`ROUTE` works in four steps:

1. Check the client coordinate before anything else.
2. Build a `(distance, name)` pair for each healthy data center and sort the pairs. Python compares the names only when the distances are equal, which is exactly the tie rule.
3. Join all the names into the candidate text.
4. Walk along the sorted pairs and stop at the first one with `load < capacity`. Add 1 to its load and return the line. If the walk ends, return the `None` line.

The text layer is separate. `execute` looks up the command in a small table that holds the number of arguments and the handler. Every argument is parsed before a handler changes anything, and a parse failure becomes `ERROR` in one place. A new command needs one new row and one new method.

**Why it is optimal:** `ROUTE` prints up to $N$ names, so it needs at least $\Omega(N)$ time. If the program learns the order only by comparing distances, then the output reveals one of $N!$ possible orders. A comparison has two outcomes, so the worst case needs at least $\log_2 N! = \Omega(N \log N)$ comparisons. The sort matches that bound.

The bound covers comparison sorting only. Rounded distances are whole numbers from 0 to 20015, so a bucket for each kilometer could replace the sort, if the names were already kept in order. That costs $O(N + 20016)$ time for each request. It is slower for the small $N$ of a real network, so I would mention it and keep the sort.

**Complexity:** These bounds treat a name as having constant length.

| Command | Time | Extra space |
|---|---|---|
| `REGISTER`, `SET_HEALTHY`, `RELEASE` | $O(1)$ expected | $O(1)$ |
| `DISTANCE` | $O(1)$ | $O(1)$ |
| `ROUTE` | $O(N + H \log H)$ for $H$ healthy centers | $O(H)$ |

`ROUTE` scans all $N$ data centers to find the healthy ones. That is $O(N \log N)$ in the worst case. The registry itself takes $O(N)$ space.

**Variants:**

1. **Exact ranking:** The router calls `exact_distance_km` in place of `haversine_km` when it builds the pairs, and it rounds only for printing. Consider a client at `0 0`, a center `b` at `0 0` and a center `a` at `0 0.003`. Center `a` is about 0.33 km away. The base rule sees two zeros and picks `a` by name, but exact ranking picks `b`. Exact ranking has a weakness of its own, because two centers at truly equal distances can differ in the last digits of a float. The name rule then does not apply to them.
2. **Release:** `ReleasingRouter` adds one row to the command table and one method. The check for a load of 0 matters, because a negative load would create capacity that does not exist.

**Follow-ups:**

1. **Faster routing without the list:** One pass that keeps the smallest `(distance, name)` with free capacity takes $O(N)$ time and needs no sort. For many data centers, I would put the healthy centers with free capacity into a spatial index, such as a k-d tree over 3D unit vectors. Straight-line distance between unit vectors grows with great-circle distance, so the nearest neighbor is the same. Rounded ties need care, because every center within the same rounded kilometer must be compared by name. Real networks have few data centers, so I would measure the simple pass first.
2. **Many threads:** The check `load < capacity` and the increment must happen as one step. Otherwise two threads can both see the last free slot. A lock around `ROUTE` is the simplest correct choice. For more throughput, compute the order without a lock and then lock only the chosen center. Check its health and load again under that lock, and move to the next candidate if it is full or unhealthy.
3. **Several machines:** A shared store with an atomic "increment if below the limit" operation keeps the count exact, but it adds a network trip to every request. A cheaper choice is to give each router a share of every center's capacity and rebalance the shares regularly. That never exceeds the total, but it can refuse a request while another router still has free slots. Each reserved slot also needs a lease that expires, so that a crashed router does not hold it forever.
4. **Health detection:** I would combine active probes with the error rate of real requests. A center changes state only after several bad or good results in a row, which avoids rapid switching. New traffic stops at once. Running requests may finish, and this fits the rule that the load is kept. Requests that fail are retried elsewhere only when they are safe to repeat, for example with an idempotency key.
5. **Spreading traffic:** The nearest-first rule fills one center completely before it uses the next. I would score each center by expected latency, which includes both distance and queueing as `load / capacity` rises. Another choice is a soft limit, such as 80 percent, after which some requests go to the second-nearest center. I would check the result against latency and refusal rates.
6. **Testing:** I test each command with a good line, each kind of bad line and both ends of each range. I check that a rejected command changes nothing by routing a request afterwards. Distance gets known values, such as a quarter turn, the date line, a pole and opposite points. The page also gives two rough airport checks, about 4150 km from SFO to JFK and about 12050 km from LAX to SYD. A seeded random test compares whole command sequences with the slow version.

**Pitfalls:**

- **Truncating the distance:** `int()` drops the fraction, so use `round()`. `DISTANCE 0 0 0 90` is about 10007.54 km, and the answer is 10008.
- **A wrong note in the source:** The page says that the raw distance for `38 -122 41 -74` is about 4079.7. The formula gives 4080.006, so the expected answer of 4080 is right, but `int()` would also return 4080 there. That example does not catch truncation, so test another pair.
- **Degrees:** `math.sin` expects radians. Convert first.
- **Opposite points:** Float error can push $a$ slightly above 1, for example with `78.6 -104 -78.6 76`. Then `sqrt(1 - a)` raises an error, which a broad `except ValueError` would hide as a wrong `ERROR`. Cap $a$ at 1.
- **Changing state too early:** Check everything first, then write. A failed `REGISTER` must leave the name free.
- **Resetting the load:** A health change must not touch the load.
- **Listing only free centers:** The candidate list includes full centers and leaves out unhealthy ones.
- **NaN:** `float("nan")` succeeds in Python. The test `lat < -90 or lat > 90` lets it through, while `not (-90 <= lat <= 90)` rejects it.
- **Loose number parsing:** `int("1_0")` is 10 in Python, and `int` also reads digits from other scripts. The solution checks the text first.

**About the round:** The timer is tight, and the invitation can arrive on the day you apply. Write the Haversine function and a small command interpreter from memory before you apply. Test each command with bad input, good input, a repeated name, and `ROUTE` with nothing healthy.

**How to say it in the interview:**

1. "I will keep a dictionary of data centers by name, and a small table that maps each command to its handler."
2. "Every handler checks all its input before it changes anything, so an `ERROR` never leaves a half-made change."
3. "I will finish registration and health first and run the given examples, because the tests follow the parts in order."
4. "Next comes the distance function. It has no state, so I can check it against a quarter turn and the date line."
5. "For routing, I sort pairs of distance and name. I print all the names and pick the first center with room. That is $O(N \log N)$, and the ordered output needs that much work with comparison sorting."
6. "I will confirm two points with you: whether ties use the rounded distance, and what to print when nothing is healthy."
