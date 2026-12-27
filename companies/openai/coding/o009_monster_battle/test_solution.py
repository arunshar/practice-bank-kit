"""Tests for o009. They import only from the module named solution."""

import random
import unittest

from solution import Monster, MonsterType, Team, battle, smart_battle

# Rows are (name, health, attack, type name or None).
TYPE_NAMES = ["FIRE", "WATER", "GRASS", "ELECTRIC"]
DOUBLE = {("FIRE", "GRASS"), ("WATER", "FIRE"), ("GRASS", "WATER"), ("ELECTRIC", "WATER")}
HALF = {("FIRE", "WATER"), ("WATER", "GRASS"), ("GRASS", "FIRE")}


def make_monster(row):
    name, health, attack, kind = row
    if kind is None:
        return Monster(name, health, attack)
    return Monster(name, health, attack, MonsterType[kind])


def make_team(name, rows):
    return Team(name, [make_monster(row) for row in rows])


def reference_damage(attack, kind, other):
    if (kind, other) in DOUBLE:
        return attack + attack
    if (kind, other) in HALF:
        return (attack - attack % 2) // 2
    return attack


def reference_log(name_a, rows_a, name_b, rows_b, smart):
    """A direct simulation that rebuilds the list of living monsters each turn."""
    sides = [[list(row) for row in rows_a], [list(row) for row in rows_b]]
    log = [f"Battle begins: {name_a} vs {name_b}"]
    turn = 0
    while True:
        living = [[row for row in side if row[1] > 0] for side in sides]
        if not living[0] or not living[1]:
            break
        target = living[1 - turn][0]
        hitters = living[turn]
        hits = [reference_damage(row[2], row[3], target[3]) for row in hitters]
        choice = hits.index(max(hits)) if smart else 0
        hitter, damage = hitters[choice], hits[choice]
        target[1] -= damage
        note = ""
        if damage > hitter[2]:
            note = " (Super effective!)"
        if damage < hitter[2]:
            note = " (Not very effective...)"
        end = "is eliminated!" if target[1] <= 0 else f"has {target[1]} HP remaining."
        log.append(f"{hitter[0]} attacks {target[0]} for {damage} damage{note}. {target[0]} {end}")
        turn = 1 - turn
    log.append(f"Battle ends: {name_a if living[0] else name_b} wins!")
    return log


HEROES = [("Dragon", 100, 25, None), ("Griffin", 80, 20, None)]
MONSTERS = [("Goblin", 30, 10, None), ("Orc", 50, 15, None), ("Troll", 70, 12, None)]
ELEMENTS = [
    ("FireDragon", 100, 20, "FIRE"),
    ("ElectricEel", 60, 15, "ELECTRIC"),
    ("GrassGolem", 120, 18, "GRASS"),
]
AQUATICS = [("WaterSerpent", 80, 15, "WATER"), ("WaterSprite", 50, 12, "WATER")]


class PartOneTests(unittest.TestCase):
    def test_source_example_full_log(self):
        log = battle(make_team("Heroes", HEROES), make_team("Monsters", MONSTERS))
        self.assertEqual(
            log,
            [
                "Battle begins: Heroes vs Monsters",
                "Dragon attacks Goblin for 25 damage. Goblin has 5 HP remaining.",
                "Goblin attacks Dragon for 10 damage. Dragon has 90 HP remaining.",
                "Dragon attacks Goblin for 25 damage. Goblin is eliminated!",
                "Orc attacks Dragon for 15 damage. Dragon has 75 HP remaining.",
                "Dragon attacks Orc for 25 damage. Orc has 25 HP remaining.",
                "Orc attacks Dragon for 15 damage. Dragon has 60 HP remaining.",
                "Dragon attacks Orc for 25 damage. Orc is eliminated!",
                "Troll attacks Dragon for 12 damage. Dragon has 48 HP remaining.",
                "Dragon attacks Troll for 25 damage. Troll has 45 HP remaining.",
                "Troll attacks Dragon for 12 damage. Dragon has 36 HP remaining.",
                "Dragon attacks Troll for 25 damage. Troll has 20 HP remaining.",
                "Troll attacks Dragon for 12 damage. Dragon has 24 HP remaining.",
                "Dragon attacks Troll for 25 damage. Troll is eliminated!",
                "Battle ends: Heroes wins!",
            ],
        )

    def test_exact_zero_health_is_eliminated_and_first_team_strikes_first(self):
        log = battle(make_team("L", [("a", 5, 5, None)]), make_team("R", [("b", 5, 5, None)]))
        self.assertEqual(
            log,
            [
                "Battle begins: L vs R",
                "a attacks b for 5 damage. b is eliminated!",
                "Battle ends: L wins!",
            ],
        )

    def test_one_health_left_is_alive(self):
        log = battle(make_team("L", [("a", 4, 5, None)]), make_team("R", [("b", 6, 5, None)]))
        self.assertEqual(log[1], "a attacks b for 5 damage. b has 1 HP remaining.")
        self.assertEqual(log[2], "b attacks a for 5 damage. a is eliminated!")
        self.assertEqual(log[3], "Battle ends: R wins!")

    def test_excess_damage_does_not_carry_over(self):
        right = make_team("R", [("b", 1, 1, None), ("c", 7, 1, None)])
        battle(make_team("L", [("a", 5, 100, None)]), right)
        self.assertEqual([m.health for m in right.monsters], [-99, -93])

    def test_monster_and_team_state(self):
        first, second = Monster("a", 3, 1), Monster("b", 3, 1)
        team = Team("T", [first, second])
        self.assertIs(team.get_first_alive(), first)
        first.take_damage(0)
        self.assertEqual(first.health, 3)
        first.take_damage(3)
        self.assertEqual(first.health, 0)
        self.assertFalse(first.is_alive())
        self.assertIs(team.get_first_alive(), second)
        self.assertFalse(team.is_defeated())
        second.take_damage(4)
        self.assertIsNone(team.get_first_alive())
        self.assertTrue(team.is_defeated())
        self.assertEqual(team.monsters, (first, second))

    def test_health_cannot_be_assigned(self):
        with self.assertRaises(AttributeError):
            Monster("a", 3, 1).health = 10

    def test_team_ignores_later_changes_to_the_input_list(self):
        rows = [Monster("a", 3, 1)]
        team = Team("T", rows)
        rows.clear()
        self.assertFalse(team.is_defeated())


class EdgeAndErrorTests(unittest.TestCase):
    def test_empty_or_defeated_side_loses_without_an_attack(self):
        for run in (battle, smart_battle):
            full = make_team("Full", [("a", 5, 5, None)])
            self.assertEqual(
                run(full, Team("None", [])),
                ["Battle begins: Full vs None", "Battle ends: Full wins!"],
            )
            self.assertEqual(
                run(Team("None", []), full),
                ["Battle begins: None vs Full", "Battle ends: Full wins!"],
            )
            fallen = Monster("x", 1, 1)
            fallen.take_damage(1)
            self.assertEqual(run(Team("Gone", [fallen]), full)[-1], "Battle ends: Full wins!")

    def test_no_living_monster_on_either_side(self):
        for run in (battle, smart_battle):
            with self.assertRaises(ValueError):
                run(Team("A", []), Team("B", []))

    def test_bad_monsters(self):
        for health, attack in [(0, 1), (-1, 1), (1, 0), (1, -5), (1.5, 1), (1, "2"), (True, 1)]:
            with self.subTest(health=health, attack=attack), self.assertRaises(ValueError):
                Monster("a", health, attack)
        with self.assertRaises(ValueError):
            Monster("a", 1, 1, "Fire")

    def test_negative_damage(self):
        monster = Monster("a", 3, 1)
        with self.assertRaises(ValueError):
            monster.take_damage(-1)
        self.assertEqual(monster.health, 3)

    def test_shared_or_repeated_monster(self):
        shared = Monster("a", 3, 1)
        with self.assertRaises(ValueError):
            Team("A", [shared, shared])
        for run in (battle, smart_battle):
            with self.assertRaises(ValueError):
                run(Team("A", [shared]), Team("B", [Monster("b", 1, 1), shared]))

    def test_equal_names_are_separate_monsters(self):
        log = battle(
            make_team("L", [("x", 1, 9, None)]),
            make_team("R", [("x", 100, 1, None), ("x", 1, 1, None)]),
        )
        self.assertEqual(log[-1], "Battle ends: R wins!")


class PartTwoTests(unittest.TestCase):
    def test_source_damage_example(self):
        dragon = Monster("FireDragon", 100, 20, MonsterType.FIRE)
        serpent = Monster("WaterSerpent", 80, 15, MonsterType.WATER)
        self.assertEqual(dragon.calculate_damage(serpent), 10)
        self.assertEqual(serpent.calculate_damage(dragon), 30)

    def test_every_type_pair(self):
        for kind in TYPE_NAMES + [None]:
            for other in TYPE_NAMES + [None]:
                with self.subTest(kind=kind, other=other):
                    hit = make_monster(("a", 1, 10, kind)).calculate_damage(
                        make_monster(("b", 1, 10, other))
                    )
                    expected = 20 if (kind, other) in DOUBLE else 5 if (kind, other) in HALF else 10
                    self.assertEqual(hit, expected)

    def test_half_damage_rounds_down(self):
        water = make_monster(("w", 9, 1, "WATER"))
        for attack, expected in [(1, 0), (2, 1), (3, 1), (4, 2), (5, 2)]:
            with self.subTest(attack=attack):
                self.assertEqual(
                    make_monster(("f", 1, attack, "FIRE")).calculate_damage(water), expected
                )

    def test_large_attack_is_exact(self):
        big = 2 * 10**30 + 3
        hit = make_monster(("f", 1, big, "FIRE")).calculate_damage(make_monster(("w", 1, 1, "WATER")))
        self.assertEqual(hit, 10**30 + 1)

    def test_zero_damage_hit_is_logged_and_the_battle_still_ends(self):
        for run in (battle, smart_battle):
            log = run(make_team("L", [("f", 3, 1, "FIRE")]), make_team("R", [("w", 3, 1, "WATER")]))
            self.assertEqual(
                log,
                [
                    "Battle begins: L vs R",
                    "f attacks w for 0 damage (Not very effective...). w has 3 HP remaining.",
                    "w attacks f for 2 damage (Super effective!). f has 1 HP remaining.",
                    "f attacks w for 0 damage (Not very effective...). w has 3 HP remaining.",
                    "w attacks f for 2 damage (Super effective!). f is eliminated!",
                    "Battle ends: R wins!",
                ],
            )

    def test_source_basic_battle(self):
        rows_a, rows_b = [("A", 50, 30, "FIRE")], [("B", 100, 10, "WATER")]
        expected = [
            "Battle begins: TeamA vs TeamB",
            "A attacks B for 15 damage (Not very effective...). B has 85 HP remaining.",
            "B attacks A for 20 damage (Super effective!). A has 30 HP remaining.",
            "A attacks B for 15 damage (Not very effective...). B has 70 HP remaining.",
            "B attacks A for 20 damage (Super effective!). A has 10 HP remaining.",
            "A attacks B for 15 damage (Not very effective...). B has 55 HP remaining.",
            "B attacks A for 20 damage (Super effective!). A is eliminated!",
            "Battle ends: TeamB wins!",
        ]
        for run in (battle, smart_battle):
            self.assertEqual(run(make_team("TeamA", rows_a), make_team("TeamB", rows_b)), expected)

    def test_attack_order_ignores_types(self):
        log = battle(make_team("Elements", ELEMENTS), make_team("Aquatics", AQUATICS))
        self.assertTrue(log[1].startswith("FireDragon attacks WaterSerpent for 10 damage"))


class PartThreeTests(unittest.TestCase):
    def test_source_smart_test(self):
        log = smart_battle(
            make_team("A", [("Fire", 50, 20, "FIRE"), ("Electric", 50, 15, "ELECTRIC")]),
            make_team("B", [("Water", 100, 10, "WATER")]),
        )
        self.assertIn("Electric attacks Water", log[1])

    def test_source_choice_between_two(self):
        team = make_team("A", ELEMENTS[:2])
        self.assertEqual(team.get_best_attacker(make_monster(AQUATICS[0])).name, "ElectricEel")

    def test_source_full_setup(self):
        # GrassGolem deals 18 * 2 = 36, which is more than ElectricEel's 30.
        log = smart_battle(make_team("Elements", ELEMENTS), make_team("Aquatics", AQUATICS))
        self.assertEqual(
            log,
            [
                "Battle begins: Elements vs Aquatics",
                "GrassGolem attacks WaterSerpent for 36 damage (Super effective!). WaterSerpent has 44 HP remaining.",
                "WaterSerpent attacks FireDragon for 30 damage (Super effective!). FireDragon has 70 HP remaining.",
                "GrassGolem attacks WaterSerpent for 36 damage (Super effective!). WaterSerpent has 8 HP remaining.",
                "WaterSerpent attacks FireDragon for 30 damage (Super effective!). FireDragon has 40 HP remaining.",
                "GrassGolem attacks WaterSerpent for 36 damage (Super effective!). WaterSerpent is eliminated!",
                "WaterSprite attacks FireDragon for 24 damage (Super effective!). FireDragon has 16 HP remaining.",
                "GrassGolem attacks WaterSprite for 36 damage (Super effective!). WaterSprite has 14 HP remaining.",
                "WaterSprite attacks FireDragon for 24 damage (Super effective!). FireDragon is eliminated!",
                "GrassGolem attacks WaterSprite for 36 damage (Super effective!). WaterSprite is eliminated!",
                "Battle ends: Elements wins!",
            ],
        )

    def test_tie_goes_to_the_earlier_monster(self):
        team = make_team(
            "A", [("w", 5, 9, "FIRE"), ("x", 5, 20, None), ("y", 5, 10, "GRASS"), ("z", 5, 20, None)]
        )
        water = make_monster(("t", 5, 1, "WATER"))
        self.assertEqual(team.get_best_attacker(water).name, "x")

    def test_best_attacker_after_deaths_in_any_order(self):
        rng = random.Random(9)
        for _ in range(200):
            rows = [
                (str(i), 1, rng.randint(1, 6), rng.choice(TYPE_NAMES + [None]))
                for i in range(rng.randint(1, 6))
            ]
            team = make_team("A", rows)
            order = list(range(len(rows)))
            rng.shuffle(order)
            living = set(order)
            for gone in order + [None]:
                for kind in TYPE_NAMES + [None]:
                    best = team.get_best_attacker(make_monster(("t", 1, 1, kind)))
                    if not living:
                        self.assertIsNone(best)
                        continue
                    want = min(
                        living, key=lambda i: (-reference_damage(rows[i][2], rows[i][3], kind), i)
                    )
                    self.assertIs(best, team.monsters[want])
                first = team.get_first_alive()
                self.assertEqual(first and first.name, str(min(living)) if living else None)
                if gone is not None:
                    team.monsters[gone].take_damage(1)
                    living.remove(gone)


class RandomizedTests(unittest.TestCase):
    def test_against_direct_simulation(self):
        rng = random.Random(20261226)
        for _ in range(1500):
            sides = []
            for prefix in "ab":
                sides.append(
                    [
                        (
                            f"{prefix}{i}",
                            rng.randint(1, 15),
                            rng.randint(1, 8),
                            rng.choice(TYPE_NAMES + [None]),
                        )
                        for i in range(rng.randint(1, 5))
                    ]
                )
            for run, smart in ((battle, False), (smart_battle, True)):
                self.assertEqual(
                    run(make_team("A", sides[0]), make_team("B", sides[1])),
                    reference_log("A", sides[0], "B", sides[1], smart),
                )

    def test_long_battles_that_open_with_zero_damage(self):
        # Attacks of 1 at half strength deal 0, so this mix has many wasted turns.
        rng = random.Random(3)
        for _ in range(300):
            sides = [
                [(f"{p}{i}", rng.randint(1, 6), 1, rng.choice(TYPE_NAMES)) for i in range(rng.randint(1, 5))]
                for p in "ab"
            ]
            total = sum(row[1] for side in sides for row in side)
            for run, smart in ((battle, False), (smart_battle, True)):
                log = run(make_team("A", sides[0]), make_team("B", sides[1]))
                self.assertEqual(log, reference_log("A", sides[0], "B", sides[1], smart))
                self.assertLessEqual(len(log) - 2, 2 * total)

    def test_second_battle_uses_the_damaged_monsters(self):
        winner = make_team("A", [("a", 9, 5, None), ("b", 9, 5, None)])
        smart_battle(winner, make_team("B", [("x", 6, 9, None)]))
        self.assertEqual([m.health for m in winner.monsters], [0, 9])
        log = smart_battle(winner, make_team("C", [("y", 5, 1, None)]))
        self.assertEqual(log[1], "b attacks y for 5 damage. y is eliminated!")

    def test_many_monsters(self):
        size = 20000
        rows = [("m", 1, 1 + i % 7, TYPE_NAMES[i % 4]) for i in range(size)]
        for run in (battle, smart_battle):
            log = run(make_team("A", rows), make_team("B", rows))
            # Each hit eliminates one monster and team A hits first.
            self.assertEqual(len(log), 2 * size + 1)
            self.assertEqual(log[-1], "Battle ends: A wins!")


if __name__ == "__main__":
    unittest.main()
