# o020: Version dependency resolver

**Metadata:** kind coding, topic graph traversal, topological order and union-find, roles SWE and RE, level untagged, round phone screen (75 minutes), difficulty medium, frequency label medium, reported month May 2026, mentions 5 linked discussions, source a reported OpenAI interview (May 2026).

**Note on the source:** The source says that the full rules of this question are not known. It states that packages carry version requirements, such as version 1 of A needing B at 2.0 or later. It names parsing, queries and a resolver, and it says that there are four parts. The split into parts, the interface, every example, every variant and every follow-up below were written for this bank.

**What the source says about the round:**

- The amount of code is very large, and even 75 minutes are short. Candidates advise you to keep writing code and not to optimize.
- The question appears beside the transformer bug hunt (o005) and the NumPy puzzle (o007).
- One candidate described Part 4 as three binary classifiers that are written one by one. The source gives no more detail, so this entry does not guess at them.
- A small resolver is enough, and nobody expects the strength of a real SAT solver.
- Another rotation uses the same slot for a different question, which has no dependencies at all. It is o079 in this bank, so prepare both.

## Problem

A package registry holds published versions of packages. Each version can require other packages, and each requirement can limit which versions are acceptable. Build the registry, answer questions about it, and choose a set of versions to install.

**Part 1, parsing:** The registry arrives as lines of text. A line has a package name and a version. The word `requires` and a comma-separated list of requirements may follow.

```text
A v1 requires B >= 2.0, C < 3
B 2.0
```

- `parse_version(text)` returns the numbers of the version as a tuple, without trailing zeros.
- `parse_requirement(text)` returns a `Requirement(package, operator, version)`. The operators are `>=`, `<=`, `==`, `!=`, `>` and `<`. A bare name accepts any version. `Requirement.accepts(version)` tests a parsed version.
- `Registry(lines)` reads all the lines.

**Part 2, queries:**

- `versions(package)` returns the published versions, newest first.
- `matching(package, rules)` returns the versions that obey every rule, newest first.
- `requirements_of(package, version)` returns the direct requirements of one version.
- `dependents(package, version)` returns each `(package, version)` pair that directly requires the package and accepts that version.

**Part 3, resolving:** `resolve(registry, requests)` receives requests such as `["A", "C >= 2"]`. It returns one version for each package that must be installed. A result is valid under these rules:

1. Every request holds.
2. Every requirement of every selected version holds.
3. Each package has at most one version.
4. Each selected package is requested, or a selected version requires it.

Raise `ConflictError` when no valid result exists. When several results are valid, use this preference rule to pick one. List the requested packages in request order. Go through the list from the start. When a package gets its version, add its required packages to the end of the list in written order, unless they are already there. Compare two valid results at the first listed package where their versions differ. The result with the newer version there wins.

**Part 4, install order:** `install_order(registry, selection)` returns the selected packages so that each one comes after everything it requires. Among the packages that could come next, the alphabetically first one goes next. Raise `CycleError` when no order exists.

## Examples

All of these examples were written for this bank. The source gives only the wording "A v1 requires B >= 2.0" as an illustration.

```text
A v1 requires B >= 2.0
A v2 requires B >= 2.0, C < 2
B 1.0
B 2.0 requires C >= 1
B 3.0 requires C >= 2
C 1.0
C 2.0
```

| # | Call | Result |
|---|---|---|
| 1 | `parse_version("1.20.0")` | `(1, 20)` |
| 2 | `matching("B", ["B >= 2.0"])` | `["3.0", "2.0"]` |
| 3 | `dependents("B", "2.0")` | `[("A", "v2"), ("A", "v1")]` |
| 4 | `resolve(registry, ["A"])` | `{"A": "v2", "B": "2.0", "C": "1.0"}` |
| 5 | `resolve(registry, ["A", "C >= 2"])` | `{"A": "v1", "B": "3.0", "C": "2.0"}` |
| 6 | `resolve(registry, ["B >= 3", "C < 2"])` | `ConflictError` |
| 7 | `install_order(registry, {"A": "v2", "B": "2.0", "C": "1.0"})` | `["C", "B", "A"]` |

In example 4, `A v2` needs `C < 2`, so `B 3.0` cannot be used. In example 5, the request for `C >= 2` rules out `A v2`.

## Constraints

- The source states no size limits.
- The tests include a chain of 5,001 packages.
- One test has ten unrelated packages with three versions each, plus a conflict among three others. It must finish within one second.
- Use only the standard library.

## Variants

The source reports no variants. These three were written for this bank.

1. **Locked versions:** `resolve(registry, requests, locked)` also receives the versions that are installed now. A locked version ranks before every other version of its package, and the rest stay newest first. The lock is a preference, so the resolver may leave it when it must.
2. **Explain a conflict:** `conflicting_requests(registry, requests)` returns requests that cannot hold together. Dropping any single one from the result must make the rest satisfiable. Return an empty list when there is no conflict.
3. **True or false variables:** `build_clauses` turns the problem into clauses over variables of the form "this version is selected". It returns `(variables, clauses)`. The list `variables` holds one `(package, version)` pair for each version of each package that the requests can reach, and variable number `i + 1` stands for `variables[i]`. A clause is a list of signed variable numbers, such as `[-1, 3]`. It holds when at least one positive number names a true variable or at least one negative number names a false variable. `solve_clauses(variable_count, clauses)` finds values for any such clauses. It returns a list with one `bool` for each variable, or `None` when no values work. It raises `ValueError` when a clause names a variable that does not exist. `resolve_with_clauses` joins the two functions and returns any valid selection, without the preference rule.

## Follow-ups

The source reports no follow-ups. These were written for this bank.

1. How hard is this problem in general?
2. The registry has thousands of packages, and the resolver is slow. What do you change?
3. What changes when two versions of one package may be installed side by side?
4. How do you support ranges such as "compatible with 1.4", and pre-release versions?
5. How do you make builds repeatable when new versions appear every day?
6. How do you tell the user why the resolution failed?
7. The registry is remote, and reading the requirements of one version costs a network call. What changes?

## Assumptions

- **Four parts:** The source does not list them, apart from the remark about Part 4 above. This entry uses parsing, queries, resolving and install order.
- **Version text:** A version is one or more groups of ASCII digits joined by dots, with an optional lowercase `v` in front. Leading zeros in a group are accepted, so `1.01` equals `1.1`.
- **Equal versions:** Trailing zeros do not matter, so `2`, `2.0` and `v2` are the same version. Publishing the same version twice raises `ValueError`.
- **Boundaries:** `>=` and `<=` include the named version, and `>` and `<` exclude it.
- **Output text:** Results show each version as it was published, such as `v1`.
- **Names:** A package name starts with an ASCII letter and continues with ASCII letters, digits, `_` or `-`. Names are case-sensitive.
- **Spaces:** The registry skips blank lines. Spaces around a line, a requirement or an operator do not matter. `parse_version` accepts no spaces.
- **Repeated rules:** The same package may appear twice in one list, as in `B >= 2, B < 3`. Both rules apply.
- **Bad input:** Malformed text raises `ValueError`. A query about an unknown package or an unpublished version raises `ValueError` too. So does a call to `matching` with a rule that names another package.
- **Missing packages:** A requirement may name a package that nobody published. That is a failed requirement, so it can lead to `ConflictError`.
- **Circles:** Two packages may require each other, and `resolve` accepts that. Only `install_order` rejects it.
- **Self-requirement:** A version that requires its own package must satisfy that rule itself. It does not wait for itself in the install order.
- **Broken selection:** `install_order` raises `ValueError` when the selection does not meet a requirement.
- **Empty requests:** The result is an empty selection.
- **Unusable lock:** A locked version that is not published is ignored. Malformed lock text raises `ValueError`.
- **Order of dependents:** The result is sorted by package name, then newest first.
