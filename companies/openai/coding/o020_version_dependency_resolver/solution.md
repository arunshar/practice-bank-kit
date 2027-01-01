# o020: Version dependency resolver, solution

The source does not know the full rules, so this answer solves the four parts that question.md defines. It recommends two pieces: a topological sort with a count of open requirements, and a small backtracking search over the allowed versions. Both are below.

**Clarifying questions:**

- What does a version look like, and is `2` the same as `2.0`?
- Which operators can appear, and can one package have several rules?
- May two versions of one package be installed together? The answer here is no.
- Which valid result do you want: any, the newest, or the closest to what is installed?
- Can requirements form a circle, and is a circle a conflict? The source treats it as the signal for a conflict. Here `resolve` accepts a circle, and only `install_order` rejects it.
- Can a requirement name a package that does not exist?
- What should a failure report?

**Brute force:** Give each of the $P$ packages either no version or one of its $V$ versions. Check every combination against the rules, and keep the best valid one. That is $(V+1)^P$ combinations, and each check reads up to $R$ rules, so the time is $O((V+1)^P \cdot R)$. The tests use this method on small inputs.

**Optimal approach:** The four parts build on each other.

1. **Parsing:** Turn a version into a tuple of integers and drop trailing zeros. Tuple comparison then gives the right order, so `1.10` is newer than `1.9`. One regular expression reads a line, and another reads a requirement.
2. **Queries:** Sort the versions of each package once. Also build a reverse index from each package to the releases that mention it, so `dependents` does not scan the whole registry.
3. **Resolving:** Use backtracking with a jump. Keep a list of packages in the order they were asked for. Give each one its newest candidate that agrees with the choices so far. Undo choices when a package has no candidate left.
4. **Install order:** Run a topological sort on the selection, with a heap for the alphabetical tie rule.

The key insight in Part 3 is to remember who caused each failure. When a candidate is rejected, the code finds the first rule that it breaks. If that rule came from an earlier choice, or rejects an earlier choice, that package goes into the blame set. A request, or a rule that the candidate places on its own package, adds no blame. The package that asked for this one is in the set too. When all candidates fail, plain backtracking would change the most recent choice, even an unrelated one. The jump goes straight back to the most recent package in the blame set. The rest of the blame moves to that package, because those choices also share the fault if it runs out of candidates.

The jump is safe. As long as the blamed choices stay the same, the failed package is still required and each of its versions is still ruled out. Changing any other package cannot help, so the skipped combinations contain no valid result. The search therefore still finds the first valid result in preference order.

**Why it is optimal:** The resolving problem is NP-complete, so no polynomial-time algorithm is known, and none exists unless P equals NP. The proof has two halves.

- **It is in NP:** A selection has at most one version for each package, and one pass over the rules checks it.
- **It is NP-hard:** Take a 3-SAT formula. Make a package for each variable, with version 1 for false and version 2 for true. Make a package for each clause, with one version for each literal. That version requires the literal's variable at the matching value. Request all clause packages. A valid selection picks one true literal for each clause, so it exists exactly when the formula can be satisfied. One test runs this reduction.

The method here is therefore a search with good pruning. It has an exponential worst case. Parsing must read all the input, so its linear part cannot be avoided.

**Complexity:** Let $L$ be the input length, $N$ the number of releases, $P$ the reachable packages, $V$ the most versions of one package, and $R$ the reachable rules.

- **Parsing:** The time is $O(L + N \log N)$ version comparisons plus the sort of the package names. The space is $O(L)$.
- **Resolving:** The worst case is $O(V^P \cdot R)$ for $V \ge 2$, plus the work on blame sets. The extra space is $O(P^2 + PV + R)$, because each open package holds a blame set and a copy of its candidate list. When nothing conflicts, each package is settled at its first candidate, and the search is fast.
- **Install order:** The time is $O(P \log P + R)$, and the space is $O(P + R)$ for the selected packages.

**Variants:**

1. **Locked versions:** Move the locked version to the front of the candidate list. The sort is stable, so the others stay newest first. The search itself does not change.
2. **Explain a conflict:** Try to drop each request once. Leave it out if the rest still conflict, and keep it otherwise. This works because dropping a request never creates a conflict: an old valid selection stays valid after you remove the packages that nothing needs. It takes at most $K + 1$ calls to `resolve` for $K$ requests. The result cannot shrink, but another conflict in the same input may be smaller.
3. **True or false variables:** Use one variable for each reachable release. Each request becomes a clause that lists its acceptable versions. Two versions of one package give the clause "not both". Each rule of a release gives the clause "not this release, or one acceptable version". The solver applies forced values, picks an open clause, tries one of its literals both ways, and repeats (this is DPLL). The clauses permit extra packages, so the last step keeps only what the requests lead to. The "not both" clauses number $O(P V^2)$.

**Follow-ups:**

1. **How hard is it?** It is NP-complete, by the reduction above. Real registries are usually easier, because most packages accept many versions of what they need.
2. **It is slow on a large registry:** First load only the packages that the requests can reach. Next, choose the package with the fewest remaining candidates, because it fails early. That changes the preference rule, so agree on it first. Then store each learned conflict as a new rule, so that the search never repeats it. SAT solvers do this under the name clause learning, and the PubGrub algorithm does it for packages. The code here only jumps back, and it forgets the conflict afterwards.
3. **Two versions side by side:** If every requirer may have its own copy, drop the "one version" rule. Each requirement can then be met alone, and conflicts between requirers disappear. A release still fails when something it needs is missing. The cost is larger installs, and values from two copies may not work together. A middle way allows one version for each major number, and then the key becomes package plus major number.
4. **Compatible ranges and pre-releases:** Rewrite "compatible with 1.4" as `>= 1.4` and `< 2`, so the resolver does not change. A pre-release such as `2.0-rc1` sorts before `2.0`, so the version key needs an extra field. Offer pre-releases only when a rule names one.
5. **Repeatable builds:** Write the selection to a lock file with a content hash for each package. Install from that file without resolving. Resolve again only when the requests change or the user asks for an update, and pass the old file as `locked` to limit the changes.
6. **Why did it fail?** Variant 2 names a set of requests that clash. A better message shows the chain, such as "A needs B >= 2, and D needs B < 2". The blame sets already hold the packages involved, so store the rejecting rule beside each package and print the rules.
7. **Remote registry:** Fetch the version list and the requirements only when the search reaches a package, and cache them. Published versions should not change, so the cache of requirements stays correct. Fetch the likely next packages in parallel. Ask the server for an index with all requirements of a package in one response.

**Pitfalls:**

- Comparing versions as text puts `1.10` before `1.9`.
- `(2,)` and `(2, 0)` are different tuples, so `2 == 2.0` fails unless you drop trailing zeros.
- Taking the newest version of each package without backtracking fails example 5.
- A new choice must be checked in both directions. Earlier rules may reject it, and its own rules may reject an earlier choice.
- Undo must remove the rules and the newly requested packages of the choice. Otherwise the result holds packages that nothing needs.
- The blame set must include the package that asked for the failed one. Without it, the search can skip valid results.
- Recursion over a chain of 5,001 packages passes Python's default recursion limit of 1000, so the code uses its own stack.
- `str.isdigit` and `\d` accept non-ASCII digits, so the patterns use `[0-9]`.
- A circle is fine for `resolve`. Only the install order needs a graph without circles.

**Order of work in 75 minutes:** The source says that finished code matters more than speed. I write the parser and the registry first, then the queries, then a plain backtracking resolver, and then the install order. The jump, the locks, the conflict report and the clauses come only after all four parts pass their tests. In the plain version, a failed package returns to the choice before it. When two rules leave no version of a package, such as `B >= 2.0` and `B < 1.5`, the candidate list of `B` is empty and the search goes back.

**How to say it in the interview:**

1. "I will fix the version format first, and I will turn versions into integer tuples so that comparison is simple."
2. "The registry keeps versions sorted newest first, plus a reverse index for the question of who depends on a release."
3. "Resolving is NP-complete in general, so I will write a backtracking search that tries the newest version first."
4. "Each new choice is checked against earlier rules, and its own rules are checked against earlier choices. I will get that working and tested before I improve it."
5. "When a package runs out of versions, I jump back to the latest choice that caused it. Unrelated packages then stop multiplying the work."
6. "Last, I sort the selection so that requirements come first, and I report a circle. With more time I would add learned conflicts and a clear error message."
