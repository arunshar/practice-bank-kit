# w057: Passenger pickup scheduler

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** SWE | **Level:** senior | **Round:** phone screen, 45 minutes | **Difficulty:** medium | **Reported month:** Jan 2026 | **Mentions:** 1

**Source:** a reported Waymo interview (Jan 2026). The source gives a short statement with no sample data and no full function signatures.

## Problem

Design and implement an object-oriented scheduler that simulates one car serving passengers.

- Pickup requests arrive as a stream.
- Each request has a pickup point and a drop-off point.
- The car serves requests strictly in the order they were submitted. It never reorders them.
- A function `travel_time(from_point, to_point)` is given to you.
- The car drives to the pickup point and then to the drop-off point. After that it can take the next request.
- Report the total elapsed time after all requests are served.

The interviewer extends the task during the round with two more operations, `skip_to` and `cancel`. The names below are the interface this bank uses. Of these names, the source gives only `skip_to(timestamp)` and `cancel(request_id)`.

| Call | What it does |
|---|---|
| `Scheduler(travel_time, start=(0, 0))` | Creates a scheduler with the clock at 0 and the car at `start`. |
| `submit(pickup, dropoff)` | Adds a request at the current clock time and returns its id. Ids are 1, 2, 3 and so on. |
| `run_all()` | Serves every remaining request and returns the clock. |
| `skip_to(timestamp)` | Moves the clock forward to `timestamp`. The car keeps working during that time. |
| `cancel(request_id)` | Removes a request whose service has not started. Returns `True` if it removed it and `False` otherwise. |
| `state(request_id)` | Returns `PENDING`, `PICKING_UP`, `IN_TRANSIT`, `COMPLETED` or `CANCELLED`. |
| `timeline(request_id)` | Returns the times at which the request was submitted, pickup began, pickup finished and drop-off happened. A time that has not happened yet is `None`. |
| `now`, `position` | The clock, and the last pickup or drop-off point the car reached (`start` before the first one). |
| `total_elapsed_time(requests, travel_time, start=(0, 0))` | Takes a list of `(pickup, dropoff)` pairs, all submitted at time 0, and returns the total elapsed time. |

## Examples

The source shows no examples. All data below is written for this bank. Travel time here is the Manhattan distance $|x_1 - x_2| + |y_1 - y_2|$, and the car starts at `(0, 0)`.

| Id | Pickup | Drop-off |
|---|---|---|
| 1 | `(0, 2)` | `(0, 5)` |
| 2 | `(1, 5)` | `(6, 5)` |
| 3 | `(4, 4)` | `(0, 0)` |

| Case | Calls after the three submissions | Result |
|---|---|---|
| Base | `run_all()` | `22` |
| Skip into a ride | `skip_to(3)` | Request 1 is `IN_TRANSIT`, and requests 2 and 3 are `PENDING`. |
| Cancel a waiting request | `skip_to(3)`, `cancel(2)`, `run_all()` | `cancel` returns `True` and `run_all` returns `18`. |
| Cancel a started request | `skip_to(3)`, `cancel(1)` | `False` |
| Skip to a drop-off time | `skip_to(5)` | Request 1 is `COMPLETED` and request 2 is still `PENDING`. |

One more case uses a new scheduler: `skip_to(10)`, `submit((0, 1), (0, 2))`, `run_all()` returns `12`.

## Constraints

The source gives no numeric limits. It says that a single-threaded simulation is graded first. This bank uses these rules:

- There are up to 200,000 requests.
- A point is a tuple of two finite numbers.
- `travel_time` returns a finite number that is zero or larger. It need not be symmetric.
- Timestamps are finite numbers, and the clock never moves backward.
- A request starts only when the clock moves beyond a moment at which the car is free and the request is next in line.
- A drop-off or pickup that falls exactly on the new clock time has happened.
- A bad point, timestamp, id or travel time raises `ValueError`.

## Variants

The source reports no variant of this question.

## Follow-ups

1. Add `skip_to(timestamp)`. It moves the simulation clock to a future time and advances the work in progress up to that time.
2. Add `cancel(request_id)`. It removes a request whose service has not started.
3. Which container holds the waiting requests, and what does each choice cost?
4. Should the caller push time into the scheduler, or should the scheduler read a clock on its own?
5. What changes if several threads call the scheduler? The source advises raising this only when the interviewer asks.

Follow-ups 1 and 2 are the two that the source reports. Follow-ups 3 and 4 are trade-offs that the source advises you to discuss. The source names concurrency only as a topic.

## Assumptions

Each point below is a choice made by this bank, because the source does not state it.

- **Start position:** The car starts at `start`, which defaults to `(0, 0)`.
- **Clock:** The clock starts at 0. The total elapsed time is measured from 0 and includes idle time.
- **Start of service:** A submitted request stays `PENDING` until the clock moves past the moment the car could begin it. A request can therefore be cancelled right after `submit`, even when the car is idle.
- **Exact times:** At the pickup time the state is `IN_TRANSIT`. At the drop-off time the state is `COMPLETED`. A request that could begin exactly at the new clock time is still `PENDING`.
- **Zero-length trips:** A trip with zero travel time completes at the moment it begins, once the clock moves past that moment or `run_all` is called.
- **Several requests in one skip:** One `skip_to` call may finish any number of requests.
- **Skip backward:** `skip_to` with a time before the clock raises `ValueError`. The current time is allowed and changes nothing.
- **Cancel results:** A started, completed or already cancelled request gives `False`. An unknown id raises `ValueError`.
- **Travel times:** `travel_time` is called twice for a request, once per leg, at the moment service begins.
- **Empty line:** `run_all` with nothing to serve returns the clock unchanged.
- **Bad travel time:** It leaves that request `PENDING`, and earlier trips stay completed.
