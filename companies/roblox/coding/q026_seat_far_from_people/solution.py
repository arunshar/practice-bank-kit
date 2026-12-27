"""q026: choose the empty seat that is farthest from the closest person."""

import heapq
from typing import List, Sequence, Tuple


def _check_seats(seats: Sequence[int]) -> None:
    """Raise ValueError unless seats holds only 0 and 1, with both present."""
    has_empty = has_person = False
    for value in seats:
        # type() is used because True == 1 and 1.0 == 1 in Python.
        if type(value) is not int or value not in (0, 1):
            raise ValueError("every seat must be the integer 0 or 1")
        if value == 1:
            has_person = True
        else:
            has_empty = True
    if not (has_empty and has_person):
        raise ValueError("the row needs an empty seat and an occupied seat")


def max_distance_to_closest(seats: Sequence[int]) -> int:
    """Return the largest distance from an empty seat to its closest person.

    seats holds 1 for an occupied seat and 0 for an empty one. Raise ValueError
    for any other value, or when no seat is empty or no seat is occupied.
    """
    _check_seats(seats)
    best = 0
    last = -1  # index of the latest person seen, or -1 before the first one
    for i, value in enumerate(seats):
        if value == 1:
            if last == -1:
                best = i  # seat 0 has a person on one side only
            else:
                best = max(best, (i - last) // 2)  # middle of the gap
            last = i
    # The last seat also has a person on one side only.
    return max(best, len(seats) - 1 - last)


def best_seat(seats: Sequence[int]) -> int:
    """Return the index of the empty seat farthest from its closest person.

    Return the smallest index on a tie. The input rules are the same as for
    max_distance_to_closest.
    """
    _check_seats(seats)
    best_distance, best_index = 0, -1
    last = -1
    for i, value in enumerate(seats):
        if value == 1:
            if last == -1:
                distance, index = i, 0
            else:
                distance = (i - last) // 2
                index = last + distance  # the left one of two middle seats
            if distance > best_distance:  # strict, so the earlier seat wins
                best_distance, best_index = distance, index
            last = i
    if len(seats) - 1 - last > best_distance:
        best_index = len(seats) - 1
    return best_index


def max_distance_circular(seats: Sequence[int]) -> int:
    """Return the largest distance to the closest person at a round table.

    The last seat is next to seat 0, and distance is the shorter way around.
    The input rules are the same as for max_distance_to_closest.
    """
    _check_seats(seats)
    first = last = -1
    widest = 0
    for i, value in enumerate(seats):
        if value == 1:
            if first == -1:
                first = i
            else:
                widest = max(widest, i - last)
            last = i
    # Go from the last person past the end of the list to the first person.
    # With one person this is a full circle.
    widest = max(widest, first + len(seats) - last)
    return widest // 2


def max_distance_sparse(num_seats: int, occupied: Sequence[int]) -> int:
    """Return the largest distance from an empty seat to its closest person.

    The row has seats 0 to num_seats - 1. occupied lists the occupied seats in
    any order. Raise ValueError for a seat number that is out of range, not an
    integer or repeated, and when no seat is empty or no seat is occupied.
    """
    if type(num_seats) is not int:
        raise ValueError("num_seats must be an integer")
    for seat in occupied:
        if type(seat) is not int or not 0 <= seat < num_seats:
            raise ValueError("an occupied seat number is out of range")
    people = sorted(occupied)
    if any(a == b for a, b in zip(people, people[1:])):
        raise ValueError("an occupied seat number is repeated")
    if not 0 < len(people) < num_seats:
        raise ValueError("the row needs an empty seat and an occupied seat")
    best = max(people[0], num_seats - 1 - people[-1])
    for left, right in zip(people, people[1:]):
        best = max(best, (right - left) // 2)
    return best


def seat_people(seats: Sequence[int], count: int) -> List[int]:
    """Return the seats that count people take, in order of arrival.

    Each person takes the empty seat farthest from its closest person at that
    moment, with the smallest index on a tie. Nobody leaves, and the input is
    not changed. Raise ValueError when count is not an integer from 0 to the
    number of empty seats. The rules for seats are the same as for
    max_distance_to_closest.
    """
    _check_seats(seats)
    n = len(seats)
    people = [i for i, value in enumerate(seats) if value == 1]
    if type(count) is not int or not 0 <= count <= n - len(people):
        raise ValueError("count must be from 0 to the number of empty seats")

    # One entry per gap: (-distance, seat, left, right). left and right are
    # people, or the walls -1 and n. Every seat between them is empty.
    def gap_entries(left: int, right: int) -> List[Tuple[int, int, int, int]]:
        if right - left < 2:
            return []  # no empty seat in between
        if left == -1:
            distance, seat = right, 0
        elif right == n:
            distance, seat = n - 1 - left, n - 1
        else:
            distance = (right - left) // 2
            seat = left + distance
        return [(-distance, seat, left, right)]

    borders = [-1] + people + [n]
    gaps = [
        entry
        for left, right in zip(borders, borders[1:])
        for entry in gap_entries(left, right)
    ]
    heapq.heapify(gaps)  # linear time, while single pushes add a log factor

    taken = []
    for _ in range(count):
        _, seat, left, right = heapq.heappop(gaps)
        taken.append(seat)
        for entry in gap_entries(left, seat) + gap_entries(seat, right):
            heapq.heappush(gaps, entry)
    return taken
