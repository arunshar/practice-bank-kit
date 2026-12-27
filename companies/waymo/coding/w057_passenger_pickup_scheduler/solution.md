# w057: Passenger pickup scheduler, solution

**Clarifying questions:**

1. Where does the car start, and does the clock start at 0?
2. Is `travel_time` given to me, and can it be zero or asymmetric?
3. When has a request "started"? Can I cancel the first request right after submitting it?
4. Can one `skip_to` finish several requests?
5. What should `cancel` do for an unknown id or a request in progress?
6. Should the total include idle time?

**Brute force:** Keep a log of every call and every request in a plain list. Replay the whole timeline from time 0 on each query, and find each request by scanning the list. With $n$ requests, each scan for the next open request costs $O(n)$, so one replay costs $O(n^2)$. The test file uses a different slow model as its check. It moves the clock one time unit at a time.

**Optimal approach:** The key insight is that time only needs to jump between events. The car has at most one active request, and that request has two events: pickup and drop-off. Both times are fixed once service starts.

- `Scheduler` owns the clock, the waiting line and the active request.
- `Request` owns its id, points, state and times. The code names it `_Request`, so that the blank exercise leaves this design to you.
- `Car` owns its position and the travel-time function.
- The waiting line is an `OrderedDict` from id to request. It is a hash map over a doubly linked list, so it removes from the front or the middle in $O(1)$ and keeps arrival order.
- A second plain `dict` keeps every request, so `state` and `cancel` still work after a request leaves the line.

To advance to time $T$, start the next request if it can begin before $T$. Apply its events that are at or before $T$. Repeat while the trip finishes by $T$. `run_all` is the same loop with $T = \infty$. The clock then stops at the last drop-off, or stays put if it was already later.

A started trip stores absolute times, so a partial skip needs no "remaining time" counter. The source suggests subtracting `min(travel_remaining, skip_amount)`. That also works, but it updates more fields and it can collect rounding error with floats.

**Why it is optimal:** Take distinct points and a travel-time function about which nothing is known. The total includes every leg of every request that is not cancelled. A program that skips the call for one leg cannot know that leg's time. Another function could differ only on that leg and give another total. So $n$ requests with distinct legs need $2n$ calls, which is $\Omega(n)$. The solution makes exactly $2n$ calls when nothing is cancelled and no call fails.

**Complexity:** These bounds count `travel_time` as $O(1)$ and use average-case hashing.

| Call | Time |
|---|---|
| `submit`, `cancel`, `state`, `timeline` | $O(1)$ |
| `skip_to` | $O(1 + k)$, where $k$ is the number of requests it starts |
| `run_all` | $O(1 + k)$ |

Each request starts at most once, so all the advancing together costs $O(n)$ plus $O(1)$ per call. Space is $O(n)$.

**Variants:** The source reports no variant. These extensions are likely, and each needs one sentence:

- **Reordering allowed:** Choosing the best order is a routing problem, and it needs a different model.
- **Several cars:** A shared line feeds whichever car is free first, which a priority queue on free time can track.
- **Requests dated in the future:** Each request then needs a release time, and the start is the later of that time and the time the car is free.

**Follow-ups:**

1. **`skip_to`:** "I keep the clock as one field and the active trip stores absolute event times. I process every event up to the target and then set the clock. A target in the past is an error. An event exactly at the target has happened."
2. **`cancel`:** "Only a pending request can be cancelled. I look it up by id, remove it from the ordered map and mark it cancelled. I do not search the line, and the other requests keep their order. Travel times are computed when each trip starts, so nothing else needs an update."
3. **Container choice:** "A `deque` is simple, but removing from the middle costs $O(n)$. A `deque` with lazy deletion marks the request and drops it when it reaches the front. That is $O(1)$ amortized and also a good answer. A balanced tree keyed by id gives $O(\log n)$ and helps if ids can arrive out of order. I use a hash map with a linked list." In CPython a plain `dict` also keeps order, but reading its first key repeatedly after many front deletions can slow down. `OrderedDict` avoids that.
4. **Push or poll clock:** "I push time in with `skip_to`. Tests are then deterministic and need no sleeping. A polled wall clock suits a live service, and I would inject it as a dependency and call `skip_to(clock())`."
5. **Threads:** "Each public call reads and writes the same fields, so I would guard each call with one lock. `travel_time` may be slow, such as a routing service. I would then compute it outside the lock and recheck that the same request is still next. Another option is one owner thread that reads commands from a queue."

**Preparation notes from the source:**

- Be able to write the skeleton of `Scheduler`, `Request`, `Car` and the state enum in under 10 minutes.
- Present the class design before you write code. The source calls this a meaningful signal in this round.
- State the trade-offs aloud first, such as a queue against a sorted map and a pushed clock against a polled clock.

**Pitfalls:**

- Do not start a request inside `submit` without saying so. The first request could then never be cancelled.
- Compute the drive to the pickup from the previous drop-off. A cancelled request must not move the car.
- Do not compute travel times at `submit` time, because a cancellation changes where the car comes from.
- Keep submitted, pickup-begin, pickup-done and drop-off times separate.
- A skip may cross several trips, so use a loop.
- Handle an idle gap: a new request begins at its submit time, not at the last drop-off.
- Call `travel_time` before changing state, so an error leaves the request pending.
- The source says weak testing is a usual cause of failure. Write a short driver: submit three, skip, cancel one, run, and check the total.

**How to say it in the interview:**

1. "Let me confirm the start point, when service counts as started, and what `cancel` returns."
2. "I will sketch `Scheduler`, `Request`, `Car` and a state enum before I write code."
3. "Time jumps between events. Only one trip is active, so one loop handles both `run_all` and `skip_to`."
4. "The waiting line needs arrival order and removal by id, so I use an ordered map."
5. "I will code the base case first and run three requests by hand."
6. "Now I add `skip_to` and `cancel`, and I test the exact drop-off time and a cancel of a started request."
