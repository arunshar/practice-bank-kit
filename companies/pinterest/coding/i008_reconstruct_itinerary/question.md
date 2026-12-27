# i008: Reconstruct Itinerary (LC 332)

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** SWE and MLE | **Level:** untagged | **Round:** phone screen warmup, technical screen and onsite coding, 60 minutes | **Reported month:** Aug and Sep 2026 | **Mentions:** 3 | **Difficulty:** Medium

**Source:** This is a reported Pinterest interview (Sep 2026). Interviewers ask the public LeetCode problem without a Pinterest story around it.

## Problem

A traveler hands you a pile of used airline tickets in no particular order. Each ticket is a pair `[from, to]`, and it covers one flight in that direction.

Rebuild the trip. The trip begins at `JFK`, and it uses every ticket exactly once. Return the cities in the order in which the traveler visited them, including the first and the last city.

Several trips may fit the same pile. In that case, return the one that comes first in dictionary order. The source compares trips by reading each one as a single string, and Assumption 1 says how this version applies that rule.

Implement this function:

```python
def find_itinerary(tickets, start="JFK") -> list[str]: ...
```

## Examples

The source says that the public LeetCode 332 examples apply, but it does not print them. Examples 1 and 2 are those public examples, written from general knowledge of the problem. Example 3 uses the practice route that the source names. Example 4 is ours.

**Example 1:**

```text
tickets = [["MUC","LHR"], ["JFK","MUC"], ["SFO","SJC"], ["LHR","SFO"]]
result  = ["JFK","MUC","LHR","SFO","SJC"]
```

**Example 2:** Two or more trips fit, and the result is the first one in dictionary order.

```text
tickets = [["JFK","SFO"], ["JFK","ATL"], ["SFO","ATL"], ["ATL","JFK"], ["ATL","SFO"]]
result  = ["JFK","ATL","JFK","SFO","ATL","SFO"]
```

**Example 3:** The trip visits city `A` twice.

```text
tickets = [["JFK","A"], ["A","B"], ["B","A"], ["A","C"]]
result  = ["JFK","A","B","A","C"]
```

**Example 4:** `KUL` comes before `NRT`, but no ticket leaves `KUL`.

```text
tickets = [["JFK","KUL"], ["JFK","NRT"], ["NRT","JFK"]]
result  = ["JFK","NRT","JFK","KUL"]
```

## Constraints

- The source gives a standard bound of up to 300 tickets.
- The public problem uses three-letter uppercase airport codes and promises that at least one valid trip exists.
- The same ticket may appear more than once, and each copy must be used.

## Variants

1. **The start city is not given:** A minority of phone screens remove the fixed `JFK` start. You must work out a city where the trip can begin, and then print the whole path. The source advises you to clarify this before you code. Implement `find_itinerary_any_start(tickets) -> list[str]`.

## Follow-ups

1. How does your code handle tickets that contain a cycle, so that the route returns to a city?
2. Can you write it iteratively? What happens to a recursive version when the route is very long?
3. What is the worst-case running time of a backtracking solution, and how does it compare with your final solution?
4. Why does your method produce the cities in the correct order?
5. How do you identify a valid origin when none is given?

## Assumptions

1. **Dictionary order:** Two trips are compared city by city, with Python's case-sensitive string order. This equals comparing the joined strings when all codes have the same length, as real airport codes do. The two rules can differ when code lengths differ, and the city-by-city rule wins here.
2. **City names:** Any non-empty string is a valid city, because the source's own practice route uses `A`, `B` and `C`. Any other value raises `ValueError`.
3. **Ticket shape:** A ticket is a list or a tuple with exactly two cities. Any other shape raises `ValueError`.
4. **No valid trip:** The public problem promises a valid trip. This version raises `ValueError` when no trip uses every ticket.
5. **No tickets:** `find_itinerary([])` returns `["JFK"]`, because the traveler never leaves. `find_itinerary_any_start([])` returns `[]`, because no city is known.
6. **Same-city tickets:** A ticket such as `["JFK","JFK"]` is accepted and used once like any other ticket.
7. **Ties between copies:** Identical tickets are interchangeable, so swapping them does not create a different trip.
8. **Several valid origins:** The source does not say which origin to pick. This version returns the first trip in dictionary order over all valid origins, so the smallest valid origin wins.
9. **Output form:** Both functions return a list. Printing the path is `" -> ".join(route)`.
10. **Input safety:** The functions do not change the caller's list.
