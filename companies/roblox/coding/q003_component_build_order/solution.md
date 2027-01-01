# q003: Build order from dependency declarations with a fixed tie-break

**Clarifying questions:**

- When a component becomes buildable, does it wait for the current wave to end, or does it compete at once? This question matters most, because reports exist for both rules.
- Do ties follow a component's own declaration, its first appearance anywhere, or its name?
- Is a name that appears only as a dependency an error, or a component that depends on nothing?
- Can one component be declared twice, and can a row repeat a dependency?
- Does any cycle make the whole answer `["Error"]`, even when other components could be built?

Let $V$ be the number of components, $E$ the number of distinct dependency entries, and $T$ the total number of strings in the input.

**Brute force:** Rescan all the rows for each wave and collect the components whose dependencies are all done. A chain has $V$ waves, and each scan reads up to $V + E$ entries, so the time is $O(V(V + E))$. The tests use an even simpler rescan as their reference.

**Optimal approach:** Use Kahn's algorithm to find the wave number of each component, and then group the components by wave.

1. Read the rows into an ordered map from each component to its set of dependencies. Return `["Error"]` if any dependency is not a key.
2. For each row `["hair", "head"]`, draw the edge `head -> hair`. Count how many dependencies each component still waits for.
3. Put every component with a count of zero in a queue, with wave number 0. When a component leaves the queue, lower the count of everything that waits for it. A component whose count reaches zero joins the queue with a wave number one higher.
4. If some component never joined the queue, there is a cycle, so return `["Error"]`.
5. Walk the components in declaration order and append each one to the list for its wave. Join the lists.

The key insight is that the wave number is fixed by the graph alone. It is one more than the largest wave number among the dependencies. The queue handles waves in increasing order, so the dependency that finishes last has the largest number and sets the right value. The tie-break is then a separate step, and walking the rows in order does it without a sort.

A simpler version is also fine in an interview. Keep the current wave in a list, sort it by row index, output it, and collect the next wave. This costs $O(T + V \log V)$. The function `build_order_with_rules` works this way.

**Why it is optimal:** Take any input whose answer is not an error, and suppose an algorithm never reads one of its strings. Replace that string with a name that appears nowhere else. If the string was a dependency, the correct answer becomes `["Error"]`. If it was the first string of a component's only row, the correct answer now contains the new name or becomes `["Error"]`. The algorithm would still give its old answer, so it would be wrong. On inputs without repeated rows, every correct algorithm therefore reads all $T$ strings, and $O(T)$ matches this bound.

**Complexity:**

| Version | Time | Extra space |
|---|---|---|
| `build_order` | $O(T)$ expected | $O(V + E)$ |
| `build_order_without_waves` | $O(T + V \log V)$ | $O(V + E)$ |
| `build_order_with_rules` | $O(T + V \log V)$ | $O(V + E)$ |
| `course_order` with $n$ courses and $m$ pairs | $O(m + n \log n)$ | $O(n + m)$ |

In the rows for `build_order_with_rules`, $V$ also counts undeclared names when they are allowed. The times assume that hashing or comparing a name takes constant time. For long names, use the total number of characters for $T$, and note that sorting by name also pays for its string comparisons.

**Variants:**

1. **No waves:** Replace the queue with a min-heap keyed by row index. Pop the smallest key, output it, and push whatever it released. The result is the legal order that is smallest when you compare lists of row indices. At each step every legal continuation must start with a buildable component, and the heap picks the smallest one. This never blocks a later step, because finishing one component cannot make another one unbuildable.
2. **First appearance or name:** Only the rank table changes. The loop stays the same. Plain string order puts `"10"` before `"9"`, so convert the names to integers if the IDs are numbers.
3. **Own declaration, with undeclared names allowed:** Add each undeclared name as a component without dependencies. The source suggests the heap key `(declaration_row_index, first_seen_index)`. An undeclared name has no row, so this code ranks it after all declared names. For `[["b","y","x"],["a"]]` the wave order is `a, y, x, b`, and the first-appearance rule gives `y, x, a, b`.
4. **Numbered courses:** Use lists indexed by ID and a min-heap of IDs. The result is `[]` when no order exists, which is the usual convention for that problem.

The two release rules part ways on the fourth source example, `[["hair","head"],["torso"],["leg","torso"],["head"]]`. The wave rule gives `torso, head, hair, leg`. The heap gives `torso, leg, head, hair`, because `leg` has a lower row index than `head`. No source example is wrong. The heap version simply follows another rule.

**Follow-ups:**

1. **Numbered courses:** The dependency part stays the same: build the edges, count, and release at zero. Only the heap key and the error value change. IDs also need a range check, because `-1` would silently read the last list element in Python.
2. **Costs:** The table above gives them. Each component enters the frontier once, and each dependency entry is handled once. The logarithm comes only from the sort or the heap.
3. **A failing order test:** First check that the output is legal, because an illegal order means the edges are reversed or a count is wrong. If it is legal, find the first position that differs. Ask whether the expected component had just been released there. If it had, and older members of the wave were still waiting, the tests use the immediate rule. Read the requirement aloud with that case, and then swap the frontier.
4. **Better error messages:** Collect the missing names in the first check, together with the rows that use them. For a cycle, keep the components that were never released. Each of them still waits for at least one member of the same group, which can be itself. So start at any of them and follow such a dependency repeatedly. A name must repeat, and the part between the two visits is a cycle. This costs $O(V + E)$.
5. **Declarations arriving over time:** Before you accept a new component's row, search from the component along the "waits for me" edges. If the search reaches one of its new dependencies, the row would close a cycle, so reject it. This costs $O(V + E)$ per row. When rows arrive often, keep a topological order and search only the part between the two endpoints. That lowers the usual cost, but a bad case can still touch most of the graph.
6. **Many machines:** If each build takes one time unit and there are enough machines, the finish time is the number of waves. With different build times, the earliest finish of a component is its own time plus the largest finish among its dependencies. The answer is the largest finish overall. With a limited number of machines the general scheduling problem is NP-hard, so real systems use a priority such as the longest remaining path.

**Pitfalls:**

- A plain first-in, first-out queue fails the fourth source example. It outputs `torso, head, leg, hair`, because `torso` leaves the queue first and releases `leg` first. Each wave must be put in row order.
- The edge for `["hair", "head"]` runs from `head` to `hair`. Reversed edges still pass a test with independent components.
- The missing-name check must come before any order is returned. Do not add undeclared names silently.
- The error is the list `["Error"]`. The string `"Error"` fails the tests.
- A dependency listed twice must not be counted twice and removed once. The versions that use names remove duplicates first. `course_order` counts a repeated pair twice and also removes it twice, which is equally correct.
- The source advises you to practice both release rules, until you can change one into the other in less than five minutes.
- A recursive depth-first search hits Python's default recursion limit of 1000 on a long chain. All the code here is iterative.

**How to say it in the interview:**

1. "Each row says what a component needs, so the edge goes from the dependency to the component."
2. "Before I code, I want to confirm the order. In this example `torso` and `head` come out before `leg`, so I read it as whole waves with row order inside a wave. Is that right?"
3. "I will check for undeclared names first, then count the open dependencies of each component and release it at zero."
4. "I record the wave of each component. Walking the rows in order then fills the waves without sorting, so the time is linear in the input."
5. "If fewer components come out than went in, there is a cycle, and I return the error list."
6. "I will test independent components, a missing name, a two-component cycle and the two-wave example. If the tests want newly released components to compete at once, I swap the queue for a heap keyed by row index."
