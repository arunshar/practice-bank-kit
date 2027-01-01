# o040 solution: OpenSheet

**Clarifying questions:**

1. Does a missing cell return 0 or `None`? I assume 0, and 0 inside a formula.
2. Are `+ - * /` enough for now? I leave brackets, signs and functions for later.
3. Does `*` come before `+`? I assume normal precedence.
4. Should a circle fail on the read or on the write? Part 1 fails on the read, and Part 2 fails on the write.
5. When a write is refused, does the cell keep its old content or become empty? I keep the old content.
6. What does division by zero do to the cell and to the cells that need it?
7. How many reads happen per write? The answer decides if Part 2 is worth its cost.

**Brute force:** On each read, find the cell names with a pattern, call `getCell` for each one, put the results into the text and run `eval`. This is the shape of the source's first sample, and it has three faults.

- It runs code that a user typed. A small parser removes that danger.
- It computes a shared cell once per route. If each level reads the level below through two cells, 60 levels need about $2^{60}$ evaluations.
- Recursion fails on a chain longer than about 1000 cells with Python's default limit.

**Optimal approach:** Treat the sheet as a directed graph with an edge from each formula to every cell that it reads. A value can be computed once all of its references are known.

- **Parsing:** `setCell` parses the text once into postfix steps with the shunting-yard method. It also stores the references without repeats. The tokenizer reads a whole name at a time, so `A1` never matches the start of `A10`.
- **Part 1:** A read is a depth-first search that evaluates each formula on the way out. Finished cells go into a dictionary that lives for one read, so a second route finds the result there. The search also keeps the set of cells on its current path. Meeting a cell on that path is a circle.
- **Part 2:** Keep the results between calls, and keep a reverse map from each cell to the formulas that read it. On a write, collect the cell and all its dependents in topological order, so that each formula comes after everything it needs. Evaluate each one once. A read is then a lookup.
- **Circle check in Part 2:** A new formula closes a circle exactly when it reads the cell itself or one of its dependents, and that list is already at hand. The check runs before any change, so a refused formula leaves the sheet intact.
- **Deep chains:** Both searches use their own stack, so chain length is not limited by Python's recursion limit.

**Why it is optimal:** Take a formula that adds $k$ distinct input cells, with nothing stored from earlier reads. Changing any single input changes the answer, so a correct read must look at all $k$ inputs. In the same way, a chain in which each cell adds 1 to the one before forces a read to look at every link. The Part 1 read does constant work per reachable cell and per formula step, so it matches this bound on these sheets up to a constant. A faster read needs work saved from earlier calls, which Part 2 does. Its read takes $O(1)$ time, and no read can take less than constant time.

**Complexity:** Let $L$ be the length of a formula text plus the number of cells that its ranges cover. Let $P$ be the number of cells that a read can reach plus the total size of their formulas. Let $D$ be the same measure for the cells that depend on the written cell, including the edges between them. Let $S$ be the total size of a whole sheet. Hash operations count as expected $O(1)$, and a cell name counts as constant length. Outside Part 1, a write also removes the references of the formula that it replaces. That work is charged to the earlier call that added them, so those write bounds are amortized in this one respect.

| Class | `setCell` | `getCell` | Extra memory |
|---|---|---|---|
| `Spreadsheet` (Part 1) | $O(L)$ for the parse | $O(P)$ on each read | $O(P)$ during a read |
| `OptimizedSpreadsheet` (Part 2) | $O(L + D)$ | $O(1)$ | results and edges, $O(S)$ |
| `HistorySpreadsheet` | $O(L + D)$ | $O(1)$ | the same, plus the text of every change |
| `WriteHeavySheet` | $O(L + D)$ for a formula. A number needs $O(D)$ at worst, and only the direct dependents when they are already stale. | $O(P)$ at worst, $O(1)$ when fresh | results and edges, $O(S)$ |

`undo` and `redo` cost the same as a write of the old text or the new text. `evaluate_sheet` and `from_json` take $O(S)$ time for all cells together. `to_json` takes $O(S + K \log K)$ for $K$ cells, because it sorts the names.

The source states $O(1)$ for `setCell` in Part 1, because its sample only stores the text. My version parses at once, so a typing error is reported to the person who made it.

**Variants (this bank's own):**

- **`WriteHeavySheet`:** A write deletes the stored results of the dependents and computes nothing. A read computes only the missing results. The invariant is that a stored result means every input of that cell is also current. So if a formula is stale, all of its dependents are stale too, and marking can stop at a stale cell. After the first of 100 updates to one input, the other 99 only look at the direct dependents.
- **`evaluate_sheet`:** This is Kahn's algorithm. Count how many formula cells each formula still waits for, and start with those that wait for none. Each finished formula lowers the count of its readers, and a reader with count zero joins the queue. Formulas that never reach zero are exactly those that lie on a circle or depend on one, so they get `#CYCLE!`.

`WriteHeavySheet` never evaluates more formulas than Part 2 on the same calls. Each evaluation of a cell can be matched to the last write that made the cell stale. Different evaluations of a cell match different writes, and Part 2 evaluates the cell on each of those writes. It also never evaluates more than Part 1, because it evaluates a subset of the formulas that each read reaches. The price is a slower first read after a write.

**Follow-ups:**

1. **Brackets and functions:** The parser already has an operator stack, so an opening bracket goes onto that stack and a closing bracket empties it down to the opening one. `SUM(` is a second kind of opening bracket. At each comma I add the finished argument to a running total, so `SUM(a, b, c)` becomes the same steps as `a + b + c`. For many functions, I would emit a step "call this function with n arguments" and keep a table of allowed names.
2. **Ranges:** I turn `A1:A10` into its ten cells when the formula is parsed. The graph then needs no change, and a cell that is set later is already a known input. This costs memory for large ranges, so I cap one range at 100,000 cells. For many large ranges, I would add the range as one node in the graph, so formulas share it. A Fenwick tree per numeric column gives $O(\log n)$ updates and range sums. Float updates by difference collect rounding error, so I would rebuild the tree from time to time.
3. **Division by zero:** I store the error as the result of the cell and raise it on a read. Cells that need the result get the same error, and the sheet recovers when the divisor changes. Real spreadsheets show a text such as `#DIV/0!`, and `evaluate_sheet` does that. The source's fast sample stores 0 for a failed formula. I would avoid that, because a wrong number looks like a right one.
4. **Saving:** I save the original text of each cell, because results can be computed again. JSON with a version number is easy to read and to change later. I write to a temporary file in the same folder, flush it to disk and then rename it over the old file, so a crash leaves the old file or the new one. On loading, I check every entry and the circles first. Then I store the cells in topological order, so each formula runs once and not once per later write.
5. **Undo and redo:** Each accepted change is a record with the cell, the old text and the new text. `undo` puts the old text back and moves the record to the redo stack. A new change clears the redo stack. Going back restores an earlier state of the whole sheet, so it can never close a circle. To limit memory, I would keep only the newest few hundred records.
6. **Two people at once:** I would give each sheet one owner process that puts edits in a single order and writes them to a log. The owner applies an edit, recomputes the affected cells and sends the changed results to the open pages. Two edits to different cells both survive. For two edits to one cell, the later one wins, and both users see who changed it. Two edits can also close a circle together, and then the owner refuses the second one. Undo should then take back only the user's own last change.
7. **Repeated references:** I store each reference once, and I test only the current path. A plain visited set would wrongly report two formulas that share an input.
8. **Costs and choice:** For a read-heavy load with few dependents, I pick Part 2, because every read is a lookup with steady delay. For a write-heavy load, I pick stale marking, because many writes to one input lead to one recomputation. With no data about the load, I would start with stale marking, because its evaluation count is never above the other two.
9. **Plain recursion:** It is shorter and fine for a first version if I state the limit. Python stops at about 1000 frames by default, so a long column of running totals would crash. Raising the limit only moves the failure. An explicit stack of (cell, iterator over its references) keeps the same order of visits and removes the limit.
10. **Showing the circle:** When the search meets a cell that is on the current path, the circle is the part of the stack from that cell to the top. I would put those names in the error message, such as `H1 -> I1 -> J1 -> H1`.
11. **Threads:** I would start with one lock around each operation. In `WriteHeavySheet` a read also changes stored results, so a lock that lets several readers in together is not safe there. If reads must not wait, one writer thread can publish an immutable snapshot, and readers use the latest snapshot.

**Pitfalls:**

The source names the first five as common mistakes.

- Forgetting the circle check, so the program never ends.
- Replacing cell names as plain text. Then `A1` also changes part of `A10`. Reading whole tokens avoids this.
- Updating only the direct neighbors in Part 2. Every cell further along must change too.
- Using `eval`, which runs any code that a user types.
- Keeping old dependency links after a formula changes. The sheet then does useless work and can report a circle that no longer exists.
- Reporting any visited cell as a circle. Only a cell on the current path is one.
- Recomputing dependents in plain breadth-first order. A cell with one short and one long route from the input can then be computed from an old value.
- Changing the sheet before the circle check passes.
- Popping operators of strictly higher precedence only. Then `8 - 3 - 2` becomes 7.
- Trusting `float()` to check a number. It accepts `nan`, `1e3` and `1_000`.
- Using `str.isdigit`, which accepts characters such as a superscript two.

**How to say it in the interview:**

1. "I will fix the rules first: a missing cell is 0, and a circle fails on the read in this version."
2. "Each formula points to the cells it reads, so the sheet is a graph. A read is a depth-first search that computes a cell after its inputs."
3. "I keep results for one read, so shared inputs are computed once. I keep the current path, so I can tell a circle from a repeated reference."
4. "I will test the five-cell example, a self-reference, a three-cell circle, and `A1` with `A10`."
5. "For a constant-time read, I store results and reverse links. A write recomputes the dependents in topological order and refuses a circle before it changes anything."
6. "The cost moves to the writes. If one input feeds many cells and changes often, I would mark them stale and compute on the next read."

If time is short, use a tokenizer that handles the four operators without brackets, get the graph search and its tests working, and then start Part 2. If you use `eval` for speed, say that it is unsafe and allow only digits, points, spaces and operators in the text.

**Notes on the source:** Examples 1 to 4 and the three parts come from the page, and its test cases are in the class `SourceCases` of `test_solution.py`. The source names the fast class `OptimizedSpreadsheet`. Its samples raise `ValueError` for a circle, and they use `eval`. The evaluation counter, the two variants, the limits and the other tests are mine.
