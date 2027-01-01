# o025: Elevator scheduling simulation

**Kind:** coding. **Topic:** stacks, queues and monotonic structures. **Roles:** SWE, RS. **Level:** untagged. **Round:** phone screen, and the general coding round on the research scientist track. **Reported month:** Nov 2026. **Mentions:** 2 (the trend report counts 1 for Aug to Oct 2026). **Difficulty:** untagged. **Frequency label:** low, marked new.

**Source:** a reported OpenAI interview (Nov 2026). The source gives the models and the loop in full but not the animation module, and it says plainly that the rules of each part are not known. A separate title in the source's problem list names a "full sweep" and an "early turn" policy for one elevator, and only that title was available. I built the exact rules below from the starter code and that title, so the real parts may differ.

## Problem

You receive a small elevator simulator that advances in ticks. The models and the loop are written for you. You write the policy, which is a function `do_tick(building) -> None` that the loop calls once per tick. In the interview each part has its own file (`part1.py`, `part2.py` and so on) with its own `do_tick`. In this bank each part has its own function name.

**The models (from the source):**

| Class | Fields and helpers |
|---|---|
| `Person` | `id: str`, `src: int` (the floor of the call), `dst: int`. It prints as `id(src->dst)`. |
| `Floor` | `level: int`, `people: list[Person]` (the people who wait there) |
| `Elevator` | `id: str`, `curr_floor: Floor`, `passengers: list[Person]`, `direction: int = 1`. The value 1 is up, -1 is down and 0 is idle. It prints as an arrow and the passengers, and printing any other direction raises an error. |
| `Building` | `elevators: list[Elevator]`, `floors: list[Floor]`, and the properties `elevator` (the first one) and `num_floors` |
| `World` | `building`, `tick_to_calls: dict[int, list[Person]]`, `tick: int = 0`. The starter code calls it `_World`. |

Floors count from 0. You may add, remove or change the fields of `Elevator`, and you may pick another direction convention. Parts 1 to 3 use one elevator.

**The loop (from the source):** `run_simulation(world, do_tick_fn, debug=False)` repeats these steps:

1. It puts each person in `tick_to_calls[tick]` at the end of the waiting list on floor `src`.
2. It draws the building when `debug` is on.
3. It calls `do_tick_fn(building)`, and then it adds 1 to the tick.
4. It prints the level of the first elevator.
5. It stops when the tick is past the largest key of `tick_to_calls`, no elevator has passengers and no floor has waiting people.

After the last tick, it draws the building once more when `debug` is on, and it returns the world.

Your policy must therefore pick up and deliver everyone, or the loop never ends. The policy sees only the building. It does not see the tick number or future calls.

**Base problem (my rules):** Write `do_tick_full_sweep(building)` for one elevator without a seat limit. In one tick the elevator does these things in order:

1. It lets off every passenger whose `dst` is the current floor.
2. It takes on everyone who waits on the current floor, whichever way they want to go.
3. It turns around if it is at the top floor going up or at the bottom floor going down.
4. It moves one floor.

The elevator turns only at the top and bottom floors, and it keeps moving when nobody needs it.

## Examples

The source gives no examples. All of these are mine. "Level at tick t" is the level at the start of the tick, before `do_tick` runs. A person who is delivered at tick t leaves during that call of `do_tick`.

Examples 1, 2 and 5 use 6 floors, one elevator on level 0 with direction 1, and these calls:

| Tick | Calls |
|---|---|
| 0 | `ann(1->3)`, `bob(3->0)` |
| 2 | `cy(2->4)` |

**Example 1 (base problem):** The levels at ticks 0 to 10 are `0 1 2 3 4 5 4 3 2 1 0`. The delivery ticks are ann 3, cy 4 and bob 10. The loop ends with `world.tick == 11`.

**Example 2 (variant 1):** The levels are `0 1 2 3 4 3 2 1 0`. The delivery ticks are ann 3, cy 4 and bob 8. The loop ends with `world.tick == 9`.

**Example 3 (variant 2):** The building has 4 floors and one elevator on level 0 with direction 1 and one seat. The calls at tick 0 are `ann(0->3)`, `bob(0->2)` and `cy(1->3)`. The levels are `0 1 2 3 2 1 0 1 2 1 2 3`. The delivery ticks are ann 3, bob 8 and cy 11.

**Example 4 (variant 3):** The building has 10 floors, with car A on level 0 and car B on level 9. Both have direction 1. The calls are `ann(1->4)` and `bob(8->2)` at tick 0, and `cy(6->9)` at tick 1. Car A visits `0 1 2 3 4 5 6 7 8 9` and serves ann and cy. Car B visits `9 8 7 6 5 4 3 2 2 2` and serves bob. The delivery ticks are ann 4, bob 7 and cy 9.

**Example 5 (variant 4):** The levels are `0 1 1 2 2 3 3 4 4 3 3 2 1 0`. The delivery ticks are ann 5, cy 7 and bob 13.

## Constraints

- The source gives no limits on floors, people or ticks.
- An elevator moves at most one floor per tick.
- The policy receives only the building, so any state that it needs, such as a timer, must live on the models.
- I chose small practice sizes: up to about 100 floors and 1,000 people.

## Variants

The source confirms at least three parts, with one elevator in parts 1 to 3. It suggests preparing for several elevators, and it does not confirm such a part. The rules here are mine.

1. **Early turn:** `do_tick_early_turn(building)` lets people off and takes everyone on, as in the base problem. Then it picks the direction. It keeps its direction while a passenger's destination or a waiting person is ahead. It turns when all remaining work is behind. It stays in place with direction 0 when there is no work. An elevator with direction 0 heads for the nearest stop, and a tie goes up.
2. **Limited seats:** `do_tick_with_seats(building)` obeys a new field `capacity: Optional[int]` on `Elevator`, where `None` means no limit. The elevator now takes only people who want to go its way. It therefore picks its direction after people leave and before people board. A full elevator does not go out of its way for waiting people.
3. **Several cars:** `do_tick_many_cars(building)` uses all of `building.elevators`. Each call goes to exactly one car, and only that car may pick the person up. The choice is made on the first tick on which the call is visible, and it does not change. The call goes to the car with the lowest estimated number of ticks to the pickup. Each car then follows variant 2 for its own calls.
4. **Doors take time:** `do_tick_door_stop(building)` follows variant 2, but a tick in which anyone leaves or boards does not include a move.
5. **Research track:** The general coding round for research scientists used the same starter kit. The report names no other difference.

## Follow-ups

The source says only that parts 2 and 3 extend the task. I added these questions:

1. Does your policy always finish? How would you prove it, and how would you notice a policy that does not?
2. Is the early-turn policy optimal? How far from the best plan can it be?
3. Can a person wait forever? What would you change?
4. How do you debug a wrong move quickly?
5. How would you measure whether one policy is better than another?
6. How would you decide which car answers a call, and when would you change that decision?
7. What changes when the building is very large?
8. What changes when passengers enter their destination on a panel in the hall, and what changes when the system sees only an up or down button?

## Assumptions

- **Order in a tick:** People leave, then people board, then the car moves. A car that arrives on a floor serves it at the start of the next tick. A person who calls on the car's floor at tick t can already board at tick t, if the rules of the part let that person board.
- **Line order:** People board in the order of the waiting list. When seats run out, the rest stay in the same order.
- **Seats:** A seat that becomes free on a floor can be used on that floor in the same tick. A capacity below 1 raises `ValueError` in `run_simulation`. The base problem and variant 1 have no limit in their rules, but the code obeys `capacity` there too when it is set.
- **Same floor:** A person whose `src` and `dst` are equal needs no seat. The person leaves the floor on the first tick on which any car is there.
- **Idle car in the base problem:** Direction 0 counts as up.
- **Idle car in variants 2 to 4:** When people wait on its floor, the first person in the line decides the direction.
- **One floor:** The elevator stays where it is.
- **Estimate in variant 3:** The estimate is a simple count of moves, and it can differ from the real pickup time. It ignores seats and calls that nobody has made yet. For an idle car it is the plain distance. A moving car that must turn first is assumed to turn only at the highest or the lowest of these floors: its current floor, the destinations of its passengers, both floors of its assigned calls, and the floor of the new call. A tie goes to the car with fewer passengers plus assigned calls, and then to the first car in the list. New calls in one tick are handed out from the lowest floor up, and in line order on a floor.
- **Bad worlds:** `run_simulation` raises `ValueError` for a floor that does not exist, which includes a negative floor. It does the same for a repeated person id, a call before the first tick, an unknown direction, a car that is not on a floor of the building, and a building without floors or cars.
- **Changes to the loop:** Mine accepts a schedule with missing ticks, while the source's loop looks up every tick and fails on a missing key. An empty schedule runs one tick in mine and fails in the source's loop, which takes the largest key of an empty dictionary. I left out the animation and the print of the level. `debug` prints one line per tick from `format_trace`. A new argument `max_ticks` raises `RuntimeError` when the run does not end in time.
