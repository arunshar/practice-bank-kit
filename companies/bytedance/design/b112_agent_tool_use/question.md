# b112: Production agent that calls tools

**Metadata:** kind ml-system-design | topic ML system design | roles RS, MLE (AML, Volcano Engine) | level senior research scientist intern | round onsite system design and research round, 60 minutes | reported Mar 2026 | mentions 1

**Source:** a reported ByteDance interview (Mar 2026).

## Problem

An LLM agent finishes a user's task by calling external tools over many steps. A demo of such an agent is easy to build, but a production version breaks in many ways. First name the problems that tool use creates in production. Then design a system that deals with them.

The prompt is open on purpose, and no single answer is expected. The round mixes system design with research. The interviewer gives credit for naming problems that are still unsolved and for offering a sensible way to limit each one.

Your design should cover the full path of one task: how the agent plans, how it chooses a tool, how the call runs, how the state changes, and how the task ends. The interviewer will steer the talk through five areas:

1. **State:** Keep complex state correct across a long chain of tool calls. Decide what stays in the context window and what moves to an outside store.
2. **Evaluation:** Decide how to measure a system this complex. Choose the unit that you score, which can be one tool call, one full trajectory or the final result of the task.
3. **Tool catalog and dispatch:** Support hundreds of tools without filling the model's context with their descriptions.
4. **Failure modes:** Detect and recover from malformed tool output, tool timeouts, loops that never end, and arguments that the model made up.
5. **Latency against quality:** Compare parallel with serial calls, and decide when to run a tool early on a guess and when to cache a result.

## Examples

The source gives no example. The case below was written for this bank, and it only makes the requirements concrete.

**User task:** "Order 8841 arrived broken. Refund it and tell me when the money will arrive."

| Step | Call | Tool result | What it tests |
|---|---|---|---|
| 1 | `get_order(order_id="8841")` | `{"status":"delivered","total_cents":4599,"payment_id":"p_310"}` | The agent uses an ID that the user gave. |
| 2 | `get_refund_policy(region="US")` | Timeout after 3 s, then a valid result on retry | A read is safe to retry. |
| 3 | `create_refund(payment_id="p_301", amount_cents=4599)` | Rejected before dispatch | The ID has a valid format, but no user message or tool result contains it. |
| 4 | `create_refund(payment_id="p_310", amount_cents=4599)` | Timeout, so the outcome is unknown | A write must not be repeated blindly. |
| 5 | `find_refund(idempotency_key="t77-s4-c1")` | `{"refund_id":"r_9","eta_days":5}` | The system finds the true outcome. |

**Required result:** There is exactly one refund of 4599 cents, and the reply gives the 5-day estimate from the tool.

## Constraints

- **Catalog size:** The agent can reach hundreds of tools.
- **Context:** All tool descriptions together must not flood the model's context.
- **Not given:** The source states no traffic, latency, cost, accuracy target or product domain.
- **Time:** The round lasts 60 minutes.

## Variants

The source reports no variant. A shorter summary of the same question names only three areas, which are state management, evaluation and failure modes. If time is short, cover those three first.

## Follow-ups

The five areas are the reported follow-ups. They are split into single questions here for drilling.

1. Which facts stay in the context window, and which facts go to an outside store?
2. What triggers a memory write, and what triggers a memory read?
3. Do you score a tool call, a trajectory or the final outcome, and why?
4. How does the agent choose among hundreds of tools? Compare retrieval over tools, a menu arranged in levels, and a learned router.
5. A tool returns malformed output. How do you detect it and recover?
6. A tool times out. What do you do, and does the answer change when the tool writes data?
7. The agent repeats itself without end. How do you detect it and stop it?
8. The model invents an argument. How do you catch it, even when the argument fits the schema?
9. When do you run calls in parallel, and when must they stay in order?
10. When is it worth running a tool on a guess, before the model has asked for it?
11. Which tool results can you cache, and for how long?
12. Which parts of this problem are still open research questions, and how do you limit the damage today?

## Assumptions

1. **Domain:** The source names none. This entry assumes a cloud platform that hosts agents for business tasks, such as support and data lookup. The tools both read and write data.
2. **Catalog:** "Hundreds" means 500 tools, with about 300 tokens of name, description and schema for each one.
3. **Traffic:** The platform runs 1M tasks per day, and the peak is 3 times the average.
4. **Task shape:** An average task has 8 model calls and 12 tool calls. The last model call writes the reply. The hard limit is 25 model calls.
5. **Latency:** The first visible progress arrives within 2 seconds. A typical interactive task ends in about 20 seconds.
6. **Model:** A strong tool-calling LLM is available as a hosted model. Training one from scratch is out of scope, but fine-tuning is in scope.
7. **Risk classes:** Each tool is marked as a read, a reversible write or an irreversible write. The tool owner sets the mark, and the platform reviews it.
8. **Permissions:** The agent acts with the rights of the user who started the task, and it never has more.
9. **Unit of evaluation:** The final task outcome decides a launch. Trajectory and tool-call scores explain why the outcome changed.
10. **Agents:** One planner agent handles a task. Sub-agents are an extension.
