# p055: Filter Kubernetes services and walk dependency chains

**Kind:** coding. **Topic:** graph traversal, topological order and union-find. **Roles:** Machine Learning Engineer, Infrastructure Engineer and Software Engineer. **Level:** not stated. **Round:** onsite coding, 60 minutes, medium difficulty. **Reported month:** May 2026. **Mentions:** 1.

**Source:** This is a reported Apple interview (May 2026). Only a short summary was available. It lists the tasks and the closing discussion, but it gives no record format, no function signatures and no examples. The format, the names and all examples below are mine.

## Problem

You receive a set of Kubernetes services. Each one has an id, some attributes, a current status and a list of the services it depends on. Write code that answers questions about them.

1. **Filter:** Return the services whose attributes match a request. Callers must be able to combine conditions.
2. **Chain:** Start at one service and return every service in its dependency chain, whether the link is direct or indirect.
3. **Status along the chain:** Report the status of the services in that chain, so an operator can see what is unhealthy.
4. **Bad data:** Some services depend on an id that has no record, and some dependencies form a cycle. Both cases must give a useful answer and must not crash or run forever.
5. **Discussion:** Describe how an AI agent could call this code through a tool server, and how you would keep the results free of noise.

The input is a JSON array of records in this form:

```json
{"id": "cart", "status": "degraded",
 "attributes": {"namespace": "shop", "tier": "back"},
 "dependencies": ["db", "cache"]}
```

A status is `healthy`, `unknown`, `degraded` or `down`, from best to worst. An id that is listed as a dependency but has no record gets the status `missing`, which ranks as worse than `down`.

Build a `ServiceCatalog` with these methods:

- `filter_services(predicate)` returns matching ids in input order. The conditions are `attribute_in`, `status_in`, `all_of`, `any_of` and `negate`.
- `dependency_chain(service_id, direction, max_depth)` returns each reachable service once, with its distance from the start and its status. The order is by distance, then by id.
- `find_cycle(service_id, direction)` returns the ids on one reachable cycle, or an empty list.
- `summarize_status(service_id, direction)` returns the total, the count per status, the worst status, the unhealthy ids, the missing ids and whether a cycle is reachable.

`direction` is `"dependencies"` (what the service needs) or `"dependents"` (what needs the service).

## Interface details

The source fixes none of these. The tests depend on them, so read them before you start.

- `parse_services(text)` turns the JSON array into a list of `Service` objects. `ServiceCatalog` takes that list.
- `attribute_in(name, values)` and `status_in(statuses)` reject a single string in place of a collection with `ValueError`. `status_in` also rejects an unknown status.
- `dependency_chain` returns `ChainNode(id, depth, status)` objects.
- `summarize_status` returns a dictionary with the keys `total`, `counts`, `worst`, `problems`, `missing` and `has_cycle`. `counts` has all five statuses. `problems` holds every id that is not `healthy`, and both id lists are in chain order.
- `list_paths(service_id, limit=100)` follows dependencies and returns `(paths, truncated)`. Each path is a pair `(ids, ending)`, where `ids` is a tuple and `ending` is `"leaf"`, `"missing"` or `"cycle"`. A `"cycle"` path ends with the repeated id. Paths come in lexicographic order of ids.
- `path_to_nearest_problem(service_id, min_status="degraded")` follows dependencies. The returned list holds the start, the services between and the target.
- `effective_statuses()` returns `{id: status}` with its keys in input order.
- `missing_dependencies()` returns `{missing_id: [dependent ids]}` with keys and lists sorted.

## Examples

The source shows no examples. These are mine, and they all use this data. The attributes are `namespace` and `tier`.

| id | status | namespace | tier | dependencies |
|---|---|---|---|---|
| web | healthy | shop | front | cart, auth |
| cart | degraded | shop | back | db, cache |
| auth | healthy | core | back | db |
| db | down | core | (not set) | none |
| jobs | unknown | shop | back | mail |
| mail | healthy | core | back | jobs |

| Query | Answer |
|---|---|
| namespace is shop and tier is back | `cart, jobs` |
| status is down or degraded | `cart, db` |
| tier is not back | `web, db` |
| chain of `web`, dependencies | `web 0 healthy, auth 1 healthy, cart 1 degraded, cache 2 missing, db 2 down` |
| chain of `db`, dependents | `db 0 down, auth 1 healthy, cart 1 degraded, web 2 healthy` |
| chain of `jobs`, dependencies | `jobs 0 unknown, mail 1 healthy` |
| cycle from `jobs` | `jobs, mail` (either one may come first) |
| cycle from `web` | empty list |
| summary of `web` | total 5, worst `missing`, unhealthy `cart, cache, db`, missing `cache`, no cycle |

## Constraints

The source states no limits. I use these targets.

- There are up to $10^5$ services and $10^6$ dependency links.
- One chain can be tens of thousands of services long.
- Ids are unique non-empty strings. Attribute names and values are strings.

## Variants

The source says to define the direction, and `direction` covers that choice. I added the four variants below for practice.

1. **Separate paths:** Return each path from the start to its end, and say whether it ended at a leaf, a missing id or a repeated id. Cap the number of paths (`list_paths`).
2. **Nearest cause:** Return a shortest path from a service to the closest other service in trouble (`path_to_nearest_problem`).
3. **Effective status of everything:** For every service at once, return the worst status in its dependency chain (`effective_statuses`).
4. **Missing report:** List each missing id with the services that depend on it (`missing_dependencies`).

## Follow-ups

The first three come from the source. The others are mine.

1. How would you expose this code as an MCP tool server for an agent? `call_tool` models this with the tool names `filter_services`, `get_dependency_chain` and `summarize_status`.
2. How should the agent keep its output from being noisy? The source names severity thresholds, result limits, removal of duplicates and summaries.
3. What should each answer say about how far to trust it and whether it was cut short? The source names confidence and truncation metadata. It does not define either one.
4. Where would the dependency data come from in a real cluster?
5. Statuses change all the time. How do you keep the answers fresh?
6. Many filter queries arrive each second. How do you make them faster?
7. How would you report every cycle in the cluster?

The format of `call_tool(catalog, name, arguments)` is mine. It returns a JSON-ready dictionary and does not raise for bad input.

| Tool | Arguments | Answer keys besides `ok` |
|---|---|---|
| `filter_services` | `attributes`, `statuses`, `limit`, `cursor` | `items` (`id`, `status`), `total`, `truncated`, `next_cursor` |
| `get_dependency_chain` | `service_id`, `direction`, `min_status`, `limit`, `cursor` | `items` (`id`, `depth`, `status`), `total`, `truncated`, `next_cursor`, `hidden_by_status`, `confidence` |
| `summarize_status` | `service_id`, `direction` | `total`, `counts`, `worst`, `has_cycle`, `complete`, `top_problems` (`id`, `status`), `more_problems`, `confidence` |

`attributes` asks for exact values. `total` counts the items before paging, `next_cursor` is a position or `None`, and `hidden_by_status` counts services better than `min_status`. `complete` is false if an id has no record. `top_problems` lists at most `MAX_TOP_PROBLEMS` services, worst first and then in chain order, and `more_problems` counts the rest. A failure is `{"ok": False, "error": {"code", "message"}}`, where the code is `unknown_tool`, `unknown_service` or `invalid_argument`. An argument that the table does not list is invalid.

## Assumptions

- **Direction:** The default is `dependencies`. The caller can ask for `dependents`.
- **Start:** The start is part of its own chain at distance 0. It must have a record, or the code raises `UnknownServiceError`, a kind of `ValueError`. This holds even if other services list the id as a dependency.
- **Distance:** A service reachable in several ways appears once, with its smallest distance.
- **Ties:** Services at the same distance are sorted by id in Python string order.
- **Missing id:** It appears in the chain with status `missing`, and the walk stops there. The status `missing` in an input record is an error.
- **Cycle:** The walk never lists a service twice. A service that depends on itself is a cycle of length one. `find_cycle` lists ids so that each depends on the next and the last depends on the first.
- **Repeated dependency:** It counts once.
- **Absent attribute:** It never matches `attribute_in`, so `negate(attribute_in(...))` does match it. An empty string is a real value.
- **Empty conditions:** `all_of()` accepts every service, and `any_of()` accepts none.
- **Depth limit:** `max_depth` is inclusive, so 0 returns only the start. A negative or non-integer limit is an error.
- **Path cap:** `list_paths` sets its truncated flag only when at least one more path exists.
- **Nearest cause:** The start does not count. Among equally near services, the smallest id wins. The default threshold is `degraded`.
- **Bad input:** A duplicate id, an unknown status, a non-string attribute value or a bare string in place of a dependency list raises `ValueError`. Extra record keys are ignored.
- **Confidence:** It is `{"level", "missing_records", "unknown_statuses"}`. The level is `partial` if any service in the full chain is `missing` or `unknown`, and `high` otherwise. A status threshold or a page does not change it. A cycle and a `down` service do not lower it. `filter_services` has no confidence, because it follows no links.
- **Tool pages:** A page holds 20 items by default and 100 at most. A cursor past the end gives an empty page.
