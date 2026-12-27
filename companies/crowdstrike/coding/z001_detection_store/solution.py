"""Detection store: reference solution for z001. Standard library only."""
from __future__ import annotations

import heapq
import json
import threading
from dataclasses import asdict, dataclass

MAX_RISK_SCORE = 2**64 - 1


@dataclass(frozen=True)
class Detection:
    unique_id: str
    risk_score: int
    data: str


def _validate(detection: Detection) -> None:
    uid, score = detection.unique_id, detection.risk_score
    if not isinstance(uid, str) or not uid:
        raise ValueError("unique_id must be a non-empty string")
    if isinstance(score, bool) or not isinstance(score, int) or not 0 <= score <= MAX_RISK_SCORE:
        raise ValueError("risk_score must be an integer from 0 to 2**64 - 1")
    if not isinstance(detection.data, str):
        raise ValueError("data must be a string")


class DetectionStore:
    """Base problem: keep records and hand them out by risk score."""

    def __init__(self) -> None:
        # unique_id -> (version, record). This is the only source of truth.
        self._live: dict[str, tuple[int, Detection]] = {}
        # (-score, version, unique_id). It may hold outdated entries.
        self._heap: list[tuple[int, int, str]] = []
        self._version = 0

    def put(self, detection: Detection) -> None:
        """Return nothing after saving the record."""
        _validate(detection)
        self._version += 1
        self._live[detection.unique_id] = (self._version, detection)
        heapq.heappush(self._heap, (-detection.risk_score, self._version, detection.unique_id))
        self._compact_if_needed()

    def get_next(self) -> Detection | None:
        """Return and remove the next record, or None when no record is waiting."""
        while self._heap:
            _, version, unique_id = heapq.heappop(self._heap)
            current = self._live.get(unique_id)
            if current is not None and current[0] == version:
                del self._live[unique_id]
                return current[1]
        return None

    def waiting_count(self) -> int:
        """Return the number of records that are waiting."""
        return len(self._live)

    def _compact_if_needed(self) -> None:
        # Rebuild when outdated entries outnumber live ones. The rebuild costs O(heap size),
        # and the outdated entries that triggered it pay for it.
        if len(self._heap) <= 2 * len(self._live) + 8:
            return
        self._live = dict(self._live)  # a fresh dict drops the slots of deleted keys
        self._heap = [(-rec.risk_score, version, uid) for uid, (version, rec) in self._live.items()]
        heapq.heapify(self._heap)


class CancellableDetectionStore(DetectionStore):
    """Variant 1: a store that can also drop a waiting record by its ID."""

    def cancel(self, unique_id: str) -> bool:
        """Return True after removing the waiting record with this ID, or False if there is none."""
        # No rebuild is needed here. Only put() grows the heap, and put() checks its size.
        return self._live.pop(unique_id, None) is not None


class BlockingDetectionStore:
    """Variant 2: a store that many threads may share."""

    def __init__(self) -> None:
        self._store = DetectionStore()
        self._ready = threading.Condition()

    def put(self, detection: Detection) -> None:
        """Return nothing after saving the record."""
        with self._ready:
            self._store.put(detection)
            self._ready.notify()

    def get_next(self, timeout: float | None = None) -> Detection | None:
        """Return and remove the next record, waiting up to timeout seconds while there is none."""
        if timeout is not None:
            # NaN fails every comparison, so "timeout < 0" would let it through.
            if not timeout >= 0:
                raise ValueError("timeout must be a number that is not negative")
            if timeout > threading.TIMEOUT_MAX:
                timeout = None  # too long for the lock, so wait without a limit
        with self._ready:
            # wait_for checks the condition again after every wake-up.
            self._ready.wait_for(lambda: self._store.waiting_count() > 0, timeout)
            return self._store.get_next()

    def waiting_count(self) -> int:
        """Return the number of records that are waiting."""
        with self._ready:
            return self._store.waiting_count()


def run_operations(payload: str) -> str:
    """Return a JSON array with the result of every get in the payload, in order."""
    store = DetectionStore()
    results: list[dict | None] = []
    for operation in json.loads(payload)["operations"]:
        if operation["op"] == "put":
            store.put(Detection(**operation["detection"]))
        elif operation["op"] == "get":
            record = store.get_next()
            results.append(None if record is None else asdict(record))
        else:
            raise ValueError(f"unknown operation: {operation['op']!r}")
    return json.dumps(results, separators=(",", ":"), ensure_ascii=False)
