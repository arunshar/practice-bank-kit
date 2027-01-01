# w011 solution

**Clarifying questions:**

- Does the score count the employee? The report says yes, so a person with no reports has score 1.
- Is there an order within a level? The interviewer required none. I would say that I visit reports in joining order, because this makes tests repeatable.
- Can employees leave or change managers? The base problem only adds people. This matters, because a full employee then stays full.
- How deep can the tree be, and which operation is most common? The answers decide how far to optimize.

**Brute force:** Store only the parent of each employee. A score query rebuilds the organization and counts it. If each query first groups employees by manager, it costs $O(N)$, where $N$ is the current number of employees. An ADD does the same work to find the spot. In total, $q$ operations cost $O(qN)$.

**Optimal approach:** For the interview, `OrgTree` is the answer to write. It stores three maps: eid to manager, eid to list of reports, and eid to score.

1. Link the reports to their managers in a second pass, because a report may be listed first.
2. List the employees from the top down, then walk that list backward and add each score into the manager's score. No recursion is needed.
3. SCORE and PARENT each read one map.
4. ADD runs a breadth-first search from the requested manager. The first employee with room is the answer.
5. ADD then walks from the chosen manager up to the CEO and adds one to each score.

The key insight is that one hire changes few scores. Only the chosen manager and the people above that manager gain a member. Every other organization stays the same.

**Why it is optimal:** SCORE and PARENT take $O(1)$ expected time with hash maps, and no method can beat a constant. The upward walk is also necessary for any design that stores every score as a plain number. If the chosen manager is at depth $d$, exactly $d + 1$ stored numbers must change. The breadth-first search is not optimal, and follow-up 1 improves it. A design that does not store the scores as plain numbers can avoid the upward walk, and `DeepOrgTree` does so. I do not claim a matching lower bound for `DeepOrgTree`.

**Complexity:** Let $s$ be the size of the requested manager's organization, $d$ the depth of the chosen manager, and $N$ the current number of employees.

| Class | Build | SCORE | PARENT | ADD |
|---|---|---|---|---|
| `OrgTree` | $O(n)$ | $O(1)$ | $O(1)$ | $O(s + d)$ |
| `FastAddOrgTree`, $k \ge 2$ | $O(n)$ | $O(1)$ | $O(1)$ | search is $O(\log^2 N)$ amortized, plus $O(d)$ for scores |
| `FastAddOrgTree`, $k = 1$ | $O(n)$ | $O(1)$ | $O(1)$ | $O(N)$ |
| `DeepOrgTree` | $O(n)$ | $O(\log N)$ expected | $O(1)$ | $O(\log N)$ expected |

The amortized bound averages over the build and all operations together. All three classes use $O(N)$ space, except that `FastAddOrgTree` can hold $O(N \log_k N)$ heap entries for $k \ge 2$. Hash map operations count as constant expected time.

**Variants:**

- **Class only, as in the interview:** `OrgTree` is the whole answer. Any order within a level is accepted there, and joining order is one valid choice.
- **Text input:** `run_commands` parses the lines and calls the class. The source example gives `3 2 4 2 2`. The page prints only four values for five operations, so its last line is missing. The code follows the stated rules.

**Follow-ups:**

1. **Find the spot faster:** Store for each employee the gap, which is the number of levels down to the nearest employee with room. The gap is 0 for an employee with room. For a full employee it is one more than the smallest gap among the reports. ADD starts at the requested manager and moves to the earliest report with the smallest gap until the gap is 0.

   This gives the same person as the level-by-level search. The descent reaches the nearest level that has room. At each step it takes the earliest branch that reaches that level, and that is how a level is ordered.

   A new hire goes under someone who had room and lands one level lower, so no existing gap shrinks. Each employee therefore keeps a small heap of (gap, position) pairs and discards outdated pairs when they reach the top. After a hire, the update moves upward and stops at the first unchanged gap.

   The gap is small when $k \ge 2$. If the gap is $g$, every level above it is full, so the organization has at least $k^g$ people and $g \le \log_k s$. Each gap can grow at most $\log_k N$ times, and this bounds the total number of heap entries. When $k = 1$ the whole company is one chain. The chosen manager is then always the last person in the chain, so one stored reference to that person would find the spot at once. The stored scores would still need the upward walk. `FastAddOrgTree` does not include this shortcut. It walks down from the requested manager to the last person and then back up to the CEO, which is why the table gives $O(N)$ for $k = 1$.

   A simpler option also works when nobody leaves. Keep the breadth-first queue for each requested manager and resume it at the next ADD. A full employee stays full, so nobody at the front needs a second look. This is good when most hires name the same few managers. The queues can use a lot of memory when many managers are named.

2. **Update the scores:** Keep the map from employee to manager, walk upward from the chosen manager, and add one at each step. This is what the candidate proposed in the report. It costs one step for each level. For reads that are rare, the updates can instead be batched and pushed up once before the next read.

3. **Very long chains:** Walk the tree in preorder and write an "enter" token and a "leave" token for each employee. An organization is then one contiguous run of tokens. The score is half the length of that run. A new last report goes just before the manager's "leave" token.

   `DeepOrgTree` keeps this sequence in a treap, which is a search tree that random priorities keep shallow. Each treap node stores a token count and the leftmost token of smallest depth among employees with room. That token is the insertion spot, because people on the same level appear in the same order in preorder and in a level-by-level search. I would describe this in a phone screen and would not try to code it there.

4. **Employees who leave:** First ask who receives the reports of the person who leaves. Removing a person with no reports subtracts one from each score on the way up. That person's manager gains room, so gaps can now shrink. The heap entries in `FastAddOrgTree` then need a version number, or a structure that can delete entries. A resumed search queue is no longer correct, because an employee it skipped may have room again. In `DeepOrgTree`, the removal deletes two tokens and marks the manager as having room.

**Pitfalls:**

- A depth-first search can return an early but deep employee when a shallower one has room.
- The room test is "fewer than $k$". Using "at most $k$" gives someone $k + 1$ reports.
- The search must start at the requested manager. Starting at the CEO can place the person in another organization.
- The upward walk must include the chosen manager and the CEO.
- Recursion fails on a long chain, because Python's default limit is 1000 frames.
- Sorting reports by eid breaks the joining order.
- The value -1 is only a marker. The code rejects it as an eid.

**How to say it in the interview:**

1. "I will confirm two rules first. The score includes the person, and any order within a level is fine, so I will use joining order."
2. "I keep the manager, the reports and the score of each person. I compute the starting scores from the bottom up without recursion."
3. "To add someone, I search level by level from the requested manager and stop at the first person with fewer than k reports."
4. "The new person adds one to the chosen manager and to everyone above. No other score changes."
5. "Reads are constant time. An add costs the size of the organization in the worst case, plus the depth."
6. "To speed up the search, I would store the distance to the nearest open spot for each person and update it on the way up. With k of at least 2, that distance is at most the log of the organization size."
