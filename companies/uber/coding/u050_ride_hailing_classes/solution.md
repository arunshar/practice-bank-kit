# u050 solution: Ride-hailing low-level design with runnable code

**Clarifying questions:**

- Which operations are in scope? I propose request, accept, decline, start, complete and cancel.
- Is a trip offered to one driver at a time, or to several drivers who race for it?
- Does the nearest driver win, or should the matching rule be easy to change?
- What happens when no driver is near: does the request fail or wait?
- Is this one process with many threads, or many servers with a shared database?
- Is the price fixed at request time or at the end?

**Brute force:** Keep all drivers in one list and put one global lock around every method. A request scans all $n$ drivers, so it takes $O(n)$ time while every other call waits. This is correct. The test file uses the same full scan, without a lock, as its reference model.

**Optimal approach:** The key insight is to separate finding a driver from winning a driver. The search may return slightly old results, because it only suggests candidates. One small atomic step then decides who gets the driver.

`try_reserve` is that step. Under the driver's own lock, it checks that the status is `AVAILABLE` and changes it to `RESERVED`. Two trips can find the same driver, but only the first call succeeds. The other trip tries its next candidate, and it searches again when its candidates run out.

| Class | Holds | Job |
|---|---|---|
| `RideService` | drivers, riders, trips | It is the facade that riders and drivers call. |
| `_Driver` | status, location, one lock | It is the only code that changes a driver's status. |
| `_TripRecord` | the current `Trip`, one lock, refusals | It makes the steps of one trip happen one at a time. |
| `DriverMap` | available drivers by map cell | It finds nearby drivers. |
| `MatchingPolicy` | nothing | It orders the candidates. |
| `FarePolicy` | prices | It prices a trip. |
| `TripEventQueue` | undelivered events | It delivers events, retries them and keeps dead letters. |

The design patterns each solve one problem:

- **Strategy:** `MatchingPolicy` and `FarePolicy` can be replaced without a change to the service.
- **Decorator:** `SurgeFare` wraps any other fare policy.
- **State machine:** One table lists every legal move of a trip. Each change goes through `_move`, so an illegal jump cannot slip in through a new method.
- **Facade:** Callers see only `RideService` and read-only copies.
- **Observer, through a queue:** The service stores events and does not know who reads them.

I avoid a singleton. The program creates one service at startup, and each test creates its own.

The request flow has five steps:

1. Compute the price. Then mark the rider as busy and create the trip under the registry lock.
2. Take the trip lock and ask `DriverMap` for the nearest few candidates.
3. Let the policy order them, and call `try_reserve` on each one.
4. On success, move the trip to `OFFERED` and store the event.
5. If all candidates are taken, search again without them. If nobody is left, end the trip as `NO_DRIVER`.

`DriverMap` divides the plane into square cells with sides of 500 meters. The search reads the pickup cell, then the ring of cells around it, then the next ring. After ring $r$, every unread driver is more than $500r$ meters away. The search can stop when it has enough drivers within that distance. When the rings would read more cells than there are drivers, it scans the drivers directly.

**Why it is optimal:** Safety needs an argument first. A driver's status changes only under that driver's lock, and only `try_reserve` moves it from `AVAILABLE` to `RESERVED`. After one trip reserves the driver, every other attempt sees a different status and fails. The driver becomes available again only when that trip gives the driver up. So two trips never hold one driver.

For speed, I do not claim that the search is optimal. If all $n$ drivers stand in one cell, it still reads them all. The gain comes from normal density, where a few cells hold enough candidates. The state changes themselves take constant expected time.

**Complexity:** Let $n$ be the number of available drivers, $m$ the number of drivers and cells that one search reads, and $k$ the candidate limit.

| Operation | Time |
|---|---|
| `update_location`, `accept`, `start`, `complete`, `cancel` | $O(1)$ expected |
| One search | $O(m \log k)$, and $m$ is $O(n)$ in the worst case |
| `request_ride`, `decline` | One search plus $O(k \log k)$ for the ordering, repeated only when all candidates were lost to other trips or dropped by the policy |
| `expire_offers` | One pass over the open offers, plus one search for each expired offer |
| Space | $O(\text{drivers} + \text{riders} + \text{trips} + \text{undelivered events})$ |

Building the `skip` set adds the number of drivers who already refused the trip. The number of rings is at most the radius divided by the cell side, rounded up, plus one, so it is a constant for fixed settings.

**Variants:**

1. **Another matching rule:** `BestRatedDriver` sorts the same candidates by rating. The limit matters here, because it keeps a top-rated driver from being pulled from far away.
2. **Surge pricing:** `SurgeFare(DistanceFare(...), 150)` charges 1.5 times the inner price. A trip stores its price at request time, so a later surge does not change it.
3. **Offers that time out:** A background thread calls `expire_offers` every second or so. The method checks the stage and the age again under the trip lock, so it cannot take a trip from a driver who just accepted. The clock is passed in, so tests need no sleep.

**Follow-ups:**

1. **A Kafka publish fails:** The trip change must not depend on the broker. I store the event together with the state change, and a separate relay publishes it later.
   - **Same transaction:** In production, the trip row and the event row go into one database transaction. This is the outbox pattern. Without it, a crash between the two writes loses the message. My in-memory queue shows the logic but does not survive a crash.
   - **Delayed retry:** A failed event waits 1, 2, 4 and more seconds. I would add random jitter so that many events do not retry together.
   - **Dead letter queue:** After the last attempt, the event is set aside and an alert fires. An operator fixes the cause and replays it.
   - **Order:** The relay holds back later events of the same trip, so a receiver does not see `COMPLETED` before `ACCEPTED`. In Kafka, the trip id is the message key, which keeps one trip on one partition. The cost is that one bad event blocks its trip. If receivers can handle gaps, use a version number per trip and let later events pass.
   - **Duplicates:** A publish can succeed and still report a timeout, so delivery is at least once. Receivers remember event ids and ignore repeats.
   - **Broker outage:** If the whole broker is down, retrying each event and filling the dead letter queue is wrong. The relay should pause and let events wait in the outbox. I did not code this pause.
2. **Many servers:** A lock in one process no longer helps. The same check moves into the database as one conditional update: set the status to `RESERVED` and the trip id where the driver id matches and the status is `AVAILABLE`. One updated row means success, and zero rows mean that another trip won. A partial unique index on the driver id of active trips adds a second guard. The map can live in Redis or in memory for each region, because it only suggests drivers.
3. **Deadlock:** Every thread takes locks in the same order: trip, driver, driver map. The registry lock and the queue lock are taken last and call nothing else that locks. No thread ever holds two trips or two drivers. Without a cycle of waiting threads, there is no deadlock. The relay never holds the queue data lock while it publishes, so a slow broker does not block riders. A custom policy runs under the trip lock, so it must not call back into the service.
4. **Vehicle types:** Add a type to the driver and the request, and keep one `DriverMap` for each type. A rider who accepts several types searches several maps. Each type can have its own `FarePolicy`.
5. **Driver cancels after accepting:** Add the move from `ACCEPTED` to `REQUESTED` to the table, and reuse the refusal path. The rider keeps the trip id and the price, and the next driver gets an offer.
6. **Client retries:** The rule of one active trip per rider already stops a second open trip. For a clean answer, the client sends a request key, and the service returns the first trip for a repeated key. Store the key in the same transaction as the trip.
7. **Testing concurrency:** I use three kinds of tests.
   - A barrier inside a test policy makes two requests see the same last driver before either may reserve. That forces the race.
   - A stress test runs eight threads on three drivers. It then reads the event log and checks that no driver holds two trips.
   - A random single-thread test compares every state with a simple model.

**Pitfalls:**

- Checking `is_available()` and then setting the status in a second step leaves a gap in which two trips can win.
- Trusting the search result is the same mistake, because the driver may be taken by then.
- Releasing the driver before storing the event can make the log show one driver on two trips.
- A thread that loses a race must search again. It must not report that no driver exists.
- An accept and a cancel can arrive together. The trip lock orders them, and both orders end in a valid state.
- A failed policy or a refused request must not leave the rider marked as busy. A policy that yields its answer lazily can fail after the call returns, so read the whole answer inside the error handler.
- Holding a lock during a network call makes one slow broker stop the whole service.
- Finished trips stay in memory here. A real service moves them to a database.

**How to say it in the interview:**

1. "I will first agree on the operations and the states of a trip and a driver."
2. "The main rule is that one driver never has two riders. I will make one method own that rule, and it checks and reserves in one atomic step."
3. "The nearby search only suggests drivers, so it can be a little stale. If I lose a race, I try the next candidate."
4. "Matching and pricing are strategies, and a table lists the legal trip moves."
5. "I will code request, accept and complete first, run them, and then add decline, cancel and timeouts."
6. "Events go into an outbox, and a relay publishes them with delayed retries and a dead letter queue. A Kafka failure never blocks a trip."

**Related entry:** This entry is new. The system design version in this bank is u071.
