# o009: Monster team battle simulation in three parts

**Kind:** coding (topic arrays, hashing and prefix sums). **Roles:** SWE. **Level:** not tagged. **Round:** phone screen and onsite coding. **Reported month:** Aug 2026. **Mentions:** 11 linked discussions, and 2 in the trend count for Aug to Oct 2026. **Source:** a reported OpenAI interview (Aug 2026).

The full question page was available for this entry.

## Problem

Write an object-oriented simulation of a fight between two teams of monsters. The interviewer looks at how you divide the work between classes, and at how easily your code accepts the next part. The parts arrive one at a time, so finish a clean and correct version of each part before you go on.

### Part 1: Basic battle

A monster has a name, a health value and an attack power. A team has a name and an ordered list of monsters. The fight follows these rules:

- Team A makes the first attack. After every single attack, the turn passes to the other team.
- The attacker is the first living monster of the team whose turn it is. The target is the first living monster of the other team.
- The target loses health equal to the attacker's attack power. The attacker loses nothing.
- A monster whose health is 0 or lower is eliminated.
- The fight stops when one team has no living monster left.

Return a log that shows the start, every attack with its damage, every elimination and the winner.

Write this interface:

- `Monster(name, health, attack)` with `is_alive() -> bool` and `take_damage(damage) -> None`
- `Team(name, monsters)` with `get_first_alive() -> Monster | None` and `is_defeated() -> bool`
- `battle(team_a, team_b) -> list[str]`

### Part 2: Monster types

Each monster also gets a type, passed as a fourth argument `monster_type`. `MonsterType` is an enum with the members `FIRE`, `WATER`, `GRASS` and `ELECTRIC`. The attacker's type and the target's type set a multiplier on the damage:

| Attacker | Target | Multiplier |
|---|---|---|
| Fire | Grass | 2 |
| Fire | Water | 0.5 |
| Water | Fire | 2 |
| Water | Grass | 0.5 |
| Grass | Water | 2 |
| Grass | Fire | 0.5 |
| Electric | Water | 2 |
| any other pair | | 1 |

Add `Monster.calculate_damage(defender) -> int`. The rule for who attacks and who is hit does not change.

### Part 3: A smarter attacking team

The target is still the first living monster of the defending team. The attacking team now looks at all its living monsters and sends the one that deals the most damage to that target. If several monsters deal the same damage, the earliest one in the team list attacks.

Add `Team.get_best_attacker(defender) -> Monster | None` and `smart_battle(team_a, team_b) -> list[str]`.

## Examples

**Example 1 (Part 1, input and quoted log lines from the source):** Team "Heroes" is Dragon (health 100, attack 25) and Griffin (80, 20). Team "Monsters" is Goblin (30, 10), Orc (50, 15) and Troll (70, 12). The source shows the first four lines and the last line. The lines between them were worked out for this bank.

```text
Battle begins: Heroes vs Monsters
Dragon attacks Goblin for 25 damage. Goblin has 5 HP remaining.
Goblin attacks Dragon for 10 damage. Dragon has 90 HP remaining.
Dragon attacks Goblin for 25 damage. Goblin is eliminated!
Orc attacks Dragon for 15 damage. Dragon has 75 HP remaining.
Dragon attacks Orc for 25 damage. Orc has 25 HP remaining.
Orc attacks Dragon for 15 damage. Dragon has 60 HP remaining.
Dragon attacks Orc for 25 damage. Orc is eliminated!
Troll attacks Dragon for 12 damage. Dragon has 48 HP remaining.
Dragon attacks Troll for 25 damage. Troll has 45 HP remaining.
Troll attacks Dragon for 12 damage. Dragon has 36 HP remaining.
Dragon attacks Troll for 25 damage. Troll has 20 HP remaining.
Troll attacks Dragon for 12 damage. Dragon has 24 HP remaining.
Dragon attacks Troll for 25 damage. Troll is eliminated!
Battle ends: Heroes wins!
```

**Example 2 (Part 2, source):** FireDragon (100, 20, FIRE) deals 10 to WaterSerpent (80, 15, WATER). WaterSerpent deals 30 to FireDragon.

**Example 3 (Part 2, setup and damage from the source):** Team "TeamA" is A (50, 30, FIRE), and team "TeamB" is B (100, 10, WATER). A deals 15 and B deals 20. The log line format with a type note comes from the source's reference code. The first two attacks give these lines, and TeamB wins the fight (worked out for this bank):

```text
A attacks B for 15 damage (Not very effective...). B has 85 HP remaining.
B attacks A for 20 damage (Super effective!). A has 30 HP remaining.
```

**Example 4 (Part 3, source):** FireDragon (attack 20, FIRE) and ElectricEel (attack 15, ELECTRIC) face WaterSerpent (WATER). The dragon would deal 10 and the eel would deal 30, so the eel attacks.

**Example 5 (Part 3, source):** Team "A" is Fire (50, 20, FIRE) and Electric (50, 15, ELECTRIC). Team "B" is Water (100, 10, WATER). The second log entry, `log[1]`, contains `Electric attacks Water`.

**Example 6 (Part 3, setup from the source, answer corrected here):** Team "Elements" is FireDragon (100, 20, FIRE), ElectricEel (60, 15, ELECTRIC) and GrassGolem (120, 18, GRASS). Team "Aquatics" is WaterSerpent (80, 15, WATER) and WaterSprite (50, 12, WATER). GrassGolem opens the fight and deals 36 to WaterSerpent, and Elements wins. The source comment says that ElectricEel attacks with 30, which breaks the source's own rule. The solution notes explain this.

## Constraints

- Health and attack are positive integers. The source gives no upper limits, and it gives no limit on team size.
- The four types and the table above are the whole type chart.
- The source gives no time limit for the program.
- A log line for an attack has the form `<attacker> attacks <target> for <damage> damage<note>. <result>`.
- The result is `<target> has <health> HP remaining.` or `<target> is eliminated!`.
- The note is ` (Super effective!)` when the damage is above the attacker's attack power. It is ` (Not very effective...)` when the damage is below it. Otherwise it is empty.

## Variants

The source reports no variants beyond the three parts.

## Follow-ups

The source reports no follow-up questions. These were added for this bank as practice:

1. How would you add a new type, such as Ice, or a type chart that is loaded from a file?
2. Can a battle run forever? What would have to change for that to happen?
3. How would you add a third way of choosing the attacker without touching the battle loop?
4. How do you keep the simulation fast when each team has 100,000 monsters?
5. Suppose the caller wants structured events or a live display. How would you change the output?
6. How would healing change your design?

## Assumptions

1. **Rounding:** The prompt does not say how to round. The source's reference code cuts off the fraction, so damage rounds down here. An attack of 1 at 0.5 deals 0, and the log still records that hit.
2. **Two entry points:** The source replaces `battle` in Part 3. This bank keeps `battle` for Parts 1 and 2 and adds `smart_battle` for Part 3, so both rules can be tested.
3. **Monsters without a type:** `monster_type` is optional and defaults to `None`. A `None` on either side gives a multiplier of 1, so Part 1 code still runs.
4. **Health at the end:** Health may go below 0. Extra damage does not carry over to the next monster. A monster at exactly 0 is eliminated.
5. **State changes:** A battle changes the monsters that it receives. Build new monsters to run it again.
6. **A team with no living monster at the start:** The other team wins with no attacks, so the log has two lines. If neither team has a living monster, both battle functions raise `ValueError`.
7. **Bad input:** Health and attack must be integers of at least 1, and `True` does not count as an integer. Damage passed to `take_damage` must be an integer of at least 0. A type must be a `MonsterType` or `None`. Any other value raises `ValueError`.
8. **Repeated monsters:** Two monsters may have the same name. The same monster object may not appear twice in one team or in both teams, and that raises `ValueError`.
9. **No healing:** Health never goes up, so an eliminated monster stays eliminated.
10. **Read-only state:** `name`, `health`, `attack` and `monster_type` can be read but not assigned. `Team.name` and `Team.monsters` can also be read, and `monsters` is a tuple.
