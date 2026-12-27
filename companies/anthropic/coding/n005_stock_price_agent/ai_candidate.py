"""n005: a tool-calling agent for stock price questions.

The module holds the agent loop, the single and batch price tools, a one-turn planner
that runs a submitted plan, and a small evaluation harness. Prices are integer cents and
plan arithmetic uses Fraction, so intermediate results are exact.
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

MAX_PARALLEL_CALLS = 8
MAX_BATCH_QUERIES = 50
MAX_PLAN_STEPS = 50
MAX_MAGNITUDE = 10 ** 30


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


PLAN_PROMPT = """Turn the user's question about daily closing stock prices into one submit_plan call.
You do not see prices. Your steps are executed in order and fill the answer template.
Available steps:
  {"id": "p", "op": "price", "ticker": "ACME", "date": "2026-10-01"}
  {"id": "d", "op": "sub", "args": ["$q", "$p"]}   (add, sub, mul, div)
  {"id": "w", "op": "pick_max", "options": {"ACME": "$x", "BOLT": "$y"}}   (pick_max, pick_min)
Use "$id" to refer to an earlier step, also as a ticker. Prices are integer cents.
Write the answer as a template such as "{w} closed at {p} cents."."""


# ------------------------------------------------------------------ input validation

def _matches_type(value: Any, type_name: str) -> bool:
    """Return True when a decoded JSON value has the given JSON Schema type."""
    if type_name == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if type_name == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if type_name == "null":
        return value is None
    python_type = {"object": dict, "array": list, "string": str, "boolean": bool}.get(type_name)
    return python_type is None or isinstance(value, python_type)


def _validate(schema: Mapping, value: Any, path: str = "input") -> list[str]:
    """Return every schema violation in value, each with the path to the bad field."""
    declared = schema.get("type") or []
    type_names = [declared] if isinstance(declared, str) else list(declared)
    if type_names and not any(_matches_type(value, name) for name in type_names):
        return [f"{path} must be of type {' or '.join(type_names)}"]

    problems: list[str] = []
    if isinstance(value, dict) and "object" in type_names:
        properties = schema.get("properties", {})
        problems += [f"{path}.{name} is required"
                     for name in schema.get("required", []) if name not in value]
        for name, item in value.items():
            if name in properties:
                problems += _validate(properties[name], item, f"{path}.{name}")
            elif schema.get("additionalProperties") is False:
                problems.append(f"{path}.{name} is not a known field")
    elif isinstance(value, list) and "array" in type_names and "items" in schema:
        for index, item in enumerate(value):
            problems += _validate(schema["items"], item, f"{path}[{index}]")
    return problems


def _require_question(question: str) -> None:
    if not isinstance(question, str) or not question.strip():
        raise ValueError("question must be a non-empty string")


def _is_positive_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 1


# ------------------------------------------------------------------ content blocks

def _join_text(content: Sequence[dict]) -> str:
    return "".join(block["text"] for block in content if block.get("type") == "text").strip()


def _tool_uses(content: Sequence[dict]) -> list[dict]:
    return [block for block in content if block.get("type") == "tool_use"]


def _have_unique_ids(calls: Sequence[dict]) -> bool:
    seen: set[str] = set()
    for call in calls:
        call_id = call.get("id")
        if not isinstance(call_id, str) or not call_id or call_id in seen:
            return False
        seen.add(call_id)
    return True


def _result_block(call_id: str, content: str) -> dict:
    return {"type": "tool_result", "tool_use_id": call_id, "content": content}


def _error_block(call_id: str, message: str) -> dict:
    return {**_result_block(call_id, message), "is_error": True}


# ------------------------------------------------------------------ tool execution

def _execute_call(call: dict, registry: Mapping[str, Tool]) -> dict:
    """Run one tool_use block and return its tool_result block. Never raises."""
    call_id, name, arguments = call["id"], call.get("name"), call.get("input")
    tool = registry.get(name) if isinstance(name, str) else None
    if tool is None:
        available = ", ".join(sorted(registry)) or "none"
        return _error_block(call_id, f"unknown tool {name!r}. Known tools: {available}")
    problems = _validate(tool.input_schema, arguments)
    if problems:
        return _error_block(call_id, "invalid input: " + "; ".join(problems))
    try:
        output = tool.run(**arguments)
        if not isinstance(output, str):
            output = json.dumps(output, sort_keys=True, allow_nan=False)
    except ToolError as exc:
        return _error_block(call_id, str(exc))
    except Exception as exc:
        return _error_block(call_id, f"internal error in {tool.name}: {type(exc).__name__}")
    return _result_block(call_id, output)


def _execute_calls(calls: Sequence[dict], registry: Mapping[str, Tool]) -> list[dict]:
    """Run the calls of one response concurrently and return the results in call order."""
    workers = min(MAX_PARALLEL_CALLS, len(calls))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(lambda call: _execute_call(call, registry), calls))


# ------------------------------------------------------------------ agent loop

def run_agent(question: str, model: Model, tools: Sequence[Tool], system: str = "",
              max_turns: int = 8) -> AgentResult:
    """Answer the question with a tool-calling loop of at most max_turns model calls."""
    _require_question(question)
    if not _is_positive_int(max_turns):
        raise ValueError("max_turns must be a positive integer")
    registry = {tool.name: tool for tool in tools}
    if len(registry) != len(tools):
        raise ValueError("tool names must be unique")

    messages: list[dict] = [{"role": "user", "content": question}]
    request = {
        "system": system,
        "tools": [{"name": tool.name, "description": tool.description,
                   "input_schema": tool.input_schema} for tool in tools],
        "messages": messages,
    }
    tool_calls = 0

    for turn in range(1, max_turns + 1):
        response = model(request)
        stop_reason, content = response["stop_reason"], response["content"]
        calls, text = _tool_uses(content), _join_text(content)

        if stop_reason == "max_tokens":
            return AgentResult(text, "truncated", turn, tool_calls, messages)
        if stop_reason == "refusal":
            return AgentResult("", "refused", turn, tool_calls, messages)

        finished = stop_reason in ("end_turn", "stop_sequence") and bool(text) and not calls
        paused = stop_reason == "pause_turn" and bool(content) and not calls
        wants_tools = stop_reason == "tool_use" and bool(calls) and _have_unique_ids(calls)
        if not (finished or paused or wants_tools):
            return AgentResult("", "bad_response", turn, tool_calls, messages)

        messages.append({"role": "assistant", "content": content})
        if finished:
            return AgentResult(text, "done", turn, tool_calls, messages)
        if wants_tools:
            if turn < max_turns:
                results = _execute_calls(calls, registry)
                tool_calls += len(calls)
            else:
                results = [_error_block(call["id"], "not run: the turn limit was reached")
                           for call in calls]
            messages.append({"role": "user", "content": results})

    return AgentResult("", "max_turns", max_turns, tool_calls, messages)


# ------------------------------------------------------------------ price tools

_DATE_PATTERN = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")

_QUERY_SCHEMA = {
    "type": "object",
    "properties": {
        "ticker": {"type": "string", "description": "Stock symbol, for example ACME"},
        "date": {"type": "string", "description": "Trading day as YYYY-MM-DD"},
    },
    "required": ["ticker", "date"],
    "additionalProperties": False,
}


def _is_iso_date(value: Any) -> bool:
    if not isinstance(value, str) or not _DATE_PATTERN.fullmatch(value):
        return False
    try:
        datetime.date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _validate_book(book: PriceBook) -> None:
    for ticker, closes in book.items():
        if not ticker or ticker != ticker.upper():
            raise ValueError(f"ticker {ticker!r} must be non-empty and upper case")
        for day, cents in closes.items():
            if not _is_iso_date(day):
                raise ValueError(f"{day!r} is not a YYYY-MM-DD date")
            if not _is_positive_int(cents):
                raise ValueError(f"the close of {ticker} on {day} must be a positive integer")


def _find_close(book: PriceBook, ticker: str, date: str) -> dict:
    """Return one close, or raise a ToolError that tells the model how to fix the call."""
    symbol = ticker.upper()
    if symbol not in book:
        raise ToolError(f"unknown ticker {ticker!r}. Known tickers: {', '.join(sorted(book))}")
    if not _is_iso_date(date):
        raise ToolError(f"{date!r} is not a valid YYYY-MM-DD date")
    closes = book[symbol]
    if date in closes:
        return {"ticker": symbol, "date": date, "close_cents": closes[date]}
    earlier = [day for day in closes if day < date]
    if not earlier:
        raise ToolError(f"no close for {symbol} on {date}; there is no earlier close")
    raise ToolError(f"no close for {symbol} on {date}; the last close before it was on {earlier[-1]}")


def make_price_tool(book: PriceBook) -> Tool:
    """Return the get_stock_price tool, which gives one close."""
    _validate_book(book)

    def run(ticker: str, date: str) -> dict:
        return _find_close(book, ticker, date)

    return Tool(
        name="get_stock_price",
        description="Get the closing price of one stock on one trading day, in integer cents. "
                    "Request several prices in one response when you need them.",
        input_schema=_QUERY_SCHEMA,
        run=run,
    )


def make_batch_price_tool(book: PriceBook) -> Tool:
    """Return the get_stock_prices tool, which gives many closes in one call."""
    _validate_book(book)

    def run(queries: list) -> list:
        if not 1 <= len(queries) <= MAX_BATCH_QUERIES:
            raise ToolError(f"send between 1 and {MAX_BATCH_QUERIES} queries, not {len(queries)}")
        rows = []
        for query in queries:
            try:
                rows.append(_find_close(book, query["ticker"], query["date"]))
            except ToolError as exc:
                rows.append({"ticker": query["ticker"], "date": query["date"], "error": str(exc)})
        return rows

    return Tool(
        name="get_stock_prices",
        description=f"Get up to {MAX_BATCH_QUERIES} closing prices in one call, in integer cents. "
                    "Rows keep the order of the queries, and a failed row has an error field.",
        input_schema={
            "type": "object",
            "properties": {
                "queries": {"type": "array", "items": _QUERY_SCHEMA,
                            "description": "Every ticker and date that the answer could need"},
            },
            "required": ["queries"],
            "additionalProperties": False,
        },
        run=run,
    )


# ------------------------------------------------------------------ one-turn plans

_STEP_ID = re.compile(r"[a-z][a-z0-9_]*")
_SLOT = re.compile(r"\{([a-z][a-z0-9_]*)\}")

_PLAN_TOOL = {
    "name": "submit_plan",
    "description": "Submit the whole computation and the answer template.",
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

_ARITHMETIC: dict[str, Callable[[Fraction, Fraction], Fraction]] = {
    "add": lambda a, b: a + b,
    "sub": lambda a, b: a - b,
    "mul": lambda a, b: a * b,
    "div": lambda a, b: a / b,
}


def _format_value(value: Fraction | str) -> str:
    """Print labels and whole numbers as they are, and other numbers with two decimals."""
    if isinstance(value, str):
        return value
    if value.denominator == 1:
        return str(value.numerator)
    return f"{float(value):.2f}"


class _PlanRunner:
    """Runs the steps of one plan in order and keeps the value of each step."""

    def __init__(self, book: PriceBook) -> None:
        self.book = book
        self.values: dict[str, Fraction | str] = {}

    def lookup(self, step_id: str) -> Fraction | str:
        if step_id not in self.values:
            raise PlanError(f"{step_id!r} does not name an earlier step")
        return self.values[step_id]

    def number(self, arg: Any) -> Fraction:
        value = self.lookup(arg[1:]) if isinstance(arg, str) and arg.startswith("$") else arg
        if isinstance(value, bool) or not isinstance(value, (int, Fraction)):
            raise PlanError(f"{arg!r} is not a number")
        return Fraction(value)

    def run_step(self, step: Mapping) -> None:
        step_id, op = step.get("id"), step.get("op")
        if not isinstance(step_id, str) or not _STEP_ID.fullmatch(step_id):
            raise PlanError(f"{step_id!r} is not a valid step id")
        if step_id in self.values:
            raise PlanError(f"step id {step_id!r} is used twice")
        if op == "price":
            self._require_fields(step, "ticker", "date")
            self.values[step_id] = self._price(step)
        elif isinstance(op, str) and op in _ARITHMETIC:
            self._require_fields(step, "args")
            self.values[step_id] = self._arithmetic(step)
        elif op in ("pick_max", "pick_min"):
            self._require_fields(step, "options")
            self.values[step_id] = self._pick(step)
        else:
            raise PlanError(f"unknown op {op!r}")

    @staticmethod
    def _require_fields(step: Mapping, *names: str) -> None:
        if set(step) != {"id", "op", *names}:
            raise PlanError(f"step {step['id']!r} must have exactly the fields id, op, {', '.join(names)}")

    def _price(self, step: Mapping) -> Fraction:
        ticker, date = step["ticker"], step["date"]
        if isinstance(ticker, str) and ticker.startswith("$"):
            ticker = self.lookup(ticker[1:])
        if not isinstance(ticker, str) or not isinstance(date, str):
            raise PlanError(f"step {step['id']!r} needs a text ticker and a text date")
        try:
            return Fraction(_find_close(self.book, ticker, date)["close_cents"])
        except ToolError as exc:
            raise PlanError(str(exc)) from exc

    def _arithmetic(self, step: Mapping) -> Fraction:
        args = step["args"]
        if not isinstance(args, list) or len(args) != 2:
            raise PlanError(f"step {step['id']!r} needs exactly two args")
        left, right = self.number(args[0]), self.number(args[1])
        if step["op"] == "div" and right == 0:
            raise PlanError(f"step {step['id']!r} divides by zero")
        value = _ARITHMETIC[step["op"]](left, right)
        if abs(value.numerator) > MAX_MAGNITUDE or value.denominator > MAX_MAGNITUDE:
            raise PlanError(f"the result of step {step['id']!r} is too large")
        return value

    def _pick(self, step: Mapping) -> str:
        options = step["options"]
        if not isinstance(options, dict) or not options:
            raise PlanError(f"step {step['id']!r} needs at least one option")
        scores = {label: self.number(arg) for label, arg in options.items()}
        target = max(scores.values()) if step["op"] == "pick_max" else min(scores.values())
        return min(label for label, score in scores.items() if score == target)


def execute_plan(plan: Mapping, book: PriceBook) -> str:
    """Run the plan and return its filled answer template. Raise PlanError if it is invalid."""
    problems = _validate(_PLAN_TOOL["input_schema"], plan, "plan")
    if problems:
        raise PlanError("; ".join(problems))
    if len(plan["steps"]) > MAX_PLAN_STEPS:
        raise PlanError(f"a plan may have at most {MAX_PLAN_STEPS} steps")
    runner = _PlanRunner(book)
    for step in plan["steps"]:
        runner.run_step(step)
    return _SLOT.sub(lambda match: _format_value(runner.lookup(match.group(1))), plan["answer"])


def run_one_turn(question: str, model: Model, book: PriceBook) -> AgentResult:
    """Answer the question with exactly one model call that submits a plan."""
    _require_question(question)
    _validate_book(book)
    messages: list[dict] = [{"role": "user", "content": question}]
    response = model({"system": PLAN_PROMPT, "tools": [_PLAN_TOOL], "messages": list(messages)})
    stop_reason, content = response["stop_reason"], response["content"]
    calls, text = _tool_uses(content), _join_text(content)

    if stop_reason == "max_tokens":
        return AgentResult("", "truncated", 1, 0, messages)
    if stop_reason == "refusal":
        return AgentResult("", "refused", 1, 0, messages)
    if stop_reason == "end_turn" and text and not calls:
        messages.append({"role": "assistant", "content": content})
        return AgentResult(text, "done", 1, 0, messages)
    if (stop_reason != "tool_use" or len(calls) != 1 or not _have_unique_ids(calls)
            or calls[0].get("name") != _PLAN_TOOL["name"]):
        return AgentResult("", "bad_response", 1, 0, messages)

    call = calls[0]
    try:
        answer, status = execute_plan(call.get("input"), book), "done"
        result = _result_block(call["id"], answer)
    except PlanError as exc:
        answer, status = "", "bad_plan"
        result = _error_block(call["id"], str(exc))
    messages.append({"role": "assistant", "content": content})
    messages.append({"role": "user", "content": [result]})
    return AgentResult(answer, status, 1, 1, messages)


# ------------------------------------------------------------------ evaluation

def _states_fact(answer: str, fact: str) -> bool:
    """Return True when the fact stands alone in the answer, not inside a longer number or word."""
    before = r"(?<![-\u22120-9A-Za-z])(?<![0-9][.,])"
    after = r"(?![0-9A-Za-z])(?![.,][0-9])"
    return re.search(before + re.escape(fact) + after, answer) is not None


def evaluate_agent(agent: Callable[[str], AgentResult], cases: Sequence[tuple[str, Sequence[str]]],
                   turn_limit: int) -> EvalReport:
    """Score the agent on (question, facts) cases, where the answer must state every fact."""
    if not cases:
        raise ValueError("there must be at least one case")
    for _, facts in cases:
        if isinstance(facts, str) or not facts or not all(facts):
            raise ValueError("every case needs a list of non-empty facts")
    if not _is_positive_int(turn_limit):
        raise ValueError("turn_limit must be a positive integer")

    report = EvalReport(total=len(cases), correct=0, within_limit=0, passed=0)
    for question, facts in cases:
        try:
            result = agent(question)
        except Exception as exc:
            report.failures.append((question, f"crashed: {type(exc).__name__}"))
            continue
        done = result.status == "done"
        correct = done and all(_states_fact(result.answer, fact) for fact in facts)
        within = result.turns <= turn_limit
        report.correct += correct
        report.within_limit += within
        report.passed += correct and within
        if not done:
            report.failures.append((question, f"status {result.status}"))
        elif not correct:
            report.failures.append((question, "wrong answer"))
        elif not within:
            report.failures.append((question, f"used {result.turns} turns"))
    return report
