# g110: Feature rollout with country and version gates and dependency cycle reporting (online assessment problem 2)

**Metadata:** kind coding, topic graph traversal, topological order and union-find, roles SWE II early career, level early career, round online assessment on HackerRank (problem 2 of 2, 90 minutes total, 60 minutes shown for this problem), AI helper enabled in the platform, difficulty hard, reported month May 2026, mentions 1 (single report), source a reported Google interview (May 2026).

## Problem

You extend a system that decides whether a user receives a feature. For each pair of user and feature it returns a decision with `enable` (bool) and `reason` (string). The assessment gives starter code. Most of the work is to repair a parser and to complete `evaluate(feature, user)`.

1. **Country gate:** Each feature has a set of allowed countries. A user from another country is rejected with the country reason. The starter code has a helper for this check, and you should use it.
2. **OS version gate:** Android and iOS each have a minimum version. A user below the minimum is rejected with the version reason.
3. **Both gates:** Both gates are always checked. When both fail, the reason is a separate combined reason.
4. **Dependencies:** A feature may depend on other features. You look at them only when both gates pass.
5. **Parser bug:** A text manifest lists the dependencies. The provided parser puts several dependencies into one string. It must return one entry for each dependency.
6. **Cases to support:** The starter `evaluate` handles only a feature with no dependency. Add these cases.
   1. The feature has exactly one dependency.
   2. The dependency is itself part of the current rollout batch. Evaluate it for the same user and pass its result up. Do not reject automatically.
   3. A direct cycle A, B, A must be reported.
   4. A depends on B, and a cycle lies further down from B. The report must reach A.
   5. For the cycle A, B, C, D, A, the report must include A, the feature you started from.
   6. The same report must list B, C and D as well.

**Interface for practice (not from the source):**

- `FeatureRule(countries, min_android, min_ios)` describes one feature of the batch. `allows_country(country)` is the country helper.
- `User(country, platform, version)` has platform `"android"` or `"ios"`.
- `parse_version(text)` returns the numbers of a dotted version without trailing zeros.
- `parse_manifest(text)` returns a dictionary from each listed feature to its list of dependencies.
- `RolloutSystem(rules, manifest_text="", released=())` receives the batch rules by name, the manifest text and the names of features that are already live.
- `evaluate(feature, user)` returns `ResultDecision(enable, reason, cycle=())`.

**A faulty parser to repair (a reconstruction of the described bug):**

```python
def parse_manifest(text):
    table = {}
    for line in text.splitlines():
        name, _, rest = line.partition(":")
        table[name.strip()] = [rest.strip()] if rest.strip() else None
    return table
```

## Examples

The source shows no examples. All of the data below was written for this bank.

```text
A: B
B: C, D
D: R
E: F
F: E
G: E
```

The batch holds A to G. R is already released. Every feature allows `{"US"}` with Android 12 and iOS 16, except that C needs Android 15. The name `user` means `User("US", "android", "14")`.

| # | Call | enable | reason | cycle |
|---|---|---|---|---|
| 1 | `evaluate("D", user)` | True | `enabled` | `()` |
| 2 | `evaluate("C", user)` | False | `os version too old` | `()` |
| 3 | `evaluate("A", user)` | False | `os version too old` | `()` |
| 4 | `evaluate("C", User("FR", "android", "14"))` | False | `country not allowed and os version too old` | `()` |
| 5 | `evaluate("D", User("FR", "android", "14"))` | False | `country not allowed` | `()` |
| 6 | `evaluate("E", user)` | False | `dependency cycle: E -> F -> E` | `("E", "F")` |
| 7 | `evaluate("G", user)` | False | `dependency cycle: E -> F -> E` | `("E", "F")` |

## Constraints

The source states none. For practice, assume up to 10,000 features and 100,000 dependency entries. A chain of dependencies may be thousands of features long.

## Variants

The source shows no variants.

## Follow-ups

The source shows no follow-up questions. These were written for this bank.

1. How would you answer many (user, feature) pairs quickly?
2. How would you report every cycle in the manifest before the rollout starts?
3. What changes if a dependency needs only one of several features?
4. What happens when the manifest or the rules change while requests are served?
5. The visible tests pass, but another starter file may call a method on `None`. What do you do?

## Assumptions

- **Reason strings:** The source does not show them. This bank uses `enabled`, `country not allowed`, `os version too old`, `country not allowed and os version too old`, `dependency cycle: X -> Y -> X` and `unknown dependency: NAME`.
- **Manifest format:** Each line is `feature: first, second`, and the delimiter is a comma. Blank lines are skipped. A line with nothing after the colon, or with no colon, has no dependency. Empty items and repeated names are dropped. Two lines for one feature raise `ValueError`.
- **Names:** A name is not empty and holds no whitespace, comma or colon. Names and country codes are case sensitive.
- **Versions:** A version is dot-separated runs of the digits 0 to 9, compared as numbers. `14` equals `14.0`. A user exactly at the minimum passes. A bad version or platform raises `ValueError`.
- **Rollout batch:** The batch is the set of features that have a rule. A released feature is enabled for every user, and its gates and dependencies are not checked. A name cannot be both.
- **Unknown names:** A dependency that is neither in the batch nor released rejects the feature. Asking about such a feature directly raises `ValueError`.
- **Several dependencies:** All of them must pass. They are checked in written order, each one fully before the next. The first failure decides the answer, so a cycle behind a later dependency is not reported.
- **Failure of a dependency:** The feature returns the same reason and cycle as the failing dependency.
- **Cycle contents:** The cycle lists only the features on the loop, each once, in dependency order. It starts at the first loop member that the check reached. A feature that only leads into the loop is not listed. A feature that depends on itself is a cycle of one.
- **Failed gates and cycles:** A feature that fails a gate has its dependencies left unread, so no cycle is reported through it.
- **Second starter file:** The source mentions a call on an object that may be `None` but does not show the code. The practice version does not reproduce it.
