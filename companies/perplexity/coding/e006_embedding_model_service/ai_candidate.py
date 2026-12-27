"""Embedding model service with dynamic batching and graceful shutdown (e006).

Caller threads submit token sequences and receive futures. Worker threads group
the waiting sequences into batches, call the model without holding any lock and
resolve the futures.
"""

from __future__ import annotations

import math
import threading
import time
from collections import deque
from concurrent.futures import Future
from dataclasses import dataclass, field
from typing import Callable, Deque, List, Optional, Sequence, Tuple

Vector = Sequence[float]
Model = Callable[[List[Tuple[int, ...]]], Sequence[Vector]]

# Longest single sleep, so that a huge wait never overflows the platform clock.
_MAX_SLEEP = 3600.0


class ServiceClosedError(RuntimeError):
    """Raised when a request arrives after shutdown has started."""


class ServiceOverloadedError(RuntimeError):
    """Raised when accepting a request would exceed max_pending."""


def _require_positive_int(name: str, value: object) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be an integer of at least 1, got {value!r}")


def _normalize_tokens(tokens: Sequence[int]) -> Tuple[int, ...]:
    """Validate one sequence and return an immutable copy of it."""
    result = tuple(tokens)
    if not result:
        raise ValueError("a sequence must hold at least one token")
    for token in result:
        if isinstance(token, bool) or not isinstance(token, int) or token < 0:
            raise ValueError(f"token ids must be non-negative integers, got {token!r}")
    return result


@dataclass(frozen=True)
class _BatchPolicy:
    """The size limit and the token limit of one batch."""

    max_size: int
    max_tokens: Optional[int]
    count_padding: bool

    def __post_init__(self) -> None:
        _require_positive_int("max_batch_size", self.max_size)
        if self.max_tokens is not None:
            _require_positive_int("max_batch_tokens", self.max_tokens)

    def validate_length(self, length: int) -> None:
        """Reject a sequence that cannot fit in any batch."""
        _require_positive_int("sequence length", length)
        if self.max_tokens is not None and length > self.max_tokens:
            raise ValueError(
                f"sequence of {length} tokens exceeds max_batch_tokens={self.max_tokens}"
            )


class _BatchStats:
    """Running size, token sum and longest length of an open batch."""

    def __init__(self, policy: _BatchPolicy) -> None:
        self._policy = policy
        self.size = 0
        self.total = 0
        self.longest = 0

    def can_add(self, length: int) -> bool:
        """Return True when a sequence of this length still fits."""
        new_size = self.size + 1
        if new_size > self._policy.max_size:
            return False
        if self._policy.max_tokens is None:
            return True
        if self._policy.count_padding:
            return new_size * self.longest <= self._policy.max_tokens
        return self.total + length <= self._policy.max_tokens

    def add(self, length: int) -> None:
        """Account for one more sequence in the batch."""
        self.size += 1
        self.total += length
        self.longest = max(self.longest, length)


@dataclass
class _Request:
    tokens: Tuple[int, ...]
    arrived: float
    future: "Future[Vector]" = field(default_factory=Future)


class EmbeddingService:
    """Serve one embedding model to many caller threads.

    A batch is sent when it is full, when max_wait_seconds has passed, or when
    the service is shutting down. Up to num_workers model calls run at once.
    max_pending limits the accepted requests that the model has not received
    yet. A setting that is out of range raises ValueError.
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
        self._policy = _BatchPolicy(max_batch_size, max_batch_tokens, count_padding)
        _require_positive_int("num_workers", num_workers)
        if max_pending is not None:
            _require_positive_int("max_pending", max_pending)
        if not math.isfinite(max_wait_seconds) or max_wait_seconds < 0:
            raise ValueError("max_wait_seconds must be finite and at least 0")

        self._model = model
        self._max_wait = max_wait_seconds
        self._max_pending = max_pending

        # The condition protects _queue, _forming and _closed.
        self._cond = threading.Condition()
        self._queue: Deque[_Request] = deque()
        self._forming: List[_Request] = []
        self._closed = False
        # One worker fills a batch at a time, so idle workers do not split traffic.
        self._collect_lock = threading.Lock()

        self._workers = [
            threading.Thread(target=self._worker_loop, name=f"embedding-worker-{i}", daemon=True)
            for i in range(num_workers)
        ]
        for worker in self._workers:
            worker.start()

    def submit(self, tokens: Sequence[int]) -> "Future[Vector]":
        """Accept one sequence and return a future for its vector."""
        return self.submit_many([tokens])[0]

    def submit_many(self, sequences: Sequence[Sequence[int]]) -> List["Future[Vector]"]:
        """Accept all sequences or none, and return their futures in order.

        Raise ValueError for an invalid sequence, ServiceClosedError after
        shutdown and ServiceOverloadedError when max_pending would be exceeded.
        """
        normalized = [_normalize_tokens(tokens) for tokens in sequences]
        for tokens in normalized:
            self._policy.validate_length(len(tokens))

        with self._cond:
            if self._closed:
                raise ServiceClosedError("the service is shut down")
            if (
                self._max_pending is not None
                and len(self._queue) + len(normalized) > self._max_pending
            ):
                raise ServiceOverloadedError(
                    f"accepting {len(normalized)} more would exceed max_pending={self._max_pending}"
                )
            now = time.monotonic()
            requests = [_Request(tokens, now) for tokens in normalized]
            self._queue.extend(requests)
            self._cond.notify_all()
        return [request.future for request in requests]

    def embed(self, tokens: Sequence[int], timeout: Optional[float] = None) -> Vector:
        """Submit one sequence and block until its vector is ready."""
        return self.submit(tokens).result(timeout)

    def shutdown(self, drain: bool = True, timeout: Optional[float] = None) -> bool:
        """Stop accepting requests and wait for the workers to finish.

        With drain=True every accepted request is answered first. With
        drain=False every request that has not reached the model is cancelled.
        Return True when all workers have stopped and False on a timeout. A call
        from a worker thread returns False without waiting.
        """
        cancelled: List[_Request] = []
        with self._cond:
            self._closed = True
            if not drain:
                cancelled = self._forming + list(self._queue)
                self._forming = []
                self._queue.clear()
            self._cond.notify_all()

        # Cancelling runs user callbacks, so it happens after the lock is released.
        for request in cancelled:
            request.future.cancel()
            request.future.set_running_or_notify_cancel()

        if threading.current_thread() in self._workers:
            return False

        deadline = None if timeout is None else time.monotonic() + timeout
        for worker in self._workers:
            if deadline is None:
                worker.join()
            else:
                remaining = max(0.0, deadline - time.monotonic())
                worker.join(min(remaining, threading.TIMEOUT_MAX))
        return not any(worker.is_alive() for worker in self._workers)

    def __enter__(self) -> "EmbeddingService":
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.shutdown()

    def _worker_loop(self) -> None:
        while True:
            with self._collect_lock:
                batch = self._next_batch()
            if batch is None:
                return
            self._run_batch(batch)

    def _next_batch(self) -> Optional[List[_Request]]:
        """Block until a batch is ready. Return None once closed and drained."""
        stats = _BatchStats(self._policy)
        with self._cond:
            while True:
                while self._queue and stats.can_add(len(self._queue[0].tokens)):
                    request = self._queue.popleft()
                    self._forming.append(request)
                    stats.add(len(request.tokens))

                if not self._forming:
                    if self._closed:
                        return None
                    self._cond.wait()
                    continue

                is_full = bool(self._queue) or not stats.can_add(1)
                deadline = self._forming[-1].arrived + self._max_wait
                remaining = deadline - time.monotonic()
                if is_full or self._closed or remaining <= 0:
                    batch, self._forming = self._forming, []
                    return batch
                self._cond.wait(min(remaining, _MAX_SLEEP))

    def _run_batch(self, batch: List[_Request]) -> None:
        """Call the model once and resolve every future in the batch."""
        # After this line a future can no longer be cancelled by its caller.
        active = [r for r in batch if r.future.set_running_or_notify_cancel()]
        if not active:
            return
        try:
            vectors = list(self._model([r.tokens for r in active]))
            if len(vectors) != len(active):
                raise RuntimeError(
                    f"model returned {len(vectors)} vectors for {len(active)} sequences"
                )
        except BaseException as error:
            for request in active:
                request.future.set_exception(error)
            return
        for request, vector in zip(active, vectors):
            request.future.set_result(vector)


def plan_batches(
    lengths: Sequence[int],
    max_batch_size: int,
    max_batch_tokens: Optional[int] = None,
    count_padding: bool = False,
) -> List[List[int]]:
    """Group sequence lengths into batches of indices, in arrival order.

    With count_padding the token count of a batch is its size times its longest
    length. Otherwise it is the sum of the lengths. Raise ValueError for an
    invalid limit and for a length that fits in no batch.
    """
    policy = _BatchPolicy(max_batch_size, max_batch_tokens, count_padding)
    batches: List[List[int]] = []
    current: List[int] = []
    stats = _BatchStats(policy)
    for index, length in enumerate(lengths):
        policy.validate_length(length)
        if current and not stats.can_add(length):
            batches.append(current)
            current, stats = [], _BatchStats(policy)
        current.append(index)
        stats.add(length)
    if current:
        batches.append(current)
    return batches
