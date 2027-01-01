# d003: AI Code Craft: delayed delivery refund workflow

**Metadata:** kind coding | topic graph traversal, topological order and union-find | roles SWE, MLE, EM | level untagged | round onsite coding (AI Code Craft, 75 minutes) | reported Nov 2026 (latest) | mentions 22 (the Q4 2026 trend guide counts 15 from May to Oct 2026, up from 3 in the six months before)

**Source:** This is a reported DoorDash interview (Nov 2026). The source gives the goals, one example graph, the variants and the follow-up questions. It does not give the text format, the refund rule or the function signatures, so this bank chose them. The Assumptions section lists each choice.

## Problem

A delivery arrived late, and the customer may be owed money. You build a small engine that reads a workflow written as text, runs it for one order, and issues a full or partial refund when the workflow says so.

**How the round works:** You use your own editor with an AI assistant such as Cursor, Copilot or Claude, and you share both the editor and the assistant panel. The interviewer wants you to use the assistant. You receive starter code, a text format for workflows and a mock refund call.

**What to build:**

1. Read the workflow text and turn it into nodes that can run.
2. Run the workflow for a late delivery. The outcome of each node picks the next edge. A typical graph checks the delay, issues a refund and then notifies the customer.
3. Issue a full or partial refund, as the workflow decides.
4. Have the assistant write tests for the engine and for the refund logic, and run them.
5. Close with a short summary of the problem, the decisions, the trade-offs and the state of the code. Add an ASCII picture that names the parts, the data paths and the protocols.

**The bank's text format:** Each line describes one node. A `#` starts a comment, and blank lines are ignored.

```
node ID ACTION [setting=number ...] [-> outcome:target ...]
```

| Action | Settings | Outcomes | Effect |
|---|---|---|---|
| `start` | none | `next` | The run begins here. |
| `late_over` | `minutes` | `yes`, `no` | It answers whether the order is more than `minutes` late. |
| `issue_refund` | `percent` | `done` | It refunds that percent of the paid amount. |
| `notify` | none | `done` | It sends `Order ID: refund of N cents`, where N is the total refunded so far in this run. |
| `end` | none | none | The run finishes here. |

**API:**

- `Order(order_id, paid_cents, promised_minute, delivered_minute)` is one delivered order.
- `parse_workflow(text)` returns a `Workflow` with `start` and `nodes`. Each `Node` has `node_id`, `action`, `params` and `edges`. Bad text raises `WorkflowError`, and an error in one line names that line as `line N`, counted from 1.
- `MockRefundApi().issue(key, order_id, amount_cents, limit_cents)` returns a `Refund` or raises `RefundRejected`. `refunds_for(order_id)` lists the accepted refunds, oldest first.
- `MockNotifier().send(key, message)` keeps a message, and `messages()` lists them. A repeated key keeps only the first message.
- `WorkflowEngine(workflow, refund_api, notifier, extra_actions=None).run(order)` returns `RunResult(order_id, status, path, refund_cents, error)`. The constructor raises `WorkflowError` when a node uses its action wrongly.
- `extra_actions` maps a name to `Action(run, outcomes, param_ranges)`. The `run` function takes a `StepContext` and the node's settings, and it returns an outcome.
- `percent_of(cents, percent)` returns the rounded share.

## Examples

**Example 1, the graph from the source:** Start leads to a question about whether the order is late. Yes leads to a refund and then to the end. No leads straight to the end. The text form below is this bank's.

```
node start  start                     -> next:late
node late   late_over minutes=0       -> yes:refund no:end
node refund issue_refund percent=100  -> done:end
node end    end
```

| Order (2000 cents paid) | Path | Refund |
|---|---|---|
| 10 minutes late | start, late, refund, end | 2000 |
| on time | start, late, end | 0 |

The source gives only the graph. The order values and the results in this table are this bank's.

**Example 2, made by this bank:** The workflow has two refund levels and a message.

```
node start   start                    -> next:late
node late    late_over minutes=0      -> yes:very no:end
node very    late_over minutes=30     -> yes:full no:half
node full    issue_refund percent=100 -> done:tell
node half    issue_refund percent=50  -> done:tell
node tell    notify                   -> done:end
node end     end
```

| Minutes late (2000 cents paid) | Refund | Messages |
|---|---|---|
| 0 | 0 | none |
| 1 | 1000 | `Order o1: refund of 1000 cents` |
| 30 | 1000 | `Order o1: refund of 1000 cents` |
| 31 | 2000 | `Order o1: refund of 2000 cents` |

## Constraints

The source states no size limits. This bank uses these limits.

- A workflow may hold a chain of at least 5,000 nodes.
- A setting is a whole number written with one to nine ASCII digits.
- `percent` runs from 1 to 100, and `minutes` is 0 or more.
- Money is a whole number of cents, and times are whole minutes.
- In both example workflows, an order that is on time never causes a refund request. The workflow text decides this, and the engine does not enforce it.
- A second run of the same order, for example after a lost reply, never creates a second refund.

## Variants

1. **Thin decision tree (recent MLE virtual onsite):** The same round was described as a decision tree for refunds, and the input contract differed between candidates. Ask whether the interviewer wants a tree evaluator, a rule engine or a parser for workflow text. The tree evaluator has its own entry, d012. Here you write the rule engine as `decide_refund_percent(rules, minutes_late)`. Each rule is `(minutes, percent)`, and the first rule with `minutes_late > minutes` gives the answer. The answer is 0 when no rule matches.
2. **Refund services from scratch (Q3 2026 onsite):** Nothing is supplied. Write three real HTTP services on separate local ports. The services stay up and call each other over HTTP. No real money moves. Some candidates saw two cooperating endpoints, so ask about processes and ports. Services that run count for more than clever graph code or a large test suite.
   - `OrdersApp(orders)` answers `GET /orders/ID` with the four order fields.
   - `RefundsApp()` answers `POST /refunds` with a body of `key`, `order_id`, `amount_cents` and `limit_cents`. It answers `GET /refunds/ORDER_ID` with `{"refunds": [...]}`.
   - `WorkflowApp(workflow, orders, refunds)` answers `POST /orders/ID/process` and `GET /orders/ID/status` with the `RunResult` fields.
   - Each app has `handle(method, path, body)`, which returns `(status, payload)`. `orders` and `refunds` are functions with the same shape as `handle`.
   - `make_server(app, port=0)` puts an app on a local port. `http_transport(base_url)` returns a function shaped like `handle` that sends real HTTP requests.
3. **Open-ended order problems:** Build a local microservice for complaints about missing items, an order that never arrived, or a delay. It gives full or partial refunds. The interviewer gives only a direction, so you set the scope and show a demo. Here you write the decision as `resolve_claim(paid_cents, item_cents, kind, missing_items=(), minutes_late=0, rules=((30, 100), (0, 50)))`. The kinds are `never_arrived`, `missing_items` and `late`.

The two-service refund system with rules about money has its own entry, d013. The claims design has its own entry, d036.

## Follow-ups

1. Which features would you add next, and how would the APIs grow?
2. How would you add payments, and how would you test them?
3. What happens when the refund API receives the same call several times?
4. The workflow is slow. How do you cut the wait that the user feels?
5. What would you improve before this system goes to production?

The source also reports questions about how you work. They ask whether you prompt or code first, why you changed a design, whether the agent can make a change, and whether a failing test blocks you. They also ask why you chose your tool and model, and whether you build agents or skills in your job.

## Assumptions

Every choice below belongs to this bank, because the source leaves the point open.

1. **Text format:** The format is the one-line form above. Line order does not matter, and names use ASCII letters, digits, `_` and `-`. Tabs and Windows line endings are accepted.
2. **Valid shape:** A workflow has exactly one `start` node, and every node can be reached from it. Every node except `end` has an outgoing edge, and `end` has none. A cycle, an unknown target, a repeated node id, a repeated setting or a repeated outcome raises `WorkflowError`.
3. **Exact edges:** A node must have one edge for each outcome of its action and no other edge. It must also have exactly the settings of its action. The engine checks this before any run.
4. **Lateness tie:** An order is late only when `delivered_minute - promised_minute > minutes`. An order that is exactly at the limit counts as not over it. An early order is not late.
5. **Delivered orders only:** The workflow runs after delivery, so both times are known. An order that never arrived belongs to variant 3.
6. **Full or partial:** The percent on the node decides. Example 2 pays 50 percent for a delay of 1 to 30 minutes and 100 percent above 30 minutes.
7. **Rounding:** A share is rounded to the nearest cent, and half a cent rounds up. When the amount is 0 cents, the engine sends no refund request and the step still succeeds.
8. **Repeated refund key:** The same key with the same three other values returns the first refund. The same key with any different value raises `RefundRejected`.
9. **Limit:** All refunds of one order together may equal `limit_cents` but not pass it. The engine passes the paid amount as the limit. An amount of 0 or less is rejected. An empty or non-string `key` or `order_id` is rejected too, and so is an amount or a limit that is not an int (a boolean included).
10. **Failed step:** Any exception in a handler, or an outcome without an edge, gives `status="failed"`. The path ends at that node, `error` names the exception type, and `refund_cents` counts only the refunds that this run confirmed. A caller may run the order again.
11. **Bad order values:** `Order` raises `ValueError` for a negative amount, a value that is not an int (a boolean included), or an id with other characters.
12. **HTTP status codes:** Success is 200. An unknown order, route or status is 404. A malformed order id in a `process` call is 400. A refund body is 400 when it is not JSON, is nested too deeply, or does not hold exactly the four fields. A rejected refund is 409, and this includes a field with a wrong type. The refund service does not know the orders, so `GET /refunds/ORDER_ID` answers 200 with an empty list for an unknown order. `process` returns 502 when the run fails, with the failed `RunResult` as the payload, and 503 when the order service does not answer.
13. **Processing twice:** A completed run is stored, and a second `process` call returns it. A failed run starts again from the first node.
14. **Claims:** `never_arrived` returns the full paid amount. `missing_items` returns the sum of those items, capped at the paid amount. When every item is missing, it returns the full paid amount. `late` applies the rules. An unknown kind, an unknown or repeated item, an empty item list for `missing_items`, items listed for another kind, or a negative price raises `ValueError`.
15. **Rules:** A rule with negative minutes or a percent outside 0 to 100 raises `ValueError`, even when an earlier rule matches.
