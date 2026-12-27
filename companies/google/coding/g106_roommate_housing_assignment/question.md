# g106: Housing assignment that satisfies the most roommate preferences

**Metadata:** kind: coding | topic: arrays, hashing and prefix sums | roles: SWE (the role tag is incomplete) | level: not stated | round: tech screen or onsite coding, 45 minutes | difficulty: medium | reported: Nov 2026 | mentions: 1

**Source:** a reported Google interview (Nov 2026).

## Problem

You get a list of apartments and a list of people. Each apartment has a number and a count of rooms. Each person either wants housemates or wants to live alone.

Put every person into an apartment. The apartments have enough rooms for everyone, but you may not be able to please everyone. Make the number of people who get their preference as large as possible.

Return a mapping from apartment number to the list of names that live there.

The starter classes are these.

```python
class Apartment:
    def __init__(self, apt_number: int, num_rooms: int): ...

class Person:
    def __init__(self, name: str, wants_housemates: bool): ...
```

A person who wants housemates is happy only when at least one other person lives in the same apartment.

The function in this bank is `assign_apartments(apartments, people)`.

## Examples

The first example is from the source.

```text
apartments = {101: 2, 102: 1, 103: 4}        # apartment number: rooms
people     = [("Mary", True), ("John", False), ("Tim", True)]
output     = {101: ["Mary", "Tim"], 102: ["John"]}
```

The next two examples were written for this bank. Other assignments with the same count are also correct.

```text
apartments = {1: 2, 2: 2}
people     = [("A", False), ("B", False), ("C", True), ("D", True)]
happy      = 2, for example {1: ["C", "D"], 2: ["A", "B"]}
```

```text
apartments = {7: 3}
people     = [("Solo", True)]
happy      = 0, output {7: ["Solo"]}
```

## Constraints

- There are enough rooms for everyone.
- The source states no input sizes.

## Variants

**Student dorm rooms (from the source, an object design framing):** Assign student IDs to room IDs. Each student prefers either a two-person room or a four-person room. The discussion covers class design, data structures and the allocation logic.

In this bank the function is `assign_dorm_rooms(rooms, students)`. It returns a mapping from student ID to room ID.

## Follow-ups

The source lists no separate follow-ups. It asks the candidate to clarify the rules and to defend the answer. Questions 1 to 4 are written from those prompts, and questions 5 and 6 were written for this bank.

1. What does "happy" mean for a person who wants housemates but ends up alone?
2. Does one person in a large apartment count as living alone?
3. May an apartment stay empty, and must every room be filled?
4. Can you argue that your method gives the largest count, or find an input where it fails?
5. What changes if a person who wants housemates needs at least $k$ of them?
6. What changes if people arrive one at a time and nobody can be moved later?

## Assumptions

- One room holds one person, so an apartment holds at most `num_rooms` people.
- A person who wants to live alone is happy only when the apartment has exactly one occupant. The room count of that apartment does not matter.
- A person who wants housemates is happy when the apartment has two or more occupants. Those occupants may have either preference.
- An apartment may stay empty, and rooms may stay empty. Empty apartments do not appear in the output.
- Any assignment with the largest happy count is accepted. The order of names inside a list does not matter.
- Apartment numbers are distinct positive integers. Room counts are positive integers. Names are distinct non-empty strings.
- Bad input raises `ValueError`. This includes more people than rooms.
- An empty list of people gives an empty mapping.
- Dorm variant: a room's size is its capacity, which is 2 or 4. A student is happy when the room's capacity equals the preference, even if a bed stays empty.
- Dorm variant: every student gets a bed. Student IDs and room IDs are non-empty strings and distinct, and there are enough beds.
