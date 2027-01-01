# p055 solution: Filter Kubernetes services and walk dependency chains

**Clarifying questions:**

- Which fields does a record have, and are attribute values strings, as Kubernetes labels are?
- Does "chain" mean what a service needs, or what breaks when it fails? I support both and default to what it needs.
- Should a chain be the set of reachable services or every separate path? I return the set, because the number of paths can grow exponentially.
- What should a missing dependency look like? I show it with the status `missing`, since hiding it would hide a likely cause.
- Which statuses exist, and which is worse? I use healthy, unknown, degraded, down, missing.

**Brute force:** Scan the whole list of records each time an id is needed, and follow every path separately. One lookup costs $O(V)$. The number of paths can reach $2^k$ in a stack of $k$ diamonds, and a cycle makes a plain recursion run until it hits Python's limit.

**Optimal approach:** Build a map from id to record once. Build two adjacency lists, one for dependencies and one for dependents.

- **Filter:** A condition is a function from a service to true or false. `all_of`, `any_of` and `negate` combine conditions, so a new kind of filter needs no change to the catalog.
- **Chain:** Run breadth-first search with a seen set. The key insight is that a service needs to be expanded only once, because its own dependencies do not change with the path that reached it. The seen set gives each service its smallest distance, and it also makes cycles harmless.
- **Cycle:** A seen set alone cannot report a cycle, because a diamond also reaches a service twice. Depth-first search with three states can. An edge to a service that is still on the current path closes a cycle, and an edge to a finished service does not.
- **Missing:** The catalog looks up the id, finds no record, and returns the status `missing` with no further links.

**Why it is optimal:** A chain query must look at every dependency link of every reachable service. If an algorithm skipped one link, that link could lead to a service seen nowhere else, and the answer would be wrong. So $\Omega(V' + E')$ time is needed, where $V'$ and $E'$ are the reachable services and links. The search matches this bound, apart from sorting ids inside one distance level for a stable order. A filter with an arbitrary condition must test every service, so $O(V)$ tests are needed without an index.

**Complexity:** $V$ is the number of services and $E$ is the number of links. String comparisons count as one step.

| Operation | Time | Extra space |
|---|---|---|
| Build the catalog | $O(V \log V + E \log V)$ | $O(V + E)$ |
| `filter_services` | $O(V)$ condition calls | $O(V)$ output |
| `dependency_chain` | $O(V' \log V' + E')$ | $O(V')$ |
| `find_cycle` | $O(V' + E')$ | $O(V')$ |
| `summarize_status` | $O(V' \log V' + E')$ | $O(V')$ |

**Variants:**

1. **Separate paths:** Depth-first search keeps the current path and a set of the ids on it. Every step extends to at least one more path, so the search never wastes a long branch. With a cap of $L$ paths and a longest path of $D$ links, it takes $O(L \cdot D)$ steps. The cap is required, because 60 diamonds in a row already give $2^{60}$ paths.
2. **Nearest cause:** Use the same breadth-first search with a parent pointer per service, and stop at the first level that holds a service in trouble. The path shows the operator why the service is affected.
3. **Effective status of everything:** One search per service costs $O(V(V + E))$. Reverse the direction instead. Start from all missing ids and mark everything that depends on them, then do the same for `down`, `degraded` and so on. The worst status arrives first, so each service is marked once. The marking takes $O(V + E)$ in total, and cycles need no special step. My code gets the missing ids from `missing_dependencies`, which sorts every id that some service depends on. The answer does not need that sort, and its cost comes on top of the marking.
4. **Missing report:** The dependents list already maps each target to the services that name it. Keep the targets that have no record.

**Follow-ups:**

1. **MCP tool server:** I would wrap the catalog in three narrow, read-only tools, and `call_tool` is a small model of them. It is not a real MCP server, because it has no transport or handshake.
   - `filter_services` takes attributes, statuses, a limit and a cursor.
   - `get_dependency_chain` takes a service id, a direction, a minimum status, a limit and a cursor.
   - `summarize_status` takes a service id and a direction, and it returns counts and the worst few problems.

   Each tool would publish an input schema and an output schema, and it returns structured JSON. Direction and status are enumerations, so the model cannot invent a value. An error carries a code and a message that says how to fix the call. An unexpected argument is an error too, because ignoring a misspelled filter would return far too much. The server runs with a read-only account limited to the namespaces the user may see. It treats attribute text as data, since a label could contain words that look like an instruction to the agent.
2. **Less noise:** The server does most of this work, so the raw cluster state never reaches the model.
   - The agent calls the summary first and asks for details only when something is wrong.
   - A minimum status hides healthy services, and `hidden_by_status` says how many were hidden.
   - Page limits have a hard maximum, and each page reports `total`, `truncated` and `next_cursor`.
   - Each service appears once, even when many paths reach it.
   - The `complete` flag is false when a record is missing, so the agent can say that its answer is partial. I would also add the time of the snapshot.
   - The final reply names the likely cause, the path to it and the count of affected services.
3. **Confidence and truncation:** Every list answer says how many items exist, whether the page was cut and where the next page starts. The summary says how many problems it left out. Chain and summary answers also carry `confidence`. Its level is `partial` when any service in the full chain has no record or has the status `unknown`, and it reports both counts. It is computed before the threshold and the paging, so hiding a row cannot hide a gap. I use counts and two levels because I have no data that would calibrate a numeric score. A level of `high` only means that the known links led to known statuses. It does not prove that the dependency list is complete or fresh.
4. **Real dependency data:** A Kubernetes Service object has labels and a selector, but it has no standard dependency list and no health field. Health can come from ready endpoints and Deployment conditions. Dependencies can come from an agreed annotation, service mesh traffic or distributed traces. Traces miss links that are rarely used, so I would record where each link came from.
5. **Fresh answers:** I would list the objects once and then watch for changes, as Kubernetes informers do. A status change updates one record. A dependency change updates the two adjacency lists. Each query should read one consistent snapshot, so I would swap in a new immutable catalog or hold a read lock.
6. **Faster filters:** Keep an index from each (attribute, value) pair to a set of ids. A request for several exact matches intersects the sets, starting with the smallest. Every update must then maintain the index, so I would add it only when a measurement shows the scan is too slow.
7. **Every cycle:** The number of separate cycles can be exponential. I would report strongly connected components, which are groups where each service reaches all the others. Tarjan's algorithm finds them in $O(V + E)$. A group with two or more services holds a cycle, and so does a single service that depends on itself.

**Pitfalls:**

- Reporting a diamond as a cycle, because the code has only one "seen" state.
- Dropping missing ids without a word, or crashing with a `KeyError` on them.
- Marking a service as seen when it leaves the queue. It can then enter the queue many times, so mark it when it enters.
- Using recursion. A chain longer than about 1000 services would exceed Python's default limit.
- Accepting `"dependencies": "api"`. Python would read the string as three one-letter ids.
- Treating an absent attribute as an empty string. The two differ, and a negated filter shows the difference.
- Using depth-first order for distances. The first visit in that order may not be the shortest one.

**How to say it in the interview:**

1. "First I will agree on the record format, the direction of a chain and what a missing dependency should return."
2. "I will index the records by id and keep links in both directions, so I can answer what a service needs and what it would affect."
3. "Filters are small functions that combine. Let me write three of them and test one combined query."
4. "The chain is a breadth-first search with a seen set. It visits each service once, so a cycle cannot trap it, and the cost is linear in the links it reaches."
5. "To name a cycle I need to know what is on the current path, so I use a depth-first search with visiting and visited states. I will test a diamond, a self-dependency and a missing id."
6. "For the agent, I would expose three narrow read-only tools with schemas, page limits and truncation fields. The summary comes first, and details come only on request."
