# u043: Fewest buses between two stops

**Metadata:** kind coding | topic shortest paths and grid search | roles SWE | level L5a in one report, untagged in the other | round phone screen and onsite coding, 60 min | reported Jun 2026 | mentions 1 | difficulty hard

**Source:** a reported Uber interview (Jun 2026). A question page gives the full prompt. An onsite report from the same month is linked to this problem, but its own text never names it, so the round is not confirmed. The question page also disagrees with itself, because its title says phone screen and its summary says onsite coding. The prompt matches the public problem LeetCode 815, Bus Routes.

## Problem

A city runs several buses. The list `routes[i]` holds the stops of bus `i`, and that bus drives through its list in a loop forever. For example, `[1, 5, 7]` means that the bus visits 1, 5, 7, 1, 5, 7 and so on.

You stand at the stop `source` and want to get to the stop `target`. You can only move by bus. Once you are on a bus, you may leave it at any stop on its route. You may change to another bus at any stop that both buses serve.

Write `numBusesToDestination(routes, source, target)`. It returns the smallest number of buses that you must board. It returns 0 when `source` equals `target`, and -1 when no sequence of buses gets you there.

## Examples

These three examples come from the source.

| routes | source | target | answer | reason |
|---|---|---|---|---|
| `[[1,2,7],[3,6,7]]` | 1 | 6 | 2 | Ride bus 0 to stop 7, then ride bus 1 to stop 6. |
| `[[7,12],[4,5,15],[6],[15,19],[9,12,13]]` | 15 | 12 | -1 | The buses at stop 15 never meet a bus that serves stop 12. |
| `[[1,5,7],[3,5,6],[6,8]]` | 5 | 5 | 0 | You are already there. |

These two examples are mine.

| routes | source | target | answer | reason |
|---|---|---|---|---|
| `[[1,5,7]]` | 7 | 1 | 1 | The bus loops, so it returns to stop 1. |
| `[[1,2]]` | 9 | 2 | -1 | No bus serves stop 9. |

## Constraints

- There are 1 to 500 routes.
- One route has 1 to $10^5$ stops, and all routes together have at most $10^5$ stops.
- Stop ids are integers from 0 up to $10^6$. One report excludes $10^6$ and the other includes it.

## Variants

**Text input (from the source):** The first line holds `n`, the number of routes. Each of the next `n` lines holds the stops of one route. The last line holds `source` and `target`. Print one integer. For the input lines `2`, `1 2 7`, `3 6 7` and `1 6`, the output is `2`. Write `solve_text(text)`.

## Follow-ups

The source lists no follow-up. It says that about 15 minutes usually remain for them. All of the following are my own practice extensions.

1. **Show the trip:** Return the rides themselves as `(bus, board_stop, exit_stop)` triples. Write `bus_itinerary(routes, source, target)`.
2. **Every destination:** Return the fewest buses from one source to every stop that can be reached. Write `buses_to_all_stops(routes, source)`. How would you serve many queries?
3. **One-way buses:** Each bus drives its list once from first to last and then stops running, so you can only ride forward. Write `num_one_way_buses(routes, source, target)`.
4. **Fares:** Boarding bus `i` costs `fares[i]`. Return the lowest total fare. Write `cheapest_fare(routes, fares, source, target)`.
5. **Scale and change:** The network covers a whole country, and routes change during the day. What would you do differently?

## Assumptions

1. **Equal stops:** The answer is 0 when `source` equals `target`, even when no bus serves that stop. The routes are not examined in that case.
2. **Unserved stops:** The answer is -1 when the two stops differ and no bus serves one of them.
3. **Changing buses:** Two buses connect only when they share the same stop id. Walking between stops is not allowed.
4. **Counting:** Every boarding counts as one bus. A target on the first bus therefore costs 1.
5. **Repeated stops:** A stop may appear twice in one route. In the looping problem this changes nothing. In the one-way variant every appearance is a real visit.
6. **Empty input:** The functions accept an empty list of routes and a route with no stops. The text format requires at least one route and at least one stop per route.
7. **Stop ids:** A valid id is an integer from 0 to $10^6$ inclusive, which is the wider of the two reported ranges. Any other id raises `ValueError`. The limits on the number of routes and stops are not enforced.
8. **Fares:** A fare is an integer of at least 0. A negative fare, or a fare list of the wrong length, raises `ValueError`.
9. **Ties:** When several trips use the fewest buses, `bus_itinerary` may return any one of them.
10. **Unreachable results:** `bus_itinerary` returns `None` when no trip exists and `[]` when the stops are equal. `num_one_way_buses` and `cheapest_fare` return -1 and 0 in those cases.
