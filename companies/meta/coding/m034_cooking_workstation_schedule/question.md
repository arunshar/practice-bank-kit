# m034: Cooking steps on typed workstations

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Difficulty:** hard | **Roles:** MLE | **Level:** level 6 | **Round:** AI-enabled coding (first onsite coding round) | **Reported:** May 2026 | **Mentions:** 1

**Source:** a reported Meta interview (May 2026). The candidate remembered only cooking steps on workbenches, two tasks, and about four parts with a possible fifth. In that account, the AI assistant wrote most of the code. The detailed statement was reconstructed on the source from that short account, and the source says that the exact input and output were not given. A trend table also lists a cooking simulation over several stations for May 2026, with only a title and keywords. The function names, the input types and the examples marked as mine are my own.

## Problem

A kitchen prepares several dishes. A dish is a list of steps. Each step has three fields.

- **Station type:** The step can run only on a workstation of this type.
- **Duration:** The step holds its workstation for this many time units.
- **Prerequisites:** These steps must end before this step starts. They may belong to the same dish or to another dish.

The kitchen has a given number of workstations of each type. A workstation runs at most one step at a time. All workstations are free at moment 0.

The source suggests this input order: the number of dishes $D$, then for each dish its step count $k$, then for each step its type $t$, its duration $p$ and its prerequisites. The number of workstations of each type is `cnt[t]`. It suggests true or false for part 1, an integer or -1 for part 2, and rows of step, workstation, start time and end time for part 3. This bank passes the same data as Python objects.

Steps are numbered 0, 1, 2, ... across all dishes in reading order, and prerequisites use these numbers. The input types are below.

```python
class Step(NamedTuple):
    station_type: str
    duration: int
    prerequisites: tuple[int, ...] = ()

dishes = [[Step("A", 1), Step("B", 1, (0,))],   # steps 0 and 1
          [Step("A", 1), Step("B", 1, (2,))]]   # steps 2 and 3
counts = {"A": 1, "B": 1}                       # workstations per type
```

**Part 1, feasibility:** Write `can_finish(dishes, counts)`. It returns `True` when every step can be completed.

**Part 2, minimum makespan:** The makespan is the moment when the last step ends. Write `minimum_makespan(dishes, counts, max_states=...)`. It returns the smallest possible makespan, or -1 when the steps cannot all be completed. It may raise `SearchLimitError` when it cannot prove the minimum within its effort limit, but it must never return an unproved value. Also write `makespan_lower_bound(dishes, counts)`, which returns a value that no schedule can beat. That value is the larger of the longest chain of prerequisites and, over the types, the total work of the type divided by its number of workstations and rounded up. It is -1 when no schedule exists.

**Part 3, schedule:** Write `build_schedule(dishes, counts, exact=False, max_states=...)`. It returns one `Assignment(step_id, workstation, start, end)` per step, in step order, or `None` when no schedule exists. A workstation is a pair such as `("A", 0)`. With `exact=False` any valid schedule is accepted if it never leaves a workstation idle while a step that could use it is waiting, and it must be fast at full size. With `exact=True` the schedule must reach the minimum makespan, or raise `SearchLimitError`.

**Part 4, extra rules:** Write `constrained_schedule(dishes, counts, same_station=(), back_to_back=(), max_states=...)` and `constrained_makespan` with the same arguments. The first returns a schedule with the smallest makespan or `None`, and the second returns the makespan or -1. Both may raise `SearchLimitError` under the same terms as part 2. The rules are described under Variants.

**Checker:** Write `is_valid_schedule(dishes, counts, rows, same_station=(), back_to_back=())`. It returns `True` when the rows cover each step once, use integers for step numbers, workstation numbers and times, and obey every rule. The checker is my addition, because it helps you test code that an assistant wrote.

Malformed input raises `ValueError`.

## Examples

**From the source:**

| Dishes | Workstations | Result |
| --- | --- | --- |
| two dishes, each with an A step and then a B step, all durations 1 | A: 1, B: 1 | feasible, makespan 3 |
| two dishes, each with 2 independent A steps, all durations 5 | A: 1 | makespan 20 |
| prerequisites that form a cycle | any | not feasible, makespan -1 |

**Mine:**

| Steps, written as number: type and duration | Workstations | Result |
| --- | --- | --- |
| 0: A 10; 1: B 1; 2: A 1 after 1; 3: B 10 after 2 | A: 1, B: 1 | makespan 12 |
| 0: A 3; 1: A 3; 2: A 2; 3: A 2; 4: A 2 | A: 2 | makespan 6 |
| the same five steps, where 0 and 2 share a workstation | A: 2 | makespan 7 |
| 0: A 1; 1: B 1 after 0; 2: A 2; 3: B 2 | A: 1, B: 1 | makespan 3 |
| the same four steps, where 1 starts exactly when 0 ends | A: 1, B: 1 | makespan 4 |

For the first example of the source, one valid schedule is step 0 on `("A", 0)` during 0 to 1, step 1 on `("B", 0)` during 1 to 2, step 2 on `("A", 0)` during 1 to 2, and step 3 on `("B", 0)` during 2 to 3.

## Constraints

- The number of dishes is between 1 and 1000.
- The total number of steps is at most 20,000.
- A duration is at most 1,000,000.
- The total number of prerequisite links is at most 50,000.
- These limits come from the reconstructed statement, so ask the interviewer for the real ones. The source does not say whether an exact minimum is expected at full size.

## Variants

1. **No interruption:** A step that has started keeps its workstation until it ends. The source lists this as an optional rule of part 4. I use it in every part, because the reported output has one start and one end per step.
2. **Same workstation:** Each group in `same_station` must run on one workstation. The source names this rule.
3. **Back to back:** For each pair `(a, b)` in `back_to_back`, step `b` starts exactly when step `a` ends. The source mentions contiguous steps without interruption in one short phrase, and this is a second way to read it.
4. **Kitchen orders:** The question m022 (kitchen orders and three chefs) may come from the same prompt, but the source does not confirm this.

## Follow-ups

The source says only that a fifth part may exist, and it does not describe it. The questions below are my own guesses at natural next steps.

1. Can you compute the exact minimum for 20,000 steps?
2. How far from the minimum can the fast schedule be?
3. What changes if a step may be interrupted and continued later?
4. What changes if a workstation can serve several types?
5. New dishes arrive while the kitchen is working. What do you do?
6. An AI assistant wrote the scheduler. How do you check it?

## Assumptions

1. **Input format:** The functions take parsed Python objects. Step numbers are global and start at 0.
2. **Touching times:** A step occupies its workstation from its start up to, but not including, its end. A workstation that becomes free at moment 5 can start the next step at moment 5. A step can also start at the exact moment when its last prerequisite ends.
3. **Zero length:** Durations are positive integers. A duration of 0 or less raises `ValueError`.
4. **Moves between stations:** Moving food and cleaning a workstation take no time.
5. **Missing type:** A type that is not in `counts` has 0 workstations. A step of that type makes the whole plan infeasible. A type that no step uses has no effect.
6. **Self and repeated prerequisites:** A step that waits for itself is a cycle, so the plan is infeasible. A prerequisite that is listed twice counts once.
7. **Bad input:** A negative count, an unknown step number (negative ones included), a value that is not an integer, and a back-to-back entry without exactly two steps raise `ValueError`.
8. **No steps:** An empty kitchen plan is feasible, its makespan is 0, and its schedule is an empty list. The stated minimum of one dish makes this an extra case.
9. **Ties:** Any schedule that obeys the rules is a correct result, so the tests check the rules and never one fixed schedule.
10. **Groups:** Two groups that share a step become one group. A group that mixes two types is infeasible. A group with fewer than two steps has no effect.
11. **Back-to-back pairs:** The two steps may use different types. A pair also means that `a` comes before `b`, even when `a` is not listed as a prerequisite. A pair of a step with itself is infeasible.
12. **Effort limit:** `max_states` limits the effort of an exact call. Its default is my choice. An exact call may also raise `SearchLimitError` at once when the plan has more than 40 steps and no quick proof exists.
