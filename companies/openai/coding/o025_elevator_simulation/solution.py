"""o025: elevator scheduling simulation.

The first half of this file is the starter kit: the models and the loop. The
second half holds the policies. A policy is a function do_tick(building) that
the loop calls once per tick.

do_tick_full_sweep   base problem: one car that turns only at the end floors
do_tick_early_turn   variant 1: one car that turns when nothing is ahead
do_tick_with_seats   variant 2: early turn with a seat limit
do_tick_many_cars    variant 3: several cars, one car for each call
do_tick_door_stop    variant 4: a tick is spent on the doors or on a move

In every policy a car first lets people off, then takes people on, and then
moves by at most one floor.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from typing import Optional

# ---------------------------------------------------------------------------
# Starter kit: the models.
# ---------------------------------------------------------------------------

UP = 1
DOWN = -1
IDLE = 0
ARROWS = {UP: "↑", DOWN: "↓", IDLE: "↔"}


@dataclass
class Person:
    id: str
    src: int
    dst: int

    def __str__(self) -> str:
        return f"{self.id}({self.src}->{self.dst})"


@dataclass
class Floor:
    level: int
    people: list[Person] = field(default_factory=list)


@dataclass
class Elevator:
    id: str
    curr_floor: Floor
    passengers: list[Person] = field(default_factory=list)
    direction: int = UP
    # The next field is not in the starter kit.
    capacity: Optional[int] = None  # None means that there is no limit

    def __str__(self) -> str:
        if self.direction not in ARROWS:
            raise ValueError(f"unknown direction {self.direction!r}")
        riders = ",".join(str(person) for person in self.passengers)
        return f"{ARROWS[self.direction]}[{riders}]"


@dataclass
class Building:
    elevators: list[Elevator]
    floors: list[Floor]

    @property
    def elevator(self) -> Elevator:
        """Return the first car."""
        return self.elevators[0]

    @property
    def num_floors(self) -> int:
        """Return the number of floors."""
        return len(self.floors)


@dataclass
class World:
    building: Building
    tick_to_calls: dict[int, list[Person]]
    tick: int = 0


# ---------------------------------------------------------------------------
# Starter kit: the loop.
# ---------------------------------------------------------------------------

def format_trace(tick: int, building: Building) -> str:
    """Return one line that shows the tick and the level, direction and riders of each car."""
    cars = " | ".join(f"{car.id} F{car.curr_floor.level} {car}" for car in building.elevators)
    return f"t={tick} {cars}"


def _check_world(world: World) -> None:
    building = world.building
    if not building.floors or not building.elevators:
        raise ValueError("a building needs at least one floor and one car")
    for index, floor in enumerate(building.floors):
        if floor.level != index:
            raise ValueError(f"floor {index} has level {floor.level!r}")
    for car in building.elevators:
        # The car must hold the same Floor object, or it would not see the waiting people.
        if not any(car.curr_floor is floor for floor in building.floors):
            raise ValueError(f"car {car.id} is not on a floor of this building")
        if car.direction not in ARROWS:
            raise ValueError(f"unknown direction {car.direction!r}")
        if car.capacity is not None and car.capacity < 1:
            raise ValueError("capacity must be at least 1")

    scheduled = [person for calls in world.tick_to_calls.values() for person in calls]
    present = [person for floor in building.floors for person in floor.people]
    present += [person for car in building.elevators for person in car.passengers]
    seen: set[str] = set()
    for person in scheduled + present:
        # A negative level would silently pick a floor from the end of the list.
        for level in (person.src, person.dst):
            if not isinstance(level, int) or not 0 <= level < building.num_floors:
                raise ValueError(f"{person} uses a floor that does not exist")
        if person.id in seen:
            raise ValueError(f"two people have the id {person.id!r}")
        seen.add(person.id)
    if any(tick < world.tick for tick in world.tick_to_calls):
        raise ValueError("a call is scheduled before the first tick")


def _is_over(world: World) -> bool:
    if world.tick <= max(world.tick_to_calls, default=-1):
        return False
    if any(car.passengers for car in world.building.elevators):
        return False
    return not any(floor.people for floor in world.building.floors)


def run_simulation(
    world: World,
    do_tick_fn: Callable[[Building], None],
    debug: bool = False,
    max_ticks: Optional[int] = None,
) -> World:
    """Return the world after everyone has arrived.

    With debug, it prints one trace line before each call of do_tick_fn. It
    raises RuntimeError when max_ticks ticks were not enough.
    """
    _check_world(world)
    ticks_done = 0
    while True:
        if max_ticks is not None and ticks_done >= max_ticks:
            raise RuntimeError(f"not finished after {max_ticks} ticks")
        for person in world.tick_to_calls.get(world.tick, ()):
            world.building.floors[person.src].people.append(person)
        if debug:
            print(format_trace(world.tick, world.building))
        do_tick_fn(world.building)
        world.tick += 1
        ticks_done += 1
        if _is_over(world):
            return world


# ---------------------------------------------------------------------------
# Small steps that the policies share.
# ---------------------------------------------------------------------------

def _heading(person: Person) -> int:
    """The direction in which a person wants to go."""
    return (person.dst > person.src) - (person.dst < person.src)


def _has_seat(car: Elevator) -> bool:
    return car.capacity is None or len(car.passengers) < car.capacity


def _let_off(car: Elevator) -> bool:
    """Drop everyone who is at the destination. Say whether anyone left.

    A waiting person whose destination is this floor also leaves here.
    """
    floor = car.curr_floor
    before = len(car.passengers) + len(floor.people)
    # New lists, because removing from a list during a loop over it skips items.
    car.passengers = [p for p in car.passengers if p.dst != floor.level]
    floor.people = [p for p in floor.people if p.dst != floor.level]
    return len(car.passengers) + len(floor.people) < before


def _take_on(car: Elevator, may_board: Callable[[Person], bool]) -> bool:
    """Board people in line order while there is a seat. Say whether anyone boarded."""
    staying: list[Person] = []
    boarded = False
    for person in car.curr_floor.people:
        if _has_seat(car) and may_board(person):
            car.passengers.append(person)
            boarded = True
        else:
            staying.append(person)
    car.curr_floor.people = staying
    return boarded


def _move(car: Elevator, building: Building) -> None:
    """Move one floor in the current direction. Direction 0 stays."""
    car.curr_floor = building.floors[car.curr_floor.level + car.direction]


def _waiting(building: Building) -> list[Person]:
    return [person for floor in building.floors for person in floor.people]


def _choose_direction(car: Elevator, calls: Iterable[Person]) -> int:
    """Keep going while there is work ahead, else turn, else become idle.

    calls holds the waiting people that this car may serve. A full car
    ignores them, because it has to let someone off first.
    """
    level = car.curr_floor.level
    calls = list(calls) if _has_seat(car) else []
    stops = [p.dst for p in car.passengers] + [p.src for p in calls]
    here = [p for p in calls if p.src == level]

    def has_work(direction: int) -> bool:
        return any((stop - level) * direction > 0 for stop in stops) or any(
            _heading(p) == direction for p in here
        )

    if car.direction != IDLE:
        for direction in (car.direction, -car.direction):
            if has_work(direction):
                return direction
        return IDLE
    if here:
        return _heading(here[0])
    if not stops:
        return IDLE
    nearest = min(stops, key=lambda stop: (abs(stop - level), -stop))
    return UP if nearest > level else DOWN


# ---------------------------------------------------------------------------
# Base problem: full sweep.
# ---------------------------------------------------------------------------

def do_tick_full_sweep(building: Building) -> None:
    """Base problem."""
    car = building.elevator
    _let_off(car)
    _take_on(car, lambda person: True)
    level, top = car.curr_floor.level, building.num_floors - 1
    if top == 0:
        return  # one floor, so there is nowhere to go
    if level == top:
        car.direction = DOWN
    elif level == 0 or car.direction == IDLE:
        car.direction = UP
    _move(car, building)


# ---------------------------------------------------------------------------
# Variant 1: early turn.
# ---------------------------------------------------------------------------

def do_tick_early_turn(building: Building) -> None:
    """Variant 1."""
    car = building.elevator
    _let_off(car)
    _take_on(car, lambda person: True)
    car.direction = _choose_direction(car, _waiting(building))
    _move(car, building)


# ---------------------------------------------------------------------------
# Variants 2 to 4: the direction is chosen before anyone boards.
# ---------------------------------------------------------------------------

def _directional_tick(
    car: Elevator,
    building: Building,
    is_mine: Callable[[Person], bool],
    doors_use_tick: bool = False,
) -> None:
    """One tick of a car that takes only people who go its way."""
    doors_used = _let_off(car)
    car.direction = _choose_direction(car, filter(is_mine, _waiting(building)))
    if _take_on(car, lambda p: is_mine(p) and _heading(p) == car.direction):
        doors_used = True
    if not (doors_use_tick and doors_used):
        _move(car, building)


def do_tick_with_seats(building: Building) -> None:
    """Variant 2."""
    _directional_tick(building.elevator, building, lambda person: True)


def _ticks_to_pickup(car: Elevator, own_calls: list[Person], person: Person) -> int:
    """Estimate when car reaches person, going its way. Seats are ignored."""
    level, goal, heading = car.curr_floor.level, person.src, _heading(person)
    direction = car.direction
    if direction == IDLE:
        return abs(goal - level)
    if (goal - level) * direction >= 0 and heading in (direction, 0):
        return abs(goal - level)  # on the way
    stops = [p.dst for p in car.passengers]
    stops += [stop for p in own_calls for stop in (p.src, p.dst)]
    stops += [level, goal]
    first_turn, second_turn = max(stops), min(stops)
    if direction == DOWN:
        first_turn, second_turn = second_turn, first_turn
    if heading != direction:
        return abs(first_turn - level) + abs(first_turn - goal)
    return (
        abs(first_turn - level)
        + abs(first_turn - second_turn)
        + abs(second_turn - goal)
    )


def _assigned_ids(car: Elevator) -> set[str]:
    """Return the ids of the waiting people that car must pick up.

    The set lives on the car, because a policy gets nothing but the building.
    """
    return vars(car).setdefault("assigned", set())


def do_tick_many_cars(building: Building) -> None:
    """Variant 3."""
    waiting = _waiting(building)
    own_calls = [[p for p in waiting if p.id in _assigned_ids(car)] for car in building.elevators]
    taken = {p.id for calls in own_calls for p in calls}
    for person in waiting:
        if person.id in taken:
            continue

        def cost(index: int) -> tuple[int, int, int]:
            car = building.elevators[index]
            load = len(car.passengers) + len(own_calls[index])
            return _ticks_to_pickup(car, own_calls[index], person), load, index

        best = min(range(len(building.elevators)), key=cost)
        own_calls[best].append(person)

    for car, calls in zip(building.elevators, own_calls):
        assigned = _assigned_ids(car)
        assigned.clear()
        assigned.update(p.id for p in calls)
        _directional_tick(car, building, lambda p, assigned=assigned: p.id in assigned)
        assigned.difference_update(p.id for p in car.passengers)


def do_tick_door_stop(building: Building) -> None:
    """Variant 4."""
    _directional_tick(building.elevator, building, lambda person: True, doors_use_tick=True)


if __name__ == "__main__":
    demo_floors = [Floor(level) for level in range(6)]
    demo_calls = {0: [Person("ann", 1, 3), Person("bob", 3, 0)], 2: [Person("cy", 2, 4)]}
    demo = World(Building([Elevator("A", demo_floors[0])], demo_floors), demo_calls)
    run_simulation(demo, do_tick_early_turn, debug=True, max_ticks=100)
    print("done at tick", demo.tick)
