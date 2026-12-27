"""Turn-based battle simulation between two teams of monsters.

Supports plain battles, elemental damage multipliers, and a smart mode in
which the attacking team always sends its hardest hitter.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from enum import Enum


class MonsterType(Enum):
    """The element of a monster."""

    FIRE = "Fire"
    WATER = "Water"
    GRASS = "Grass"
    ELECTRIC = "Electric"


# Attacker type -> target types that take double or half damage.
STRONG_AGAINST: dict[MonsterType, frozenset[MonsterType]] = {
    MonsterType.FIRE: frozenset({MonsterType.GRASS}),
    MonsterType.WATER: frozenset({MonsterType.FIRE}),
    MonsterType.GRASS: frozenset({MonsterType.WATER}),
    MonsterType.ELECTRIC: frozenset({MonsterType.WATER}),
}
WEAK_AGAINST: dict[MonsterType, frozenset[MonsterType]] = {
    MonsterType.FIRE: frozenset({MonsterType.WATER}),
    MonsterType.WATER: frozenset({MonsterType.GRASS}),
    MonsterType.GRASS: frozenset({MonsterType.FIRE}),
    MonsterType.ELECTRIC: frozenset(),
}


def _check_int(value: object, minimum: int, field: str) -> None:
    """Raise ValueError unless value is an integer of at least minimum."""
    if type(value) is not int or value < minimum:
        raise ValueError(f"{field} must be an integer >= {minimum}, got {value!r}")


class Monster:
    """A fighter with a name, health, attack power and an optional type."""

    def __init__(
        self,
        name: str,
        health: int,
        attack: int,
        monster_type: MonsterType | None = None,
    ) -> None:
        _check_int(health, 1, "health")
        _check_int(attack, 1, "attack")
        if monster_type is not None and not isinstance(monster_type, MonsterType):
            raise ValueError(f"unknown monster type: {monster_type!r}")
        self._name = name
        self._health = health
        self._attack = attack
        self._monster_type = monster_type

    @property
    def name(self) -> str:
        """The monster's name."""
        return self._name

    @property
    def health(self) -> int:
        """The current health, which can drop below zero."""
        return self._health

    @property
    def attack(self) -> int:
        """The base attack power."""
        return self._attack

    @property
    def monster_type(self) -> MonsterType | None:
        """The monster's element, or None if it has none."""
        return self._monster_type

    def is_alive(self) -> bool:
        """Return True while the monster has health left."""
        return self._health > 0

    def take_damage(self, damage: int) -> None:
        """Reduce health by damage."""
        _check_int(damage, 0, "damage")
        self._health -= damage

    def calculate_damage(self, defender: Monster) -> int:
        """Return the damage dealt to defender, rounded down."""
        if self._monster_type is None or defender.monster_type is None:
            return self._attack
        if defender.monster_type in STRONG_AGAINST[self._monster_type]:
            return self._attack * 2
        if defender.monster_type in WEAK_AGAINST[self._monster_type]:
            return self._attack // 2
        return self._attack


class Team:
    """A named, ordered group of monsters."""

    def __init__(self, name: str, monsters: Iterable[Monster]) -> None:
        self._name = name
        self._monsters = tuple(monsters)
        if len({id(m) for m in self._monsters}) != len(self._monsters):
            raise ValueError("the same monster cannot join a team twice")
        self._first_alive = 0
        self._rankings: dict[MonsterType | None, list[Monster]] = {}
        self._best_alive = 0

    @property
    def name(self) -> str:
        """The team's name."""
        return self._name

    @property
    def monsters(self) -> tuple[Monster, ...]:
        """All monsters in team order, including eliminated ones."""
        return self._monsters

    def get_first_alive(self) -> Monster | None:
        """Return the first living monster, or None if the team is defeated."""
        while self._first_alive < len(self._monsters):
            monster = self._monsters[self._first_alive]
            if monster.is_alive():
                return monster
            self._first_alive += 1
        return None

    def is_defeated(self) -> bool:
        """Return True when no monster is left alive."""
        return self.get_first_alive() is None

    def get_best_attacker(self, defender: Monster) -> Monster | None:
        """Return the living monster that deals the most damage to defender.

        Damage depends on the defender only through its type, so the team is
        ranked once per defender type and eliminated monsters are skipped.
        """
        ranking = self._rankings.get(defender.monster_type)
        if ranking is None:
            ranking = sorted(self._monsters, key=lambda m: m.calculate_damage(defender))
            ranking.reverse()
            self._rankings[defender.monster_type] = ranking
        while self._best_alive < len(ranking):
            monster = ranking[self._best_alive]
            if monster.is_alive():
                return monster
            self._best_alive += 1
        return None


AttackerRule = Callable[[Team, Monster], "Monster | None"]


def battle(team_a: Team, team_b: Team) -> list[str]:
    """Fight with the first living monster attacking and return the log."""
    return _simulate(team_a, team_b, lambda team, _target: team.get_first_alive())


def smart_battle(team_a: Team, team_b: Team) -> list[str]:
    """Fight with the strongest available attacker and return the log."""
    return _simulate(team_a, team_b, Team.get_best_attacker)


def _simulate(team_a: Team, team_b: Team, pick_attacker: AttackerRule) -> list[str]:
    """Alternate single attacks until one team is defeated."""
    if {id(m) for m in team_a.monsters} & {id(m) for m in team_b.monsters}:
        raise ValueError("a monster cannot fight for both teams")
    if not team_a.monsters and not team_b.monsters:
        raise ValueError("a battle needs at least one living monster")

    log = [f"Battle begins: {team_a.name} vs {team_b.name}"]
    attackers, defenders = team_a, team_b
    while not team_a.is_defeated() and not team_b.is_defeated():
        target = defenders.get_first_alive()
        attacker = pick_attacker(attackers, target)
        damage = attacker.calculate_damage(target)
        target.take_damage(damage)
        log.append(_format_attack(attacker, target, damage))
        attackers, defenders = defenders, attackers

    winner = team_a if team_b.is_defeated() else team_b
    log.append(f"Battle ends: {winner.name} wins!")
    return log


def _format_attack(attacker: Monster, target: Monster, damage: int) -> str:
    """Describe an attack after its damage has been applied."""
    if damage > attacker.attack:
        note = " (Super effective!)"
    elif damage < attacker.attack:
        note = " (Not very effective...)"
    else:
        note = ""
    if target.is_alive():
        result = f"{target.name} has {target.health} HP remaining."
    else:
        result = f"{target.name} is eliminated!"
    return f"{attacker.name} attacks {target.name} for {damage} damage{note}. {result}"
