# s015 solution

**Clarifying questions:**

- Which operation is more frequent? The source says that interviewers want to hear this question first. Here the answer is reads.
- Does the count include the person? I return only the reports, and I say so before I code.
- What should happen for an unknown person or for a cycle? I raise an error and leave the chart unchanged.
- Can `add_edge` name new people, or an employee who already leads a team? I allow both.

**Brute force:** Store only the manager of each person and the reports of each manager. `count_reports` walks everyone below the person, which costs $O(s)$ for an organization of $s$ people. A write costs $O(1)$ without the cycle check. This is the wrong trade for a workload with many reads.

**Optimal approach:** Store the answer for each person, and let writes repair the stored answers.

1. Build a map from employee to manager and a map from manager to reports.
2. Start from the people who never appear as an employee, and list everyone from the top down. If someone is missing from the list, the edges contain a cycle.
3. Read that list backward. Each person's size is 1 plus the sizes of their reports. No recursion is needed.
4. `count_reports` returns the stored size minus 1.
5. `add_edge` adds the employee's size to the manager and to everyone above the manager.
6. `move` first walks up from the new manager. If it meets the employee, the move would make a cycle. Otherwise it subtracts the employee's size along the old chain and adds it along the new chain.

The key insight is that a moved organization stays the same inside. Only the people above the old position and above the new position see a different total.

**Why it is optimal:** A read costs $O(1)$ expected time, and nothing beats a constant. For writes, compare only designs that store each count as a plain number. Suppose the old manager and the new manager have a closest shared boss. Everyone on the two chains strictly below that boss gets a new count, so any such design must rewrite all of those numbers. Our walk also touches the shared boss and the people above, where the two changes cancel. Stopping at the shared boss would save that work, but the worst case stays $O(\text{depth})$. Designs that do not store plain counts can write faster, and `BusyOrgChart` is one.

**Complexity:** Let $n$ be the number of people, $d$ the largest depth that the call touches, and $s$ the number of reports below the person.

| Operation | `OrgChart` | `BusyOrgChart` |
|---|---|---|
| Build | $O(n)$ | $O(n \log n)$ expected |
| `count_reports` | $O(1)$ | $O(\log n)$ expected |
| `add_edge` | $O(d)$ | $O(\log n)$ expected |
| `move` | $O(d)$ | $O(\log n)$ expected |
| `list_reports` | $O(s)$ | not included |

Both classes use $O(n)$ space. Hash map operations count as constant expected time. In a chain, $d$ can be $n - 1$.

**Variants:**

- **List version:** `list_reports` is a breadth-first walk over the reports map. It costs $O(s)$, and the output alone has $s$ entries, so no method can do better.
- **REST version:** `UserClient` keeps one map of users and one map of reports. A `put` that changes the manager runs the same upward cycle check as `move`. The hard part in the real round is the provided test code, so read it before you write any logic. Note the exact paths, the body keys and the expected status codes.

This is a sketch of the real server code. I did not run it, and it needs the `fastapi` package. It shows two of the five routes.

```python
# Not run. The routes match UserClient, but the body checks do not. By default,
# pydantic turns "1" into 1, and this model accepts an empty name or a negative id.
from typing import Optional
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()
users: dict[int, dict] = {}
reports: dict[int, dict[int, None]] = {}

class User(BaseModel):
    id: int
    name: str
    manager_id: Optional[int] = None

@app.post("/user/", status_code=201)
def create_user(user: User):
    if user.id in users:
        raise HTTPException(409, "the id is taken")
    if user.manager_id is not None and user.manager_id not in users:
        raise HTTPException(409, "bad manager")
    users[user.id] = {"id": user.id, "name": user.name, "manager_id": user.manager_id}
    reports[user.id] = {}
    if user.manager_id is not None:
        reports[user.manager_id][user.id] = None
    return users[user.id]

@app.get("/user/{user_id}/reports")
def read_reports(user_id: int):
    if user_id not in users:
        raise HTTPException(404, "not found")
    found = list(reports[user_id])
    for person in found:
        found.extend(reports[person])
    return [users[person] for person in found]
```

**Follow-ups:**

1. **One line changes:** Let `size` be the size of the moved employee's organization. Subtract it from the old manager and everyone above. Add it to the new manager and everyone above. `add_edge` does only the second half. Check for a cycle before the first write, so that a rejected call leaves the chart unchanged.

2. **Ten million people and constant change:** I would ask for the depth first. The upward walk costs one step per level, and it does not depend on the total number of people. If the chart is shallow, the simple design still works at this size.

   A deep chart needs another structure. Walk the tree depth first and write an "enter" token and a "leave" token for each person. This is an Euler tour. Everyone below a person sits between that person's two tokens, so the count is half the number of tokens between them. A move cuts one contiguous run and pastes it before the new manager's "leave" token.

   `BusyOrgChart` keeps the tokens in a treap, which is a binary tree that random priorities keep shallow. Each node stores how many tokens lie below it. Cut, paste and position lookup all take $O(\log n)$ expected time. The cycle check is also a position test, because the new manager must not lie inside the employee's run. In an interview I would describe this and would not offer to code it in 45 minutes.

   A service has a second problem. Every change under the top person updates the top person's count, so concurrent writers compete for that one record. If slightly old counts are acceptable, I would log the changes, combine them for a short period, and apply the totals in a batch. Moves still need one agreed order, because two moves that are valid alone can form a cycle together.

3. **Reads against writes:** With mostly reads, store the counts. With mostly writes and rare reads, store only the reports map and count on demand. With many of both on a deep chart, use the token sequence. With changes that arrive in one nightly batch, rebuild all counts in $O(n)$.

**Pitfalls:**

- The stored size includes the person, so the answer needs the minus 1.
- `move` must carry the whole organization's size. Subtracting 1 is wrong for anyone who has reports.
- The cycle check must run before any update. If the link changes first, the upward walk can loop forever.
- `add_edge` with an unknown manager must not create that manager when the call fails.
- Recursion fails on a long chain, because Python's default limit is 1000 frames.
- A cycle in the starting edges may sit beside a valid tree. Finding a top person does not prove that the input is valid, so compare the number of people reached with the total.

**How to say it in the interview:**

1. "Which is more frequent, reads or writes? You said reads, so I will store the answer for each person."
2. "I will return the number of reports without the person, and I will raise an error on a cycle."
3. "I build the sizes from the bottom up in one pass. A size is 1 plus the sizes of the direct reports."
4. "A read is one lookup. For a move, I check for a cycle, subtract the team's size up the old chain, and add it up the new chain. That costs the depth."
5. "I will trace moving 5 from 2 to 3. Person 2 drops from 3 to 1, person 3 rises from 0 to 2, and person 1 stays at 5."
6. "For a very deep org that changes constantly, I would keep an Euler tour in a balanced tree, and every operation becomes logarithmic."
