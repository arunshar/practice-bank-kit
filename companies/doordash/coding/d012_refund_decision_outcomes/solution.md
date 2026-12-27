# d012 solution: Evaluate a refund decision tree for many requests

**Clarifying questions:**

- Are `true` and `1` equal? I assume that values of different types are never equal.
- Can integers be negative? I assume yes.
- What happens when a field is missing or an ordering check meets a string? The prompt rules both out, so I raise an error that names the problem.
- Is the tree usually shallow? The limits allow $Q \cdot H = 10^9$ steps, so the answer decides whether a plain walk is enough.
- May I use the AI assistant for the parser and the tests? In this round the answer is reported to be yes, but I still explain and check each part.

**Brute force:** Turn every leaf into a rule that lists all checks on its path from the root. For each request, try the rules until one matches. There are up to $N$ rules with up to $H$ checks each, so this costs $O(Q \cdot N \cdot H)$ time. The test file uses this method as its reference.

**Optimal approach:** Parse each node once and store it by id. For each request, build a dictionary from field to value and start at node 1. At an internal node, compare the field with the threshold and move to one child. Stop at a leaf and output its result.

The key insight is that each check rules out one whole side of the tree. A request therefore looks at one node on each level and never at the other branches. The loop is iterative, because a height of $10^4$ is above Python's default recursion limit of 1000.

Most of the risk is in the values, so I convert each value once and compare by type. Python treats `True == 1` as true, so `compare` also requires the two types to be equal.

**Why it is optimal:** Every program that reads the whole input spends time proportional to its size, which covers the $N$ nodes and all request fields. The walk adds $O(H)$ for each request. When $H$ is no larger than about $K$, that extra cost is within the cost of reading the request, so the walk matches the reading bound. When $H$ is much larger than $K$, the walk is not the best method, and Variant 1 improves on it.

**Complexity:** Let $H$ be the height and $K$ the number of fields in a request. Field names and values have at most 50 characters, so one comparison counts as constant.

- Time is $O(N + Q(K + H))$.
- Extra space is $O(N + K)$ when requests are handled one at a time. `solve` also holds the input text and the output.

**Variants:**

- **Variant 1 (deep tree, many requests):** `decide_all` replaces the walk with a small number of larger questions.
  1. Pick a node $c$ that splits the tree into two pieces of similar size: the subtree of $c$, and everything else. In a binary tree some cut leaves at least about one third of the nodes on each side.
  2. Ask whether the request gets from the top of the piece to $c$. If yes, continue inside the subtree of $c$. If no, continue in the other piece.
  3. Repeat until one node is left. The number of rounds is $O(\log N)$, because each round removes a constant fraction of the nodes.

  Step 2 has to be cheap even when the path to $c$ is long. All checks on one field along that path merge into one rule. The rule holds a lowest value, a highest value, one required value and a set of excluded values. A request passes when each of its fields passes one rule, which takes $O(K)$ time.

  The split is called an edge centroid decomposition. Building it costs $O(N \log N)$ time and space. Answering costs $O(K \log N)$ for each request, so the total is $O(N \log N + QK \log N)$.

  I timed both methods on this Mac with $Q = 10^5$ and 50 fields in each request. Parsing is not included, and the two walk times on the chains are scaled up from 200 requests. The walk times are ranges, because two runs on the chains differed by almost a factor of two.

  | Tree | `decide_all`, build and answer | Plain walk |
  |---|---|---|
  | Chain of $10^4$ checks on 1 field | 0.6 s | about 140 to 270 s |
  | Chain of $10^4$ checks over 50 fields | 6.6 s | about 160 to 290 s |
  | Random tree with 99,999 nodes | 1.3 s | 0.4 s |

  The walk wins on the random tree, so I would keep it as the default and switch only for deep trees.
- **Workflow versions from the discussion:** They are not confirmed as this problem. d003 covers the refund workflow.

**Follow-ups:**

1. **Explain a result:** `explain` returns the result with the list of (node id, outcome) pairs. In production I would also log the tree version and the field values that were checked. Support can then replay the decision exactly.
2. **Missing or wrong fields:** The service should not guess when money is involved. I would catch the error, return `ESCALATE` so a person decides, and count these cases by field name. A rising count usually points to a change in an upstream service. The library itself keeps raising an error, so the policy stays in one visible place.
3. **New tree versions:** Treat a tree as immutable data with a version number. Check it when it loads, as `RefundRules` does, and then replace the reference to the active tree in one step. A request keeps the tree that it started with. Before the release, run the new tree next to the old one on recent requests and review every changed result. Keep the old version ready for a rollback.
4. **Stream of requests:** The walk needs one request at a time, so I would read a line, write its result and forget it. Memory is then $O(N + K)$. The tree is read-only, so several workers can share one version. If they do, attach the request number so that results can be put back in order.
5. **Testing, including AI code:** I would test each operator just below, at and just above its threshold. I would add `true` against `1`, negative integers, a one-leaf tree and a chain of $10^4$ nodes. A random test against the rule-list method covers the rest. I read AI code for the same points, because a sample test does not reveal them.

**Pitfalls:**

- Python's `True == 1` is true, so a boolean field can match an integer threshold by accident. The code in the source's write-up has this gap.
- `str.isdigit` accepts characters such as `²`, and then `int` fails. The source's code uses `isdigit`, so I compare against the ten ASCII digits.
- Child id 0 or a negative id silently reads from the end of a Python list. The constructor rejects such ids.
- A recursive walk fails on deep trees.
- A true check goes to `left`. Swapping the sides is easy to miss when the test tree is symmetric.
- A false `<` means `>=`, and a false `<=` means `>`. Variant 1 depends on this.
- Converting the threshold again for every request wastes time. Convert it once when the node is parsed.

**How to say it in the interview:**

1. "I will restate the input, then confirm how types compare and what a missing field should do."
2. "Each check removes one side of the tree, so I follow one path from the root to a leaf."
3. "I separate parsing, comparing and walking, so each part has its own tests."
4. "I run the sample, and then I test the threshold values, `true` against `1`, and a single leaf."
5. "The cost is $O(N + Q(K + H))$. At the largest limits, $Q \cdot H$ is $10^9$, so I would ask whether deep trees are real."
6. "If they are, I split the tree into balanced pieces and merge the checks on each path by field. If they are not, I would spend the remaining time on versioning and audit logs."
