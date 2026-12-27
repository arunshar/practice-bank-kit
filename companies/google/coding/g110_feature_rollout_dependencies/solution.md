# g110: Solution

**Clarifying questions:**

- What are the exact reason strings, and does a dependency failure keep the child's reason?
- What is the manifest delimiter, and can a line have no dependency?
- With several dependencies, must all pass, and which failure should I report?
- Should the cycle report hold only the loop, or also the path that leads into it?
- Is a dependency outside the rollout batch already live, or is it an error?
- How long can a dependency chain be?

**Brute force:** Parse the manifest. To evaluate a feature, check its gates and call the same function on each dependency, passing a copy of the path. A name that is already on the path is a cycle. This is correct, but it checks a shared dependency once for every path that reaches it. In a chain of $k$ diamonds there are $2^k$ paths, so the time is exponential. Deep chains also exceed Python's recursion limit.

**Optimal approach:** Walk the dependency graph depth first with three states for each feature.

- A feature is **untouched** before the walk reaches it.
- It is **on the path** while its dependencies are being checked.
- It is **passed** after all of them succeed.

The key insight is that reaching a feature that is on the path means there is a loop. The loop is exactly the part of the path from that feature to the end, so slicing the path names every member. Reaching a passed feature needs no work, because everything below it already succeeded. The gates run once when a feature is first entered. An explicit stack of iterators replaces recursion.

The structured result carries the decision and the cycle together. A child's failure ends the walk and becomes the answer for the entry feature. This one rule covers cases 2 to 6.

**Why it is optimal:** Consider a feature that is enabled. Suppose a method answers without reading one dependency entry that the walk can reach. Change that entry to the name of the feature that owns it. The feature now depends on itself, so the correct answer changes, but the method cannot notice. So a single call that reuses no earlier work must read every reachable feature and entry in the worst case, which is $\Omega(V + E)$. The walk does $O(V + E)$ work.

**Complexity:**

- Construction reads the manifest once, so it is linear in the length of the text.
- One `evaluate` call takes $O(V + E)$ time over the reachable part and $O(V)$ extra space. It treats a version and a name as short strings.
- Answering $P$ pairs costs $O(P(V + E))$, because no result is kept between calls.

**Variants:** The source shows none.

**Follow-ups:**

1. **Many pairs:** For one user, keep the set of passed features across calls, and store each failure by entry feature. A passed result does not depend on the path. A cycle report does, because it starts at the first member reached, so I would not reuse it for another entry. Users with the same country, platform and version also share results, so I would cache by that triple.
2. **Every cycle before rollout:** Listing all simple cycles can take exponential output, because a dense graph has exponentially many. I would report the strongly connected components with Tarjan's algorithm in $O(V + E)$. A component with two or more features, or with a self-edge, contains a cycle. This check ignores users, so it finds loops that the gates would hide.
3. **One of several:** A group passes when any member passes. A cycle in one choice must then not end the whole walk, because another choice may succeed. A feature is enabled only if it can be built from features already enabled. I would compute this by starting from features with no needs and releasing the others as their groups are met.
4. **Live changes:** I would build a new immutable `RolloutSystem`, validate it, and swap one reference. Each request then sees one consistent version, and caches belong to that version.
5. **The `None` call:** I would fix it if time allows. Hidden tests are not visible, so two passing visible tests do not show that the code is right. I would search for the lookup that can return `None`, add a guard, and rerun the tests.

**Pitfalls:**

- Returning after the first failed gate hides the combined reason.
- Comparing versions as strings puts `"9"` above `"10"`.
- A parser that returns `None` for an empty line breaks the later loop or string call.
- A broad condition such as `if len(deps) > 1` skips the case with one dependency.
- One visited set cannot tell a shared dependency from a loop. The path must be tracked separately.
- A feature must leave the path when it finishes.
- Reporting the whole path includes features that only lead into the loop.
- Rejecting a dependency only because it is in the batch is wrong. It must be evaluated.

**Notes on the assessment:** The report says that pasting failing test output into the AI panel helped to find the bug. It refused questions about how Python `split` and `strip` behave and was weak on `None` attribute errors, so know those yourself. Prefer a small patch to the parser over a rewrite. Before the timed part, spend about 5 minutes trying the AI panel on the sample problem, so you learn what it refuses.

**How to say it in the interview:**

1. "I will restate the order: both gates first, then dependencies only if both pass."
2. "I will fix the parser first with a small change, and make an empty line give an empty list."
3. "`evaluate` will return a decision plus an optional cycle, so failures can pass upward unchanged."
4. "I will walk the dependencies depth first and keep the current path, so a repeat shows me the whole loop."
5. "I will remember passed features, which keeps one call linear, and use a stack to avoid deep recursion."
6. "I will test no dependency, one dependency, a shared dependency, a direct loop, a long loop and a loop below the entry."
