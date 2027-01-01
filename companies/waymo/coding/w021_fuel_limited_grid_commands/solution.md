# Solution for w021

**Clarifying questions:**

- Does refuel work only on a station cell, and what does it do elsewhere? I assume that it does nothing elsewhere.
- Can a station be used more than once, and does the tank have a cap? I assume reuse and no cap.
- Is the goal any cell of the last column? I assume that it is.
- Does the drive end as soon as the vehicle arrives, even in the middle of a cycle? I assume that it does.
- What should I return when no program works? I return `None`.
- How big is the grid? The size decides whether the fuel limit can matter.

**Brute force:** There are $5^{10} = 9{,}765{,}625$ programs. Simulate each one until it arrives or fails. Let $n$ be the memory size and let $g$ be the number of columns between the start and the goal. One simulation takes at most about $n \cdot g$ steps, so the total is $O(5^n \cdot n \cdot g)$ time. In the report, a commenter met the same question at another company and did not pass. That person also saw only this approach.

The simulation needs a stop rule. Let the first cycle move the vehicle by $(d_r, d_c)$ in total. Every later cycle repeats the same path, shifted by that amount.

- If $d_c \le 0$, no later cycle gets further right than the first cycle did. The vehicle then arrives in the first cycle or never.
- If $d_c \ge 1$, each cycle gains at least one column. The drive ends within $g$ cycles.

This rule is simpler than a set of visited states, and it also works when the fuel keeps growing.

**Optimal approach:** I would write the search in two stages.

*Stage 1, `find_program`:* Build the program one command at a time while driving the first cycle. A prefix that crashes or runs dry removes every program that starts with it. Stop as soon as the first cycle reaches the last column. Also drop a prefix when the free slots cannot bring the vehicle at least one column right of the start. When all slots are full, `drive` checks the later cycles. This is the version to code in the interview.

*Stage 2, `find_program_wide_map`:* The key insight is to guess the net movement $(d_r, d_c)$ of one cycle first, together with the number of full cycles $K$ before the arrival. The vehicle is at cell $p + c \cdot (d_r, d_c)$ in cycle $c$ when it is at cell $p$ in the first cycle. One look at $p$ therefore tells us whether that slot is safe in every cycle and in which cycles it stands on a station.

Many prefixes are then interchangeable. Two prefixes behave the same from now on when these five items agree:

1. the current cell
2. the number of moves so far
3. the move count at which cycle $K$ reached the goal, if it has
4. for each useful refuel, the number of moves before it
5. for each useful refuel, the set of cycles in which it stands on a station

The search keeps one prefix per state and drops the others.

**Why it is optimal:** I claim correctness here, and I do not claim a lower bound on the time.

- Stage 1 drops a prefix only in two cases. The first case is a failure that every extension shares. The second case is a prefix that can neither gain a column over a full cycle nor reach the last column in the first one. The goal lies right of the start, so reaching it also needs a gain of at least one column. No working program is lost.
- Stage 2 tries every net movement and every possible $K$. The fuel before each move depends only on the cycle number, the moves so far and the refuels so far. Equal states therefore have equal fuel at every later moment, so one representative is enough.
- Both functions run `drive` on programs that need more than one cycle, and stage 2 runs it on every answer. The seeded test compares both functions with a separate brute force.

**Complexity:**

- On a grid of $R$ rows and $C$ columns, stage 1 takes $O(5^n \cdot (n \cdot g + RC))$ time in the worst case, because each call of `drive` also checks the whole grid. It takes $O(n)$ extra space. It is often fast when an answer exists. It is slow when none exists. On an open map of 21 by 203 cells, my runs took 0.9 s for $n = 6$, 4.1 s for $n = 7$ and 24 s for $n = 8$. That growth suggests more than ten minutes for $n = 10$, which I did not run.
- Stage 2 tries $O(n^2 \log n)$ pairs of net movement and $K$. Without useful stations, each pair has $O(n^4)$ states, because there are $O(n^2)$ cells, $O(n)$ move counts and $O(n)$ arrival counts. Looking up a cell for all cycles costs $O(K)$ once per pair.
- Stations add the refuel history to the state, so the worst case can still grow exponentially in $n$. The open 21 by 203 map took about 0.1 s for $n = 10$. I also closed the column before the goal, so that no program works, and I placed stations at random. The slowest of these maps took about 2 s.

**Variants:**

1. **Strict refuel:** A refuel off a station fails the prefix in stage 1. In stage 2 the slot must stand on a station in every cycle that executes it.
2. **Tank cap:** Apply `min(fuel, capacity)` after each refuel. Equal states still see the same refuels at the same moments, so stage 2 stays correct.
3. **Smallest memory:** Try 1, 2, 3 and so on, and return the first size that works. A linear scan is needed under the strict rule, as follow-up 6 explains.
4. **Wide map:** Use stage 2.

**Follow-ups:**

1. **When can the simulation stop?** Look at the net column change after the first cycle. A change of zero or less means that the vehicle never gets further right. A positive change limits the number of cycles by $g$.
2. **What if a station works only once?** Add the set of used stations to the simulation. The stop rule still holds, because it uses only positions. Stage 1 needs only that extra set. Stage 2 needs a new state, because two slots can now compete for the same station.
3. **What if the goal is one given cell?** The vehicle may now pass the goal column and come back, or move left overall. The stop rule changes to this one: a zero net movement repeats the first cycle, and any other net movement leaves the grid after at most $\max(R, C)$ cycles. The column pruning must go. A valid replacement keeps a prefix while the first cycle can still reach the goal or while the net movement can still be nonzero.
4. **What if the memory has no limit?** This becomes a shortest path problem with fuel. Search over (cell, fuel). A route never needs more than $RC$ units at once, because a simple path to the goal is shorter than that. Cap the fuel at $RC$, so there are at most $RC \cdot (RC + 1)$ states.
5. **How do I use the fewest moves?** Do not stop at the first answer. Count the moves until arrival for each working program and keep the best one. In stage 1, drop a prefix when its moves already reach the best count.
6. **Does more memory help in every case?** Under the default rule it never hurts. Append a refuel to a working program. The path stays the same and the fuel is never lower at any move, so the longer program works too. Under the strict rule this fails. On a narrow staircase, `down, right` works with 2 or 4 commands and no program of 3 commands works. The tests show this case.

**Pitfalls:**

- A negative row or column silently reads the other end of a Python list. Check the bounds before you read the cell.
- The arrival test must run after each command. A test at the end of each cycle misses arrivals in the middle and reports false crashes.
- The vehicle may arrive with 0 units. A check for "fuel is 0" right after a move rejects valid answers.
- A search over (cell, fuel) alone ignores the memory limit. The next command depends on the slot, and the program is the same in every cycle.
- A program that passes the first cycle can still crash or run dry later.
- The reference code uses `int.bit_count`, which needs Python 3.10 or later.
- With the given numbers, fuel can only matter when the drive needs more than 100 moves. Test that case on purpose.

**How to say it in the interview:**

1. "I will first fix the refuel rule, the goal and the result for no answer. I assume that refuel works only on a station and does nothing elsewhere."
2. "There are about 9.8 million programs, so exhaustive search is a fair start. I need a simulator that knows when to stop."
3. "Each cycle is the first cycle shifted by the net movement. If the net column gain is not positive, the vehicle arrives in the first cycle or never."
4. "I build the program slot by slot while I drive the first cycle. A crash removes every program with that prefix, and a prefix that cannot gain a column is dropped too."
5. "I test a detour, a blocked road, a goal at exactly 100 moves and a goal at 101 moves."
6. "If maps are wide, I guess the net movement first. Then I check each slot against all cycles at once and merge prefixes that have the same fuel history."
