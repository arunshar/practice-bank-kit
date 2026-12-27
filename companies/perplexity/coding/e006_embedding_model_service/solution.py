"""Embedding model service with batched requests and shutdown (e006)."""

from __future__ import annotations

import math
import threading
import time
from collections import deque
from concurrent.futures import Future
from typing import Callable, Deque, List, Optional, Sequence, Tuple

Vector = Sequence[float]
Model = Callable[[List[Tuple[int, ...]]], Sequence[Vector]]


class ServiceClosedError(RuntimeError):
    """Raised when a request arrives after shutdown has started."""


class ServiceOverloadedError(RuntimeError):
    """Raised when accepting a request would exceed max_pending."""


def _check_positive_int(name: str, value: object) -> None:
    # bool is a subclass of int, so True would otherwise pass as 1.
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be an integer of at least 1, got {value!r}")


class _Limits:
    """The two batch limits, shared by the offline planner and the service."""

    def __init__(self, max_size: int, max_tokens: Optional[int], padded: bool) -> None:
        _check_positive_int("max_batch_size", max_size)
        if max_tokens is not None:
            _check_positive_int("max_batch_tokens", max_tokens)
        self.max_size = max_size
        self.max_tokens = max_tokens
        self.padded = padded

    def check_single(self, length: int) -> None:
        """Reject a sequence that could never fit, even in a batch of its own."""
        _check_positive_int("sequence length", length)
        if self.max_tokens is not None and length > self.max_tokens:
            raise ValueError(
                f"sequence has {length} tokens, above the limit of {self.max_tokens}"
            )

    def fits(self, count: int, total: int, longest: int, length: int) -> bool:
        """Can a batch with these running values accept one more sequence?"""
        if count + 1 > self.max_size:
            return False
        if self.max_tokens is None:
            return True
        if self.padded:
            return (count + 1) * max(longest, length) <= self.max_tokens
        return total + length <= self.max_tokens


class _Request:
    __slots__ = ("tokens", "future", "arrived")

    def __init__(self, tokens: Tuple[int, ...], arrived: float) -> None:
        self.tokens = tokens
        self.future: "Future[Vector]" = Future()
        self.arrived = arrived


def _check_tokens(tokens: Sequence[int]) -> Tuple[int, ...]:
    copy = tuple(tokens)  # the caller may change its own list later
    if not copy:
        raise ValueError("a sequence must hold at least one token")
    for token in copy:
        if isinstance(token, bool) or not isinstance(token, int) or token < 0:
            raise ValueError(f"token ids must be non-negative integers, got {token!r}")
    return copy


class EmbeddingService:
    """Serve one embedding model to many caller threads.

    model takes a list of token-id tuples and returns one vector per tuple, in
    the same order. No model call may exceed max_batch_size sequences or
    max_batch_tokens tokens. A request waits at most about max_wait_seconds for
    companions once a worker is free. num_workers is the largest number of model
    calls that may run at the same time. max_pending limits the requests that
    are accepted but not yet handed to the model. Raise ValueError for a setting
    that is out of range.
    """

    def __init__(
        self,
        model: Model,
        max_batch_size: int = 32,
        max_wait_seconds: float = 0.005,
        max_batch_tokens: Optional[int] = None,
        count_padding: bool = False,
        num_workers: int = 1,
        max_pending: Optional[int] = None,
    ) -> None:
        self._limits = _Limits(max_batch_size, max_batch_tokens, count_padding)
        _check_positive_int("num_workers", num_workers)
        if max_pending is not None:
            _check_positive_int("max_pending", max_pending)
        if not (math.isfinite(max_wait_seconds) and max_wait_seconds >= 0):
            raise ValueError("max_wait_seconds must be finite and at least 0")
        self._model = model
        self._max_wait = max_wait_seconds
        self._max_pending = max_pending

        # _changed guards _queue, _forming and _closed.
        self._changed = threading.Condition()
        self._queue: Deque[_Request] = deque()
        self._forming: List[_Request] = []  # the one batch being filled now
        self._closed = False
        # Only one worker fills a batch at a time. Otherwise two idle workers
        # would split the same traffic into two half-empty batches.
        self._collector = threading.Lock()

        self._workers = [
            threading.Thread(target=self._run, name=f"embed-{i}", daemon=True)
            for i in range(num_workers)
        ]
        for worker in self._workers:
            worker.start()

    # ---- caller side -----------------------------------------------------

    def submit(self, tokens: Sequence[int]) -> "Future[Vector]":
        """Accept one sequence and return a future that will hold its vector.

        Raise ValueError for an invalid sequence, ServiceClosedError after
        shutdown and ServiceOverloadedError when max_pending would be exceeded.
        """
        return self.submit_many([tokens])[0]

    def submit_many(self, sequences: Sequence[Sequence[int]]) -> List["Future[Vector]"]:
        """Accept all sequences or none, and return one future for each, in order.

        The errors are the same as for submit.
        """
        checked = [_check_tokens(tokens) for tokens in sequences]
        for tokens in checked:
            self._limits.check_single(len(tokens))
        with self._changed:
            if self._closed:
                raise ServiceClosedError("the service is shut down")
            pending = len(self._queue) + len(self._forming)
            if self._max_pending is not None and pending + len(checked) > self._max_pending:
                raise ServiceOverloadedError("too many pending requests")
            now = time.monotonic()
            requests = [_Request(tokens, now) for tokens in checked]
            self._queue.extend(requests)
            self._changed.notify_all()
        return [request.future for request in requests]

    def embed(self, tokens: Sequence[int], timeout: Optional[float] = None) -> Vector:
        """Submit one sequence, wait for it, and return its vector."""
        return self.submit(tokens).result(timeout)

    def shutdown(self, drain: bool = True, timeout: Optional[float] = None) -> bool:
        """Stop accepting requests, then wait for the workers to stop.

        With drain, every accepted request is still answered. Without it, the
        requests not yet handed to the model are cancelled. Calls may be
        repeated. Return True when every worker has stopped, and False when the
        timeout in seconds ran out first. A call from a future's callback on a
        worker thread does not wait, and it returns False.
        """
        dropped: List[_Request] = []
        with self._changed:
            self._closed = True
            if not drain:
                dropped = self._forming + list(self._queue)
                self._forming = []
                self._queue.clear()
            self._changed.notify_all()
        # Cancelling runs user callbacks, so it happens outside the lock.
        for request in dropped:
            request.future.cancel()
            request.future.set_running_or_notify_cancel()

        deadline = None if timeout is None else time.monotonic() + timeout
        if threading.current_thread() in self._workers:
            # A future's callback called shutdown. It must not wait for its own
            # worker, and two such callbacks must not wait for each other.
            return False
        for worker in self._workers:
            left = None
            if deadline is not None:
                left = min(max(0.0, deadline - time.monotonic()), threading.TIMEOUT_MAX)
            worker.join(left)
        return not any(worker.is_alive() for worker in self._workers)

    def __enter__(self) -> "EmbeddingService":
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.shutdown()

    # ---- worker side -----------------------------------------------------

    def _run(self) -> None:
        while True:
            with self._collector:
                batch = self._collect()
            if batch is None:
                return
            self._process(batch)  # no lock is held during the model call

    def _collect(self) -> Optional[List[_Request]]:
        """Block until a batch is ready. None means closed and empty."""
        with self._changed:
            total = longest = 0
            while True:
                # Move over everything that fits, strictly in arrival order.
                while self._queue:
                    length = len(self._queue[0].tokens)
                    if not self._limits.fits(len(self._forming), total, longest, length):
                        break
                    self._forming.append(self._queue.popleft())
                    total += length
                    longest = max(longest, length)

                if not self._forming:
                    if self._closed:
                        return None
                    self._changed.wait()
                    continue

                # The batch is full when the queue head was refused, or when
                # even a one-token sequence could not be added.
                full = bool(self._queue) or not self._limits.fits(
                    len(self._forming), total, longest, 1
                )
                left = self._forming[0].arrived + self._max_wait - time.monotonic()
                if full or self._closed or left <= 0:
                    batch, self._forming = self._forming, []
                    return batch
                # A very long wait would overflow the platform clock, so sleep in parts.
                self._changed.wait(min(left, 3600.0))

    def _process(self, batch: List[_Request]) -> None:
        # Skip requests whose caller cancelled. After this line a future can no
        # longer be cancelled, so setting its result cannot fail.
        live = [r for r in batch if r.future.set_running_or_notify_cancel()]
        if not live:
            return
        try:
            vectors = list(self._model([r.tokens for r in live]))
            if len(vectors) != len(live):
                raise RuntimeError(
                    f"model returned {len(vectors)} vectors for {len(live)} sequences"
                )
        except BaseException as error:  # the worker must outlive a bad batch
            for request in live:
                request.future.set_exception(error)
            return
        for request, vector in zip(live, vectors):
            request.future.set_result(vector)


def plan_batches(
    lengths: Sequence[int],
    max_batch_size: int,
    max_batch_tokens: Optional[int] = None,
    count_padding: bool = False,
) -> List[List[int]]:
    """Return the batches, as lists of indices into lengths, in arrival order.

    A batch ends only when the next sequence would break a limit. The token
    count of a batch is the sum of its lengths, or its size times its longest
    length when count_padding is true. Raise ValueError for a limit or a length
    below 1, and for a length above max_batch_tokens.
    """
    limits = _Limits(max_batch_size, max_batch_tokens, count_padding)
    batches: List[List[int]] = []
    current: List[int] = []
    total = longest = 0
    for index, length in enumerate(lengths):
        limits.check_single(length)
        if current and not limits.fits(len(current), total, longest, length):
            batches.append(current)
            current, total, longest = [], 0, 0
        current.append(index)
        total += length
        longest = max(longest, length)
    if current:
        batches.append(current)
    return batches
