# p139: Rebuild a trip that uses every airline ticket once

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** SWE | **Level:** not stated | **Round:** phone screen | **Reported:** May 2026 | **Mentions:** 1 | **Difficulty:** medium | **Frequency:** single report

**Source:** a reported Apple interview (May 2026). The source gives the task, two examples and the limits. It names no function and lists no follow-ups. The answer is reused from the pinterest bank (i008) and checked against the rules and examples of this page.

## Problem

You receive a pile of airline tickets in no particular order. Each ticket is a pair `[from, to]`, and it covers one flight in that direction. All the tickets belong to one traveler.

Rebuild the trip. It begins at `JFK`, and it uses every ticket exactly once. Return the airports in the order in which the traveler visited them, including the first and the last airport.

Several trips may fit the same pile. In that case, return the one that comes first in dictionary order, when each trip is read as one string. For example, `["JFK","LGA"]` comes before `["JFK","LGB"]`. The pile always allows at least one trip of this kind.

For practice, you write this function:

```python
def find_itinerary(tickets, start="JFK") -> list[str]: ...
```

## Examples

The first two examples come from the source. The others are mine.

**Example 1:**

```text
tickets = [["MUC","LHR"], ["JFK","MUC"], ["SFO","SJC"], ["LHR","SFO"]]
result  = ["JFK","MUC","LHR","SFO","SJC"]
```

**Example 2:** More than one trip fits. The trip `["JFK","SFO","ATL","JFK","ATL","SFO"]` also uses every ticket, but it comes later in dictionary order.

```text
tickets = [["JFK","SFO"], ["JFK","ATL"], ["SFO","ATL"], ["ATL","JFK"], ["ATL","SFO"]]
result  = ["JFK","ATL","JFK","SFO","ATL","SFO"]
```

**Example 3:** The trip visits `BOS` twice.

```text
tickets = [["JFK","BOS"], ["BOS","DEN"], ["DEN","BOS"], ["BOS","LAX"]]
result  = ["JFK","BOS","DEN","BOS","LAX"]
```

**Example 4:** `KUL` comes before `NRT`, but no ticket leaves `KUL`.

```text
tickets = [["JFK","KUL"], ["JFK","NRT"], ["NRT","JFK"]]
result  = ["JFK","NRT","JFK","KUL"]
```

## Constraints

From the source:

- There are between 1 and 300 tickets.
- Each ticket holds exactly two airports, and the two are different.
- Each airport code has exactly three uppercase English letters.
- At least one valid trip exists.

The source does not exclude two tickets with the same pair. Each copy must be used.

## Variants

The source lists no variants. This one is mine.

1. **The start airport is not given:** You must work out an airport where the trip can begin, and then return the whole trip. Implement `find_itinerary_any_start(tickets) -> list[str]`.

## Follow-ups

The source lists no follow-ups. These are mine.

1. How does your code handle tickets that contain a cycle, so that the route returns to an airport?
2. Can you write it iteratively? What happens to a recursive version when the route is very long?
3. What is the worst-case running time of a backtracking solution, and how does it compare with your final solution?
4. Why does your method produce the airports in the correct order?
5. How do you identify a valid origin when none is given?

## Assumptions

1. **Dictionary order:** Two trips are compared airport by airport, with Python's case-sensitive string order. This equals comparing the joined strings when all codes have the same length, as the source promises. The two rules can differ when code lengths differ, and the airport-by-airport rule wins here.
2. **Airport names:** The practice functions are more general than the source. Any non-empty string is a valid airport, and any other value raises `ValueError`.
3. **Ticket shape:** A ticket is a list or a tuple with exactly two airports. Any other shape raises `ValueError`.
4. **No valid trip:** The source promises a valid trip. This version raises `ValueError` when no trip uses every ticket.
5. **No tickets:** `find_itinerary([])` returns `["JFK"]`, because the traveler never leaves. `find_itinerary_any_start([])` returns `[]`, because no airport is known.
6. **Same-airport tickets:** The source excludes a ticket such as `["JFK","JFK"]`. This version accepts it and uses it once like any other ticket.
7. **Ties between copies:** Identical tickets are interchangeable, so swapping them does not create a different trip.
8. **Several valid origins:** When the start is not given, the answer is the first trip in dictionary order over all valid origins. The smallest valid origin therefore wins.
9. **Input safety:** The functions do not change the caller's list.
10. **Large piles:** The code does not enforce the limit of 300 tickets. The tests also use a route of 50,000 tickets, and the functions must handle it.
