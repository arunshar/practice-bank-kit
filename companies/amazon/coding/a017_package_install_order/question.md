# a017: Install packages with dependencies or return the build order

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** SWE | **Level:** not stated | **Round:** phone screen and onsite coding | **Reported:** Aug 2026 and Sep 2026 | **Mentions:** 3 | **Difficulty:** medium

**Source:** a reported Amazon interview (Sep 2026). The full question page was available. It gave the rules, one variant and one follow-up in prose, but no example with concrete data.

## Problem

You receive a map from each software package to the packages that it needs directly. A package can be installed only after everything it needs is installed. Those packages can have needs of their own.

You also receive the name of one target package. Return an ordered list that holds the target and every package it needs, directly or through other packages. Each package must come after everything it needs, so the target is last.

The source suggests two practice targets of 15 minutes each. The first is for the base problem, and the second is for the rerun follow-up below.

The data can contain a circular dependency. Your code must detect one and stop with an error.

```python
def build_order(dependencies: Mapping[str, Iterable[str]], target: str) -> list[str]: ...
```

The interviewer also expects you to state the time, the extra space, and the total space when the input map is counted.

## Examples

The source has no worked example. It only suggests two shapes to try by hand: a diamond, and a graph with a dependency that points back. All the data below was written for this bank.

**A diamond:**

```text
app  needs lib, log
lib  needs core
log  needs core
core needs nothing
game needs core

target: app
valid:  [core, lib, log, app]  or  [core, log, lib, app]
```

The shared package `core` appears once, and `game` is absent because `app` does not need it.

**One dependency that points back:**

```text
app  needs lib
lib  needs core
core needs lib

target: app
result: an error, because lib and core need each other
```

**Small cases:**

| Map | Target | Result |
|---|---|---|
| core needs nothing | core | [core] |
| app needs app | app | error |
| app needs lib, and lib is not in the map | app | error |

## Constraints

- The source gives no size limits. Assume that a chain of needs can be tens of thousands of packages long.
- A package that several others need must appear only once.
- An error must be raised for any circular dependency that the target can reach.

## Variants

The source describes both variants. The function names in Python style are this bank's choice.

1. **Install version (phone screen):** Each package is now an object with an `install()` method. That method installs only that one package and ignores its needs. Write `install_with_dependencies(package)` so that everything the package needs is installed first. This bank places the method on a `PackageInstaller` class, which receives the map.
2. **Task execution:** The input is a map from each task to its prerequisites, and there is no single target. Return an order that runs every task legally, or report a circular dependency. Write `task_order(prerequisites)`.

## Follow-ups

1. **Rerun after a change (from the source):** Some tasks have changed since the last full run. Find every task that must run again, including tasks that are affected only through other tasks. Return them in a valid order. Write `tasks_to_rerun(prerequisites, changed)`.
2. **Skipped prerequisites (from the source):** When is it safe to leave an unchanged prerequisite out of the rerun?
3. **Stopping on an error (added for this bank):** What state is the machine in when a cycle is found, or when one `install()` call fails halfway?
4. **Parallel installs (added for this bank):** How would you change the design if independent packages could be installed at the same time?

## Assumptions

- **Cycle behavior:** The source leaves this open. This bank raises `CycleError`, a kind of `ValueError`. Its `cycle` attribute lists the names around the cycle, and the first name is repeated at the end.
- **Order among independent packages:** The source leaves this open. Any valid order is accepted, and the tests check validity only.
- **Cycles elsewhere:** `build_order` and the installer look only at what the target needs. A cycle or an unknown name in an unrelated part of the map is not an error. `task_order` and `tasks_to_rerun` cover the whole map, so any cycle is an error there.
- **Unknown names:** Every package must have its own entry in the map, even when it needs nothing. A reachable name without an entry raises a plain `ValueError`, and so does an unknown target or changed task.
- **Names:** A name is a non-empty string. Any other value raises `ValueError`, and so does a bare string where a collection of names is expected.
- **Repeats and self-needs:** A name that is listed twice counts once. A package that needs itself is a cycle.
- **Installer safety:** If a cycle or an unknown package is found, nothing from that call is installed.
- **Installer memory:** One `PackageInstaller` never installs the same package twice, even across calls. A package counts as installed only after its `install()` returns. If `install()` raises, the error reaches the caller, and a later call can continue from there.
- **Stable map:** The map does not change while an installer is using it. Package objects can be used as map keys. The needs of a package object are a list or another collection that can be read again, because a retry reads them a second time.
- **Rerun result:** The changed tasks are part of the result. An empty change set gives an empty list. Unchanged tasks outside the result still have valid results from the last run.
- **Empty map:** `task_order` returns an empty list.
