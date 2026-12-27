# q026: Seat with the largest distance to the closest person

**Metadata:** kind: coding | topic: two pointers and sliding window | roles: SWE | level: untagged | round: untagged | reported month: untagged | mentions: 1 (a single report) | difficulty: easy

**Source:** a reported Roblox interview (month not stated). Only a one-sentence summary was available. It asks for the best empty seat, and it says that the problem is LeetCode 849. The details below follow the usual public form of that problem, and they are this bank's choices. The source also carries technique tags, and `solution.md` states them.

## Problem

A row has n seats, numbered 0 to n - 1. The list `seats` holds 1 for each occupied seat and 0 for each empty seat. At least one seat is occupied, and at least one is empty.

You will sit in one empty seat. The distance between seats a and b is `|a - b|`. Choose a seat whose distance to the closest occupied seat is as large as possible, and return that distance.

```python
def max_distance_to_closest(seats) -> int: ...
```

The summary speaks of choosing the seat, while the usual public form returns the distance. Variant 1 returns the seat.

## Examples

The source shows no examples. All of these were written for this bank.

| Seats | Distance | Reason |
|---|---|---|
| 0 0 1 0 0 0 0 1 | 2 | Seats 0, 4 and 5 are each 2 away from the closest person. |
| 1 0 0 0 0 0 1 0 0 | 3 | Seat 3 is 3 away from both neighbors. |
| 1 0 0 0 0 0 | 5 | Seat 5 is 5 away from the only person. |
| 0 0 0 1 0 1 | 3 | Seat 0 is 3 away from the person at seat 3. |
| 0 1 | 1 | Seat 0 is the only empty seat. |

## Constraints

The source states no limits. This bank uses the following ones.

- The number of seats n satisfies $2 \le n \le 100{,}000$.
- Every value is 0 or 1.
- The row has at least one 0 and at least one 1.

## Variants

The source lists no variants. These four were added for this bank.

1. **Return the seat:** Return the index of the best seat, and return the smallest index on a tie. Write `best_seat(seats)`. The answers for the five rows above are 0, 3, 5, 0 and 0.
2. **Round table:** Seat n - 1 is next to seat 0, and distance is measured the shorter way around. Return the best distance. Write `max_distance_circular(seats)`. For 1 0 0 0 0 0 the answer is 3, and for 0 0 0 1 0 1 it is 2.
3. **Huge row:** The row has `num_seats` seats, and you receive only the list of occupied seat numbers, in any order. Return the best distance. Write `max_distance_sparse(num_seats, occupied)`. For 1,000,000,000 seats with seats 900,000,000 and 100 occupied, the answer is 449,999,950.
4. **Several people:** `count` people arrive one after another. Each one takes the best seat at that moment, with the smallest index on a tie, and nobody leaves. Return their seats in order of arrival. Write `seat_people(seats, count)`. For 0 0 1 0 0 0 0 1 and 3 people, the answer is [0, 4, 1].

## Follow-ups

The source lists no follow-ups. These were added for this bank.

1. The row arrives as a stream, and you cannot store it. Does your method still work?
2. In variant 4, people can also leave. What changes?
3. All `count` people arrive together, and you may place them as a group. Make the smallest distance between a new person and anyone else as large as possible. How would you solve it?
4. The seats form a grid, and distance is the number of row steps plus column steps. How would you find the best seat?

## Assumptions

- **Return value:** The base function returns the distance. The summary does not settle this, so ask the interviewer.
- **Tie:** Several seats can share the best distance. This does not affect the distance. When a seat is returned, the smallest index wins.
- **Ends of the row:** A wall is not a person. Only occupied seats count for the distance.
- **Neighboring seats:** You may sit directly next to a person. The distance is then 1, and it is the smallest possible answer.
- **No person or no empty seat:** The input breaks the rules, so every function raises `ValueError`.
- **Bad values:** A seat value other than the integers 0 and 1 raises `ValueError`. `True`, `1.0` and `"1"` are not accepted.
- **Round table with one person:** Distance to that person is the shorter of the two ways around.
- **Huge row input:** Every occupied seat number must be an integer from 0 to `num_seats - 1`. A negative number, a number past the end or a repeated number raises `ValueError`.
- **Number of people:** `count` must be an integer from 0 to the number of empty seats, or the function raises `ValueError`. Zero people gives an empty list.
- **Size limit:** The code does not enforce the upper limit on n.
- **Input list:** The functions do not change the caller's list.
