# i005: Pick the nearest eligible elevator, then simulate timed requests

**Kind:** coding. **Topic:** heaps, top-k, intervals and sweep line. **Roles:** SWE. **Level:** untagged. **Round:** phone screen and onsite coding, 45 minutes. **Reported month:** Jul and Sep 2026. **Mentions:** 4. **Difficulty:** medium. **Frequency label:** medium.

**Source:** a reported Pinterest interview (Sep 2026). The source gives the full rules of the base problem, except the tie rule. It gives only a short summary of the timed form and of the floor 1 form, and it says that their rules are incomplete. It gives no example inputs. I chose the missing rules, and they are listed under Assumptions.

## Problem

A building has several elevators. For each one you know two things at this moment:

- its current floor
- its state, which is `"up"`, `"down"` or `"idle"`

One passenger stands on a floor and wants to go `"up"` or `"down"`. Return the index of the closest elevator that may take this passenger. Return `-1` when no elevator may.

These rules decide which elevators may take the passenger:

- An idle elevator may take a passenger who wants to go either way.
- A moving elevator may take the passenger only if the passenger's floor is on its current path and the passenger wants to go the way it moves.
- An elevator that stands on the passenger's floor but moves the other way may not take the passenger.

Distance is the number of floors between the elevator and the passenger.

```python
def nearest_elevator(elevators: Sequence[tuple[int, str]], floor: int, direction: str) -> int
```

Each elevator is a pair `(floor, state)`.

## Examples

All examples are mine, because the source has none.

**Base problem:** The first two rows use `cars = [(1, "up"), (9, "down"), (4, "idle"), (6, "up")]`.

| Elevators | Request | Answer | Reason |
|---|---|---|---|
| `cars` | floor 5, `"up"` | `2` | Car 3 is also one floor away, but it has already passed floor 5. Car 0 is four floors away. |
| `cars` | floor 8, `"down"` | `1` | Car 1 comes down and is one floor away. |
| `[(5, "up"), (2, "down")]` | floor 4, `"up"` | `-1` | Car 0 is past the passenger, and car 1 goes the other way. |
| `[(5, "down"), (9, "idle")]` | floor 5, `"up"` | `1` | Car 0 is on the right floor but moves the other way. |

**Variant 1:** Each request is `(floor, direction, time)`.

| Start floors | Requests | Answer |
|---|---|---|
| `[1, 10]` | `(5, "up", 0)` | `0` |
| `[1, 10]` | the row above, then `(8, "up", 2)` | `1` |
| `[1, 10]` | the row above, then `(9, "down", 7)` | `1` |
| `[1, 20]` | `(5, "up", 0)`, `(7, "up", 10)` | `0` |
| `[3]` | `(9, "up", 0)`, `(5, "down", 1)` | `-1` |

**Variant 2:** Each call is `(pickup, destination)`.

| Number of cars | Calls | Answer |
|---|---|---|
| 2 | `(1, 6)`, `(2, 9)`, `(8, 3)` | `1` |
| 3 | `(1, 6)`, `(4, 2)`, `(5, 1)` | `0` |

**Variant 3:** Each car is `(floor, end_floor)`, and each call is `(pickup, destination, time)`.

| Cars | Calls | Answer |
|---|---|---|
| `[(10, 10), (3, 8)]` | `(2, 7, 0)`, `(5, 1, 4)` | `0` |
| `[(10, 10), (3, 8)]` | the row above, then `(3, 6, 12)` | `1` |
| `[(5, 9)]` | `(2, 4, 1)` | `-1`, or `0` when calls may wait |

## Constraints

- The source gives no limits on the number of elevators, floors or requests.
- In the timed forms, an elevator moves one floor per second.
- My practice sizes are up to 20,000 elevators and 20,000 requests for variant 4, and small inputs for the other parts.

## Variants

1. **Timed requests:** `last_server_timed(start_floors, requests)`. All elevators start idle on the given floors. Requests come in order of arrival, and each has a floor, a direction and a timestamp. Return the elevator that serves the last passenger. The source does not say what a request does to an elevator, so ask for those rules first.
2. **Calls from floor 1:** `last_server_sequential(n, calls)`. All `n` elevators start on floor 1. Calls come one after another, and each call ends before the next one starts. Return the elevator that serves the last call. The source does not give the selection rule or the format of a call.
3. **Overlapping calls:** `last_server_overlapping(cars, calls, wait=False)`. This is the follow-up to variant 2. Elevators start in arbitrary states, and a call may arrive while an elevator still serves an earlier one. Return the elevator that serves the last call. The `wait` option is my addition.
4. **Fast lookup:** Keep a data structure that changes as requests arrive and finds the nearest eligible elevator without a look at every elevator. Write it as `ElevatorDispatcher(start_floors)` with the method `request(floor, direction, time) -> int`, under the rules of variant 1.

One comment in the source says that the floor 1 form looks different from versions that were shared earlier. Expect either form.

## Follow-ups

The source asks for the timed simulation and for the fast lookup. In one phone screen the timed part came with about twenty minutes left, and pseudocode was enough. I added the questions below.

1. Which rules must you settle before you can write the simulation?
2. What should happen to a passenger whom no elevator may take?
3. What goes wrong if you move every elevator by the elapsed time and do nothing else?
4. Is the nearest elevator the best choice for the passengers?
5. What changes when stops take time, elevators have a seat limit, or the building has a top and a bottom floor?

## Assumptions

- **Tie:** Equal distances go to the lowest index.
- **Same floor:** An elevator on the passenger's floor may take the passenger if it is idle or moves the wanted way. The distance is 0.
- **Path of a moving elevator:** In the base problem the path has no known end, so every floor ahead is on it. The timed variants keep this rule. A pickup past the last planned stop makes the trip longer.
- **Floors:** A floor is any integer, and zero and negative floors are fine. Only variant 2 has a lowest floor, which is 1. The timed variants have no top or bottom floor.
- **State while driving to a pickup:** The state is the way the elevator moves. An elevator that goes down to fetch a passenger who wants to go up has the state `"down"`.
- **Variant 1, end of a job:** A request holds no destination, so its job ends when the elevator reaches the passenger. The elevator is idle after its last pickup.
- **Variants 2 and 3, end of a job:** A call holds a destination, and its direction follows from the two floors. The elevator is idle on its last stop. Pickup and destination must differ.
- **Variant 3, start:** A car `(floor, end_floor)` is moving toward `end_floor` at time 0, and it is idle when the two are equal. An elevator that goes one way to a pickup and then the other way first finishes everything on its current way.
- **Stops:** Stops take no time, and there is no seat limit.
- **Order within one second:** Elevators move first, so an elevator that arrives at time `t` is already idle at `t`, or already faces its next way. Then the requests of that second are handled in input order.
- **No eligible elevator:** The passenger is lost, and nothing changes. The answer is `-1` if this is the last request. With `wait=True`, calls stay in a line, and each second the oldest call is tried first.
- **Selection rule in variant 2:** The nearest idle elevator to the pickup floor gets the call.
- **Times:** Times are integers from 0 up, and they never decrease. Equal times are fine.
- **Empty input:** No elevators or no requests gives `-1`.
- **Bad input:** An unknown state or direction, a floor or time that is not an integer, a decreasing time or a floor below 1 in variant 2 raises `ValueError`.
