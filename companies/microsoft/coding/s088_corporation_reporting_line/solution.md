# s088: Solution

**Clarifying questions:**

- Does `setManager` take an employee and a manager, or a team and a manager? The report does not say, so I would ask this first. I assume an employee and a manager.
- Does `checkReportingLine` cover indirect managers? I assume that it does.
- Can a person have more than one manager? I assume at most one.
- What should happen with an unknown person or a loop? I assume an error with no change of state.
- Does a team change also change the manager? I assume that it does not.

**Source keywords:** The trend guide tags this question with object-oriented design and tree. The practice write-up adds hash table and cycle detection.

**Brute force:** Store the links as a list of `(employee, manager)` pairs. Finding one person's manager scans the list, so climbing a chain of $h$ links costs $O(nh)$ time for $n$ people. That is $O(n^2)$ on one long chain.

**Optimal approach:** Keep two dictionaries. One maps each person to a team, and it also records who exists. The other maps a person to their direct manager, and a missing entry means that there is no manager.

The key insight is that each person has at most one link upward, so everyone above a person lies on a single path. No branching search is needed. `checkReportingLine` starts at the employee's direct manager and climbs until it finds the target or runs out of links. Starting one level up makes the self query false.

The loop check in `setManager` is the same climb. The stored links have no loop before the call, so a new loop must use the new link from employee to manager. That happens exactly when the employee is the proposed manager or already sits above them. The code therefore climbs from the proposed manager and rejects the call if it meets the employee. It writes only after the check, so a rejected call changes nothing. The absence of loops also guarantees that every climb ends.

The employee's old link does not disturb this check. If the climb reaches the employee, the call is rejected before that old link would be followed.

**Why it is optimal:** `setTeam` does constant work, which cannot be improved beyond constants. For the climb, the claim is limited to this storage, where only direct managers are kept. Take a query whose target is in a separate tree, so the answer is false. If the code skipped the link of some person on the chain, that link could have pointed to the target, and the answer would be true. The code must therefore read all $h$ links. Other storage can answer faster, and follow-ups 1 and 2 cover it.

**Complexity:** Let $h$ be the number of links above the starting person.

| Operation | Time (expected) |
|---|---|
| `setTeam` | $O(1)$ |
| `setManager` | $O(h)$ from the proposed manager, and $O(1)$ for a null manager |
| `checkReportingLine` | $O(h)$ |

Storage is $O(n)$. With $k = 10^4$ operations, no chain can have more than $k$ links, so the total is below $k^2 = 10^8$ steps. A script needs two operations to add each linked person, so the real cost is lower. For example, a script that builds one chain by adding people at the bottom and then queries it takes about $1.7 \times 10^7$ steps at worst.

**Variants:**

- **Managers belong to teams (mine):** `TeamLedCorporation` stores person to team and team to manager. A person's direct manager is derived as the manager of their team, or nobody when they manage that team themselves. The climb is the same, but both updates can now create a loop.
  - `setTeam` changes only one upward link, the employee's own. It climbs from the new team's manager and rejects the move if it meets the employee.
  - `setManager` changes the upward link of every member of the team. It climbs from the new manager and rejects the change if it meets any member of that team. A manager who is a member of the team becomes the top of their chain, so that case is safe.
  - All three operations take $O(h)$ time, and storage is $O(n + t)$ for $t$ teams.

**Follow-ups:**

1. **Many queries, few updates:** I would number the tree with a depth-first walk and store an entry time and an exit time for each person. The manager is above the employee exactly when the two differ and the manager's interval contains the employee's interval. A query then takes $O(1)$ time. An update makes the numbers stale, so I would rebuild them in $O(n)$ time at the next query. The walk should be iterative because a chain can be deep.
2. **Many queries and many updates:** A link-cut tree supports linking, cutting and finding a root in $O(\log n)$ amortized time. An ancestor test works by exposing the path from the employee to the root and checking whether the manager lies on it. It is long to write, and most org charts are shallow, so I would first measure the real chain length and keep the simple climb if it is small.
3. **Threads:** Suppose that one thread sets A under B while another sets B under A. Both checks can pass before either write, and the result is a loop. A later climb could then run forever. One lock must cover the check and the write together. Queries should take the same lock, or a read lock, so that they see one consistent chart.
4. **Removing an employee:** The rule is a product choice, so I would ask. A common choice moves the direct reports to the removed person's manager. That cannot create a loop, because it only shortens chains. With the current maps, finding the direct reports takes an $O(n)$ scan. A map from manager to a set of direct reports makes it proportional to the number of reports.
5. **Dotted-line managers:** I would store dotted links in a separate map from a person to a set of managers. If they count toward the reporting line, the structure is a directed graph without loops, and a query becomes a graph search with a visited set. That takes $O(V + E)$ time. If they do not count, the main code stays unchanged.
6. **SQL:** I would use a table `employee(id, name, team_id, manager_id)` where `manager_id` refers to `employee(id)`. A recursive query climbs the chain. A plain foreign key cannot prevent loops, so the check and the update must run in one serializable transaction, or under a lock on the whole chart, with a retry on conflict.

**Pitfalls:**

- Comparing only the employee and the manager catches a loop of one person and misses longer loops.
- Climbing from the employee instead of the proposed manager checks the wrong chain. It would reject a valid move to a manager higher in the same chain.
- Removing the old link before the check loses it when the call is then rejected.
- Starting the query climb at the employee makes the self query true.
- `setTeam` must not reset the manager of an existing person.
- A driver that catches errors too broadly can hide a misspelled method name.
- A recursive climb fails on long chains, because Python's default recursion limit is 1000. The code uses a loop, and a test covers a chain of 10,000 people.

**How to say it in the interview:**

1. "The function names leave some room, so let me confirm the signatures. Does a manager belong to a person or to a team, and do indirect managers count?"
2. "Each person has at most one manager, so everyone above a person forms one path. I will keep one map for teams and one for direct managers."
3. "A query climbs from the direct manager until it finds the target or reaches the top."
4. "Setting a manager runs the same climb from the proposed manager. If it meets the employee, the link would close a loop, so I raise an error before I write anything."
5. "Team updates take constant time, and the other two take time proportional to the chain length."
6. "I will test a two-level chain, a self query, a long loop, a removed manager and a team change. If queries dominate, I can precompute tree intervals."
