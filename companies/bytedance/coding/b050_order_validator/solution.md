# b050: Order validator with dependent rules, solution

The source gives no example, so there is no source example to check. The source leaves the interface open on purpose, and the code follows the choices in `question.md`.

**Clarifying questions:**

1. Does a prerequisite only fix the order, or must it also pass before the next rule runs? I assume that it must pass, and I offer the other reading as an option.
2. Should validation stop at the first failure or report all failures? I assume that it reports all of them.
3. What does an order look like, and is the price range for each item or for the total? I assume a list of items with a name and a price in whole cents, and a range for each item.
4. Are the price limits inclusive? I assume that both are.
5. What happens to dependents when a rule is removed? The source says that they inherit the prerequisites of the removed rule.
6. What should happen for a duplicate name, an unknown prerequisite or a cycle? I assume a `ValueError` and no change to the state.
7. Can callers add an edge between two existing rules? This matters because it is the only call here that can create a cycle.

**Brute force:** Store the rules in a list. To validate, scan the list again and again, and run the first rule that has not run yet and whose prerequisites are all done. With $V$ rules and $E$ edges, each scan can look at every edge, and there are $V$ scans. This costs $O(V(V + E))$ time for each order. It is correct and easy to write, and the tests use the same idea as their reference.

**Optimal approach:** Store each rule once by name, and keep two sets for it: its prerequisites and its dependents. The two directions serve different calls. Ordering needs "who waits for me", blocking needs "whom do I wait for", and removal needs both.

The design rests on three facts:

- **A new rule cannot create a cycle:** A cycle through a rule needs an edge out of it. A rule that was just added has no dependents, so it has no edge out.
- **A late edge needs one search:** The edge $p \to r$ closes a cycle exactly when a path from $r$ to $p$ already exists. A search from $r$ along the dependents answers this. The case $p = r$ is covered because the search starts at $r$.
- **Removal keeps the order between survivors:** Deleting rule $m$ replaces each path $p \to m \to s$ with the edge $p \to s$. Every new edge stands for an old path, and every old path through $m$ still has a replacement. The remaining rules can therefore reach each other exactly as before. A cycle after the removal would imply a cycle before it, so the graph stays acyclic.

Validation has two steps:

1. Build the execution plan with Kahn's algorithm. Count the prerequisites of each rule, put the rules with count 0 in a heap, and pop them one at a time. Each pop lowers the count of its dependents. The heap is keyed by the time of insertion, so the order is the same on every run.
2. Walk through the plan. Run a rule only when all its prerequisites are in the set of passed rules. Skipped rules never enter that set, so blocking spreads to later rules without extra code.

The plan is cached, and each change to the rules clears it. Orders usually arrive much more often than rule changes, so most validations skip step 1.

Here is example 4, where `remove_rule("m")` runs:

| | Before | After |
|---|---|---|
| prerequisites of `m` | `a`, `b` | the rule is gone |
| prerequisites of `x` | `m` | `a`, `b` |
| prerequisites of `y` | `m` | `a`, `b` |
| dependents of `a` | `m` | `x`, `y` |
| dependents of `b` | `m` | `x`, `y` |

**Why it is optimal:** The claims here are limited to what I can argue.

- **Checks:** An order that passes needs all $V$ checks to run. If a program skipped one check, that check could be the one that fails, and the program would give the same answer in both cases. The code runs each check at most once.
- **Ordering:** The plan does constant work for each rule and edge, plus heap work of $O(V \log V)$. The heap only provides the fixed tie rule. With a plain queue the cost is $O(V + E)$, but ties would then follow the queue and not the time of insertion.
- **Removal:** Let the rule have $a$ prerequisites and $b$ dependents. If no direct edge existed between the two groups, the result has $ab$ new edges. Any method that stores direct edges must write all of them, so $\Omega(ab)$ is needed for this representation. Follow-up 2 uses another representation to avoid it.

**Complexity:** Let $a$ and $b$ be the numbers of prerequisites and dependents of the rule in the call. Let $n$ be the number of items in the order. Set and dictionary costs are expected costs.

| Operation | Time |
|---|---|
| `add_rule` | $O(a)$ |
| `add_dependency` | $O(V + E)$ for the cycle search |
| `remove_rule` | $O(1 + a + b + ab)$ |
| building the plan after a change | $O(E + V \log V)$ |
| `validate` with a cached plan | $O(n + V + E)$ plus the time of the checks |
| each built-in check | $O(n)$ |

The space is $O(V + E)$. Repeated removals can raise $E$, up to at most $V(V-1)/2$ for an acyclic graph.

**Variants:**

1. **Stop at the first failure:** The loop checks one more condition before each rule. I put the rules that did not run into `skipped`, so the caller sees that they were not tested. This option suits a fast rejection path. Collecting all failures suits a user who must fix the order.
2. **Order only:** The loop ignores the set of passed rules. This reading fits rules that share prepared data and do not depend on each other's result. It is unsafe when a check relies on something that its prerequisite verified.

**Follow-ups:**

1. **Rewiring on removal:** Copy the two neighbor sets, delete the edges of the rule, and add the union in both directions. It costs $O(1 + a + b + ab)$. It cannot create a cycle, because each new edge replaces an old path. Sets also remove duplicates, so nothing breaks when the direct edge already existed. If the interviewer wants the dependents to be removed or the call to be refused, only this method changes.
2. **Avoiding many new edges:** Keep the removed rule in the graph and mark it as inactive. It has no check, and it counts as passed exactly when all its prerequisites passed. Every rule then passes, fails or is skipped as it would be with rewiring, and a removal costs $O(1)$. The plan must pop a ready inactive node before any active rule. Otherwise the node waits its turn in the heap, its dependents become ready later, and the tie order can differ from the rewired graph. The price is that inactive nodes stay in memory and in each plan. A cleanup step can delete an inactive node when $ab \le a + b$, because the new edges then do not outnumber the old ones. An inactive node also makes it possible to enable the rule again. The reference model in the tests keeps removed rules in this way and looks through them to find the nearest active rules. It agrees with the rewiring code on random operations.
3. **Loading from a file:** Read all names first and reject duplicates and unknown prerequisites. Then add every edge, and run Kahn's algorithm once. If the plan is shorter than the number of rules, a cycle exists, and the rules left over contain it. This costs $O(E + V \log V)$. Calling `add_dependency` for each edge would cost $O(E(V + E))$ because of the repeated search. Build a new validator and swap it in only after it is valid.
4. **Many threads:** Use one lock for writers. Each writer changes the graph, builds a new immutable plan while it holds the lock, and publishes it with one reference assignment. A reader takes the current plan once and uses it for the whole order, so it never sees half of a change. The code already uses an immutable plan for each run. It still builds the plan lazily and has no lock, so it is not safe for threads as written.
5. **Slow remote checks:** Start every rule whose prerequisites passed, and use a bounded worker pool. When a rule finishes, lower the counts of its dependents and start those that become ready. With enough workers and only the checks counted, an order that passes takes the time of the slowest dependency chain. Each remote call needs a timeout. I would also separate "the rule failed" from "the rule could not be checked", because the second case may deserve a retry. Results should be reported in plan order so that the output stays stable.
6. **Working with the assistant:** I decide the interface, the schema and the error rules first, and I say them aloud. Then I give the assistant one small part at a time, such as "write `remove_rule` that updates both edge sets". I read each change before I accept it. In this problem I look for six mistakes:
   - The code updates only one edge direction.
   - The cycle search runs in the wrong direction.
   - A cached plan is not cleared after a change.
   - A rejected `add_rule` leaves half of its edges behind.
   - A price limit is exclusive by accident.
   - A deep chain hits Python's default recursion limit of 1000.

   I write the expected values of the tests myself. An assistant that writes both the code and the tests can repeat the same mistake in both.
7. **Fifteen minutes left:** I deliver `add_rule`, `remove_rule` with rewiring, `validate` and the two built-in rules, with no cache and no late edges. Prerequisites must then exist when a rule is added, and rewiring only links an older rule to a newer one. The insertion order is therefore a valid execution order, and Kahn's algorithm is not needed yet. Four tests come next: one pass, one failure for each built-in rule, one blocked rule and one removal. I say what is missing.

**Pitfalls:**

- Deleting a rule without rewiring lets a dependent run even though an earlier rule failed.
- Updating one edge direction only gives a graph that looks right until the next removal or cycle search.
- A cached order must be cleared in all three methods that change the graph.
- Checking the prerequisites one by one while writing edges leaves a half-added rule after an error. Check everything first.
- A check that returns `True` for "passes" would be read as a message. The code raises `TypeError` for it.
- A bare string is iterable in Python, so `prerequisites="ab"` would mean two rules named `a` and `b`. The code rejects it.
- `isinstance(True, int)` is true in Python, so a price of `True` needs its own test.
- Prices as floating-point numbers bring rounding problems at the limits. Whole cents avoid them.
- A recursive search fails on a long chain. The code uses an explicit stack and a heap, and a test runs a chain of 5000 rules.

**How to say it in the interview:**

1. "The interface is open, so I will first fix the order schema, the result format and the error rules. Does a failed prerequisite block the rules after it, and do you want all failures or only the first?"
2. "I store each rule once and keep both its prerequisites and its dependents as sets. Validation runs a topological order, and ties go to the rule that was added first."
3. "Adding a new rule cannot create a cycle. Adding an edge between existing rules can, so I search from the rule to the new prerequisite and reject the edge if I find a path."
4. "On removal, I connect each prerequisite to each dependent. Every new edge replaces an old path, so the order between the other rules stays the same and no cycle appears. It costs the product of the two degrees."
5. "I will let the assistant draft one method at a time. I will review both edge directions and the cache, and I will write the expected test values myself."
6. "Now I run the tests: the price limits, a blocked chain, a removal in the middle, a rejected cycle, and a random comparison with a slow model."
