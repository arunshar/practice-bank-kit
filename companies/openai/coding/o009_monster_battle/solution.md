# o009: Solution

**Clarifying questions:**

- Does the turn pass after each attack or after each full round? It passes after each attack.
- How does half damage round? The prompt does not say. I round down and state that choice.
- Does extra damage carry over to the next monster? No.
- Which log text do you expect, and will tests compare it exactly? I ask for one sample line of each kind.
- May the battle change the monsters that I receive? Yes here, and I say so in the docstring.
- What happens if a team is empty? The other team wins, and two empty teams are an error.
- In Part 3, does the team choose its attacker or its target? It chooses the attacker. The part's title mentions targeting, so this question is worth asking.

**Brute force:** Simulate the rules directly. On each turn, scan the defending team for its first living monster. Then scan the attacking team for its first living monster, or for its strongest one in Part 3. With $n$ monsters in total and $k$ attacks, this takes $O(kn)$ time. It is a good first version in an interview, because it is short and easy to check.

**Optimal approach:** The key insight is that nothing heals, so a dead monster never matters again. Each scan can therefore continue from where the last one stopped.

1. `Monster` owns its health, and only `take_damage` lowers it. `calculate_damage` looks up the type pair in a table.
2. `Team` keeps a position called `_front`. Every monster before it is dead. `get_first_alive` moves the position past dead monsters and returns the monster there.
3. For Part 3, damage depends on the target only through the target's type. The first time a type appears as a target, the team sorts its monsters by the damage that they deal to that type, strongest first. The sort is stable, so equal monsters keep their team order, and this gives the required tie rule.
4. Each sorted list has its own position that skips dead monsters. The monster at that position is the best living attacker.
5. One private loop, `_run_battle`, takes the attacker rule as a function. `battle` passes the first living monster, and `smart_battle` passes the best attacker.

The table stores multipliers in half units, so 4 means 2, 2 means 1, and 1 means 0.5. The damage is `attack * halves // 2`. This keeps the math in exact integers even when the attack is too large for a float.

**Why it is optimal:** The log has one line per attack plus two more, so writing it takes $\Omega(k)$ time. Skipping dead monsters costs $O(n)$ over the whole battle for each list, because a position only moves forward. Parts 1 and 2 therefore take $O(n + k)$, and every program that validates each monster and writes this log needs that much.

Part 3 adds a sort for each target type that appears. That $O(n \log n)$ term is not proven necessary. In a battle, monsters die from the front of the list, so a table of the best attacker in each suffix would take $O(n)$ per type. I keep the sort because `get_best_attacker` then stays correct when a caller hurts monsters in any order.

The battle also ends. In this chart, every 0.5 pair has a 2 in the opposite direction. Suppose an attack deals 0. Then the attacking team's front monster also deals 0 to the target, since in Part 3 nobody on the team does better. So that front monster has an attack of 1 and is weak against the target. On the next turn, the target can hit that front monster for at least 2. So at least one of any two attacks in a row lowers the total health of the living monsters. The last attack eliminates a monster, so it lowers the total as well. With a starting total of $H$, this gives $k \le 2H$.

**Complexity:** Let $t$ be the number of different target types, which is at most 5 when `None` is counted.

| Part | Time | Extra space besides the log |
|---|---|---|
| 1 and 2 | $O(n + k)$ | $O(n)$ |
| 3 | $O(t\,n \log n + k)$ | $O(t\,n)$ |

The $O(n)$ space in Parts 1 and 2 comes from the tuple and from the check for shared monsters.

**Variants:** The source reports none beyond the three parts.

- **Part 1:** Use `battle` with monsters that have no type.
- **Part 2:** Use `battle` with typed monsters.
- **Part 3:** Use `smart_battle`.

**A source example that looks wrong:** In the full Part 3 setup, a source comment says that ElectricEel attacks WaterSerpent for 30. The team also has GrassGolem, which has attack 18 and is Grass. Grass against Water has a multiplier of 2, so the golem deals 36, and 36 is more than 30. The source's own rule and its own code both pick GrassGolem. The comment is right only for the smaller example without the golem. The code here follows the rule, and a test checks the full log.

**Design principles:** The source names four, and each one has a place in this code.

- **Encapsulation:** Health is read-only from outside, and only `take_damage` changes it.
- **Single responsibility:** `Monster` holds its own state, `Team` answers questions about the group, and the battle function owns the turns.
- **Open to extension, closed to change:** A new type adds rows to the table, and no method changes.
- **Separate concerns:** The rules of the fight stay outside the definition of a monster.

**Follow-ups:**

1. **New types or a loaded chart:** A new type needs one enum member and its rows in the table. No method changes. For a loaded chart, I would build a `TypeChart` object with a `multiplier(attacker, defender)` method, check every row on load, and pass the object into the battle. `calculate_damage` would then take the chart as an argument. A chart with multipliers such as 1.25 would need `Fraction` values or a larger common denominator than 2.
2. **Endless battles:** This chart cannot cause one, as shown above. A new chart could, if two types were each weak against the other. Two monsters with an attack of 1 would then trade hits of 0 forever. The simplest fix is a minimum damage of 1. Another fix is to stop when two attacks in a row deal 0 damage and call it a draw. No health changed in those two turns, so the same two attacks would repeat.
3. **Another attacker rule:** The rule is a function that takes the team and the target and returns a living monster. A new rule, such as the monster with the least health, is a new function passed to `_run_battle`. If callers need their own rules, I would make that parameter public and check that the returned monster is alive and on the team.
4. **Large teams:** Direct scans can cost $O(kn)$. With 100,000 monsters on each side and one hit per monster, that is on the order of $10^{10}$ steps. The moving positions reduce the scan cost to $O(n)$ in total for each list. The log then becomes the largest cost, so I would yield lines one at a time to avoid holding them all in memory.
5. **Structured events:** I would have the loop yield small records, such as an attack with the attacker, target, damage and remaining health. A separate formatter would turn each record into text. Tests could then compare data, and a live display could read the same stream.
6. **Healing:** Healing a living monster changes nothing here, because the positions depend only on who is alive. Reviving a dead monster breaks the rule that positions only move forward. I would then keep the living positions in a heap and add a monster again when it revives. Each update would cost $O(\log n)$. With revival, I would also need a turn limit, because the battle might not end.

**Pitfalls:**

- **Wrong side chosen in Part 3:** The team picks its attacker, and the target stays the first living monster.
- **Tie rule:** Compare with `>` when you scan from the front. Using `>=` picks the last monster of a tie. `sorted(..., reverse=True)` keeps equal items in their original order, so it is safe.
- **Switching turns on elimination:** The turn passes after every attack, even when the target dies.
- **Winner check:** Only the target can die on a turn, so a draw cannot happen once both teams start with a living monster.
- **Keys by name:** Names can repeat, so do not use them as dictionary keys for monsters.
- **Reused monsters:** A second battle with the same objects starts with damaged monsters.
- **Stored attacker:** Do not keep a best attacker for the wrong target type. The choice must change when a target of a new type steps up.

**How to say it in the interview:**

1. "I will confirm the turn rule, the rounding rule and the exact log text first."
2. "`Monster` owns health and damage, `Team` answers who is alive, and one battle function owns the turns and the log."
3. "I will write Part 1 with simple scans, run the Heroes example, and check a monster that lands on exactly 0."
4. "For Part 2, I move damage into `calculate_damage` with a table of type pairs. The loop changes by one line, plus a note in the log."
5. "For Part 3, only the choice of attacker changes, so I pass that rule into the same loop. I keep the earliest monster on a tie."
6. "The simple version costs $O(kn)$. Since dead monsters stay dead, I can keep a moving position and one sorted list per target type, which removes the repeated scans. I would also mention that this chart cannot cause an endless battle, but a new chart could."
