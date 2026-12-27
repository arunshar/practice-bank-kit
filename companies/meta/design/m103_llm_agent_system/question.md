# m103: LLM agent system for ticket triage or code review

**Metadata:** kind ml-system-design | topic ML system design | roles SWE, MLE, Infra Eng | level not stated | round onsite system design in the AI-native loop, 45 minutes | reported Apr 2026 and May 2026 | mentions 5 | difficulty hard | frequency medium

**Source:** a reported Meta interview (Apr 2026 and May 2026).

## Problem

Design a system in which a large language model (LLM) agent automates a piece of engineering work. The interviewer picks the task. Two tasks are confirmed by the reports:

- **Ticket triage:** The agent starts from an alert, collects the context that an engineer would look for, and suggests how to resolve the problem.
- **Code review:** The agent reads the diff of a pull request and returns review comments in a fixed structure.

You have 45 minutes. Choose the shape of the agent, either one ReAct loop or several cooperating agents, and defend it. A ReAct loop is a single model that alternates between reasoning, calling a tool and reading the result. Then cover the tools, the memory, the checks on the output, the cost and the handling of failures.

## Examples

The source describes the input and output of each task in one line and gives no sample data.

| Task | Input | Work | Output |
|---|---|---|---|
| Ticket triage | an alert | gather context | a proposed resolution |
| Code review | a pull request diff | review the change | structured comments |

The two cases below were made for this bank, and they only fix the expected behavior.

**Ticket triage case:**

```text
input:   alert "checkout p99 latency above 2 s", service=checkout, started 10:02
context: deploy 4711 of checkout finished at 09:58
         db pool wait time rose from 3 ms to 900 ms at 10:01
         deploy 4711 changed pool_size from 50 to 5
output:  severity=high, owner=checkout-oncall
         cause: deploy 4711 shrank the connection pool
         evidence: [deploy:4711, metric:db_pool_wait, diff:4711#pool_size]
         proposed action: roll back deploy 4711 (needs human approval)
```

**Code review case:**

```text
input:   diff that changes  "if user is None: return"  to  "if not user.active: return"
output:  file=auth.py, line=42, severity=bug
         claim: user can be None here, so user.active raises AttributeError
         evidence: the caller at login.py line 17 passes the result of find_user, which may be None
         suggestion: check for None before reading user.active
```

## Constraints

| Item | Reported value |
|---|---|
| Interview length | 45 minutes, the same as the classic system design round |
| Traffic, latency and budget | not given, so state your own numbers |
| Agent shape | open, and the interviewer may argue against your first choice |
| Use of the LLM | each call needs a reason, because plain code should do the rest |
| Write actions | human approval is one of the reported validation topics |
| Cost | expect to state a cost per call and per ticket or pull request |

## Variants

1. **Ticket triage agent:** This prompt is confirmed. The run is long, and the number of tool calls depends on what the agent finds.
2. **Code review agent:** This prompt is confirmed. The input is bounded by the diff, and the main risk is noisy comments.
3. **Single ReAct loop:** One reported interviewer moved a candidate from a triage, investigate and resolve pipeline to this shape. Ask about the preferred shape before you commit.
4. **Multi-agent pipeline:** Be ready to defend this shape for the same prompt as well.
5. **No live AI help:** One candidate saw AI assistance in the preparation material and did not get it in the interview. Practice the design on a plain whiteboard.

The round was introduced on 16 April 2026. The source has few reports and warned that the prompts could change through the third quarter of 2026. It advises candidates to look for newer reports one or two weeks before the interview. The source lists software engineers among the roles. It has little evidence that they really get this round.

## Follow-ups

1. Would you use one ReAct loop or a pipeline such as triage, investigate and resolve? What would change your mind?
2. Which steps need an LLM, and which steps should be deterministic code? Justify each model call.
3. How are tools registered, described, rate limited and authorized?
4. What belongs in the short-term scratchpad, and what belongs in the long-term vector store? What do you evict?
5. How does the orchestrator plan, retry and limit the number of iterations?
6. How do you validate outputs with replay of a golden set, structured validators and human approval of writes?
7. What does one call cost, and what does one ticket or pull request cost? What happens when the budget runs out?
8. How do you detect hallucinations?
9. How do you make tool retries idempotent?
10. What do you log and trace so that a bad run can be explained?

## Assumptions

The prompt leaves the points below open. Each choice is ours unless it is marked as reported.

1. **Lead task:** The answer designs ticket triage in full. It then shows what changes for code review.
2. **Users:** The users are on-call engineers inside one large company. The agent has no contact with outside customers.
3. **Volume:** The company produces 100,000 alert events per day. Grouping duplicates leaves 20,000 tickets per day.
4. **Peak load:** Peak traffic is 10 times the average, because one outage triggers many alerts together.
5. **Latency:** A proposal should arrive within 2 minutes at p95. An engineer needs about that long to open a laptop and the dashboards.
6. **Authority:** The agent may read systems freely within its permissions. Every write to production needs human approval in the first version.
7. **Shape:** The default is one ReAct loop inside a deterministic workflow. The pipeline is the prepared alternative.
8. **Prices:** The arithmetic uses illustrative prices of $3 per million input tokens and $15 per million output tokens. Cached input costs one tenth of the input price. A small model costs $0.25 and $1.25. Replace these with real prices.
9. **Cost formula:** The source multiplies input tokens, output tokens and a rate, which is wrong. The cost is input tokens times the input rate plus output tokens times the output rate.
10. **Model source:** The platform calls a hosted LLM through an internal gateway. Training a model from scratch is out of scope.
11. **History:** At least one year of resolved tickets exists, with an owner and a written resolution for many of them.
12. **Dates:** The source gives 5 May 2026 as the last report. A trend guide in the same source shows no mention from May to October 2026, so treat the question as real but possibly less frequent.
