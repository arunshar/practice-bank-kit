# g067 solution: Spreadsheet set_cell and get_cell

The report did not record the second and third requirements. This solution follows the reconstruction in `question.md`, where Part 2 adds formulas and Part 3 makes reads $O(1)$.

## Clarifying questions

**Clarifying questions:**

1. Which of these requirements are follow-ups, and should I build them in order? The reporter lost this round partly by designing all three at once, so ask this first.
2. What does a value look like? Is it only an integer, or can it be a formula string? Which operators can a formula use?
3. What should an unset cell return? I will assume 0.
4. What is the cell name format, and should names be case-insensitive?
5. What should happen on a cycle? Should the write fail, or should the read fail?
6. What is the read-to-write ratio? This decides between lazy evaluation and eager propagation.

## Brute force

**Brute force:** Part 1 is already optimal as a hash map, with $O(1)$ per call. For Part 2, the naive reader evaluates a formula by recursing into every referenced cell with no memo. On a diamond-shaped graph, the same cell is evaluated once per path, so a read can cost time exponential in the depth. A chain of $k$ diamonds has $2^k$ paths. This naive evaluator also needs a path set to detect cycles.

## Optimal approach

**Optimal approach:** Treat the sheet as a directed graph. An edge goes from a formula cell to each cell its formula reads.

For **Part 2 (lazy)**, store the parsed formula of each cell. On `get_cell`, run a depth-first search from the target with a memo table and three colors (unvisited, on the stack, done). Each reachable cell is computed once, after all of its inputs. Seeing a cell that is still on the stack means the graph has a cycle. The code uses an explicit stack so a chain of thousands of cells does not hit Python's recursion limit.

For **Part 3 (eager)**, keep four maps: the parsed formula, the forward edges (`deps`), the reverse edges (`users`), and a cached value per cell. A read is one dictionary lookup. A write follows three steps.

1. Parse the new value and find its new dependencies. Search forward from those dependencies. If the search reaches the cell being written, the write would close a cycle, so raise before changing anything.
2. Replace the cell's old edges with the new edges in both maps.
3. Collect every cell downstream of the written cell through `users`. Then run Kahn's algorithm on that affected subgraph only. Each affected cell is recomputed once, after all of its affected inputs are final.

The key insight is that a write only changes the cells downstream of it. Topological order over just that set means each dependent is recomputed exactly once, even when many paths lead to it.

## Why it is optimal

**Why it is optimal:** A read in Part 3 is a single hash lookup, and no read can beat $O(1)$. For a write, any correct algorithm must at least update every affected cell whose value changes, which in the worst case is all $A$ downstream cells. So $\Omega(A)$ is a lower bound for a write in the worst case. Kahn's algorithm costs $O(A + E_A)$ because it recomputes each affected cell from all of its references. A version that applies only the changes along edges between affected cells can read fewer references. The cycle check costs time proportional to the cells reachable from the new dependencies. That is the region where a cycle could close, so a general graph gives no cheaper exact test without extra index structures.

In Part 2, the memo makes each read $O(V_r + E_r)$ over the reachable subgraph. Every reachable cell can affect the answer, so a lazy read cannot skip any of them without a cache.

## Complexity

**Complexity:**

| Version | `set_cell` | `get_cell` | Space |
|---|---|---|---|
| BasicSheet | $O(1)$ | $O(1)$ | $O(N)$ |
| LazySheet | $O(F)$ to parse | $O(V_r + E_r)$ | $O(N + E)$ |
| EagerSheet | $O(F + R + A + E_A)$ | $O(1)$ | $O(N + E)$ |

Here $N$ is the number of set cells and $E$ is the number of references. $F$ is the formula length after every range is expanded into its cells, and $R$ is the size of the cycle-check search. The cost of removing old references is charged to the write that added them. $A$ is the number of affected cells, and $E_A$ counts the references held by those cells.

## Variants

**Variants:**

1. **Part 1 only:** Use a dictionary with `get(cell, 0)`. Normalize names to uppercase.
2. **Lazy formulas:** Writes are cheap and reads pay for the evaluation. This is the right choice when writes dominate reads. A cycle is found at read time, and the write that caused it is already stored.
3. **Eager formulas:** Reads are $O(1)$ and writes pay for propagation. This is the right choice when reads dominate writes. A cycle is rejected at write time, and the sheet keeps its old state because the check runs before any mutation.
4. **SUM over a range:** Only the parser changes. `SUM(A1:B2)` expands into the four cells of the rectangle, each with the sign of the term. The graph code is unchanged. For huge ranges, see follow-up 5.

## Follow-ups

**Follow-ups:**

1. **Which parts are follow-ups:** Ask at the start: "Should I build the basic version first and then extend it?" Then state the plan out loud. Build Part 1 in a few minutes, test it, and design the class so formulas slot in later. If the interviewer interrupts often, say politely, "Let me finish this function first, and then I will take your question."
2. **Cycle at write time or read time:** Write-time rejection keeps the sheet valid and gives the user an error right away, which matches real spreadsheet products. Read-time detection is simpler but stores a broken state. In both cases, detection uses DFS colors or a reachability test.
3. **Making reads $O(1)$:** Cache every value and keep reverse edges. A write propagates through the downstream set in topological order. The trade is a more expensive write, bounded by the affected subgraph.
4. **Avoiding repeated recomputation:** A naive propagation pushes the change down every path, so a cell with many parents is recomputed many times and may show a stale value in between. Kahn's algorithm over the affected set computes each cell once. A cheaper extra is to stop at a cell whose new value equals its old value, but then the in-degree counting must still release its children.
5. **Ranges and other functions:** Expand small ranges into edges. For very large ranges such as `SUM(A1:A100000)`, store the range as one node and keep an interval index from cell to the ranges that contain it. For `SUM`, an update can then apply the delta directly. For `MAX`, a delta is not enough, so keep a heap or a segment tree per range.
6. **A shared online spreadsheet:** Shard the sheet by blocks of rows and columns. Keep the dependency graph near the data, and recompute on the server so all editors see the same values. Order concurrent edits with operational transforms or a central sequence number per sheet. Push recomputed cells to clients as diffs. Very wide fan-out can be recomputed in the background, with cells marked stale until it finishes.

## Pitfalls

**Pitfalls:**

1. Forgetting to remove the old dependency edges when a cell is overwritten. A stale edge creates false cycles and wrong propagation.
2. Mutating the graph before the cycle check. A rejected write must leave every map unchanged.
3. Missing the self reference `A1 = "=A1"`. The reachability search must check the target before the visited set.
4. Counting a repeated reference once. `=A1+A1` must add A1 twice, so keep the term list and do not collapse it into a set for evaluation.
5. Recursion depth. A chain of 3,000 cells overflows Python's default limit in a recursive DFS.
6. Parsing errors such as a trailing operator, a double operator, or a lowercase name. Normalize case and reject malformed formulas.
7. Treating an unset reference as an error. The stated choice is that it reads as 0.

## How to say it in the interview

**How to say it in the interview:**

1. "Before I start, which of these requirements are follow-ups? I plan to build the basic store first, test it, and then extend it." Confirm the default of 0 and the cell name format.
2. "Part 1 is a hash map from normalized cell name to integer, so both calls are $O(1)$." Write it and dry-run the example in one minute.
3. "Formulas make this a dependency graph. I will store parsed formulas and evaluate with DFS plus a memo, and a cell still on the stack means a cycle."
4. "If reads dominate, I will cache values and keep reverse edges. A write checks for a cycle first, then recomputes only the downstream cells in topological order with Kahn's algorithm."
5. "A write costs $O(F + R + A + E_A)$ for parsing, the cycle check and the recompute, and a read costs $O(1)$."
6. Close with the edge cases: overwriting removes old edges, a rejected write leaves the sheet unchanged, and `=A1+A1` counts twice.

## Note on the source examples

The source recorded no example inputs, so every example in `question.md` is constructed for this bank. No source example needed correction.
