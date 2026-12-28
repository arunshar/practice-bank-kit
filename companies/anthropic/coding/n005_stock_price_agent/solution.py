"""n005: a hand-written tool-calling loop for stock price questions.

Prices are integer cents, so no answer depends on floating point. The model is any
function that takes a request dict and returns {"stop_reason": ..., "content": [...]},
with the same content blocks as the Messages API. Tests use a fake one.
"""
from __future__ import annotations

import datetime
import json
import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any, Callable, Mapping, Sequence

Model = Callable[[dict], dict]
PriceBook = Mapping[str, Mapping[str, int]]


class ToolError(Exception):
    """A failure whose message the model is allowed to read."""


class PlanError(ValueError):
    """A plan that cannot be carried out."""


@dataclass(frozen=True)
class Tool:
    """One tool: its name, its description, its JSON schema, and the function behind it."""

    name: str
    description: str
    input_schema: dict
    run: Callable[..., Any]


@dataclass
class AgentResult:
    """What one run produced."""

    answer: str
    status: str
    turns: int
    tool_calls: int
    messages: list = field(default_factory=list)


@dataclass
class EvalReport:
    """The totals of one evaluation run."""

    total: int
    correct: int
    within_limit: int
    passed: int
    failures: list = field(default_factory=list)


# --------------------------------------------------------------------------- prompts

LOOP_PROMPT = """You answer questions about daily closing stock prices.
Prices come only from the tools. Never state a price from memory.
Tool prices are integer cents.
If a tool returns an error, read it, fix the input, and try again. If the data does not
exist, say so.
When you have every price you need, reply with one short sentence and no tool call."""

# Part 2. The added lines change how the model plans, and the loop stays the same.
TWO_TURN_PROMPT = LOOP_PROMPT + """

Work in two steps.
Step 1: list every ticker and date that the answer could need, for every possible outcome
of a comparison. Request all of them in one response.
Step 2: answer from the results.
Example: for "which of A and B rose more, and what did the winner close at on day 3",
request day 1, day 2 and day 3 for both A and B at once."""

# Part 3. The model writes the whole computation, and code carries it out.
PLAN_PROMPT = """You turn a question about daily closing stock prices into one submit_plan call.
You will not see any price. Code runs your steps and fills in your answer template.
Step operations:
  {"id": "p", "op": "price", "ticker": "ACME", "date": "2026-10-01"}   the close in cents
  {"id": "d", "op": "sub", "args": ["$q", "$p"]}                      also add, mul, div
  {"id": "w", "op": "pick_max", "options": {"ACME": "$x", "BOLT": "$y"}}   also pick_min
"$name" uses the result of an earlier step, and it works as a ticker too.
The answer is a template such as "{w} closed at {d} cents."."""


# --------------------------------------------------------------------------- running tools

_MAX_PARALLEL = 8
_JSON_TYPES: dict[str, type | tuple[type, ...]] = {
    "object": dict, "array": list, "string": str, "boolean": bool,
    "integer": int, "number": (int, float), "null": type(None),
}


def _has_type(value: Any, kind: str) -> bool:
    # bool is a subclass of int in Python, so it needs its own check.
    if isinstance(value, bool) and kind in ("integer", "number"):
        return False
    return isinstance(value, _JSON_TYPES.get(kind, object))


def _schema_errors(schema: Mapping, value: Any, path: str = "input") -> list[str]:
    """Check the small part of JSON Schema that these tools use."""
    declared = schema.get("type")
    kinds = [declared] if isinstance(declared, str) else declared or []
    if kinds and not any(_has_type(value, kind) for kind in kinds):
        return [f"{path} must be of type {' or '.join(kinds)}"]
    errors: list[str] = []
    if "object" in kinds and isinstance(value, dict):
        properties = schema.get("properties", {})
        for name in schema.get("required", []):
            if name not in value:
                errors.append(f"{path}.{name} is required")
        for name, item in value.items():
            if name in properties:
                errors += _schema_errors(properties[name], item, f"{path}.{name}")
            elif schema.get("additionalProperties") is False:
                errors.append(f"{path}.{name} is not a known field")
    elif "array" in kinds and isinstance(value, list) and "items" in schema:
        for i, item in enumerate(value):
            errors += _schema_errors(schema["items"], item, f"{path}[{i}]")
    return errors


def _tool_result(call_id: str, content: str, is_error: bool = False) -> dict:
    block = {"type": "tool_result", "tool_use_id": call_id, "content": content}
    if is_error:
        block["is_error"] = True
    return block


def _run_call(block: dict, by_name: Mapping[str, Tool]) -> dict:
    """Run one tool_use block. Every failure becomes a result, so nothing escapes the loop."""
    call_id = block["id"]
    name = block.get("name")
    tool = by_name.get(name) if isinstance(name, str) else None
    if tool is None:
        known = ", ".join(sorted(by_name)) or "none"
        return _tool_result(call_id, f"unknown tool {name!r}. Known tools: {known}", True)
    errors = _schema_errors(tool.input_schema, block.get("input"))
    if errors:
        return _tool_result(call_id, "invalid input: " + "; ".join(errors), True)
    try:
        value = tool.run(**block["input"])
        text = value if isinstance(value, str) else json.dumps(value, sort_keys=True, allow_nan=False)
    except ToolError as exc:
        return _tool_result(call_id, str(exc), True)
    except Exception as exc:  # A bug in a tool must not end the run or show its internals.
        return _tool_result(call_id, f"internal error in {tool.name}: {type(exc).__name__}", True)
    return _tool_result(call_id, text)


def _run_calls(calls: Sequence[dict], by_name: Mapping[str, Tool]) -> list[dict]:
    """Run the calls of one response at the same time and keep their order."""
    if len(calls) == 1:
        return [_run_call(calls[0], by_name)]
    with ThreadPoolExecutor(max_workers=min(_MAX_PARALLEL, len(calls))) as pool:
        return list(pool.map(lambda call: _run_call(call, by_name), calls))


# --------------------------------------------------------------------------- the loop

def _text_of(content: Sequence[dict]) -> str:
    return "".join(b["text"] for b in content if b.get("type") == "text").strip()


def _calls_of(content: Sequence[dict]) -> list[dict]:
    return [b for b in content if b.get("type") == "tool_use"]


def _ids_are_usable(calls: Sequence[dict]) -> bool:
    ids = [c.get("id") for c in calls]
    return all(isinstance(i, str) and i for i in ids) and len(set(ids)) == len(ids)


def _check_question(question: str) -> None:
    if not isinstance(question, str) or not question.strip():
        raise ValueError("question must be a non-empty string")


def run_agent(question: str, model: Model, tools: Sequence[Tool], system: str = "",
              max_turns: int = 8) -> AgentResult:
    """Return the AgentResult of answering the question with at most max_turns model calls."""
    _check_question(question)
    if isinstance(max_turns, bool) or not isinstance(max_turns, int) or max_turns < 1:
        raise ValueError("max_turns must be a positive integer")
    by_name = {tool.name: tool for tool in tools}
    if len(by_name) != len(tools):
        raise ValueError("tool names must be unique")
    definitions = [{"name": t.name, "description": t.description, "input_schema": t.input_schema}
                   for t in tools]

    messages: list[dict] = [{"role": "user", "content": question}]
    tool_calls = 0
    for turn in range(1, max_turns + 1):
        # The model gets its own list, so a client that keeps the request sees no later edits.
        response = model({"system": system, "tools": definitions, "messages": list(messages)})
        reason, content = response["stop_reason"], response["content"]
        calls, text = _calls_of(content), _text_of(content)

        if reason in ("end_turn", "stop_sequence") and text and not calls:
            messages.append({"role": "assistant", "content": content})
            return AgentResult(text, "done", turn, tool_calls, messages)

        if reason == "pause_turn" and content and not calls:
            # A server-side tool needs more time. Send the same content back to continue.
            messages.append({"role": "assistant", "content": content})
            continue

        if reason == "tool_use" and calls and _ids_are_usable(calls):
            # Keep the whole content, because text and thinking blocks belong to the turn.
            messages.append({"role": "assistant", "content": content})
            if turn == max_turns:
                # No later call could read the results, so skip the work but keep the
                # transcript valid: every tool_use still gets its tool_result.
                results = [_tool_result(c["id"], "not run: the turn limit was reached", True)
                           for c in calls]
            else:
                results = _run_calls(calls, by_name)
                tool_calls += len(calls)
            # All results go back in one user message.
            messages.append({"role": "user", "content": results})
            continue

        # Every other case ends the run. A cut-off response can hold half a tool call,
        # so its calls are never run and it is left out of the transcript.
        if reason == "max_tokens":
            return AgentResult(text, "truncated", turn, tool_calls, messages)
        status = "refused" if reason == "refusal" else "bad_response"
        return AgentResult("", status, turn, tool_calls, messages)
    return AgentResult("", "max_turns", max_turns, tool_calls, messages)


# --------------------------------------------------------------------------- price tools

_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
_MAX_BATCH = 50
_QUERY_SCHEMA = {
    "type": "object",
    "properties": {
        "ticker": {"type": "string", "description": "Stock symbol, for example ACME"},
        "date": {"type": "string", "description": "Trading day as YYYY-MM-DD"},
    },
    "required": ["ticker", "date"],
    "additionalProperties": False,
}


def _is_date(text: Any) -> bool:
    # fromisoformat alone also accepts forms such as 20261001 in newer Python versions.
    if not isinstance(text, str) or not _DATE.fullmatch(text):
        return False
    try:
        datetime.date.fromisoformat(text)
    except ValueError:
        return False
    return True


def _check_book(book: PriceBook) -> None:
    for ticker, days in book.items():
        if not ticker or ticker != ticker.upper():
            raise ValueError(f"ticker {ticker!r} must be non-empty and upper case")
        for day, cents in days.items():
            if not _is_date(day):
                raise ValueError(f"{day!r} is not a YYYY-MM-DD date")
            if isinstance(cents, bool) or not isinstance(cents, int) or cents <= 0:
                raise ValueError(f"the close of {ticker} on {day} must be a positive integer")


def _lookup(book: PriceBook, ticker: str, date: str) -> dict:
    """Find one close. Each error says how to fix the call, which saves the model a turn."""
    symbol = ticker.upper()
    if symbol not in book:
        raise ToolError(f"unknown ticker {ticker!r}. Known tickers: {', '.join(sorted(book))}")
    if not _is_date(date):
        raise ToolError(f"{date!r} is not a valid YYYY-MM-DD date")
    days = book[symbol]
    if date not in days:
        earlier = [d for d in days if d < date]  # ISO dates compare correctly as text
        hint = f"the last close before it was on {max(earlier)}" if earlier else "there is no earlier close"
        raise ToolError(f"no close for {symbol} on {date}; {hint}")
    return {"ticker": symbol, "date": date, "close_cents": days[date]}


def make_price_tool(book: PriceBook) -> Tool:
    """Return the get_stock_price tool, which gives one close."""
    _check_book(book)

    def run(ticker: str, date: str) -> dict:
        return _lookup(book, ticker, date)

    return Tool("get_stock_price",
                "Get the closing price of one stock on one trading day, in integer cents. "
                "Call it several times in one response when you need several prices.",
                _QUERY_SCHEMA, run)


def make_batch_price_tool(book: PriceBook) -> Tool:
    """Return the get_stock_prices tool, which gives many closes in one call."""
    _check_book(book)

    def run(queries: list) -> list:
        if not 1 <= len(queries) <= _MAX_BATCH:
            raise ToolError(f"send between 1 and {_MAX_BATCH} queries, not {len(queries)}")
        rows = []
        for query in queries:
            try:
                rows.append(_lookup(book, query["ticker"], query["date"]))
            except ToolError as exc:  # One bad row must not lose the good ones.
                rows.append({"ticker": query["ticker"], "date": query["date"], "error": str(exc)})
        return rows

    schema = {
        "type": "object",
        "properties": {"queries": {"type": "array", "items": _QUERY_SCHEMA,
                                   "description": "Every ticker and date that the answer could need"}},
        "required": ["queries"],
        "additionalProperties": False,
    }
    return Tool("get_stock_prices",
                f"Get up to {_MAX_BATCH} closing prices in one call, in integer cents. Results keep "
                "the order of the queries. A row that fails has an error field.",
                schema, run)


# --------------------------------------------------------------------------- one turn

_STEP_ID = re.compile(r"[a-z][a-z0-9_]*")
_SLOT = re.compile(r"\{([a-z][a-z0-9_]*)\}")
_MAX_STEPS = 50
_MAX_SIZE = 10 ** 30  # Repeated mul steps could otherwise build numbers with trillions of digits.
_PLAN_TOOL = {
    "name": "submit_plan",
    "description": "Submit the full computation and the answer template. Code runs it.",
    "input_schema": {
        "type": "object",
        "properties": {
            "steps": {"type": "array", "items": {"type": "object"}},
            "answer": {"type": "string"},
        },
        "required": ["steps", "answer"],
        "additionalProperties": False,
    },
}


def _show(value: Fraction | str) -> str:
    """Whole numbers print as they are. Others get two decimals, and halves go away from zero."""
    if isinstance(value, str):
        return value
    if value.denominator == 1:
        return str(value.numerator)
    hundredths = int(abs(value) * 100 + Fraction(1, 2))
    sign = "-" if value < 0 and hundredths else ""
    return f"{sign}{hundredths // 100}.{hundredths % 100:02d}"


def _fields(step: Mapping, names: set[str]) -> None:
    if set(step) != {"id", "op"} | names:
        raise PlanError(f"step {step['id']!r} must have exactly the fields id, op, {', '.join(sorted(names))}")


def execute_plan(plan: Mapping, book: PriceBook) -> str:
    """Return the answer text of the plan. Raise PlanError when the plan is not valid."""
    errors = _schema_errors(_PLAN_TOOL["input_schema"], plan, "plan")
    if errors:
        raise PlanError("; ".join(errors))
    steps = plan["steps"]
    if len(steps) > _MAX_STEPS:
        raise PlanError(f"a plan may have at most {_MAX_STEPS} steps")
    values: dict[str, Fraction | str] = {}

    def resolve(ref: str) -> Fraction | str:
        # Only earlier steps are in `values`, so a plan cannot refer to itself or loop.
        if ref[1:] not in values:
            raise PlanError(f"{ref!r} does not name an earlier step")
        return values[ref[1:]]

    def number(arg: Any) -> Fraction:
        if isinstance(arg, str) and arg.startswith("$"):
            arg = resolve(arg)
        if isinstance(arg, bool) or not isinstance(arg, (int, Fraction)):
            raise PlanError(f"{arg!r} is not a number")
        return Fraction(arg)

    for step in steps:
        step_id, op = step.get("id"), step.get("op")
        if not isinstance(step_id, str) or not _STEP_ID.fullmatch(step_id):
            raise PlanError(f"{step_id!r} is not a valid step id")
        if step_id in values:
            raise PlanError(f"step id {step_id!r} is used twice")
        value: Fraction | str
        if op == "price":
            _fields(step, {"ticker", "date"})
            ticker, date = step["ticker"], step["date"]
            if isinstance(ticker, str) and ticker.startswith("$"):
                ticker = resolve(ticker)
            if not isinstance(ticker, str) or not isinstance(date, str):
                raise PlanError(f"step {step_id!r} needs a text ticker and a text date")
            try:
                value = Fraction(_lookup(book, ticker, date)["close_cents"])
            except ToolError as exc:
                raise PlanError(str(exc)) from exc
        elif op in ("add", "sub", "mul", "div"):
            _fields(step, {"args"})
            if not isinstance(step["args"], list) or len(step["args"]) != 2:
                raise PlanError(f"step {step_id!r} needs exactly two args")
            a, b = (number(arg) for arg in step["args"])
            if op == "div" and b == 0:
                raise PlanError(f"step {step_id!r} divides by zero")
            value = a + b if op == "add" else a - b if op == "sub" else a * b if op == "mul" else a / b
            if abs(value.numerator) > _MAX_SIZE or value.denominator > _MAX_SIZE:
                raise PlanError(f"the result of step {step_id!r} is too large")
        elif op in ("pick_max", "pick_min"):
            _fields(step, {"options"})
            if not isinstance(step["options"], dict) or not step["options"]:
                raise PlanError(f"step {step_id!r} needs at least one option")
            scores = {label: number(arg) for label, arg in step["options"].items()}
            best = max(scores.values()) if op == "pick_max" else min(scores.values())
            value = min(label for label, score in scores.items() if score == best)
        else:
            raise PlanError(f"unknown op {op!r}")
        values[step_id] = value

    # str.format would let a template read object attributes, so fill the slots by hand.
    return _SLOT.sub(lambda m: _show(resolve("$" + m.group(1))), plan["answer"])


def run_one_turn(question: str, model: Model, book: PriceBook) -> AgentResult:
    """Return the AgentResult of answering the question with exactly one model call."""
    _check_question(question)
    _check_book(book)
    messages: list[dict] = [{"role": "user", "content": question}]
    response = model({"system": PLAN_PROMPT, "tools": [_PLAN_TOOL], "messages": list(messages)})
    reason, content = response["stop_reason"], response["content"]
    calls, text = _calls_of(content), _text_of(content)
    if reason == "end_turn" and text and not calls:
        messages.append({"role": "assistant", "content": content})
        return AgentResult(text, "done", 1, 0, messages)
    if reason == "max_tokens":
        return AgentResult("", "truncated", 1, 0, messages)
    if (reason != "tool_use" or len(calls) != 1 or not _ids_are_usable(calls)
            or calls[0].get("name") != _PLAN_TOOL["name"]):
        return AgentResult("", "refused" if reason == "refusal" else "bad_response", 1, 0, messages)
    try:
        answer, status = execute_plan(calls[0].get("input"), book), "done"
        result = _tool_result(calls[0]["id"], answer)
    except PlanError as exc:
        answer, status = "", "bad_plan"
        result = _tool_result(calls[0]["id"], str(exc), True)
    # The transcript stays valid. run_agent cannot resume it yet, so that needs a change to the loop.
    messages += [{"role": "assistant", "content": content}, {"role": "user", "content": [result]}]
    return AgentResult(answer, status, 1, 1, messages)


# --------------------------------------------------------------------------- evaluation

def _states(answer: str, expected: str) -> bool:
    """True when `expected` stands alone in the answer, so 150 is not found in 1500 or 150.25."""
    # \u2212 is the minus sign that a model may write in place of a hyphen.
    pattern = r"(?<![-\u22120-9A-Za-z])(?<![0-9][.,])" + re.escape(expected) + r"(?![0-9A-Za-z])(?![.,][0-9])"
    return re.search(pattern, answer) is not None


def evaluate_agent(agent: Callable[[str], AgentResult], cases: Sequence[tuple[str, Sequence[str]]],
                   turn_limit: int) -> EvalReport:
    """Return the EvalReport of the agent on cases of (question, facts the answer must state)."""
    # A plain string would be read as one fact per character.
    if not cases or any(isinstance(facts, str) or not facts or not all(facts) for _, facts in cases):
        raise ValueError("there must be a case, and every case needs a list of non-empty facts")
    if isinstance(turn_limit, bool) or not isinstance(turn_limit, int) or turn_limit < 1:
        raise ValueError("turn_limit must be a positive integer")
    report = EvalReport(len(cases), 0, 0, 0)
    for question, facts in cases:
        try:
            result = agent(question)
        except Exception as exc:  # One crash must not hide the score of the other cases.
            report.failures.append((question, f"crashed: {type(exc).__name__}"))
            continue
        correct = result.status == "done" and all(_states(result.answer, f) for f in facts)
        within = result.turns <= turn_limit
        report.correct += correct
        report.within_limit += within
        report.passed += correct and within
        if result.status != "done":
            report.failures.append((question, f"status {result.status}"))
        elif not correct:
            report.failures.append((question, "wrong answer"))
        elif not within:
            report.failures.append((question, f"used {result.turns} turns"))
    return report
