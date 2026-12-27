# a065: Spreadsheet cells with values and formulas, solution

**Clarifying questions:**

- Which interface do you want: stored values with sum formulas, one-off evaluation, or both? The source says to ask this first. I build both.
- Does a stored formula stay live after its inputs change? I assume yes, as in LeetCode 631.
- Which operators and terms are allowed? I support `+` over whole numbers, cells and ranges.
- What should a cycle do? I reject the write and leave the sheet unchanged.
- Are reads or writes more frequent? The answer decides where the formula work happens.
- What is the value of an empty cell? I use 0.

**Brute force:** Store only the content of each cell. On `get`, evaluate the formula recursively and evaluate every input again. This is correct, and it needs no invalidation. However, it repeats shared work. If each cell uses two cells of the layer above, then a read over $k$ layers makes about $2^k$ calls. Recursion also fails on long chains, because Python's default limit is 1,000 frames. The model in the test file works this way.

**Optimal approach:** Treat each reference as a directed edge from an input cell to the cell that uses it.

Every cell gets the same form: a constant plus a count for each referenced cell. The formula `=A1:B2+A1+5` becomes constant 5 with counts `{A1: 2, A2: 1, B1: 1, B2: 1}`. A plain value is a constant with no counts, so one write path handles values and formulas.

The sheet keeps three maps:

- `content` maps a cell to its constant and counts.
- `users` maps a cell to the set of cells whose formulas mention it. These are the reverse edges.
- `cache` maps a cell to its value when that value is known.

The key insight is that one set of cells answers two questions. The cells downstream of `X` are the cells that a write to `X` can change. They are also exactly the cells that `X` must not refer to, because a link from any of them back to `X` closes a cycle. So the reverse edges serve both invalidation and cycle detection.

A write to `X` takes four steps:

1. Parse and validate everything. If the new content has references, walk downstream from `X`. If the walk meets a referenced cell, or if `X` itself is referenced, raise `ValueError`. Nothing has changed yet.
2. Remove `X` from the `users` set of each old input.
3. Store the new content, and add `X` to the `users` set of each new input.
4. Drop the cached values of `X` and of the cells downstream. The walk stops at a cell whose value is already dropped.

The early stop in step 4 is safe because of an invariant: if a formula cell has no cached value, then no cell that uses it has one either. A read keeps this true, because it fills in all inputs before it stores a result.

A read uses an explicit stack. It looks at the top cell. If some inputs are unknown, it pushes them. Otherwise it computes the sum, stores it and pops the cell. Each cell is computed once between invalidations.

The old formula of `X` cannot disturb the cycle check. Its edges point into `X`, and the sheet had no cycle before, so a walk downstream from `X` does not come back to `X`.

**Why it is optimal:** I claim this for a read that has to compute, and not for every operation. Take one read after a change, and suppose that no upstream value is known. Say that $s$ different value cells feed the formula and that they were all just rewritten. Every count is positive, so a change in any one of those values changes the answer. A method that skips one of them would return the same number for two sheets with different answers. So the values must be processed at some point, on the write or on the read, and that costs at least $s$ steps. The read here visits each upstream cell and link a constant number of times. That is linear in the stored graph. A cached read costs $O(1)$ lookups. I do not claim that the write cost is the lowest possible.

**Complexity:** Let $K$ be the number of terms in the new formula after its ranges are expanded into cells, and let $K_{old}$ be the same number for the formula it replaces. Let $D$ be the number of cells and links downstream of the written cell. Let $U$ be the number of upstream cells and links whose values are unknown. The counts treat arithmetic and hash lookups as constant-time steps.

| Operation | `Spreadsheet` | `FastReadSpreadsheet` |
|---|---|---|
| `set`, `clear` | $O(K_{old} + D)$, and it stops early at dropped cells | $O(K_{old} + D)$ |
| `set_formula` | $O(K + K_{old} + D)$ | $O(K + K_{old} + D)$ |
| `get` | $O(1)$ when known, otherwise $O(U)$ | $O(1)$ |
| `evaluate` | $O(K + U)$ | $O(K)$ |

The space is $O(\text{cells} + \text{links})$. Empty cells use no memory.

**Variants:**

1. **LeetCode 631 style (`ExcelSumSheet`):** This is the same engine with a different front door. The `sum` method adds up the counts of all listed references, stores them with constant 0 and returns the value. The row and column arrive as separate arguments, so I validate each one alone. Joining column `"A1"` and row `2` into the text `"A12"` would accept an invalid column.
2. **LeetCode 3484 style (`PairSumSheet`):** No formula is stored, so no graph is needed. One map from cell to value is enough. Every operation costs $O(1)$ for names of bounded length. Say this early, because the full engine would waste the 30 minutes.
3. **Fast reads (`FastReadSpreadsheet`):** A write computes the change $\delta$ of its own cell and pushes it downstream. If `Y` uses `X` with count $c$, then `Y` changes by $c \cdot \delta_X$. One walk counts how many affected inputs each cell has. A second pass handles a cell only after all its affected inputs are final, which is Kahn's topological order. Each link is used once in each pass, and unaffected inputs are not read at all. This trick relies on formulas being sums.

**Follow-ups:**

1. **Recompute on write or evaluate on read:** Work on read is better when writes come in bursts, because ten writes to `A1` cause one recomputation. It also skips cells that nobody looks at. The cost is that the first read after a change can be slow. Work on write is better when reads are frequent or must have steady latency. The cost is that every write pays for all affected cells, even when nobody reads them. Real products can mix the two: they mark cells as outdated on a write, and then they recompute only the visible cells. I would start with work on read, because it has less code to get wrong.
2. **How an update reaches dependent cells:** It follows the reverse edges in `users`. Without them, a write would have to scan every formula. The work-on-read version only drops cached values along the way. The work-on-write version sends the change along in topological order. A plain breadth-first push is wrong there, because it can compute a cell before all its inputs are final.
3. **Cycles:** The write raises `ValueError` before any change. The other common choice is to store the formula and show an error in every cell on the cycle or downstream of it, as `#REF!`-style errors do. That needs an error state in the cache and a new check whenever a link is removed. Rejecting is simpler, and it guarantees that reads terminate.
4. **Subtraction, multiplication or `MAX`:** Counts are no longer enough for the general case, so each cell keeps a parsed expression tree plus its set of inputs. The graph, the cycle check, the invalidation and the read order all stay the same. Subtraction alone still works with negative counts. However, a count of zero, as in `=A1-A1`, must still keep its link if the cycle rule is about references. The $\delta$ push of Variant 3 no longer works for `MAX`, so an affected cell is recomputed from its inputs.
5. **Very large ranges:** Expanding a range creates one link per cell, so 1,000 formulas over 10,000 cells create 10 million links. I would store the range itself as one input. An interval tree or a coarse grid of tiles then finds the ranges that contain a changed cell. For sums, a two-dimensional Fenwick tree can answer a range over plain values in $O(\log R \cdot \log C)$. Ranges that contain formula cells need more care, because those values must be current first.
6. **Thread safety:** I would start with one lock around each public method. A read also needs it, because `get` fills the cache. With `FastReadSpreadsheet`, reads change nothing, so a reader-writer lock lets reads run in parallel. A large service could give each sheet one writer and serve reads from an immutable snapshot.

**Pitfalls:**

- Old links must go away when a formula is replaced. Otherwise a legal formula can later be refused as a cycle.
- Links into a cleared cell must stay. The formulas that refer to it are still live.
- A plain set of references loses repeats, so `=A1+A1` would count `A1` once.
- A failed write must not leave half of its changes behind. Parse and check first, and change state last.
- The downstream walk needs a visited check. Without one, 60 layers of shared inputs take about $2^{60}$ steps.
- `str.isdigit` accepts digits from other scripts, so the parser compares with the ten ASCII digits. Row 0 must be refused too.
- Recursive evaluation fails on long chains.

**How to say it in the interview:**

1. "The interface is open, so let me ask first. Do cells store live formulas, or do I only evaluate a formula on request? If it is only on request, one hash map is enough."
2. "For live formulas, I see cells as nodes and references as edges. I store each cell as a constant plus counts, and I keep reverse edges to the cells that use it."
3. "On a write, I walk downstream from the cell. If I meet one of the new references, the formula would close a cycle, so I refuse it before I change anything."
4. "Then I remove the old edges, add the new ones and drop the cached values downstream. A read computes missing inputs first and caches each result."
5. "I use an explicit stack, so a long chain is safe. A cached read is constant time, and a write costs the downstream cells and links."
6. "I would dry-run an overwritten formula, a chain, a repeated reference and a bad cell name. If reads must be fast, I would push changes on the write in topological order."

**Practice note:** The round is 30 minutes. Write the parser for single cells first, then the write path, then the read. Add ranges only when the rest works.
