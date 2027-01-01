# g140 solution: Employee hierarchy with add and delete

The source tags this question with tree, hash map and object design.

**Clarifying questions:**

- Where do a deleted manager's reports go? I assume one step up, to that manager's own manager.
- What happens when the CEO is deleted? I promote the direct report who joined first, and I offer a policy that refuses the call.
- Can an existing employee change manager? If not, adding people one at a time under existing managers can never form a loop.
- In the seniority version, does the group mean direct reports or everybody below? I assume direct reports.
- Does the promoted person keep their own team? I assume that they do.

**Brute force:** Keep a list of `(employee, manager)` records. Every delete scans all $n$ records to find the person and to repair each record that names them as manager. Each delete costs $O(n)$ time, even for a person with no reports.

**Optimal approach:** Keep a hash map from id to a node. Each node stores a link to its manager and a hash map of its direct reports.

- **Add:** Check that the id is new and that the manager exists, then link the two nodes. A new person has no reports, so the new link cannot close a loop.
- **Delete a manager:** Point each direct report at the deleted person's manager, and put them in that manager's map. The link to the manager is the reason that no search of the tree is needed.
- **Delete the CEO:** Choose the direct report who joined first. That person takes the empty place, and the other direct reports move under them. The policy `"reject"` raises an error before anything changes.
- **Move:** Climb from the new manager to the top. If the climb meets the employee, the move would close a loop, so raise an error before writing anything.

**Why it is correct:** The chart is one tree, and every operation keeps it one tree.

1. An add hangs a leaf on the tree.
2. A base delete connects each report to a person who was already above them, so chains only get shorter.
3. A promotion first cuts the promoted person's branch off. The deleted person's other branches are then hung under that person. None of those branches contains the promoted person, so no loop can appear.
4. A move from a tree can close a loop only when the new manager is the employee or sits below them. The climb finds exactly that case.

**Why it is optimal:** Let $c$ be the number of direct reports of the deleted person. In this layout each direct report holds a link that names the deleted person. All $c$ of those links must change, so the delete needs $\Omega(c)$ writes. Follow-up 1 shows a different layout that avoids them. An add does constant work.

**Complexity:** Times are expected, because of hashing. Let $h$ be the number of people above the new manager and $s$ the number of people below the deleted person.

| Operation | Time |
|---|---|
| `addEmployee` | $O(1)$ |
| `deleteEmployee`, base and direct group | $O(1 + c)$ |
| `deleteEmployee`, subtree group | $O(1 + s)$ |
| `moveEmployee` | $O(1 + h)$ |
| `getManager`, `getCeo` | $O(1)$ |
| `getDirectReports` | $O(1 + c \log c)$, because it sorts by joining order |
| `find_reporting_cycle` | $O(n)$ for $n$ entries |

Storage is $O(n)$.

**Variants:**

1. **Replacement by seniority:** Store a level and a joining number in each node. The replacement is the maximum of `(level, -joined)` over the direct reports. They take the deleted person's place, keep their own reports and receive the others. The CEO needs no special policy, because the same rule names the next CEO. A heap of reports for each manager would find the replacement faster, but the delete still moves $c - 1$ people, so the bound stays $O(c)$.
2. **Group means everybody below:** Collect all descendants with a growing list, and take the same maximum. The replacement may come from several levels down. That person leaves their old manager, and their own reports come along.
3. **Refuse policy:** The check runs before any write, so a refused call changes nothing. A third choice is a new root with no person in it. It keeps every team in place, but each reader must then handle a manager seat that is empty.
4. **Imported data:** Follow manager links from each person and mark everyone on a finished path as clear. A walk that returns to a person on its own path has found a loop. Each person is walked once, so this is linear. A climb from every person without the marks would take $O(n^2)$ time on one long chain.

**Follow-ups:**

1. **A manager with 50,000 reports:** Let each team be one object that stores its manager, and let people point to their team. In the base version, a delete merges the deleted person's team into the team that held the deleted person. With union-find, a merge and a `getManager` call both take near-constant amortized time. Union-find cannot split a set, so a move gives the person a fresh element in the new team and leaves the old element behind as an empty placeholder. Each team also keeps a linked list of its members, which two teams can join in $O(1)$ time. I have not coded this layout.
2. **Changing levels:** The current code reads levels only during a delete, so an update is one $O(1)$ write. That is a good reason not to keep a heap for each manager, because every level change would then need a heap update.
3. **Everybody below, and "is A above B":** A walk over the report maps lists a subtree in time linear in its size. One ancestor check climbs from B and takes time linear in the depth of B. When such checks are far more common than changes, number the tree with one depth-first walk and compare intervals in $O(1)$ time. The numbers must be rebuilt after a change.
4. **Threads:** Two moves can each pass the loop check and then close a loop together, for example A under B and B under A. A reader can also see a half-finished delete. One lock around each whole operation fixes both, and readers must take it too.
5. **Undo:** Store the deleted node, the ids of the reports that moved, the person who was promoted and that person's old manager. Undo is then the reverse of the same link changes, and it costs the same $O(1 + c)$. It is valid only as the very next change, so a longer history needs a stack of such records.

**Pitfalls:**

- **Stale links down:** A delete must fix the manager link of each report and the report map of each manager. Forgetting one side shows up only at a later delete.
- **A promoted person who manages themselves:** Remove the promoted person from the old group before handing out the other reports.
- **CEO with one report or none:** With one report, that person becomes CEO. With none, the chart is empty, and the next add may create a new CEO.
- **Ties in seniority:** `max` over the level alone returns the first maximum in the map's order. That order is not the joining order after people have moved, so compare the joining number too.
- **A loop check in the wrong direction:** Climb from the new manager. Climbing from the employee would reject a legal move to a manager higher in the same chain.
- **Writing before checking:** Every check must come first, so that a rejected call leaves the chart as it was.

**How to say it in the interview:**

1. "I will keep a map from id to node, and each node knows its manager and its direct reports. Then a delete never searches the tree."
2. "I need a policy for deletes. Reports of a deleted manager move one step up. If the CEO leaves, the report who joined first takes over."
3. "Adding a new person cannot create a loop. Moving an existing person can, so I climb from the new manager before I change anything."
4. "For seniority, I pick the largest level among the direct reports and break ties by joining order. That person takes the seat, keeps their own team and receives the rest."
5. "An add is constant time. A delete is linear in the number of direct reports, because each one gets a new manager."
6. "I will test a leaf, a middle manager, the CEO, the last person, a tie in level and a move that would close a loop."
