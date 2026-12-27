# a098: Find conflicting events per user

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** SWE | **Level:** SDE II | **Round:** onsite coding, 25 minutes | **Reported:** Jun 2026 | **Mentions:** 1 (a single report) | **Difficulty:** medium

**Source:** a reported Amazon interview (Jun 2026). A full question page was available. It gives the event fields and the three rules for a conflict. It asks for the conflicting events or pairs, and it says to settle the output form. It shows no examples, limits, function signature, variants or follow-up questions. Each section below says which parts were written for this bank.

## Problem

You receive a list of events. Each event records a user name, a region name and a timestamp. You also receive a threshold K.

Two events conflict when all three rules hold:

1. They belong to the same user.
2. They happened in different regions.
3. Their timestamps differ by less than K.

Find every conflicting pair. The source accepts events or pairs and does not say how to name them. This entry asks for pairs of positions in the input list. Return `(i, j)` with `i < j` for each pair, in any order.

```python
Event = tuple[str, str, int]  # (user, region, timestamp)

def find_conflicts(events, threshold) -> list[tuple[int, int]]: ...
```

## Examples

The source shows no examples. All of these were added for this bank. Example 4 follows a test that the source suggests in words.

**Example 1:** K = 10.

| Position | User | Region | Timestamp |
|---|---|---|---|
| 0 | ana | us | 100 |
| 1 | ana | eu | 105 |
| 2 | ana | eu | 110 |
| 3 | bo | us | 103 |
| 4 | ana | ap | 112 |
| 5 | bo | us | 104 |

```text
result: (0, 1), (1, 4), (2, 4)
```

Events 0 and 2 are exactly 10 apart, so they do not conflict. Events 1 and 2 share a region. The two events of bo also share a region.

**Example 2:** The input is not in time order, and K = 5.

```text
events: ("ana", "eu", 20), ("ana", "us", 3), ("ana", "us", 17)
result: (0, 2)
```

**Example 3:** Two events of one user have the same timestamp and different regions. They conflict for K = 1. They do not conflict for K = 0.

**Example 4:** One pair shares a region and one pair does not. K = 10.

```text
events: ("ana", "us", 0), ("ana", "us", 1), ("bo", "us", 50), ("bo", "eu", 55)
result: (2, 3)
```

## Constraints

- The source gives no limits. Assume up to 100,000 events, in any order.
- Assume that one user may own most of the events, and that many of them may be close together in one region.
- Timestamps and K are integers in the same unit, and K is at least 0.

## Variants

The source names three output forms: pairs, the set of involved events, and a yes or no answer. The pairs are the base problem, and variants 3 and 5 are the other two. Variants 1, 2 and 4 were added for this bank. All function names are ours.

1. **Count only:** Return the number of conflicting pairs without listing them. Write `count_conflicts(events, threshold)`. The count may be far too large to list.
2. **Flag users:** Return the set of users with at least one conflict. Write `users_with_conflicts(events, threshold)`.
3. **Flag events:** Return the set of positions of events that belong to at least one conflict. Write `events_in_conflict(events, threshold)`.
4. **Live stream:** Events arrive one at a time, and timestamps never go down. Write a `ConflictMonitor(threshold)` class. Its `add(user, region, timestamp)` method returns the arrival numbers of the earlier events that conflict with the new one. The first event has arrival number 0.
5. **Yes or no:** Return `True` if any two events conflict, and `False` otherwise. Write `has_conflict(events, threshold)`.

## Follow-ups

The source shows no follow-up questions. Questions 6 and 7 are built from its preparation and clarification notes. Questions 1 to 5 were added for this bank.

1. What is the running time when one user has 100,000 events in the same region within K?
2. The interviewer changes the rule to "at most K". What changes in the code?
3. The events do not fit on one machine. How do you split the work?
4. Events in the stream can arrive late. How do you handle them?
5. How would you use this as an account-security alert, and what false alarms do you expect?
6. Why is your method better than checking every pair? When is it no better?
7. Which small input would you write first to test both the region rule and K?

## Assumptions

- **Boundary:** The difference must be strictly less than K, as the source says. A difference of exactly K is not a conflict.
- **Equal timestamps:** The difference is 0, so the pair conflicts when K is at least 1 and the regions differ.
- **K = 0:** No pair can conflict, so the result is empty.
- **Output:** The source leaves the form open. The base problem returns pairs. Each pair appears once as `(i, j)` with `i < j`. The order of the pairs is free.
- **All pairs:** Every conflicting pair is wanted. Neighbors in time are not the only candidates.
- **Duplicates:** Repeated events count as separate events, because each has its own position. Two identical events share a region, so they do not conflict with each other.
- **Names:** User and region names are non-empty strings, compared exactly and with case. A bad name raises `ValueError`.
- **Numbers:** Timestamps are integers and may be negative. A non-integer or boolean value raises `ValueError`, and so does a negative K.
- **Event shape:** An event that is not a tuple or list of three items raises `ValueError`.
- **Stream:** A timestamp below the latest accepted one raises `ValueError`, whichever user it belongs to. An event that raises an error changes nothing and uses no arrival number.
