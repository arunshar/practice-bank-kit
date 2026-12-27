# d003 solution: delayed delivery refund workflow

**Clarifying questions:**

1. What should the finished system look like when it runs? It could be a library with tests, one process, or several services on separate ports.
2. What does the workflow text look like, and may I choose the format? Can it hold cycles or parallel branches?
3. Which rule separates a full refund from a partial one, and does it live in the text or in code?
4. Is an order that arrives exactly on the limit late?
5. May the same order be processed twice, and what should the second call return?
6. What does the mock refund call promise when it receives the same request again?
7. Which part of the starter code must keep its signatures?

**Brute force:** The quickest answer is an `if` chain in code: check the delay, call refund, send a message. It runs in $O(1)$ per order, but it ignores the workflow text, so every policy change needs a deploy. A second weak answer keeps the text as a list of lines and searches the list for each next node. That costs $O(S \cdot N)$ for a run of $S$ steps over $N$ nodes. It also finds a bad edge only when a customer reaches it.

**Optimal approach:** Split the work into three parts, and do every check before any money can move.

1. **Parser:** Read each line into a node and store the nodes in a dictionary by id. Then check the shape: one start, known targets, no cycle, and no node that start cannot reach.
2. **Handler table:** Each action name maps to a function, the outcomes it may return, and the range of its settings. The engine constructor compares every node with this contract. A forgotten `no` edge fails at load time.
3. **Executor:** Begin at start, call the node's handler, and follow the edge for its outcome until `end`. One `try` block turns every handler error into the same failed result.

The key insight is that the graph walk is easy and the side effect is hard. A refund reply can be lost after the money was recorded, so a retry is certain to happen at some point. Each refund therefore carries a fixed key, `order_id:node_id`. The refund service stores the key with its first result, and it returns that result on every repeat. The service also checks the order's refund total against the paid amount in the same locked step.

**Why it is optimal:**

- **Parsing:** The parser must look at every character outside comments. If it skipped one, an adversary could make that line invalid there, and the parser would give the wrong answer. The shape check visits each node and edge once, and it also cannot skip one, because any skipped edge could point to an unknown node.
- **Running:** Each step on the path has to call its handler, so $S$ steps need at least $S$ calls. The engine adds one expected $O(1)$ dictionary lookup per step.
- **Ending:** The checked graph has no cycle, so a run visits each node at most once. Every node except `end` has an edge for each allowed outcome, so a run without errors stops only at `end`.

**Complexity:** Let $L$ be the text length, $N$ the nodes, $E$ the edges and $S \le N$ the steps in one run.

| Part | Time | Space |
|---|---|---|
| `parse_workflow` | $O(L + N + E)$, plus sorting names when some nodes cannot be reached | $O(L)$ |
| `run` | $O(S)$ plus the handlers | $O(S)$ for the path |
| `MockRefundApi.issue` | expected $O(1)$ | $O(R)$ for $R$ refunds |
| `MockRefundApi.refunds_for` | $O(R)$ | $O(R)$ |

**Variants:**

1. **Rule engine:** `decide_refund_percent` returns the first rule that matches, in $O(k)$ for $k$ rules. The order of the rules matters, so the strictest rule goes first. A test shows that the two rules `(30, 100)` and `(0, 50)` agree with Example 2 for every delay from -5 to 49 minutes. The tree evaluator is in d012.
2. **Three services:** Each app is a plain object with `handle(method, path, body)`, and a thin HTTP server wraps it. The same engine runs in both versions, because `_RemoteRefundApi` has the same `issue` method as the mock. Tests can wire the apps by direct calls, and one test uses three real ports. The commands below start three separate processes.
3. **Order problems:** `resolve_claim` turns a claim into cents. It caps the item total at the paid amount, because a discounted order can cost less than its items.

```
python3 solution.py orders   --port 8001
python3 solution.py refunds  --port 8002
python3 solution.py workflow --port 8003 --orders-url http://127.0.0.1:8001 --refunds-url http://127.0.0.1:8002
curl -X POST http://127.0.0.1:8003/orders/late10/process
curl http://127.0.0.1:8003/orders/late10/status
```

This is the closing picture for the live version.

```
 client
   |  HTTP + JSON: POST /orders/ID/process, GET /orders/ID/status
   v
+--------------------------+   GET /orders/ID    +----------------+
| workflow service :8003   | ------------------> | orders :8001   |
| parser, engine, handlers | <------------------ | owns orders    |
| owns run results and     |   order JSON        +----------------+
| messages (in memory)     |
|                          |   POST /refunds     +----------------+
|                          | ------------------> | refunds :8002  |
|                          | <------------------ | owns refunds,  |
+--------------------------+   refund JSON       | keys, totals   |
                                                 +----------------+
```

**Closing summary to say with the picture:** "The system turns a late delivery into a refund request, and the policy lives in text. I chose a strict parser, a fixed key per refund step, and one service that owns the refund total. The trade-off is that state lives in memory, so a restart loses it. Both branches of the graph run, and the retry test passes. Durable storage and authentication are missing."

**Follow-ups:**

1. **Next features and API growth:** I would start with partial refunds by item, because customers often miss one item. `POST /refunds` would accept a list of item ids and amounts next to the total. Next I would add a dry run, `POST /workflows/ID/preview`, so that an operations person can test a policy without money. Then I would add versions, `POST /workflows` and `GET /workflows/ID/versions/N`, and store the version on each run. New fields would be optional, so old callers keep working.
2. **Payments and their tests:** I would put the provider behind the same `issue` interface and pass it our key. The refund row would move through `PENDING`, `SUBMITTED`, `SUCCEEDED` or `FAILED`, and an unknown result would stay `SUBMITTED` until a status check settles it. I would test with a fake provider that times out before the write, times out after the write, sends the same webhook twice, and sends webhooks out of order. After every scenario I would check that the refunded total never passes the paid amount. A small contract test would run against the provider's sandbox.
3. **Repeated calls to the refund API:** The first call stores the key, the request and the result in one transaction. A repeat with the same request returns the stored result. A repeat with a different amount gets 409, because it shows a bug in the caller. A database would enforce this with a unique constraint on the key, because a read followed by a write lets two calls pass together. The total check locks the order's payment row, so two different keys also cannot pass the paid amount.
4. **A slow workflow:** I would first measure each step with a trace. Then `process` would save the job, return 202 with a run id at once, and let a worker finish it. The client reads `status` or receives a push message. Slow steps that the customer does not wait for, such as the message, move behind a queue. Independent reads can run at the same time, and each call gets a timeout. Parsed workflows are already kept in memory.
5. **Before production:** I would add durable state first, so that a crash can resume from the last finished step. An outbox table would write the state change and the message together. Next come retries with backoff and jitter, authentication between services, and limits on refund size with a human review above them. I would also log every decision with the order, node and workflow version. Alerts would watch the refund rate, the failure rate and runs that are stuck. The caller sends the limit today, and the refund service should read the paid amount from the payment record.

**How to answer the questions about AI use:** Give true answers from your own work, and prepare them before the round.

- **Prompt or code first:** I read the starter code, write the interfaces and the invariants, and then prompt for one part at a time.
- **Failing test:** I read the failure and decide whether the test or the code is wrong. It blocks me when it touches money, and I say so.
- **Keeping or rejecting a suggestion:** I name the reason aloud. For example, I reject a retry loop around a refund call that has no fixed key.
- **Reading generated tests:** I look for the missing cases, such as the exact limit, a lost reply, a forgotten edge and a cycle.

**Pitfalls:**

- Pasting the prompt into the assistant before you read the starter code is a reported way to fail.
- A new random key on each retry removes the protection, because the service sees a new request.
- A key that holds only the order id breaks a workflow with two refund steps on one path.
- Renaming a refund node while an order is being retried changes its key. The total limit still holds, but a partial refund could be paid twice. Pin the workflow version on each run.
- Marking a shared node as a cycle is wrong. Two branches may meet at one node, and only an edge back to a node on the current path closes a cycle.
- Floating point money gives wrong cents. Use whole cents and state the rounding rule.
- A recursive graph check fails near Python's default recursion limit of 1000, so the code uses its own stack.
- `str.isdigit` accepts digits from other scripts, so the parser matches ASCII digits only.
- A long review of each generated line costs the demo. Check the interfaces and the points where services meet.

**Round notes from the source:**

- The grade covers speed, the quality of your prompts, your checks of generated code, and your reasons for each choice. Say those reasons aloud.
- The interviewer may tell you to change the approach halfway through, to see how fast you recover.
- A demo that works end to end with a sensible scope counts for more than elaborate abstractions.
- **Practice plan:** Build a parser, an executor and a handler table once before the round. Keep reusable prompts for a codebase summary, five parser edge tests and uniform executor errors. Record your screen while you speak, and practice judging generated code in 30 seconds.
- **Timed drills:** Run both branches of the graph in 15 minutes and start the live services in 20. Produce and check the summary and the picture within 5 minutes.

**Limits of this code:** The run results, refunds and messages live in memory. The services have no authentication. A failed run starts again from the first node, which is safe here because both side effects use fixed keys.

**How to say it in the interview:**

1. "Before I prompt, I want to agree on what runs at the end. Do you want one process with tests, or services on separate ports?"
2. "I will read the starter code and then fix the text format and the refund rule with you. I treat an order exactly on the limit as not late."
3. "I will ask the assistant for the parser first, with tests for cycles, unknown targets and missing edges. I reject bad workflows at load time, so no customer finds them."
4. "Now I run both branches of the supplied graph. The on-time order never reaches the refund step."
5. "Next I drop the refund reply on purpose and run the order again. The ledger still shows one refund, because the key is the order id plus the node id."
6. "I will close with the summary and the picture. The next step is durable state, and then partial refunds by item."
