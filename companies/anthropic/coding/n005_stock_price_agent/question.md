# n005: Write a tool-calling agent loop for stock price questions

**Metadata:** kind coding | topic ML system design | roles SWE, RE, RS, MLE | level not stated | round phone screen, tech screen and onsite coding, 55 minutes, Colab with screen share | reported Oct 2026 | mentions 11

**Source:** a reported Anthropic interview (Oct 2026). The source gives a short description of the task. It shows no starter code, no tool schema, no question set and no examples. This bank wrote the function signatures, the price data and every example below.

## Problem

You get a notebook that can call Claude through the Messages API. Its starter code answers a stock price question when one tool call is enough. Harder questions need several prices and some reasoning between them.

**Part 1:** Turn the starter into an agent loop that you write by hand. The loop must keep going while the model asks for tools, and it must return the final answer.

**Part 2:** Cut the number of turns that the agent needs. You may change the prompt, the tools and the loop.

The task is open ended. You choose the prompts and describe the tools, and you must show progress on one real input. You may read documentation. You may not use an AI assistant, except for the supplied API inside your code.

**Round notes:** This is one of several options on the research track, and it also appears in ordinary software engineering loops. The portal may then say only "coding interview" and give no question number. The interviewer sees your screen and watches how you change your prompts. Some interviewers send only the task link and say little, so explain your plan aloud anyway. In October 2026 one onsite used a hand-written agent loop in place of system design.

**Practice interface:** The model is a plain function, so you can work without the network.

```python
response = model({"system": str, "tools": [...], "messages": [...]})
# response == {"stop_reason": str, "content": [block, ...]}
```

A block is one of these dicts, and the shapes match the Messages API. Other block types can appear.

```python
{"type": "text", "text": "..."}
{"type": "tool_use", "id": "t1", "name": "get_stock_price", "input": {...}}
{"type": "tool_result", "tool_use_id": "t1", "content": "...", "is_error": True}   # sent by you
```

Each entry of `tools` holds `name`, `description` and `input_schema`. Write these functions:

- `run_agent(question, model, tools, system="", max_turns=8) -> AgentResult` runs the loop. `tools` is a list of `Tool(name, description, input_schema, run)`. One turn is one call of `model`.
- `make_price_tool(book) -> Tool` returns the tool `get_stock_price(ticker, date)`. Its result is `{"ticker", "date", "close_cents"}`. `book` maps a ticker to a dict of date to closing price in cents.

`AgentResult` holds `answer`, `status`, `turns`, `tool_calls` and `messages`. The status is one of these:

| Status | When |
|---|---|
| `done` | The model stopped with `end_turn` or `stop_sequence`, with text and no tool call. `answer` is the text. |
| `max_turns` | The model still wanted to continue after `max_turns` calls. |
| `truncated` | The stop reason is `max_tokens`. `answer` is the partial text. |
| `refused` | The stop reason is `refusal`. |
| `bad_response` | Anything else, such as `tool_use` with no call in it. |

## Examples

All of these examples are ours. They use this price book, in cents:

| Ticker | 2026-10-01 | 2026-10-02 | 2026-10-05 |
|---|---|---|---|
| ACME | 15000 | 15300 | 14900 |
| BOLT | 8000 | 8400 | 8820 |
| CRUX | 22000 | 21500 | no data |

**Example 1:** "What did ACME close at on 2026-10-02?" The model asks for one price and then answers.

```text
turn 1  tool_use  get_stock_price(ACME, 2026-10-02)  ->  15300
turn 2  end_turn  "ACME closed at 15300 cents."
status done, turns 2, tool_calls 1
```

**Example 2:** "Did ACME or BOLT rise more, in percent, from 2026-10-01 to 2026-10-05, and what did the winner close at on 2026-10-02?"

```text
turn 1  tool_use  four calls: ACME and BOLT on 2026-10-01 and 2026-10-05
turn 2  text "BOLT rose more." and tool_use get_stock_price(BOLT, 2026-10-02)
turn 3  end_turn  "BOLT rose more, and it closed at 8400 cents."
status done, turns 3, tool_calls 5
```

ACME fell by 0.67 percent and BOLT rose by 10.25 percent. Turn 2 holds text and a tool call together, so text alone does not mean that the model is finished.

**Example 3:** The model misspells a ticker, reads the error, and tries again.

```text
turn 1  tool_use  get_stock_price(ACNE, 2026-10-01)  ->  error result
turn 2  tool_use  get_stock_price(ACME, 2026-10-01)  ->  15000
turn 3  end_turn  "15000 cents."
status done, turns 3, tool_calls 2
```

## Constraints

- The round lasts 55 minutes. A good practice target is a working loop from a blank notebook in under 20 minutes.
- One response can hold several `tool_use` blocks. Calls from one response must run at the same time, up to 8 at once.
- A failing tool must not end the run. The model must see the failure and get a chance to recover.
- The loop must stop after `max_turns` model calls.
- `messages` must stay a valid transcript. Every `tool_use` gets one `tool_result` with the same id, in the next user message and in the same order.
- Use only the Python standard library.

## Variants

**Variant 1, three parts (reported):** The starter code has planted bugs. First repair it until the agent works. Then answer every question of a given set in at most two turns. Finally answer each question in one turn.

The real bugs were not shown. This practice starter has bugs that we planted, so find them before you write your own loop:

```python
def starter(question, model, tools):
    by_name = {t.name: t for t in tools}
    defs = [{"name": t.name, "description": t.description, "input_schema": t.input_schema} for t in tools]
    messages = [{"role": "user", "content": question}]
    while True:
        content = model({"system": "", "tools": defs, "messages": messages})["content"]
        text = "".join(b["text"] for b in content if b["type"] == "text")
        if text:
            return text
        call = next(b for b in content if b["type"] == "tool_use")
        output = by_name[call["name"]].run(**call["input"])
        messages.append({"role": "assistant", "content": call["name"]})
        messages.append({"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": call["name"], "content": output}]})
```

Practice interface for the two-turn part:

- `make_batch_price_tool(book) -> Tool` returns the tool `get_stock_prices(queries)`. It takes 1 to 50 `{"ticker", "date"}` items and returns one row for each, in order. A failed row holds `ticker`, `date` and `error`.
- `evaluate_agent(agent, cases, turn_limit) -> EvalReport` scores an agent. A case is `(question, facts)`, where `facts` lists strings that the answer must state. The report holds `total`, `correct`, `within_limit`, `passed` and `failures`.

Practice interface for the one-turn part, which is our own design:

- `run_one_turn(question, model, book) -> AgentResult` makes one model call. The model gets one tool named `submit_plan`, with input `{"steps": [...], "answer": "template"}`.
- `execute_plan(plan, book) -> str` runs the plan and returns the answer text. It raises `PlanError` for a plan that is not valid.

| Step | Meaning |
|---|---|
| `{"id", "op": "price", "ticker", "date"}` | The close in cents. |
| `{"id", "op": "add", "sub", "mul" or "div", "args": [a, b]}` | Exact arithmetic on two numbers. |
| `{"id", "op": "pick_max" or "pick_min", "options": {label: number}}` | The label with the largest or smallest number. |

An argument is an integer or `"$id"`, which means the result of an earlier step. A ticker can also be `"$id"`. The template `"{id}"` prints a result. For example, a plan for Example 2 ends with a `pick_max` step `win`, a `price` step `p` whose ticker is `"$win"`, and the template `"{win} rose more, and it closed at {p} cents."`.

**Variant 2, AI-assisted coding (reported):** You work with the Claude Code CLI in a browser editor that resembles VS Code with GitHub. Web search is allowed, and you need no account. The interviewer grades how well you delegate, verify and review code that an AI wrote. The repository can be new to you. Two forms were reported:

- **Pull request review:** Review four pull requests, explain the problem that each one solves, and comment on each. Then improve one of them and update it. All four reviews are required. The repository was in TypeScript, and the language could not be changed. Entry n022 (pull_request_review) covers this form.
- **Frontend:** Fix two open pull requests, and then fix a product team's list of issues in the same codebase.

The reported study scope for this variant has four areas:

- **API:** message roles, system and user prompts, images, token limits, reasoning effort, prompt caching, and time to first and last token.
- **Agents:** agents and subagents, permission prompts, background tasks, and ways that a control loop fails.
- **Tools:** calling tools in general, with strict schemas and with parallel calls. The named tools are bash, computer use, memory, web search and tool search. MCP and programmatic tool calling are also in scope.
- **Safety:** jailbreaks, refusals, hallucinations, and actions that nobody intended.

Three topics are excluded, which are linear algebra, PyTorch and the internals of the KV cache. The source calls the grading rules of this variant unclear. One reader asked for experiences with it, and no answer was shown.

## Follow-ups

The source reports the first two. The others are ours.

1. How do you make the loop more robust? Refactor it now, during the round.
2. How would you evaluate this agent? What do you measure?
3. When can the agent not finish in two turns, and what can you change?
4. A price tool hangs for a minute. What does your loop do?
5. How do you control the cost of a long run?
6. A tool result contains text that tells the model to ignore its rules. What do you do?
7. What changes if a tool places an order and does not only read a price?
8. The user asks for "the latest price". What does the agent need?

## Assumptions

1. **Turn:** One turn is one model call. Ask this first in the interview, because some people count a call plus its tool results as one turn.
2. **Money:** Prices are positive integers in cents. A book with any other price, a lower-case or empty ticker, or a bad date raises `ValueError`.
3. **Lookups:** A lower-case ticker in a call is accepted. A date must be a real day written as YYYY-MM-DD in ASCII digits. A missing day is an error that names the last earlier day with data.
4. **Tool errors:** The message of a `ToolError` goes to the model. For any other exception the model sees only the exception type and the tool name.
5. **Tool results:** A string goes back unchanged. Any other value goes back as JSON with sorted keys, and a value that JSON cannot hold is an error result.
6. **Input checks:** The loop checks each input against the types and required fields of the tool's schema before it runs the tool. It rejects unknown fields when the schema sets `additionalProperties` to false. `type` may be one name or a list of names. Other schema keywords are not checked.
7. **Counting:** `tool_calls` counts every call that the loop tried to run, and failed calls are included. Calls that the turn limit blocked are not counted.
8. **Last turn:** If the model asks for tools on the last allowed turn, the tools do not run. Each call gets an error result, so the transcript stays valid. The answer is empty.
9. **Transcript:** For `truncated`, `refused` and `bad_response`, the last response is left out of `messages`. No tool from such a response runs.
10. **Empty answer:** `end_turn` without text is a `bad_response`. So are a tool call under `end_turn`, and call ids that are empty or repeated.
11. **Pause:** `pause_turn` means that a server-side tool needs more time. The loop appends the content and calls the model again, and this counts as a turn. A pause with no content, or with a `tool_use` block for your own code, is a `bad_response`.
12. **API failures:** An exception from `model` leaves `run_agent`, because the SDK already retries.
13. **Bad arguments:** An empty question, `max_turns` below 1 or two tools with one name raise `ValueError` before any model call.
14. **Plan numbers:** Whole results print without decimals. Other results print with two decimals, and a half rounds away from zero. A negative value that rounds to zero prints as `0.00`.
15. **Plan ties:** `pick_max` and `pick_min` return the first tied label in alphabetical order.
16. **Plan limits:** A plan has at most 50 steps. An arithmetic result whose numerator or denominator is above $10^{30}$ is a `PlanError`. A step with missing or extra fields is also a `PlanError`.
17. **Plan endings:** One valid `submit_plan` call gives `done`, and an invalid plan gives `bad_plan`. Both count one tool call. Plain text with `end_turn` is `done`. The other statuses follow the table above, with an empty answer, except that `run_one_turn` treats `stop_sequence` and `pause_turn` as `bad_response`.
18. **Evaluation:** A fact counts only when it stands alone, so `150` is not found in `1500`, `150.25`, `2,150` or `-150`. Facts given as one plain string raise `ValueError`. An empty list of cases, a case with no facts, an empty fact and a `turn_limit` that is not a positive integer also raise `ValueError`. A case passes when the status is `done`, every fact is present, and the turns are within the limit. An agent that raises an exception fails its case and has no turn count.
