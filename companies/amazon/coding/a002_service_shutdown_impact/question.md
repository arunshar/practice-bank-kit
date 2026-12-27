# a002: Services made unavailable by a shutdown

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** SWE, MLE | **Level:** not stated for the main question (one variant came from an L5 loop) | **Round:** phone screen and onsite coding, 45 minutes | **Reported:** Aug 2026 and Oct 2026 | **Mentions:** 11 | **Difficulty:** medium

**Source:** a reported Amazon interview (Oct 2026). The statement, one example, the variants and the follow-up titles were available. The approach and the two written follow-up answers were not, so everything in `solution.md` is original.

## Problem

A company runs many services, and some of them need others to work. A service becomes unavailable as soon as any service it depends on is unavailable.

You receive the dependencies and a set of services that are being shut down. Return every service that becomes unavailable as a result. Include the services that depend on a shut-down service only through a chain of other services.

The interviewer leaves the input format to you. This entry uses a list of `(consumer, dependency)` pairs, where `("A", "B")` means that A needs B.

```python
def affected_services(dependencies, shut_down) -> set[str]: ...
```

## Examples

**From the source:** The dependencies are listed as consumer, then dependency.

```text
A -> B
C -> B
D -> C
shut down: {B}
result:    {A, C, D}
```

D appears because D needs C, and C needs B.

**Added for this bank:** These use the same three dependencies.

| Shut down | Result | Reason |
|---|---|---|
| {C} | {D} | Only D needs C. |
| {A} | {} | Nothing needs A. |
| {B, C} | {A, D} | C was shut down on purpose, so it is not reported. |
| {} | {} | Nothing was shut down. |

## Constraints

- The dependencies contain no cycle. The source advises you to confirm this aloud before you code.
- The source gives no size limits. Assume that the lists can be large and that a dependency chain can be tens of thousands of services long.
- The result is a set, so its order does not matter.

## Variants

The source describes variants 1 to 3 directly. It names variants 4 and 5 only by comparing them to well-known problems, so their exact rules here are this bank's choice.

1. **Map input:** The input is a map from each service to the list of services that directly depend on it. Write `affected_from_dependents(dependents, shut_down)`.
2. **Class version:** A `Service` has a `name` and a `depends_on` list. Write a `ServiceRegistry` whose `shutdown(services)` method returns the affected set.
3. **Courses (LC 207, and LC 210 for the order):** There are `n` courses, and `[a, b]` means that b must be taken before a. Decide whether every course can be finished. Write `can_finish_courses(n, prerequisites)`. The interviewer may present it with a very short prompt, so ask whether the goal is an order, a reachable set or a cycle check.
4. **Recipes and supplies (compared to LC 2115):** Each item lists all the ingredients it needs, and an ingredient may be another item. Return the items that can be made from the starting supplies. Write `makeable_items(needs, supplies)`. An AWS security team at L5 asked a round like this one. The full entry is a076.
5. **What is needed to make something (compared to LC 2050):** The same L5 loop asked a second dependency round straight after the first. The candidate compared it to scheduling courses in parallel. This bank asks for the fewest months to finish all courses when course i takes `months[i]` and any number can run together. Write `minimum_months(n, prerequisites, months)`. The full entry is a077.

## Follow-ups

1. Return one valid order of the courses. Write `course_order(n, prerequisites)`.
2. If the courses contain a cycle, return the courses on that cycle. Write `find_course_cycle(n, prerequisites)`.
3. Is there another approach? Write `affected_services_alternative(dependencies, shut_down)`.
4. Is your traversal BFS or DFS? Are you sure? The interviewer may repeat this question.
5. What are the time and space costs? Trace a small example by hand.

## Assumptions

- **Services that were shut down:** They are never in the result, even when one of them depends on another. The source example leaves B out but does not cover the second case.
- **Partial failure:** Losing one dependency is enough to make a service unavailable. There are no backups or optional dependencies.
- **Cycles:** The input should have none. If one appears, the shutdown functions still finish and return the correct reachable set. A service that depends on itself changes nothing.
- **Duplicates:** Repeated pairs and repeated shut-down names have no extra effect.
- **Unknown names:** A list of pairs cannot show a service that has no dependencies and no consumers. An unknown shut-down name therefore affects nothing. The class version has a full list of services, so there it raises `ValueError`.
- **Class version:** `shutdown` answers a what-if question and does not change the registry. A repeated service name or an undeclared dependency raises `ValueError`.
- **Names:** A name is a non-empty string and is case-sensitive. A bare string in place of a collection of names raises `ValueError`, and so does an entry that is not a pair.
- **Courses:** Labels run from 0 to n - 1, and anything else raises `ValueError`, including negative labels. Zero courses can be finished, and their order is the empty list.
- **No valid order:** `course_order` returns `None`, which keeps this case apart from the empty order of zero courses.
- **Cycle output:** Any one cycle is accepted, starting anywhere on it. Each course is a prerequisite of the next, and the last is a prerequisite of the first. The result is empty when there is no cycle.
- **Recipes:** Supplies never run out, and an item with no ingredients can be made. An item that is only in the supplies is usable but is not reported as made.
- **Months:** Each duration is an integer of at least 0. A cycle gives `None`, and zero courses take 0 months. A course may start in the same month that its last prerequisite ends.
