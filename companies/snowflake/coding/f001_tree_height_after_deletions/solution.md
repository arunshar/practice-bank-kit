# f001: Solution

**Clarifying questions:**
- Does height count nodes or edges? The reported examples use both.
- May the root be deleted? If so, what should a forest or an empty result return?
- Is the input an edge list, a parent list or node objects? Can the tree be one long chain?
- For the follow-up, do you want the count or the set? Is any smallest set fine?
- Is dynamic programming allowed? One reported screen banned it after the first idea was discussed.

**Brute force:** For the base task, walk up from every node and count the survivors on the way. That takes $O(n \cdot H)$ time for a tree of $H$ levels, which is $O(n^2)$ on a chain. For the follow-ups, try every subset of nodes in order of size and compute the height of each one. That takes $O(2^n \cdot n)$ time with the fast height function. It is fine for $n \le 15$, and the tests use this idea as the correctness check.

**Optimal approach:**

*Base task.* You never need to rebuild the tree. Let $h(v)$ be the number of surviving nodes on the best downward path in the subtree of $v$. Then

$$h(v) = \max_{c} h(c) + [v \text{ is not deleted}],$$

and the maximum over no children is 0. A deleted node passes its best child through and adds nothing, which is exactly what moving its children up does. The code lists the nodes with parents first and then reads that list backward, so there is no recursion. The height in edges is one less than the height in nodes.

*Fewest deletions.* Let $L(v)$ be the number of levels in the original subtree of $v$, so a leaf has $L = 1$. Let $b$ be the allowed number of nodes per path.

**Key insight:** Delete exactly the nodes with $L(v) > b$. The values of $L$ strictly increase as you walk up a path. The survivors on one path therefore have different values from $1$ to $b$, so there are at most $b$ of them. High nodes are the good ones to delete, because one deletion there shortens many paths at once.

When the root must stay, it uses one level itself. Each child subtree then has budget $b - 1$, so delete every node except the root that has $L(v) > b - 1$.

**Why it is optimal:** The base task has to read its whole input. On a chain with nothing deleted, changing the status of any one node changes the answer, so an algorithm that skips a node can be wrong. That gives $\Omega(n)$ time.

The size of the deletion set needs its own argument. Split the tree into chains. Each node continues its chain into one child with the largest $L$, and every other child starts a new chain. Each chain ends at a leaf, and its $L$ values going up from the leaf are $1, 2, 3, \dots$ with no gaps. Each chain lies on one downward path, so at most $b$ of its nodes may survive. A chain of length $\ell$ therefore needs at least $\max(0, \ell - b)$ deletions. That number is exactly how many of its nodes have $L > b$. The chains do not overlap, so adding them up shows that every valid set has at least as many nodes as ours.

With a kept root, apply the same argument to each child subtree with budget $b - 1$.

**Complexity:**

| Function | Time | Extra space |
|---|---|---|
| `remaining_height` | $O(n)$ | $O(n)$ |
| `min_deletions`, `min_deletion_set` | $O(n)$ | $O(n)$ |
| `deepest_min_deletion_set` | $O(n \cdot \min(b, H))$ | $O(n \cdot \min(b, H))$ |
| `deepest_min_deletion_totals` | $O(n \log n)$ | $O(n)$ |

These bounds assume that a hash lookup and one integer operation take constant time. A recursive base solution needs only $O(H)$ stack space when the children lists already exist. It fails in Python on a chain longer than the default recursion limit of 1000.

**Variants:**
- **Edge list or parent list:** Convert to a parent dict first and check for one root, unknown parents and cycles. The rest of the code stays the same.
- **Retained root:** Use the rule with budget $N - 1$ below the root. In source example B, $N = 2$, so nodes with $L > 1$ below the root go. Only node 2 qualifies. A limit below 1 cannot be met, because the root alone has height 1.
- **Binary tree:** Nothing changes, because the rule never uses the number of children. For `[1, 2, 3]` and target 1, only node 1 has $L > 1$, so the answer is 1.
- **No dynamic programming:** The rule is already a greedy method. If the interviewer feels that computing $L$ bottom-up is dynamic programming, describe it as peeling. Remove all current leaves, and repeat this $b$ times. A node leaves in round $L(v)$, so the nodes that remain are the ones to delete. This sketch does it with a counter per node, and it gave the same sets as `min_deletion_set` on random trees.

```python
def peel(parent, budget):
    open_children = {v: 0 for v in parent}
    for up in parent.values():
        if up is not None:
            open_children[up] += 1
    layer = [v for v in parent if open_children[v] == 0]
    remaining = set(parent)
    for _ in range(budget):
        if not layer:
            break
        following = []
        for v in layer:
            remaining.discard(v)
            up = parent[v]
            if up is not None:
                open_children[up] -= 1
                if open_children[up] == 0:
                    following.append(up)
        layer = following
    return remaining  # the nodes to delete when the root may go
```

**Follow-ups:**
1. **Fewest deletions:** Count the nodes with $L(v) > b$. The source mentions a deepest-first greedy, which deletes a node when its current height goes over the limit, and it does not prove it. That greedy is correct when the root may be deleted. After the nodes below are handled, a node with $L(v) > b$ sees a current height of $b + 1$, so the greedy deletes the same nodes as our rule. With a kept root, run it on each child subtree with limit $N - 1$. The source calls the budget table the safer choice in a screen, because the greedy is easy to get wrong. The chain argument above removes that doubt, and the tests compare the rule with every subset on small trees.
2. **Return the set:** Return those nodes directly. No choices need to be stored and walked back.
3. **Prefer deeper deletions:** The simple rule deletes the highest nodes, so it can be the worst choice here. On the chain a-b-c-d with limit 2 it deletes a and b, but c and d have a larger depth sum. This version needs a budget table. Let $D(v, b)$ be the cheapest deletions in the subtree of $v$ so that every surviving path in it has at most $b$ nodes. For $b \ge 1$,

   $$D(v, b) = \min\Big(\sum_c D(c, b-1),\; w(v) + \sum_c D(c, b)\Big),$$

   and $D(v, 0)$ deletes the whole subtree. The first option keeps $v$, and the second deletes it. The price is $w(v) = M - \text{depth}(v)$, where $M$ is one more than the sum of all depths. One extra deletion always costs more than any depth gain, so the sum ranks by size first and by depth second. A row can stop at $L(v)$, because a larger budget costs nothing. The code stores one keep or delete bit per state and walks down from the root to rebuild the set. With $w(v) = 1$ this is the standard table for follow-up 1.
4. **Discussion:** One deletion lowers by one every path that goes through that node, and it changes no other path. The set comes from one pass over the nodes in the simple version, or from the stored bits in the table version. The complexity table above gives the totals.
5. **Totals only:** For a fixed $v$, look at how much each extra level of budget saves. These savings never grow. Siblings share the same budget, so their $i$-th savings add up. Adding $v$ inserts the single value $w(v)$ into the sorted list, because $D$ takes the better of keeping and deleting $v$ at each budget. Keep the list in a heap and merge the shorter heap into the longer one. A heap has $L(v)$ values, or one less at a kept root. The shorter heaps are the ones that are used up, and their total size is at most $n$, so the time is $O(n \log n)$. The answer is the total price minus the $b$ largest savings at the root. With a kept root, leave its price out and use the $b - 1$ largest.
6. **Many limits:** Count how many nodes have each value of $L$ and build suffix sums. Each `k` is then one lookup after $O(n)$ preparation. With a kept root, leave the root out of the counts and look up `k - 1`.

**Pitfalls:**
- Mixing units gives an answer that is off by one. The first source example counts edges and the retained-root example counts nodes.
- Dropping the whole subtree of a deleted node solves a different problem.
- Using budget $N$ below a kept root is wrong, because the root already uses one level. Source example A catches this.
- Deleting all nodes below the first $N$ levels of the tree is valid, but it is not always smallest. In source example B it deletes two nodes, and one is enough.
- One pair of (deletions, height) per node is not enough for a table solution, because the best choice depends on how many levels the ancestors leave.
- The source says that `k = 0` with a deletable root keeps the leaves and costs $n$ minus the number of leaves. That is correct in edges. In nodes, `k = 0` deletes everything.
- A reader asked whether node 7 really hangs from node 6 in the first drawing. The stated path 1-3-6-7 settles it, and the example is right.
- A recursive solution fails on a long chain in Python.

**How to say it in the interview:**
1. "First I want to fix the rules. Does height count nodes or edges, can the root be deleted, and is dynamic programming allowed later?"
2. "I do not need to rebuild the tree. A deleted node passes up the best height of its children, and a surviving node adds one."
3. "I will code it with an explicit order so that a long chain is safe. Then I will run a single node, a deleted root, two deleted nodes in a row, and everything deleted."
4. "For the fewest deletions, I look at each node's original subtree height. I delete every node whose height is over the limit, because one deletion near the top shortens many paths."
5. "It is optimal because I can split the tree into chains that each end at a leaf. Each chain can keep at most `k` nodes, and my rule keeps exactly that many when the chain is long enough."
6. "If you prefer deeper deletions, the simple rule no longer works. I then use a table over node and remaining budget, with size first and depth second, and I check it against brute force on small trees."
