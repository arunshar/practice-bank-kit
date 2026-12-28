# n005: solution

**Clarifying questions:**

- Is a turn one model call, or a model call plus its tool results? I count model calls.
- May I add or change tools in part 2, or only the prompt?
- Does the question set need prices only, or also arithmetic such as percent change?
- Do any tools change data, or do they all only read?
- What should the agent return when it runs out of turns?

**Brute force:** Call the model, run one tool call, send the result back, and repeat. A question that needs $k$ prices then takes $k + 1$ model calls. Example 2 needs 5 prices, so it takes 6 turns. Each turn also sends the whole transcript again, so the total input grows as $O(k^2)$ when each result has a similar size.

**Optimal approach:** The key insight is that a turn is only needed when the model must read something before it can decide what to ask next. The number of turns should follow the longest chain of such decisions, and the number of prices should not matter.

1. **Loop:** Call the model and branch on `stop_reason`. On `tool_use`, append the whole assistant content, run every call at the same time, and return all results in one user message. On `end_turn`, return the text.
2. **Fewer turns through the prompt:** Tell the model to list every price that any outcome could need, and to request them all in one response. In Example 2 the model does not know the winner yet, so it asks for 2026-10-02 for both stocks. That costs one extra lookup and saves a turn.
3. **Fewer turns through the tools:** A batch tool turns many lookups into one call, so the plan no longer depends on whether the model emits parallel calls. Error messages also save turns, because "the last close before it was on 2026-10-02" lets the model fix the call at once.
4. **One turn:** The model writes the full computation as data, and code runs it. The model never sees a price, so it does not need a second call.

These are the three prompts in short form. The full text is in `solution.py`.

- **Loop prompt:** It gives the role, says that prices come only from tools, says what to do on an error, and defines when to stop. This is the four-part template from the source: role, tool summary, form of the output, and exit condition.
- **Two-turn prompt:** It adds "list every ticker and date for every possible outcome, request all of them in one response, then answer", plus one worked example.
- **Plan prompt:** It lists the step operations and says that code will fill the answer template.

**Why it is optimal:** Suppose a price is not in the prompt, and the model itself writes the answer text. The first call cannot have seen that price, so at least two calls are needed. One round of calls followed by an answer reaches that bound. One turn is possible only when this assumption is dropped. Either code puts the prices in the prompt before the call, or code finishes the answer after the call. For a chain of $d$ lookups in which each input can only be found by reading the previous result, the plain loop needs $d + 1$ calls. Fetching a superset or running a plan in code shortens that chain.

**Complexity:** Let $T$ be the turns, $k$ the tool calls and $c$ the calls in one response.

- **Time:** The waiting time is $T$ model calls plus, for each round, about $\lceil c/8 \rceil$ tool latencies when all tools take the same time. The loop's own work is linear in the size of the blocks, plus $O(T^2)$ for copying the message list. $T$ is at most `max_turns`.
- **Tokens:** Input tokens are the sum of the transcript sizes over all turns. Fewer turns cut this directly.
- **Plan:** Checking and running a plan of $s \le 50$ steps takes $O(s + L)$ operations on bounded numbers, where $L$ is the size of the plan, including its options and template.

**Variants:**

*Repair the starter.* The practice starter has eight defects:

1. It returns as soon as any text appears, but text can come with a tool call.
2. It runs only the first `tool_use` block and drops the others.
3. It stores the tool name as the assistant message, and the original blocks are lost.
4. It uses the tool name as `tool_use_id`, but the id of the call is required.
5. It crashes on an unknown tool, a bad input or a tool exception.
6. It sends a dict as the result content, but the content must be a string or a list of content blocks.
7. It never reads `stop_reason`, so a cut-off response looks finished and half a tool call can run.
8. It has no turn limit.

I would fix 3, 4 and 6 first, because the API rejects the second request until they are right. Then I would run Example 1, fix 1 and 2, and run Example 2.

*Two turns.* Use the batch tool and the two-turn prompt, set `max_turns=2`, and score the question set with `evaluate_agent`. Read each failure before changing the prompt again. If one question truly needs a chain, move that step into a tool. A tool such as "compare the change of these tickers" is one example.

*One turn.* There are two honest designs:

| Design | Good | Bad |
|---|---|---|
| Put the prices in the prompt before the call | It is very simple, and the model can phrase the answer freely. | Code must guess which prices matter, or the prompt must hold the whole table. The model also does the arithmetic. |
| The model submits a plan that code runs (`run_one_turn`) | The arithmetic is exact, and the table can have any size. | It covers only the listed operations, and the model cannot react to a missing price. |

I would start with the first design when the table is small. I coded the second one, because it still works when the table is large. When a plan fails, the result holds a valid transcript with the error. `run_agent` starts from a question and cannot resume that transcript, so continuing from it needs a small change to the loop. The API's programmatic tool calling follows the same idea, because the model writes code that calls the tools.

*AI-assisted coding.* Work in a visible cycle: find the problems, rank them, make one change, run a test, and explain the result. Two changes and a third review can fill the session, so take the changes you understand first. Never call a change done before you have run a check on it. The source suggests two drills of 20 minutes each. In the first, read four small TypeScript pull requests, and write what each one solves plus one concrete comment. In the second, improve one of them with the assistant, read the diff, run one focused check, and name what is still open.

**The real client:** This adapter connects the loop to the API. It was not run here, because the bank uses no network and no key.

```python
import anthropic
client = anthropic.Anthropic()

def claude(request):
    r = client.messages.create(model="claude-opus-5-6", max_tokens=16000, **request)
    return {"stop_reason": r.stop_reason, "content": [b.to_dict() for b in r.content]}
```

- **Tool choice:** Leave it on `auto`. Current Opus and Sonnet models reject a forced tool with a 400 error, so the prompt must ask for `submit_plan`. If the model answers in text, treat an answer that states a price as a failure in the evaluation.
- **Strict tools:** `strict: true` on a tool makes the API hold inputs to the schema when the stop reason is `tool_use`. I keep the local check, because it also catches mistakes in my own schema. On the newest models a strict call can also stop with `schema_enforcement_failed`. The loop reports that as `bad_response` and runs none of its calls, and the caller can send the request again.
- **Thinking blocks:** Send them back unchanged. The loop does this because it stores the whole content.

**Follow-ups:**

1. **Robustness and refactor:** I split the code into three parts, which are the loop, the function that runs one call, and the tools. The function for one call turns every failure into a `tool_result` with `is_error`. The loop has a turn limit, and it handles each stop reason by name. An unknown stop reason ends the run with a clear status, because guessing could run half a call.
2. **Evaluation:** I use a fixed set of questions with known facts. It mixes single lookups, comparisons, chains, missing days, unknown tickers and questions that need no tool. `evaluate_agent` reports correct answers, answers within the turn limit and passed cases. I would also measure mean turns, tool error rate, tokens and latency, which this code does not report. I run each question several times because outputs vary, and I keep some questions out of prompt tuning. The checker looks for exact facts, so it can still accept a sentence that states the right number about the wrong stock. It also rejects a right number in another form, such as `8,400` for the fact `8400`. I read a sample by hand for both reasons.
3. **When two turns fail:** Two turns fail when the next input can only come from reading a result, and the set of possible inputs is too large to fetch. "Find the sector leader, then its supplier, then the supplier's price" is one case. I can fetch a superset if it is small, add a tool that does the join on the server, or let the model submit a plan.
4. **Hanging tool:** This code waits, which is a real gap. I would give each tool client its own network timeout, and turn the timeout into an error result. A timeout on the Python future alone does not stop the thread, so the network timeout is the real fix. A read can be retried once.
5. **Cost:** The loop caps turns, and the client adapter caps output tokens with `max_tokens`. I would also add up the usage of each response against a budget, but the adapter does not return that usage yet. The system prompt, the tool list and the old messages never change during a run, so prompt caching can reuse them. I keep tool results short, and I can cache prices of past days, because this price book does not change them.
6. **Injected text:** A tool result is data. The prompts in this code do not say so yet. A line that says so would help, but a prompt is not a security boundary. The real limit is what the tools can do. Here they only read prices, so a successful injection can spoil one answer but cannot trade. Tools with side effects need checks in code.
7. **A tool that places an order:** I would not run it in parallel with other writes. I would ask the user to approve each order in code, before the call runs. Each order gets an idempotency key, so a retry after a timeout cannot place it twice.
8. **Latest price:** The model has no clock and does not know the market calendar. I would pass the current date in the user message, or add a tool that returns the last close with its date. The answer should state that date.

**Pitfalls:**

- Do not split the results of one response over several user messages. The API asks for all of them in one message, and splitting them also teaches the model to stop making parallel calls.
- Do not run tools from a response that ended with `max_tokens`. A cut-off input can still parse as valid JSON.
- Do not drop a failed call. Every `tool_use` needs its `tool_result`, or the next request fails.
- Do not let the model do money arithmetic in floats. The plan uses exact fractions.
- Do not fill the template with `str.format`. A template such as `{x.__class__}` would read object attributes.
- Bound the numbers in a plan. Fifty `mul` steps that square their input would build a number with about $2^{49}$ digits.
- Reserve time for errors. Unfixed error handling was reported as a likely reason for rejection.

**How to say it in the interview:**

1. "I will count one model call as one turn. Let me first run the starter on an easy question, so I know the client works."
2. "The loop branches on the stop reason. For `tool_use` I keep the whole assistant message, run every call, and send all results back together."
3. "Now I add failures: an unknown tool, a bad input, an exception and the turn limit. Each failure goes back to the model as an error result." Then run Example 3.
4. "This comparison takes three turns. The third turn exists because the model waits to learn the winner. I will ask for both candidates up front, and that gives two turns."
5. "Two is the minimum while the model writes the answer from prices it has read. For one turn, code must do the last step, so the model submits a plan."
6. "I will score the question set for correct answers and turns, read the failures, and tell you what I would fix next."
