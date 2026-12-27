# a015 solution: Lowest common manager in an org chart

**Clarifying questions:**

- How does the hierarchy arrive? It could be a child-to-manager map, a manager-to-reports list, or node objects. The source says that the format is not fixed.
- Does an employee count as their own manager? For a pair, the source says that the higher employee is the answer. I would confirm the same rule for the list version.
- Are both names certain to exist, and are names unique? The L6 interviewer put such checks out of scope, so one question is enough.
- Is this one query or many queries on a fixed hierarchy?

**Brute force:** For every person, collect their whole organization and test whether it contains both employees. Keep the smallest organization that does. With $n$ people this takes $O(n^2)$ time in the worst case, because a chain has $n$ organizations of average size about $n/2$.

**Optimal approach:** Every person who covers `first` lies on the path from `first` up to the top. The same holds for `second`. The two paths join at some person, and they are identical above that point because each person has only one manager. The answer is the person where they join.

1. Walk up from `first` and store each person in a set. Include `first`.
2. Walk up from `second`, starting with `second`.
3. Return the first person who is already in the set.

Starting both walks at the employees themselves handles the case where one manages the other, so it needs no special branch.

**Why it is optimal:** Let $h$ be the number of levels. The method reads each manager link on the two paths at most a constant number of times. Now take two separate chains of about $h$ people that meet only at the top person, and query the two bottom people. The correct answer is the top person. Suppose an algorithm answers without reading the manager of some person $x$ on the first chain. We could change that manager to the highest person on the second chain below the top. The hierarchy is still a tree, and the answer is now that person. The algorithm saw no difference, so it is wrong on one of the two inputs. The same argument covers the second chain. Every correct algorithm must therefore read $\Omega(h)$ links in the worst case.

**Complexity:** The pair query on `manager_of` takes $O(h)$ expected time with hashing and $O(h)$ extra space. In a chain, $h = n$.

| Function | Time | Extra space |
|---|---|---|
| `lowest_common_manager` | $O(h)$ | $O(h)$ |
| `lowest_common_manager_of_group` with $k$ listed names | $O(k + m)$, where $m \le n$ is the number of people on the upward paths | $O(k + m)$ |
| both `reports` functions | $O(n + k)$ | $O(n + k)$ |
| `lowest_common_ancestor` | $O(n)$ | $O(n)$ |

**Variants:**

- **Reports list:** The links now point down, so nobody can walk up directly. The code reads the lists once, finds the only person whom nobody lists as a report, and counts targets as in the first follow-up. The pair is a list of two names. An alternative is to invert the lists into `manager_of` and reuse the base code. Both take $O(n)$ time. A linear scan is needed in the worst case for a deterministic algorithm. If the managers have small teams, the two employees may be in the last teams that it reads, and it cannot tell earlier whether they share a team.
- **Plain binary tree:** `solution.py` records each node's parent and then reuses the base code. This works on deep trees. The version that interviewers expect first is the short recursive one below. The source suggests being able to write it in less than 10 minutes.

```python
def lca(node, p, q):
    if node is None or node is p or node is q:
        return node
    left = lca(node.left, p, q)
    right = lca(node.right, p, q)
    if left and right:
        return node            # One target is on each side.
    return left or right       # Pass up whatever was found.
```

  The call returns `None`, a target, or the answer. It takes $O(n)$ time and $O(h)$ stack space. It assumes that both nodes exist. If only one exists, it returns that node and gives no warning. It also fails with `RecursionError` near depth 1000 under Python's default limit.

**Follow-ups:**

1. **A whole list of employees:** Give each person a count of how many listed employees are in their organization, themselves included. A person's count is 1 if they are listed, plus the counts of their direct reports. One post-order pass, which handles reports before managers, fills in all counts. Let $k$ be the number of different listed names. The people with count $k$ are exactly the answer and everyone above the answer. The first person to reach $k$ in post-order is therefore the lowest one, and the pass can stop there. This takes $O(n + k)$ time.

   Combining the names two at a time does give the right answer. On a deep hierarchy it can walk the same long path again for each name, which costs $O(k \cdot h)$. The interviewer in the report rejected it and pointed toward the counts.

   With `manager_of`, the code avoids building team lists. It stores the path from one listed employee to the top. Each other employee climbs until they meet that path or a person whom an earlier climb already visited. The answer is the highest meeting point on the path. Each person off the path is stepped through once, so the total is linear. If the interviewer wants only the counting version, invert the map into team lists first.

   In code, the recursive counting version is short, but it needs the depth caveat. `solution.py` lists people from the top down with a stack and reads that list backward, which has the same effect.

2. **Strictly above:** Compute the usual answer. If that person is not one of the queried employees, nothing changes. If that person is queried, return their manager. Nobody lower can work, because the usual answer is the lowest person who covers everyone. If the person at the top was queried, there is no valid answer.

3. **Many queries:** For $q$ pair queries on a fixed hierarchy, use binary lifting. Store each person's depth and their manager 1, 2, 4, 8 and so on levels up. This takes $O(n \log n)$ time and space to build and $O(\log n)$ time per query. An Euler tour with a sparse table lowers the query to $O(1)$ after the same build cost. If people change managers often, the stored tables go stale, and the plain $O(h)$ walk is a sensible choice because real org charts are shallow.

**Pitfalls:**

- Starting the climb at the manager instead of the employee gives the wrong answer when one employee manages the other.
- Comparing the count with the length of the list fails when a name repeats. Compare it with the number of different names.
- Picking any person with a full count is wrong, because the top person always has one. The lowest such person is needed.
- Writing `while person:` stops early on a name such as `0` or an empty string. Test `is not None`.
- Comparing binary-tree nodes by value fails when values repeat. Compare the nodes themselves.
- Recursion on a chain of 100,000 people exceeds Python's default limit of 1000.
- The source shows no examples, so the ones in `question.md` are mine and there is no source example to dispute.

**How to say it in the interview:**

1. "Let me confirm the input. I will assume a map from employee to manager, and an employee who manages the other is the answer."
2. "Each person has one manager, so each employee has one path to the top. The answer is where the two paths first join."
3. "I store the first path in a set and climb from the second employee until I hit the set. This is $O(h)$ time and space." Then write the code in a few minutes.
4. Trace two cases by hand, since the editor may not run code. Use Gus and Eve, who sit at different depths, and then Ben and Gus, where one manages the other.
5. "For a list, I count how many different targets each organization contains, from the bottom up. The first person who covers all the different targets is the answer. This is one pass, so it does not repeat a climb for every name."
6. Write code for the list version as well. The report says that a candidate who only describes it may see the round end a few minutes early. Finish with a repeated name and with the top person in the list.
