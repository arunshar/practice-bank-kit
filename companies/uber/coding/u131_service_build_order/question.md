# u131: Build order for one target service

**Metadata:** kind: coding | topic: graph traversal, topological order and union-find | roles: SWE | level: not tagged, but the title of one related report names a staff role | round: phone screen, 60 minutes | reported month: Dec 2025 (last asked 2025-12-01) | mentions: 4 | difficulty: medium | listed frequency: medium

**Source:** a reported Uber interview (Dec 2025). The full question page was available. It gave the rules and one follow-up in prose, but no signature, no limits and no worked example. It says that the problem is equivalent to a well-known pair of practice problems about course prerequisites. Parts of the answer start from the Amazon bank (a017), which has a similar problem with package names in a map.

## Problem

A system has `n` services. You receive a list of pairs, and the pair `(a, b)` says that service `a` depends on service `b`. Service `b` must therefore be built before service `a`. Services can depend on each other through other services.

You also receive one target service. Return a build order for it, which is a list that holds the target and every service that it needs, directly or through other services. Each service appears once, and it comes after everything that it depends on. Services that the target does not need must not appear. Any valid order is accepted.

For the base problem, you may assume that the dependencies contain no cycle.

The source gives no signature. This bank labels the services `0` to `n - 1` and uses this one:

```python
def build_order(n: int, pairs: Sequence[tuple[int, int]], target: int) -> list[int]: ...
```

The interviewer asks for the exact time and space cost, and a vague answer counts against you. Say what each letter in your bound stands for.

## Examples

The source has no worked example. All of these are mine.

**Example 1:** `n = 5`, `pairs = [(0, 1), (0, 2), (1, 3), (2, 3), (4, 3)]`, `target = 0`.

The answer is `[3, 1, 2, 0]` or `[3, 2, 1, 0]`. Services 1 and 2 share service 3, which appears once. Service 4 is absent, because service 0 does not need it.

**Small cases:**

| `n` | `pairs` | `target` | Result |
|---|---|---|---|
| 1 | `[]` | 0 | `[0]` |
| 3 | `[(0, 1), (1, 2)]` | 1 | `[2, 1]` |
| 3 | `[(0, 1), (0, 2), (1, 2)]` | 0 | `[2, 1, 0]` |
| 3 | `[(1, 2), (2, 1)]` | 0 | `[0]`, because service 0 does not need the cycle |

## Constraints

The source gives no size limits. For practice, take `n` and the number of pairs up to 100,000, and assume that a chain of dependencies can be as long as `n`.

## Variants

1. **Cycles (source follow-up):** The dependencies can now contain a cycle. The source accepts an empty result or an error. In this bank, `build_order` raises `CycleError`, and `build_order_or_empty(n, pairs, target)` returns `[]`.
2. **A second method (source preparation):** The source advises you to have two different methods ready. Write `build_order_or_empty` with a method that differs from `build_order`.
3. **All services (related problem):** There is no target. Return an order of all `n` services, or raise `CycleError`. Write `full_build_order(n, pairs)`. This is the related problem that the source names.
4. **Many targets (bank):** The graph is fixed, and targets arrive one after another. Write a class `BuildPlanner(n, pairs)` with a method `build_order(target)`.
5. **Parallel builds (bank):** Any number of services can be built at the same time, and each build takes one round. Return the list of rounds for the target, with as few rounds as possible. Every service goes into the earliest round that is possible for it. Write `build_rounds(n, pairs, target)`. Example 1 gives `[[3], [1, 2], [0]]`.

## Follow-ups

The first three follow-ups come from the source. The others are mine.

1. The graph has a cycle. How do you notice it, and what do you return?
2. What exactly are your time and space costs, and what do the letters mean?
3. Which part of the graph matters for one target, and how do you find it?
4. What happens when a chain of dependencies is 100,000 services long?
5. One service has changed. Which services must be built again, and in which order?

## Assumptions

- **Labels:** Services are the integers `0` to `n - 1`. Any other label in a pair or as a target raises `ValueError`, and so does a boolean.
- **Number of services:** `n` is an integer of at least 0. With `n = 0` there is no valid target, and `full_build_order` returns `[]`.
- **Pairs:** Each pair is a tuple or a list with two labels. Anything else raises `ValueError`. Bad labels are rejected even in pairs that the target does not need.
- **Repeated pairs:** A pair that is listed twice means the same as one copy.
- **Self-dependency:** The pair `(a, a)` is a cycle.
- **Cycles elsewhere:** Only a cycle that the target can reach matters for the functions with a target. In `full_build_order`, any cycle is an error.
- **Cycle report:** `CycleError` is a kind of `ValueError`. Its attribute `cycle` lists the services around the cycle. Each one depends on the next one, and the first is repeated at the end.
- **Empty result:** A valid order holds at least the target, so `[]` from `build_order_or_empty` means only that a cycle was found.
- **Ties:** Any valid order is accepted, and the order inside one round does not matter.
- **Input safety:** No function changes `pairs`. `BuildPlanner` copies what it needs, so later changes to `pairs` have no effect.
