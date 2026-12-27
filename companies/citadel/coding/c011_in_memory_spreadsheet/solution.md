# c011 solution: spreadsheet cells with values and formulas

**Clarifying questions:**

1. What does a formula look like? I assume a string with parentheses and normal precedence.
2. What is the value of an unset cell? I assume 0, as in common spreadsheets. In a treasury tool I would ask whether an error is safer.
3. Should a circular formula fail when it is set or when it is read?
4. What does division by zero do to the cell and to the cells that need it?
5. How many reads happen per write, and how many cells depend on a typical input? This answer picks the design.

**Brute force:** Parse the formula on each read and call `get_cell` recursively for each reference. The code is short, but it has two faults. A cell that is reached by many routes is computed once per route. If each level reads the level below through two cells, 60 levels need about $2^{60}$ evaluations. Recursion also fails on a chain longer than about 1000 cells.

**Optimal approach:** Treat the sheet as a directed graph with an edge from each formula to every cell that it reads. A value can be computed once all of its references are known, so a read is a depth-first search that evaluates each formula on the way out.

- **Parsing:** `set_formula` parses the text once into postfix steps with the shunting-yard method. It also stores the references without repeats.
- **One result per read:** Finished cells go into a dictionary that lives for one read. A second route to the same cell finds the result there.
- **Circular check:** The search keeps the set of cells on its current path. Meeting a cell on that path is a cycle. Meeting a finished cell is normal sharing.
- **Deep chains:** The search uses its own stack, so chain length is not limited by Python's recursion limit.

**Why it is optimal:** Take a formula that sums $k$ distinct input cells, with nothing stored from earlier reads. Changing any single input changes the answer, so a correct read must look at all $k$ inputs. In the same way, a chain in which each cell adds 1 to the one before forces a read to look at every link. The base read does constant work per reachable cell and per formula step, so it matches this bound on these sheets up to a constant. A faster read needs work saved from earlier calls, which is what the variants do.

**Complexity:** Let $L$ be the length of a formula. Let $P$ be the number of cells that a read can reach plus the total size of their formulas. Let $D$ be the same measure for the cells that depend on the written cell, including the edges between them. Hash operations count as expected $O(1)$. In the two variants, a write also removes the references of the formula that it replaces. That work is charged to the earlier call that added them, so the write bounds below are amortized in this one respect.

| Design | `set_cell` | `set_formula` | `get_cell` | Extra memory |
|---|---|---|---|---|
| `Spreadsheet` | $O(1)$ | $O(L)$ | $O(P)$ on each read | $O(P)$ during a read |
| `ReadHeavySpreadsheet` | $O(D)$ | $O(L + D)$ | $O(1)$ | results and reverse edges |
| `WriteHeavySpreadsheet` | $O(D)$ worst case, and only the direct dependents when they are already stale | $O(L + D)$ for the circular check | $O(P)$ worst case, $O(1)$ when fresh | results and reverse edges |

**Variants:**

- **Variant 1, `ReadHeavySpreadsheet`:** Keep a reverse map from each cell to the formulas that read it. On a write, collect the cell and all its dependents in topological order, so that each formula comes after everything it needs. Then evaluate each one once. A new formula is circular exactly when it reads the cell itself or one of its dependents, and that list is already at hand. The check runs before any change, so a refused formula leaves the sheet intact.
- **Variant 2, `WriteHeavySpreadsheet`:** A write deletes the stored results of the dependents and computes nothing. A read computes only the missing results. The invariant is that a stored result means every input of that cell is also current. So if a formula is stale, all of its dependents are stale too, and marking can stop at a stale cell. After the first of 100 price updates, the other 99 only look at the direct dependents.

Variant 2 never evaluates more formulas than Variant 1 on the same calls. Each evaluation of a cell in Variant 2 can be matched to the last write that made the cell stale. Different evaluations match different writes, and Variant 1 evaluates the cell on each of those writes. Variant 2 also never evaluates more than the base class, because it evaluates a subset of the formulas that each read reaches. The price is a slower first read after a write.

**Follow-ups:**

1. **Nested formulas:** The graph search handles them with no special case. A reference to a formula is a cell that must finish first.
2. **Circular references:** A self-reference is a path of length one, so one rule covers direct and indirect cases. I raise on read in the base class because writes stay cheap and users can enter cells in any order. I raise on write in the variants because they already have the reverse edges. The person who typed the bad formula then sees the error at once.
3. **Repeated references:** I store each reference once, and I test only the current path. A plain visited set would wrongly report `A1 * A1`, or two formulas that share an input.
4. **Costs and choice:** For a read-heavy load with a small number of dependents, I pick compute on set, because every read is then a lookup with steady latency. For a write-heavy load, I pick stale marking, because many writes to one input lead to one recomputation. If I had to choose with no data, I would start with stale marking, because its evaluation count is never above the other two. I would switch if the delay of the first read hurts users. The base class suits a small sheet that is read rarely, since it has no stored result that could be wrong.
5. **Overwriting:** I first remove the old edges of the cell and then add the new ones. The dependents keep their edges, because they refer to the cell by name. Their results are recomputed in Variant 1 and deleted in Variant 2. If the old edges stay, the sheet does useless work and can report a cycle that no longer exists.
6. **Business meaning:** Suppose that a treasury desk uses the sheet for cash balances and funding costs. A stale number can lead to a wrong funding decision, so correct invalidation matters more than speed. Errors must stay visible in every dependent cell and must not turn into 0. I would also show the time of the last update, and I would log each formula change with its author. Bursts of market data favor stale marking, and a screen that shows every cell all day favors compute on set.
7. **Range sums:** I would add the range as one node in the graph, so a formula does not need 1000 edges. A Fenwick tree per numeric column gives $O(\log n)$ updates and range sums. Float updates by difference collect rounding error, so I would use `Decimal` or rebuild from time to time.
8. **Threads:** I would start with one lock around each operation. In Variant 2 a read also changes stored results, so a plain reader and writer lock is not safe there. If reads must not wait, one writer thread can publish an immutable snapshot, and readers use the latest snapshot.
9. **Money:** I would use `Decimal` with a stated precision and rounding rule for ledger amounts. Floats are acceptable for analytics such as rates and risk numbers. This answer uses floats to keep the code short enough for the round.

**Pitfalls:**

- Reporting any visited cell as a cycle. Only a cell on the current path is one.
- Recomputing dependents in plain breadth-first order. A cell with one short and one long route from the input can then be computed from an old value.
- Forgetting to remove old edges on an overwrite.
- Changing the sheet before the circular check passes.
- Stopping the stale marking at the wrong place. It may stop at a cell that is already stale, and it must continue through a cell that was fresh.
- Popping operators of strictly higher precedence only. Then `8 - 3 - 2` becomes 7.
- Using `eval`, which runs any code that a user types.
- Using `str.isdigit`, which accepts characters such as a superscript two.
- Answering the design question with "it depends". The report describes a candidate whose code ran correctly and who was still rejected for weak system design.

**How to say it in the interview:**

1. "I will fix the rules first: formula syntax, unset cells, division by zero, and when a circular formula fails."
2. "Each formula points to the cells it reads, so the sheet is a graph. A read is a depth-first search that computes a cell after its inputs."
3. "I keep results for one read, so shared inputs are computed once. I keep the current path, so I can tell a cycle from a repeated reference."
4. "I will write this version now, and test a nested formula, a self-reference, a longer circle, and `A1 * A1`."
5. "Reads repeat work here. With reverse edges I can compute on set, or mark dependents stale and compute on get."
6. "Compute on set gives constant-time reads and slow writes to popular inputs. Stale marking absorbs bursts of writes. I would pick stale marking for live inputs, and compute on set for a dashboard that is read all day."

The source also suggests that you rehearse a three-minute answer to the read-heavy and write-heavy question. Steps 5 and 6 are the outline for it.

**Notes on the source:** The source showed no examples, so there is no source example to check. The design of the two variants follows its preparation tips. The contracts, the evaluation counter and the tests are mine.
