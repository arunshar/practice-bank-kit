# o040 solution: OpenSheet

**Clarifying questions:**

1. What interface do you want? I propose `set_cell`, `set_formula` and `get_cell`.
2. Which operators are needed, and do formulas have parentheses and signs? I assume `+ - * /` with normal precedence.
3. What is the value of an unset cell? I assume 0, as in common spreadsheets.
4. Should a circular formula fail when it is set or when it is read?
5. What does division by zero do to the cell and to the cells that need it?
6. How many reads happen per write, and how many cells depend on a typical input? This answer picks the design.

**Brute force:** Parse the formula on each read and call `get_cell` recursively for each reference. The code is short, but it has two faults. A cell that is reached by many routes is computed once per route. If each level reads the level below through two cells, 60 levels need about $2^{60}$ evaluations. Recursion also fails on a chain longer than about 1000 cells.

**Optimal approach:** Treat the sheet as a directed graph with an edge from each formula to every cell that it reads. The key insight is that a value can be computed once all of its references are known. So a read is a depth-first search that evaluates each formula on the way out.

- **Parsing:** `set_formula` parses the text once into postfix steps with the shunting-yard method. It also stores the references without repeats.
- **One result per read:** Finished cells go into a dictionary that lives for one read. A second route to the same cell finds the result there.
- **Circular check:** The search keeps the set of cells on its current path. Meeting a cell on that path is a cycle. Meeting a finished cell is normal sharing.
- **Deep chains:** The search uses its own stack, so chain length is not limited by Python's recursion limit.

**Why it is optimal:** Take a formula that sums $k$ distinct input cells, with nothing stored from earlier reads. Changing any single input changes the answer, so a correct read must look at all $k$ inputs. In the same way, a chain in which each cell adds 1 to the one before forces a read to look at every link. The base read does constant work per reachable cell and per formula step, so it matches this bound on these sheets up to a constant. A faster read needs work saved from earlier calls, which is what Variants 1 and 2 do.

**Complexity:** Let $L$ be the length of a formula. Let $P$ be the number of cells that a read can reach plus the total size of their formulas. Let $D$ be the same measure for the cells that depend on the written cell, including the edges between them. Let $S$ be the total size of a whole sheet. Hash operations count as expected $O(1)$, and a cell name counts as constant length. In Variants 1 and 2, a write also removes the references of the formula that it replaces. That work is charged to the earlier call that added them, so the write bounds below are amortized in this one respect.

| Design | `set_cell` | `set_formula` | `get_cell` | Extra memory |
|---|---|---|---|---|
| `OpenSheet` | $O(1)$ | $O(L)$ | $O(P)$ on each read | $O(P)$ during a read |
| `ReadHeavySheet` | $O(D)$ | $O(L + D)$ | $O(1)$ | results and reverse edges |
| `WriteHeavySheet` | $O(D)$ worst case, and only the direct dependents when they are already stale | $O(L + D)$ for the circular check | $O(P)$ worst case, $O(1)$ when fresh | results and reverse edges |

`evaluate_sheet` takes $O(S)$ time and memory for all cells together.

**Variants:**

- **Variant 1, `ReadHeavySheet`:** Keep a reverse map from each cell to the formulas that read it. On a write, collect the cell and all its dependents in topological order, so that each formula comes after everything it needs. Then evaluate each one once. A new formula is circular exactly when it reads the cell itself or one of its dependents, and that list is already at hand. The check runs before any change, so a refused formula leaves the sheet intact.
- **Variant 2, `WriteHeavySheet`:** A write deletes the stored results of the dependents and computes nothing. A read computes only the missing results. The invariant is that a stored result means every input of that cell is also current. So if a formula is stale, all of its dependents are stale too, and marking can stop at a stale cell. After the first of 100 updates to one input, the other 99 only look at the direct dependents.
- **Variant 3, `evaluate_sheet`:** This is Kahn's algorithm. Count how many formula cells each formula still waits for, and start with those that wait for none. Each finished formula lowers the count of its readers, and a reader with count zero joins the queue. Formulas that never reach zero are exactly those that lie on a circle or can reach one, so they get `#CYCLE!`.

Variant 2 never evaluates more formulas than Variant 1 on the same calls. Each evaluation of a cell in Variant 2 can be matched to the last write that made the cell stale. Different evaluations of a cell match different writes, and Variant 1 evaluates the cell on each of those writes. Variant 2 also never evaluates more than the base class, because it evaluates a subset of the formulas that each read reaches. The price is a slower first read after a write.

**Follow-ups:**

1. **Circular references:** A self-reference is a path of length one, so one rule covers direct and indirect cases. I raise on read in the base class because writes stay cheap and users can enter cells in any order. I raise on write in Variants 1 and 2 because they already have the reverse edges. The person who typed the bad formula then sees the error at once.
2. **Repeated references:** I store each reference once, and I test only the current path. A plain visited set would wrongly report two formulas that share an input.
3. **Costs and choice:** For a read-heavy load with few dependents, I pick compute on set, because every read is then a lookup with steady latency. For a write-heavy load, I pick stale marking, because many writes to one input lead to one recomputation. With no data about the load, I would start with stale marking, because its evaluation count is never above the other two. I would switch if the delay of the first read hurts users.
4. **Overwriting:** I first remove the old edges of the cell and then add the new ones. The dependents keep their edges, because they refer to the cell by name. Their results are recomputed in Variant 1 and deleted in Variant 2. If the old edges stay, the sheet does useless work and can report a cycle that no longer exists.
5. **Plain recursion:** It is shorter and fine for a first version if I state the limit. Python stops at about 1000 frames by default, so a long column of running totals would crash. Raising the limit only moves the failure. An explicit stack of (cell, iterator over its references) keeps the same order of visits and removes the limit.
6. **Showing the circle:** When the search meets a cell that is on the current path, the circle is the part of the stack from that cell to the top. I would put those names in the error message, such as `H1 -> I1 -> J1 -> H1`.
7. **Range sums:** Expanding the range into 1000 references works first and needs only a parser change. For many large ranges, I would add the range as one node in the graph, so formulas share it. A Fenwick tree per numeric column gives $O(\log n)$ updates and range sums. Float updates by difference collect rounding error, so I would rebuild the tree from time to time.
8. **Threads:** I would start with one lock around each operation. In Variant 2 a read also changes stored results, so a plain reader and writer lock is not safe there. If reads must not wait, one writer thread can publish an immutable snapshot, and readers use the latest snapshot.
9. **Shared online sheet:** I would give each sheet one owner process that puts edits in a single order and writes them to a log. The owner applies an edit, recomputes the affected cells and sends the changed results to the open clients. Clients show their own edit at once and correct it when the ordered result arrives. Recomputation can favor the cells that someone is looking at, and stale marking fits that well. References between sheets need messages between owners, and I would ask about them before designing that part.

**Pitfalls:**

- Reporting any visited cell as a cycle. Only a cell on the current path is one.
- Recomputing dependents in plain breadth-first order. A cell with one short and one long route from the input can then be computed from an old value.
- Forgetting to remove old edges on an overwrite.
- Changing the sheet before the circular check passes.
- Stopping the stale marking at the wrong place. It may stop at a cell that is already stale, and it must continue through a cell that was fresh.
- Popping operators of strictly higher precedence only. Then `8 - 3 - 2` becomes 7.
- Accepting part of a name. `A1B2` must be an error, and it must not be read as `A1`.
- Using `eval`, which runs any code that a user types.
- Using `str.isdigit`, which accepts characters such as a superscript two.

**How to say it in the interview:**

1. "I will fix the rules first: formula syntax, unset cells, division by zero, and when a circular formula fails."
2. "Each formula points to the cells it reads, so the sheet is a graph. A read is a depth-first search that computes a cell after its inputs."
3. "I keep results for one read, so shared inputs are computed once. I keep the current path, so I can tell a cycle from a repeated reference."
4. "I will write this version now, and test a nested formula, a self-reference, a longer circle, and `A1 * A1`."
5. "Reads repeat work here. With reverse edges I can compute on set in topological order, or mark dependents stale and compute on get."
6. "Compute on set gives constant-time reads and slow writes to popular inputs. Stale marking absorbs bursts of writes. Tell me the load, and I will pick one."

If time is short, write the tokenizer for `+` and `-` only, get the graph search and its tests working, and then add precedence.

**Notes on the source:** The source showed no examples, so there is no source example to check. Its tags name graph, depth-first search, topological sort and recursion, and two more tags were hidden. The base class uses the depth-first search, and the variants use the topological order. The interface, the variants, the evaluation counter and the tests are mine.
