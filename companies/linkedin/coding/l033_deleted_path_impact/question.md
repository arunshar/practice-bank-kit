# l033: Services affected by deleted paths

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** SWE, Infra Eng | **Level:** untagged | **Round:** onsite coding with an AI assistant in the editor, 60 minutes | **Reported:** Dec 2025 | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported LinkedIn interview (Dec 2025). The full page was available. It gives the manifest shape, one example manifest and three sub-tasks, and it shows no expected output. The function names, the exact rules and all answers below were chosen for this bank.

## Problem

A JSON manifest describes a set of services. It maps each service name to the path that the service reads (`read_from`) and the path that it writes (`write_to`). Someone deletes a list of paths. Find the services that this affects.

Paths are absolute and use `/`, such as `/data/raw/orders`. The source shows one path string under each key. This bank also accepts a list of path strings there. Solve three parts.

1. **Direct impact:** return the services that read or write one of the deleted paths. Write `affected_exact(manifest, deleted) -> list[str]`.
2. **Directory tree:** the paths now form a directory tree, and deleting a path also deletes everything below it. Return the services that read or write a path that is gone. A service counts once, even when deleted paths overlap. Write `affected_in_tree(manifest, deleted) -> list[str]`.
3. **Service chain:** a service affected as in part 2 produces bad output. A service that reads this output, or a path below it, is affected too, and its own outputs are then bad as well.
   - First return every affected service. Write `affected_with_chain(manifest, deleted) -> list[str]`.
   - Then answer for each deleted path on its own. List its affected services so that a service comes before every service that reads its output. Write `impact_per_path(manifest, deleted) -> dict[str, list[str]]`.

The functions that return one list return the service names in sorted order without repeats. The manifest arrives as a parsed dictionary. The helper `parse_manifest(text)` turns the JSON text into that dictionary, and it gives every key a list.

## Examples

The manifest in examples 1 and 2 comes from the source:

```json
{
  "svcA": {"read_from": "/data/raw/orders", "write_to": "/data/clean/orders"},
  "svcB": {"read_from": "/data/clean/orders", "write_to": "/reports/daily"},
  "svcC": {"read_from": "/data/raw/logs", "write_to": "/data/clean/logs"}
}
```

**Example 1:** `deleted = ["/data/raw/orders"]`. The source's deleted list starts with this path and does not show the rest. The answers were worked out for this bank.

| Part | Answer |
|---|---|
| 1 | `["svcA"]` |
| 2 | `["svcA"]` |
| 3, all | `["svcA", "svcB"]` |
| 3, per path | `{"/data/raw/orders": ["svcA", "svcB"]}` |

**Example 2:** `deleted = ["/data/raw", "/data/raw/logs"]`. This deleted list was made for this bank.

| Part | Answer |
|---|---|
| 1 | `["svcC"]` |
| 2 | `["svcA", "svcC"]` |
| 3, all | `["svcA", "svcB", "svcC"]` |
| 3, per path | `{"/data/raw": ["svcA", "svcB", "svcC"], "/data/raw/logs": ["svcC"]}` |

Examples 3 and 4 were made for this bank. They use this manifest:

```json
{
  "ingest": {"read_from": ["/raw/events"], "write_to": ["/clean/events"]},
  "report": {"read_from": ["/clean/events/daily"], "write_to": ["/reports/daily"]},
  "mailer": {"read_from": ["/reports/daily"], "write_to": []},
  "backup": {"read_from": ["/raw"], "write_to": ["/backup/raw"]},
  "audit": {"read_from": ["/raw/events-old"], "write_to": ["/audit"]}
}
```

**Example 3:** `deleted = ["/raw"]`

| Part | Answer |
|---|---|
| 1 | `["backup"]` |
| 2 | `["audit", "backup", "ingest"]` |
| 3, all | `["audit", "backup", "ingest", "mailer", "report"]` |
| 3, per path | `{"/raw": ["audit", "backup", "ingest", "report", "mailer"]}` |

**Example 4:** `deleted = ["/raw/events"]`

| Part | Answer |
|---|---|
| 1 | `["ingest"]` |
| 2 | `["ingest"]` |
| 3, all | `["ingest", "mailer", "report"]` |
| 3, per path | `{"/raw/events": ["ingest", "report", "mailer"]}` |

The service `audit` is safe here, because `/raw/events-old` is a different path that only starts with the same letters.

## Constraints

The source gives no limits. This bank uses these:

- There are at most $10^4$ services.
- All listed and deleted paths together have at most $2 \cdot 10^5$ parts. The path `/raw/events` has two parts.
- One path can have thousands of parts, and one chain can pass through thousands of services.
- Services may depend on each other in a cycle.

## Variants

The source shows no variants. These variants were added for this bank.

1. **Tree picture:** another reading of the directory part is that you must show the tree. Return the manifest's paths as indented lines and mark the deleted ones. Write `tree_view(manifest, deleted) -> list[str]`. With only `ingest` and `audit` reading and writing `/raw/events`, `/clean/events` and `/raw/events-old`, and with `/raw/events` deleted, the lines are:

   ```
   /
     clean
       events
     raw
       events [deleted]
       events-old
   ```

2. **Readers of a parent directory:** in example 4, `backup` reads all of `/raw`, so losing `/raw/events` may hurt it. Add a parameter `either_direction`. When it is `True`, a listed path above a deleted path counts too, and so does reading a path above a bad output. In example 4, part 2 then returns `["backup", "ingest"]`.

## Follow-ups

The source's only escalation is the three parts above. All of these follow-ups were added for this bank.

1. For each affected service, show why it is affected. Write `impact_chains(manifest, deleted) -> dict[str, list[str]]`, which returns one shortest chain of services for each name.
2. The data is restored and every affected service must run once. In what single order? Write `repair_order(manifest, deleted) -> list[str]`.
3. The manifest stays the same and thousands of deletion requests arrive. What do you keep between requests?
4. Two services write the same path and only one of them is affected. Is a reader of that path really affected?
5. A team wants to ask "what breaks if I delete this?" before the deletion. How do you turn this code into a safe tool?
6. The manifest is wrong or out of date. How would you notice?

## Assumptions

- **One string or a list:** the source shows one path string under each key. A list of paths is accepted too, and a string means a list of one.
- **Parent prefix:** the source says that part 2 affects paths that share a parent prefix, and then says to mark the whole subtree of a deleted path. This bank follows the subtree rule. A sibling is safe, so deleting `/data/raw/orders` does not touch `/data/raw/logs`.
- **Overlap:** the source asks not to count twice when deleted paths share a parent. Here a service appears once however many deleted paths hit it. Two deleted siblings do not delete their parent.
- **Per path:** each deleted path is judged alone. The keys are the path strings as written, so a repeated string gives one key. A path that affects nobody maps to an empty list.
- **Order in part 3:** a producer comes before its readers among the affected services. The smallest name comes first whenever several services could go next. A cycle among the services of one path raises `ValueError`.
- **Writers count:** a service that writes to a deleted path is affected, because its target is gone. The source does not say this.
- **Everything goes bad:** when a service is affected, all of its outputs are bad. The manifest does not say which input feeds which output.
- **Direction of the chain:** badness moves from a writer to a reader only. Another writer of the same bad path is not affected.
- **Several producers:** one affected producer is enough to make a path bad.
- **Same rule for both causes:** a bad output covers its own path and everything below it, just like a deleted path.
- **Touching:** a path is at or below itself, so an exact match counts in every part.
- **Whole names only:** paths are compared part by part, so `/data/log` is not above `/data/logs`. Case matters.
- **Path form:** a path starts with `/`. One trailing slash is ignored, so `/a/` equals `/a`. The path `/` is the root and contains everything. An empty part, `.` or `..` raises `ValueError`.
- **Unknown deleted path:** a deleted path that no service lists is legal and may affect nobody. Apart from the root, `tree_view` shows such a path only when a listed path lies below it.
- **Empty input:** an empty manifest or an empty deleted list gives an empty answer. `tree_view` still returns the root line.
- **Missing and unknown keys:** a missing `read_from` or `write_to` means an empty list. Any other key raises `ValueError`, because a misspelled key would hide a dependency.
- **Bad shapes:** an empty service name, a value that is neither a string nor a list, and a repeated key in the JSON text all raise `ValueError`. So does JSON that is nested too deeply for the parser.
- **Ties:** `impact_chains` may return any shortest chain. `repair_order` takes the smallest name whenever several services could go next.
- **Cycles:** parts 1 and 2 and `affected_with_chain` accept cycles. `repair_order` raises `ValueError` when affected services form a cycle. A service that reads its own output is not a cycle here.
- **Links:** symbolic links and wildcards do not occur.
