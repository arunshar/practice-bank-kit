"""g106: housing assignment that satisfies the most roommate preferences."""

from dataclasses import dataclass
from typing import Dict, List


@dataclass(frozen=True)
class Apartment:
    """An apartment with a positive number and a positive count of rooms."""

    apt_number: int
    num_rooms: int


@dataclass(frozen=True)
class Person:
    """A person with a distinct name and a housing preference."""

    name: str
    wants_housemates: bool


@dataclass(frozen=True)
class DormRoom:
    """A dorm room that holds `capacity` students (2 or 4)."""

    room_id: str
    capacity: int


@dataclass(frozen=True)
class Student:
    """A student who prefers a room with capacity `preferred_size` (2 or 4)."""

    student_id: str
    preferred_size: int


def _is_positive_int(value: object) -> bool:
    return type(value) is int and value > 0


def _check_ids(ids: list, what: str) -> None:
    if any(not isinstance(i, str) or not i for i in ids):
        raise ValueError(f"every {what} must be a non-empty string")
    if len(set(ids)) != len(ids):
        raise ValueError(f"every {what} must be distinct")


def _check_apartments(apartments: List[Apartment], people: List[Person]) -> None:
    numbers = [a.apt_number for a in apartments]
    if not all(_is_positive_int(n) for n in numbers):
        raise ValueError("apartment numbers must be positive integers")
    if len(set(numbers)) != len(numbers):
        raise ValueError("apartment numbers must be distinct")
    if not all(_is_positive_int(a.num_rooms) for a in apartments):
        raise ValueError("room counts must be positive integers")
    _check_ids([p.name for p in people], "name")
    if any(type(p.wants_housemates) is not bool for p in people):
        raise ValueError("wants_housemates must be True or False")
    if len(people) > sum(a.num_rooms for a in apartments):
        raise ValueError("there are more people than rooms")


def assign_apartments(
    apartments: List[Apartment], people: List[Person]
) -> Dict[int, List[str]]:
    """Return {apartment number: names}, placing every person.

    The number of people whose preference is met is as large as possible.
    Apartments with nobody in them are left out. Raise ValueError on bad input.
    """
    _check_apartments(apartments, people)
    order = sorted(apartments, key=lambda a: (a.num_rooms, a.apt_number))
    loners = [p.name for p in people if not p.wants_housemates]
    social = [p.name for p in people if p.wants_housemates]

    # Step 1: give as many loners as possible a whole apartment, smallest first.
    # Stop when the people left over would no longer fit in the rest.
    private = 0
    free_rooms = sum(a.num_rooms for a in order)
    while private < min(len(loners), len(order)):
        rooms_after = free_rooms - order[private].num_rooms
        people_after = len(people) - private - 1
        if rooms_after < people_after:
            break
        free_rooms = rooms_after
        private += 1
    homes = {order[i].apt_number: [loners[i]] for i in range(private)}

    # Step 2: seat everyone else. Step 1 guarantees that nobody has to live
    # alone here while an unhappy loner remains, so queue order is not critical.
    queue = social + loners[private:]
    rest = order[private:]
    multi_room = sum(1 for a in rest if a.num_rooms >= 2)
    shared_count = min(multi_room, len(queue) // 2)
    cut = len(rest) - shared_count
    others, shared = rest[:cut], rest[cut:]  # shared = the largest ones

    # Each shared apartment starts with two people, then takes extras.
    spare = min(sum(a.num_rooms for a in shared), len(queue)) - 2 * shared_count
    seated = 0
    for apartment in shared:
        extra = min(spare, apartment.num_rooms - 2)
        spare -= extra
        homes[apartment.apt_number] = queue[seated:seated + 2 + extra]
        seated += 2 + extra

    # Whoever is left lives alone, one per remaining apartment.
    for apartment, name in zip(others, queue[seated:]):
        homes[apartment.apt_number] = [name]
    return homes


def assign_dorm_rooms(
    rooms: List[DormRoom], students: List[Student]
) -> Dict[str, str]:
    """Return {student ID: room ID}, placing every student in a bed.

    The number of students whose room has their preferred capacity is as large
    as possible. Raise ValueError on bad input.
    """
    _check_ids([r.room_id for r in rooms], "room ID")
    _check_ids([s.student_id for s in students], "student ID")
    if any(type(r.capacity) is not int or r.capacity not in (2, 4) for r in rooms):
        raise ValueError("room capacity must be 2 or 4")
    if any(
        type(s.preferred_size) is not int or s.preferred_size not in (2, 4)
        for s in students
    ):
        raise ValueError("preferred size must be 2 or 4")
    if len(students) > sum(r.capacity for r in rooms):
        raise ValueError("there are more students than beds")

    # One list entry per free bed, grouped by room capacity.
    beds: Dict[int, List[str]] = {2: [], 4: []}
    for room in rooms:
        beds[room.capacity].extend([room.room_id] * room.capacity)

    placed: Dict[str, str] = {}
    waiting: List[str] = []
    for student in students:
        if beds[student.preferred_size]:
            placed[student.student_id] = beds[student.preferred_size].pop()
        else:
            waiting.append(student.student_id)

    leftover = beds[2] + beds[4]
    for student_id in waiting:
        placed[student_id] = leftover.pop()
    return placed
