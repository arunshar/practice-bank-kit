"""o009: a turn-based battle between two teams of monsters, in three parts."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from enum import Enum


class MonsterType(Enum):
    """The element of a monster."""

    FIRE = "Fire"
    WATER = "Water"
    GRASS = "Grass"
    ELECTRIC = "Electric"


# Multipliers are stored in half units (4 is 2x, 2 is 1x, 1 is 0.5x), so all
# damage math stays in exact integers. A pair that is missing here is neutral.
_NEUTRAL_HALVES = 2
_MULTIPLIER_HALVES: dict[tuple[MonsterType, MonsterType], int] = {
    (MonsterType.FIRE, MonsterType.GRASS): 4,
    (MonsterType.FIRE, MonsterType.WATER): 1,
    (MonsterType.WATER, MonsterType.FIRE): 4,
    (MonsterType.WATER, MonsterType.GRASS): 1,
    (MonsterType.GRASS, MonsterType.WATER): 4,
    (MonsterType.GRASS, MonsterType.FIRE): 1,
    (MonsterType.ELECTRIC, MonsterType.WATER): 4,
}


def _require_int(value: object, minimum: int, label: str) -> None:
    """Raise ValueError unless value is a real int that is at least minimum."""
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{label} must be an integer of at least {minimum}")


class Monster:
    """A monster with a name, health, attack power and an optional type."""

    def __init__(
        self,
        name: str,
        health: int,
        attack: int,
        monster_type: MonsterType | None = None,
    ) -> None:
        """Create a monster. Raise ValueError for a bad health, attack or type."""
        _require_int(health, 1, "health")
        _require_int(attack, 1, "attack")
        if monster_type is not None and not isinstance(monster_type, MonsterType):
            raise ValueError("monster_type must be a MonsterType or None")
        self._name = name
        self._health = health
        self._attack = attack
        self._monster_type = monster_type

    @property
    def name(self) -> str:
        """Return the name."""
        return self._name

    @property
    def health(self) -> int:
        """Return the current health, which may be 0 or negative."""
        return self._health

    @property
    def attack(self) -> int:
        """Return the base attack power."""
        return self._attack

    @property
    def monster_type(self) -> MonsterType | None:
        """Return the type, or None for a monster without one."""
        return self._monster_type

    def is_alive(self) -> bool:
        """Return True if health is above 0."""
        return self._health > 0

    def take_damage(self, damage: int) -> None:
        """Lower health by damage. Raise ValueError if damage is negative."""
        _require_int(damage, 0, "damage")
        self._health -= damage

    def calculate_damage(self, defender: Monster) -> int:
        """Return the damage that one hit on defender deals, rounded down."""
        halves = _NEUTRAL_HALVES
        if self._monster_type is not None and defender.monster_type is not None:
            pair = (self._monster_type, defender.monster_type)
            halves = _MULTIPLIER_HALVES.get(pair, _NEUTRAL_HALVES)
        # Rounds down, so an attack of 1 at half strength deals 0.
        return self._attack * halves // 2


class Team:
    """A named, ordered group of monsters."""

    def __init__(self, name: str, monsters: Iterable[Monster]) -> None:
        """Create a team. Raise ValueError if one monster object appears twice."""
        self._name = name
        self._monsters = tuple(monsters)
        if len({id(monster) for monster in self._monsters}) != len(self._monsters):
            raise ValueError("a monster can appear only once in a team")
        # Every monster before this position is dead. Nothing heals, so the
        # position only moves forward.
        self._front = 0
        # For each defender type: our monsters from strongest hit to weakest,
        # and the position of the first one that may still be alive.
        self._ranked: dict[MonsterType | None, tuple[Monster, ...]] = {}
        self._ranked_front: dict[MonsterType | None, int] = {}

    @property
    def name(self) -> str:
        """Return the name."""
        return self._name

    @property
    def monsters(self) -> tuple[Monster, ...]:
        """Return all monsters, alive or not, in team order."""
        return self._monsters

    def get_first_alive(self) -> Monster | None:
        """Return the first living monster, or None if there is none."""
        self._front = _skip_dead(self._monsters, self._front)
        if self._front == len(self._monsters):
            return None
        return self._monsters[self._front]

    def get_best_attacker(self, defender: Monster) -> Monster | None:
        """Return the living monster that deals the most damage to defender.

        On a tie, return the one that comes first in the team. Return None if
        no monster is alive.
        """
        kind = defender.monster_type
        if kind not in self._ranked:
            # sorted() is stable even with reverse=True, so ties keep team order.
            self._ranked[kind] = tuple(
                sorted(
                    self._monsters,
                    key=lambda monster: monster.calculate_damage(defender),
                    reverse=True,
                )
            )
            self._ranked_front[kind] = 0
        ranked = self._ranked[kind]
        front = _skip_dead(ranked, self._ranked_front[kind])
        self._ranked_front[kind] = front
        return None if front == len(ranked) else ranked[front]

    def is_defeated(self) -> bool:
        """Return True if no monster is alive."""
        return self.get_first_alive() is None


def _skip_dead(monsters: tuple[Monster, ...], position: int) -> int:
    """Return the first position at or after position that holds a living monster."""
    while position < len(monsters) and not monsters[position].is_alive():
        position += 1
    return position


def battle(team_a: Team, team_b: Team) -> list[str]:
    """Run the battle of Parts 1 and 2 and return its log.

    The first living monster of the attacking team attacks. Raise ValueError
    if the teams share a monster or if neither team has a living monster.
    """
    return _run_battle(team_a, team_b, lambda team, defender: team.get_first_alive())


def smart_battle(team_a: Team, team_b: Team) -> list[str]:
    """Run the battle of Part 3 and return its log.

    The living monster that deals the most damage to the defender attacks.
    Raise ValueError in the same cases as battle.
    """
    return _run_battle(
        team_a, team_b, lambda team, defender: team.get_best_attacker(defender)
    )


def _run_battle(
    team_a: Team,
    team_b: Team,
    choose_attacker: Callable[[Team, Monster], Monster | None],
) -> list[str]:
    """Run one battle. The attacker rule is the only part that varies."""
    ids_a = {id(monster) for monster in team_a.monsters}
    if any(id(monster) in ids_a for monster in team_b.monsters):
        raise ValueError("the two teams must not share a monster")
    if team_a.is_defeated() and team_b.is_defeated():
        raise ValueError("at least one team needs a living monster")

    log = [f"Battle begins: {team_a.name} vs {team_b.name}"]
    attacking, defending = team_a, team_b
    while not attacking.is_defeated():
        defender = defending.get_first_alive()
        if defender is None:
            break
        attacker = choose_attacker(attacking, defender)
        assert attacker is not None  # the attacking team is not defeated
        damage = attacker.calculate_damage(defender)
        defender.take_damage(damage)
        log.append(_describe_attack(attacker, defender, damage))
        attacking, defending = defending, attacking

    winner = team_a if team_b.is_defeated() else team_b
    log.append(f"Battle ends: {winner.name} wins!")
    return log


def _describe_attack(attacker: Monster, defender: Monster, damage: int) -> str:
    """Return the log line for a hit that has already been applied."""
    note = ""
    if damage > attacker.attack:
        note = " (Super effective!)"
    elif damage < attacker.attack:
        note = " (Not very effective...)"
    if defender.is_alive():
        result = f"{defender.name} has {defender.health} HP remaining."
    else:
        result = f"{defender.name} is eliminated!"
    return f"{attacker.name} attacks {defender.name} for {damage} damage{note}. {result}"
