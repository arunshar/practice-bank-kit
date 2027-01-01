# s023: Attack-path classes with a function that validates or builds a path

**Kind:** coding (object-oriented design) | **Topic:** graph traversal, topological order and union-find | **Roles:** Software Engineer, SDE | **Level:** untagged for this system | **Round:** onsite round 2, object-oriented design (a 45-minute slot in the round guide) | **Reported month:** Oct 2026, and Nov 2026 in the round guide | **Difficulty:** medium in the round guide, untagged in the report | **Mentions:** 1

**Source:** a reported Microsoft interview (Oct 2026). The report gives the class list and one sentence for the function. The exact path rules, the severity formula, the JSON format and the size limits were added by the source, and they are not confirmed interview requirements. The function names other than `build_attack_path` are choices made for this bank.

## Problem

A security team describes how an attacker could move from one cloud resource to the next. The round has two parts.

**Part 1, class design:** Write these classes.

| Class | What it holds |
|---|---|
| `Node` | `id`, `name`, `criticality` |
| `VirtualMachine` | everything in `Node`, plus `internet_connectivity` |
| `Database` | everything in `Node`, plus `sensitive_data` |
| `Edge` | `source` node, `target` node, and its own `criticality` |
| `AttackPath` | ordered `nodes`, ordered `edges`, and a `severity` |

**Part 2, validation or construction:** Write `build_attack_path(nodes, edges)`. It returns an `AttackPath` when the input forms one, and `None` when it does not.

- Every edge has a direction. The nodes and the edges can arrive in any order.
- All the given nodes and edges together must form exactly one directed path that visits each node once.
- The input is invalid when two nodes share an id, or when an edge names a node that is not in the input.
- The input is invalid when an edge starts and ends at the same node, or when an edge is repeated.
- The input is invalid when the graph forks, joins, holds a cycle, or falls into separate pieces.
- One node with no edges is a valid path. An empty node collection is invalid.
- The severity is the largest criticality among all nodes and edges.
- The result lists nodes and edges in path order.

**JSON form:** `solve_json(text)` reads an object with `nodes` and `edges`. The `type` of a node is `node`, `vm` or `database`. An edge names its ends by id in `source` and `target`. The answer holds `valid`, `node_ids` and `severity` for a valid path, and only `valid` otherwise.

The generated blank exercise shows the finished classes. Write Part 1 on an empty page first, with a target of 10 minutes, and then use the blank for Part 2. The `AttackPath` constructor in the blank calls `is_ordered_path` (variant 1), so write that function first.

## Examples

This example comes from the source:

```text
Input:  {"nodes":[{"type":"database","id":2,"name":"db","criticality":5,"sensitive_data":true},
                  {"type":"vm","id":1,"name":"web","criticality":2,"internet_connectivity":true}],
         "edges":[{"source":1,"target":2,"criticality":3}]}
Output: {"valid":true,"node_ids":[1,2],"severity":5}
```

These examples are mine. Every node is written as its id, and `a>b` is an edge.

| Nodes | Edges | Result |
|---|---|---|
| 0, 1, 2, 3 | 1>0, 3>1, 2>3 | valid, order 2, 3, 1, 0 |
| 7 | none | valid, order 7 |
| none | none | invalid |
| 0, 1, 2 | 0>1, 0>2 | invalid, the graph forks |
| 0, 1, 2 | 0>2, 1>2 | invalid, the graph joins |
| 0, 1, 2, 3 | 0>1, 2>3, 3>2 | invalid, there are two pieces and one is a cycle |

## Constraints

These limits come from the source:

- There are 0 to 100,000 nodes and 0 to 100,000 edges.
- Ids and criticalities are integers from 0 to $10^9$.
- Every record has the fields that it needs, each with the right type, and `type` is always one of the three names.

## Variants

1. **Validate only (from the wording "validates or builds"):** The caller claims that the lists are already in path order. `is_ordered_path(nodes, edges)` returns whether that is true.
2. **Source to target (from the preparation advice in the source):** `is_path_between(nodes, edges, source_id, target_id)` returns whether all the nodes and edges form one path that starts and ends at the given ids.
3. **Search a larger graph (mine, a likely next requirement):** The nodes and edges form any directed graph. `find_attack_path(nodes, edges)` returns a path from a virtual machine with internet connectivity to a database with sensitive data. It returns `None` when there is no such path.
4. **Other systems in the same round:** The round guide also lists a parking lot, a library catalog, a vending machine, an online shop, and chess pieces behind one interface. Those systems have their own bank entries where the bank covers them.
5. **Verbal variant (Azure IC4):** The interviewer asks for short definitions. The topics are abstract class against interface, how polymorphism works, memory layout and vtable cost, and idempotency guarantees.

## Follow-ups

The source says that the interviewer adds a new requirement during the round, and that the prompt can turn into system design. It does not list the exact requirement for this system. The round guide names the qualities that the interviewer judges, and questions 1 to 4 come from that list. Questions 5 to 7 are mine.

1. Where do you draw the line between a class, an abstract class and an interface here?
2. Why does `VirtualMachine` inherit from `Node`, and when would you use composition?
3. The team wants a different severity formula. What changes in your code?
4. A path now has a status, such as open, mitigated and closed. How do you encode the transitions?
5. The caller wants to know why the input was rejected. How do you report that?
6. The team adds a new resource type, such as a storage bucket. What changes?
7. How would this become a service that finds attack paths across a whole cloud tenant?

## Assumptions

- **Which form to write:** The report says "validates or constructs". `build_attack_path` does both, because a result of `None` means invalid.
- **Identity:** Two nodes are the same node when their ids match. An edge is matched to the input nodes by id, and the result holds the nodes from the `nodes` argument.
- **Repeated edge:** A second edge with the same source and target is invalid, even when its criticality differs.
- **Bad field values:** A negative id, a bool used as a number, a non-string name or a non-bool flag raises `ValueError` in the constructor. The upper limit of $10^9$ is not checked.
- **Bad shape against bad data:** A well-formed input that is not a path returns `None`, or `{"valid":false}` in the JSON form. Broken JSON, a missing field, an unknown type, or a `nodes` or `edges` value that is not a list raises `ValueError`.
- **Severity ties:** A tie does not matter, because only the largest value is returned.
- **`AttackPath` rule:** The constructor raises `ValueError` when its nodes and edges are not in path order. It trusts the severity that it receives.
- **Path of one node in variant 2:** The answer is true when both ids equal the id of that node.
- **Choice of path in variant 3:** The path has the fewest edges. Ties go to the smallest list of node ids, compared from the start.
- **Parallel edges in variant 3:** The edge with the largest criticality is used, and the earliest one wins a tie. Loops and cycles are allowed in the input.
- **Bad graph in variant 3:** A repeated id or an unknown endpoint raises `ValueError`, because `None` already means that no path exists.
- **JSON output:** The answer has no spaces, like the source example.
