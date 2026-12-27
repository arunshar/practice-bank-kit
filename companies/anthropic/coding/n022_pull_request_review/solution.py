"""Python model of the corrected pull requests in this folder.

The practice pull requests are in TypeScript, and solution.ts holds their real fixes.
This file holds the same rules in Python, so that they can be drilled with unittest.
PR 5, PR 6 and the three issues belong to the frontend variant.
"""
from __future__ import annotations

import asyncio
import time
from collections import OrderedDict
from collections.abc import Awaitable, Callable, Mapping, Sequence
from typing import Any

# ---------------------------------------------------------------- PR 1


class ApiError(Exception):
    """The model API answered with an error, or did not answer (status None)."""

    def __init__(self, status: int | None, retry_after_seconds: float | None = None) -> None:
        super().__init__(f"API error {status}")
        self.status = status
        self.retry_after_seconds = retry_after_seconds


def _can_retry(error: ApiError) -> bool:
    return error.status is None or error.status in (408, 409, 429) or error.status >= 500


def with_retry(send: Callable[[], Any], max_attempts: int = 3,
               sleep: Callable[[float], None] = time.sleep, first_wait: float = 0.5) -> Any:
    """Return the first successful reply of send, or raise the last error that send raised."""
    if max_attempts < 1 or first_wait < 0:
        raise ValueError("max_attempts must be at least 1 and first_wait must not be negative")
    attempt = 1
    while True:
        try:
            return send()
        except ApiError as error:  # any other exception is a bug, so it passes straight through
            if not _can_retry(error) or attempt + 1 > max_attempts:
                raise
            wait = error.retry_after_seconds  # 0 is a real value, so compare with None
            if wait is None:
                wait = first_wait * 2 ** (attempt - 1)
        sleep(wait)
        attempt += 1


# ---------------------------------------------------------------- PR 2


def trim_history(messages: Sequence[dict], count_tokens: Callable[[dict], int],
                 max_tokens: int = 100_000) -> list[dict]:
    """Return the messages to send as a new list, or raise ValueError when no legal part fits."""
    if max_tokens < 1:
        raise ValueError("max_tokens must be at least 1")
    if not messages:
        return []
    total = 0
    start = None
    for index in range(len(messages) - 1, -1, -1):
        message = messages[index]
        total += count_tokens(message)
        if total > max_tokens:
            break
        # A tool result needs the call before it, so it cannot open the chat.
        if message["role"] == "user" and not message.get("tool_result_ids"):
            start = index
    if start is None:
        raise ValueError("the latest turn does not fit")
    return list(messages[start:])


# ---------------------------------------------------------------- PR 3


class ReplyCache:
    """Remembers the replies to recent requests."""

    def __init__(self, load: Callable[[dict], Awaitable[str]], max_entries: int = 1000,
                 ttl_seconds: float = 60, clock: Callable[[], float] = time.monotonic) -> None:
        if max_entries < 1 or ttl_seconds <= 0:
            raise ValueError("max_entries and ttl_seconds must be positive")
        self._load = load
        self._max_entries = max_entries
        self._ttl_seconds = ttl_seconds
        self._clock = clock
        self._replies: OrderedDict[tuple, tuple[str, float]] = OrderedDict()  # oldest use first
        self._in_flight: dict[tuple, asyncio.Task] = {}

    async def get(self, request: Mapping[str, Any]) -> str:
        """Return the reply to a request with the keys model, system, prompt and temperature."""
        key = tuple(request[name] for name in ("model", "system", "prompt", "temperature"))
        hit = self._replies.get(key)
        if hit is not None:
            text, saved_at = hit
            if self._clock() - saved_at < self._ttl_seconds:
                self._replies.move_to_end(key)
                return text
            del self._replies[key]
        task = self._in_flight.get(key)
        if task is None:
            task = asyncio.create_task(self._load_and_save(key, dict(request)))
            self._in_flight[key] = task
            task.add_done_callback(lambda done: self._forget(key, done))
        # shield: one caller that gives up must not cancel the load for the others.
        return await asyncio.shield(task)

    async def _load_and_save(self, key: tuple, request: dict) -> str:
        text = await self._load(request)  # a failure is never stored
        self._replies[key] = (text, self._clock())
        if len(self._replies) > self._max_entries:
            self._replies.popitem(last=False)
        return text

    def _forget(self, key: tuple, task: asyncio.Task) -> None:
        del self._in_flight[key]
        if not task.cancelled():
            task.exception()  # marks the error as seen, even when every caller has gone


# ---------------------------------------------------------------- PR 4


async def run_tool_calls(calls: Sequence[dict], tools: Mapping[str, dict],
                         ask_user: Callable[[dict], Awaitable[bool]],
                         max_parallel: int = 4) -> list[dict]:
    """Return one result dict per call, with the keys tool_use_id, content and is_error."""
    if max_parallel < 1:
        raise ValueError("max_parallel must be at least 1")

    def result(call: dict, content: str, is_error: bool) -> dict:
        return {"tool_use_id": call["id"], "content": content, "is_error": is_error}

    results: list[dict | None] = [None] * len(calls)
    approved = []
    for index, call in enumerate(calls):  # one question at a time, before anything runs
        tool = tools.get(call["name"])
        if tool is None:
            results[index] = result(call, f"unknown tool: {call['name']}", True)
            continue
        allowed = not tool["needs_approval"]
        if not allowed:
            try:
                allowed = (await ask_user(call)) is True
            except Exception:
                allowed = False  # no clear yes means no
        if allowed:
            approved.append(index)
        else:
            results[index] = result(call, "the user did not approve this call", True)

    slots = asyncio.Semaphore(max_parallel)

    async def run_one(index: int) -> None:
        call = calls[index]
        async with slots:
            try:
                results[index] = result(call, await tools[call["name"]]["run"](call["input"]), False)
            except Exception as error:
                results[index] = result(call, f"tool failed: {error}", True)

    await asyncio.gather(*(run_one(index) for index in approved))
    return results


# ---------------------------------------------------------------- Frontend variant


class SearchBox:
    """State of a search box. The screen shows results, loading and failed."""

    def __init__(self, search: Callable[[str], Awaitable[list[str]]]) -> None:
        self.results: list[str] = []
        self.loading = False
        self.failed = False
        self._search = search
        self._latest = 0

    async def type(self, query: str) -> None:
        """Handle a key press. Return None after results, loading and failed are up to date."""
        self._latest += 1
        ticket = self._latest
        self.failed = False
        if not query.strip():
            self.results = []
            self.loading = False
            return
        self.loading = True
        try:
            results, failed = await self._search(query), False
        except Exception:
            results, failed = [], True
        if ticket != self._latest:
            return  # a newer key press owns the screen
        self.results, self.failed, self.loading = results, failed, False


def merge_messages(shown: Sequence[dict], fetched: Sequence[dict]) -> list[dict]:
    """Return the messages to show, each with the keys id, sent_at and text."""
    by_id = {message["id"]: message for message in [*shown, *fetched]}
    return sorted(by_id.values(), key=lambda message: message["sent_at"])


def can_send(text: str, reply_in_progress: bool, max_chars: int = 10_000) -> bool:
    """Return True when the Send button should work."""
    return not reply_in_progress and bool(text.strip()) and len(text) <= max_chars


def badge_text(unread: int) -> str:
    """Return the text of the unread badge, or an empty string when there is no badge."""
    if unread < 0:
        raise ValueError("unread must not be negative")
    if unread == 0:
        return ""
    return "99+" if unread > 99 else str(unread)


def shorten_title(title: str, limit: int = 40) -> str:
    """Return a one-line chat title of at most limit characters."""
    if limit < 1:
        raise ValueError("limit must be at least 1")
    clean = " ".join(title.split()) or "New chat"
    return clean if len(clean) <= limit else clean[:limit - 1].rstrip() + "…"
