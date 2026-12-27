# i003: Pin and board graph distance

**Kind:** coding | **Topic:** shortest paths and grid search | **Roles:** SWE and MLE | **Level:** untagged | **Round:** phone screen and onsite coding, 60 minutes | **Reported month:** Aug and Sep 2026 | **Mentions:** 4 | **Difficulty:** Medium

**Source:** reported Pinterest interviews (Aug and Sep 2026).

## Problem

You receive a list of entries. Each entry holds a board name and the list of pins saved on that board. One pin may be saved on several boards.

Two different pins are one hop apart when at least one board holds both of them. The distance between two pins is the smallest number of pin-to-pin hops that leads from one to the other. Boards do not count as steps.

Write three functions over this input.

1. `are_connected(entries, first_pin, second_pin)` tells whether any chain of hops links the two pins.
2. `pin_distance(entries, first_pin, second_pin)` returns the fewest hops between the two pins.
3. `board_distance(entries, first_board, second_board)` picks one pin from each board so that the two pins are as close as possible, and it returns their hop count.

The two distance functions return `-1` when no chain exists.

## Examples

These boards and the three pin distances come from the source.

| Board | Pins |
|---|---|
| travel | mountain, lake, hotel |
| decor | house, pond, hotel |
| doodle | picasso, lake |
| cars | byd, xpeng |

| Query | Answer | Reason |
|---|---|---|
| `pin_distance(mountain, lake)` | 1 | Both pins are on travel. |
| `pin_distance(mountain, house)` | 2 | The chain is mountain, hotel, house. |
| `pin_distance(pond, picasso)` | 3 | The chain is pond, hotel, lake, picasso. |

The next answers use the same boards, but the queries are mine because the source gives no example for parts 1 and 3.

| Query | Answer | Reason |
|---|---|---|
| `are_connected(pond, picasso)` | True | The chain above links them. |
| `are_connected(mountain, byd)` | False | No board links the cars pins to the others. |
| `board_distance(travel, decor)` | 0 | Both boards hold hotel. |
| `board_distance(decor, doodle)` | 1 | hotel and lake share travel. |
| `board_distance(decor, cars)` | -1 | No chain exists. |

## Constraints

The source gives no size limits. These targets are mine.

- The input may hold up to 200,000 (board, pin) memberships in total.
- One board may hold tens of thousands of pins.
- A chain may be thousands of hops long.
- Names are non-blank strings, and case matters.

## Variants

1. **Score-based phone screen (from the source):** The function receives a mapping from board to pins, a start pin and a destination pin, and it returns a shortest path score. The source says that its sample outputs contradict each other about reachability, so the scoring rule is not known. Ask whether the score counts pin hops or moves between boards, and ask which value means "no path". The code here is `shortest_path_score(boards, start, destination, unit, unreachable)`, and it supports both units.
2. **Stored hop weights (from the source):** Each pin-to-pin link now carries its own stored cost. Return the cheapest total cost between two boards. The code here is `weighted_board_distance(entries, pin_links, first_board, second_board)`.

## Follow-ups

1. How does the solution change when links have different weights? (from the source)
2. Give a small example where a search that fixes each node's distance the first time it sees the node returns a wrong answer, when some links cost 0 and others cost 1. Then write a correct version as `mixed_cost_distance(links, start, goal)` over one-way links. (from the source)
3. One board holds a very large number of pins. How much memory does your graph need? (from the source notes)
4. The same boards must answer many queries. What do you precompute? (mine)
5. How do you return the chain of pins as well as its length? (mine)
6. How do you handle new saves that arrive between queries? (mine)

## Assumptions

- **Queried nodes:** Parts 1 and 2 take pins, and part 3 takes boards. The source warns that the interview form varies, so confirm this first.
- **Same pin twice:** The distance from a known pin to itself is 0, and the pin is connected to itself.
- **Boards that share a pin:** Their distance is 0, because the same pin can be chosen on both sides. The source's definition implies this, but confirm it.
- **Same board twice:** The distance is 0 when the board has a pin.
- **Empty board:** It is a valid board with no pins, so its distance to every board, itself included, is `-1`.
- **No path:** The answer is `-1`. The source does not fix this value.
- **Unknown pin or board:** The function raises `ValueError`.
- **Repeated data:** A pin listed twice on one board counts once. Two entries with the same board name are merged.
- **Names:** A pin and a board may have the same name and stay separate. A blank name or a name that is not a string raises `ValueError`. A plain string given in place of a list of pins also raises `ValueError`.
- **Score units:** `"pin_hops"` counts hops. `"board_moves"` counts switches from one board to another, and the first board is free. Both units give 0 when the start is the destination. The `unreachable` value must be `None` or a negative integer, so that it cannot look like a real score.
- **Weighted links:** The stored links work in both directions and replace the shared-board links completely. A weight must be a number from 0 to $10^{100}$, so a total cannot overflow. When a pair is stored twice, the cheaper link counts. Both pins of a link must appear on some board.
- **Mixed cost links:** Each link is a one-way `(from, to, cost)` triple with integer cost 0 or 1. The cost from a node to itself is 0. A goal that no link reaches gives `-1`.
