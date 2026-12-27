# f095: Trace a service outage from logs and call dependencies

**Metadata:** kind coding, topic graph traversal, topological order and union-find, roles SWE, level not shown, round phone screen and onsite coding, reported Feb 2026 (last asked 24 Feb 2026), mentions 1, difficulty medium.

**Source:** a reported Snowflake interview (Feb 2026). The full question was available. The wording below is a restatement.

## Problem

A system has crashed. You investigate it with its log lines and with a record of which service calls which. The interview has three parts.

**Part 1, first error line:** `logs` is a list of strings. Each line starts with `[Info]`, `[Warn]` or `[Error]`. Two rules hold. Once an `[Error]` line appears, every later line is also an `[Error]` line. The line just before the first `[Error]` line is a `[Warn]` line. Return the index of the first `[Error]` line, or -1 when there is none. The log can be very long, so you should read only a small part of it.

```python
def first_error_index(logs: list[str]) -> int: ...
```

**Part 2, all affected services:** `calls` maps a service to the list of services that it calls. When a service crashes, each service that depends on it also fails, whether the dependency is direct or indirect. `first_error_service` is the service that crashed. Return the set of all services that fail, including that one.

```python
def impacted_services(calls: dict[str, list[str]], first_error_service: str) -> set[str]: ...
```

**Part 3, longest chain of failures:** Return one longest chain of failures that starts at `first_error_service`. Each next service in the chain calls the service before it.

```python
def longest_error_chain(calls: dict[str, list[str]], first_error_service: str) -> list[str]: ...
```

## Examples

The three examples below come from the source.

**Part 1:**

```
logs = [
    "[Info] boot",
    "[Info] warmup",
    "[Warn] timeout retries high",
    "[Error] downstream unavailable",
    "[Error] service unhealthy",
]
answer = 3
```

**Part 2:**

```
calls = {
    "A": ["B", "C"],   # A calls B and C
    "B": ["D"],
    "C": ["D"],
    "E": ["A"],
    "F": ["C"],
}
first_error_service = "D"
answer = {"D", "B", "C", "A", "E", "F"}
```

**Part 3:** the graph and the start are the same as in Part 2.

```
answer = ["D", "B", "A", "E"]
```

The examples below are mine.

```
first_error_index([])                                  -> -1
first_error_index(["[Info] a", "[Warn] b"])            -> -1
impacted_services({"A": ["B"]}, "Z")                   -> {"Z"}
longest_error_chain({"A": ["B"]}, "A")                 -> ["A"]
longest_error_chain({"A": ["B"], "B": ["A"]}, "A")     -> ValueError
longest_group_chain({"A": ["B"], "B": ["A"], "C": ["A"]}, "B")  -> [["A", "B"], ["C"]]
```

## Constraints

- The source shows no limits.
- My practice limits are up to $10^5$ log lines, $10^5$ services and $2 \cdot 10^5$ calls. A chain can be as long as the number of services.
- Service names are non-empty strings.

## Variants

1. **Loops in the dependencies:** Services can call each other in a loop. Services that depend on each other, directly or indirectly, form one group. Return a longest chain of groups that starts with the group of `first_error_service`. Each next group contains a service that calls a service in the group before it. Signature: `longest_group_chain(calls, first_error_service) -> list[list[str]]`.
2. **A deep chain is enough:** The interviewer does not need the longest chain. Return a chain from `first_error_service` with no repeated service, which cannot be made longer at its end. Signature: `unextendable_chain(calls, first_error_service) -> list[str]`.

## Follow-ups

1. After Part 1, find every service that fails (Part 2).
2. After Part 2, find one longest chain of failures (Part 3).
3. What changes when the call graph has a cycle?
4. What does the guaranteed `[Warn]` line before the first error add to Part 1?
5. How does your Part 3 cost change if you store a whole chain for each service?

## Assumptions

- **Source rules:** Parts 1 to 3 and their signatures come from the source. Both variants are mentioned there only briefly, so their signatures and rules are my choices.
- **Tags:** A line counts as an error only when it starts with exactly `[Error]`. The same text later in a line does not count.
- **Valid logs:** The input obeys both rules. The function does not check the whole log, because that would mean reading every line. The result on a log that breaks the first rule is not defined.
- **Error on the first line:** The second rule cannot apply when the first line is an error. The answer is then 0.
- **Link between parts:** The source does not say how a log line names a service. `first_error_service` is a separate input.
- **Direction:** A failure travels from the called service to its callers.
- **Unknown service:** A start that appears nowhere in `calls` fails alone.
- **Repeated calls:** A callee listed twice has the same effect as listing it once.
- **Cycles in Part 3:** The function raises `ValueError` when a cycle is reachable from the start along failure steps. A service that calls itself is a cycle. A cycle that the failure cannot reach is ignored.
- **Ties in Part 3:** Among the longest chains, return the one that is smallest when compared name by name, as Python compares lists. The source gives no rule, and this rule yields the source example.
- **Length in variant 1:** The longest chain has the most groups. It does not count the services inside them.
- **Order in variant 1:** Each group is a sorted list. Among the longest chains, return the smallest one as Python compares lists of lists.
- **Variant 2:** Any chain that meets the rule is accepted. A start that calls itself does not appear twice.
