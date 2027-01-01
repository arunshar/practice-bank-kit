"""j044: a feature flag SDK with a flag store, a local client and percentage rollouts."""
from __future__ import annotations

import copy
import hashlib
import json
import math
import threading
import time
from dataclasses import dataclass, replace
from typing import Any, Callable, Mapping, Optional, Union

FlagValue = Union[bool, int, float, str]
FULL_ROLLOUT = 10_000                       # 100 percent, counted in hundredths of a percent


@dataclass(frozen=True)
class Evaluation:
    """The answer to one lookup, with enough detail to explain it."""

    flag_key: str
    value: Any
    reason: str                             # one of the reason words listed in question.md
    version: Optional[int] = None           # version of the flag data that was used
    rule_index: Optional[int] = None        # position of the rule that decided, if one did


# ----- Parsed flag data. Everything here is immutable, so threads can share it. -----
@dataclass(frozen=True)
class _Condition:
    attribute: str
    op: str
    operand: Any                            # a frozenset of typed values, or a number


@dataclass(frozen=True)
class _Rule:
    conditions: tuple[_Condition, ...]
    rollout_bps: int
    split: tuple[tuple[FlagValue, int], ...]    # a plain value has the whole weight


@dataclass(frozen=True)
class _Flag:
    enabled: bool
    off_value: FlagValue
    fallthrough: FlagValue
    rules: tuple[_Rule, ...]


@dataclass(frozen=True)
class _Snapshot:
    version: int
    flags: Mapping[str, _Flag]


def _kind(value: object) -> Optional[str]:
    """Name the type family of a flag value, or return None when the type is not allowed."""
    if isinstance(value, bool):             # bool is a subclass of int, so test it first
        return "bool"
    if isinstance(value, int) or (isinstance(value, float) and math.isfinite(value)):
        return "number"
    if isinstance(value, str):
        return "string"
    return None


def _need(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _check_fields(raw: object, what: str, required: set[str], optional: set[str]) -> None:
    """Refuse unknown fields, because ignoring one could widen a rollout by accident."""
    _need(isinstance(raw, Mapping), f"{what} must be a mapping")
    names = set(raw)
    _need(required <= names, f"{what} is missing {required - names}")
    _need(names <= required | optional, f"{what} has unknown fields {names - required - optional}")


def _parse_condition(raw: Any) -> _Condition:
    _check_fields(raw, "condition", {"attribute", "op", "operand"}, set())
    attribute, op, operand = raw["attribute"], raw["op"], raw["operand"]
    _need(isinstance(attribute, str) and attribute != "", "attribute must be a non-empty string")
    if op in ("in", "not_in"):
        _need(isinstance(operand, (list, tuple)), f"{op} needs a list")
        _need(all(_kind(v) for v in operand), f"{op} needs plain values")
        # The kind is part of the key, so True does not equal 1 here.
        return _Condition(attribute, op, frozenset((_kind(v), v) for v in operand))
    _need(op in ("gte", "lt"), f"unknown operator {op!r}")
    _need(_kind(operand) == "number", f"{op} needs a number")
    return _Condition(attribute, op, operand)


def _parse_rule(raw: Any) -> _Rule:
    _check_fields(raw, "rule", set(), {"conditions", "rollout_bps", "value", "split"})
    _need(("value" in raw) != ("split" in raw), "a rule needs exactly one of value and split")
    conditions = raw.get("conditions", [])
    _need(isinstance(conditions, (list, tuple)), "conditions must be a list")
    bps = raw.get("rollout_bps", FULL_ROLLOUT)
    _need(_is_int(bps) and 0 <= bps <= FULL_ROLLOUT, "rollout_bps must be an int from 0 to 10000")
    split = [(raw["value"], FULL_ROLLOUT)] if "value" in raw else raw["split"]
    _need(isinstance(split, (list, tuple)), "split must be a list")
    for entry in split:
        _need(isinstance(entry, (list, tuple)) and len(entry) == 2, "a split entry is [value, weight]")
        _need(_is_int(entry[1]) and entry[1] >= 0, "a weight must be an int of at least 0")
    _need(sum(weight for _, weight in split) == FULL_ROLLOUT, "weights must add up to 10000")
    return _Rule(tuple(_parse_condition(c) for c in conditions), bps,
                 tuple((value, weight) for value, weight in split))


def _parse_flag(raw: Any) -> _Flag:
    _check_fields(raw, "flag", {"enabled", "off_value", "fallthrough"}, {"rules"})
    _need(isinstance(raw["enabled"], bool), "enabled must be a bool")
    rules_raw = raw.get("rules", [])
    _need(isinstance(rules_raw, (list, tuple)), "rules must be a list")
    rules = tuple(_parse_rule(r) for r in rules_raw)
    values = [raw["off_value"], raw["fallthrough"]] + [v for r in rules for v, _ in r.split]
    kinds = {_kind(v) for v in values}
    _need(None not in kinds and len(kinds) == 1, "all values of a flag must share one plain type")
    return _Flag(raw["enabled"], raw["off_value"], raw["fallthrough"], rules)


def _parse_snapshot(raw: Any) -> _Snapshot:
    _check_fields(raw, "snapshot", {"version", "flags"}, set())
    _need(_is_int(raw["version"]) and raw["version"] >= 0, "version must be an int of at least 0")
    _need(isinstance(raw["flags"], Mapping), "flags must be a mapping")
    flags = {}
    for key, definition in raw["flags"].items():
        _need(isinstance(key, str) and key != "", "a flag key must be a non-empty string")
        flags[key] = _parse_flag(definition)
    return _Snapshot(raw["version"], flags)


# ----- Evaluation -----
def _slot(flag_key: str, unit_id: str, purpose: str) -> int:
    """Map a unit to a number from 0 to 9999 that is the same in every process.

    The flag key makes two flags pick different units. The purpose keeps the "is this unit
    admitted" draw independent of the "which value does it get" draw. JSON quotes each part,
    so ("a", "b:c") and ("a:b", "c") cannot turn into the same text.
    """
    text = json.dumps([flag_key, purpose, unit_id])
    digest = hashlib.sha256(text.encode("ascii")).digest()
    return int.from_bytes(digest[:8], "big") % FULL_ROLLOUT


def _condition_holds(condition: _Condition, unit_id: Any, attributes: Mapping[str, Any]) -> bool:
    actual = unit_id if condition.attribute == "unit_id" else attributes.get(condition.attribute)
    kind = _kind(actual)
    if kind is None:                        # a missing or unusable attribute never matches
        return False
    if condition.op == "in":
        return (kind, actual) in condition.operand
    if condition.op == "not_in":
        return (kind, actual) not in condition.operand
    if kind != "number":
        return False
    return actual >= condition.operand if condition.op == "gte" else actual < condition.operand


def _rule_value(rule: _Rule, flag_key: str, unit_id: Any,
                attributes: Mapping[str, Any]) -> Optional[tuple[FlagValue]]:
    """Return the value in a 1-tuple when the rule applies, else None."""
    if not all(_condition_holds(c, unit_id, attributes) for c in rule.conditions):
        return None
    has_unit = isinstance(unit_id, str) and unit_id != ""
    if rule.rollout_bps < FULL_ROLLOUT:
        if not has_unit or _slot(flag_key, unit_id, "rollout") >= rule.rollout_bps:
            return None
    for value, weight in rule.split:
        if weight == FULL_ROLLOUT:          # everyone gets this value, so no id is needed
            return (value,)
    if not has_unit:
        return None
    slot = _slot(flag_key, unit_id, "split")
    for value, weight in rule.split:
        if slot < weight:
            return (value,)
        slot -= weight
    return None                             # not reached, because the weights add up to 10000


def _read_context(json_context: Any) -> tuple[Mapping[str, Any], bool]:
    """Return the context as a mapping, and whether the text was readable."""
    if json_context is None:
        return {}, True
    try:
        context = json.loads(json_context) if isinstance(json_context, str) else None
    except (ValueError, RecursionError):    # broken text, or text that is nested too deeply
        context = None
    return (context, True) if isinstance(context, dict) else ({}, False)


class FlagView:
    """Lookups against one fixed version of the flag data. A client creates these."""

    def __init__(self, snapshot: Any,       # a _Snapshot, or None before any data
                 on_evaluation: Optional[Callable[[Evaluation], None]] = None,
                 defaults: Optional[Mapping[str, bool]] = None) -> None:
        self._snapshot = snapshot
        self._on_evaluation = on_evaluation
        self._defaults = defaults or {}

    def get(self, feature_key: str, json_context: Optional[str] = None) -> bool:
        """Return whether the feature is on for the context, or the declared default."""
        context, readable = _read_context(json_context)
        default = self._defaults.get(feature_key, False) if isinstance(feature_key, str) else False
        result = self._safely_decide(feature_key, context.get("userId"), default, context)
        if not readable and result.reason in ("RULE", "FALLTHROUGH"):
            # The value is the one for a caller without a context. The reason shows the problem.
            result = replace(result, reason="BAD_CONTEXT")
        self._report(result)
        return result.value

    def evaluate(self, flag_key: str, unit_id: Optional[str], default: Any,
                 attributes: Optional[Mapping[str, Any]] = None) -> Evaluation:
        """Return the value of the flag for this unit, with the reason for it."""
        result = self._safely_decide(flag_key, unit_id, default, attributes or {})
        self._report(result)
        return result

    def get_value(self, flag_key: str, unit_id: Optional[str], default: Any,
                  attributes: Optional[Mapping[str, Any]] = None) -> Any:
        """Return the value of the flag for this unit, or the default."""
        return self.evaluate(flag_key, unit_id, default, attributes).value

    def is_enabled(self, flag_key: str, unit_id: Optional[str],
                   attributes: Optional[Mapping[str, Any]] = None, default: bool = False) -> bool:
        """Return the value of a boolean flag for this unit, or the default."""
        return self.evaluate(flag_key, unit_id, bool(default), attributes).value

    def _safely_decide(self, flag_key: str, unit_id: Any, default: Any,
                       attributes: Mapping[str, Any]) -> Evaluation:
        try:
            return self._decide(flag_key, unit_id, default, attributes)
        except Exception:                   # a flag lookup must not break its caller
            version = self._snapshot.version if self._snapshot else None
            return Evaluation(flag_key, default, "ERROR", version)

    def _report(self, result: Evaluation) -> None:
        if self._on_evaluation is not None:
            try:
                self._on_evaluation(result)
            except Exception:
                pass                        # a broken metrics hook must not break it either

    def _decide(self, flag_key: str, unit_id: Any, default: Any,
                attributes: Mapping[str, Any]) -> Evaluation:
        snapshot = self._snapshot
        if snapshot is None:
            return Evaluation(flag_key, default, "NOT_READY")
        flag = snapshot.flags.get(flag_key)
        if flag is None:
            return Evaluation(flag_key, default, "NOT_FOUND", snapshot.version)
        if default is not None and _kind(default) != _kind(flag.off_value):
            return Evaluation(flag_key, default, "TYPE_MISMATCH", snapshot.version)
        if not flag.enabled:
            return Evaluation(flag_key, flag.off_value, "OFF", snapshot.version)
        for index, rule in enumerate(flag.rules):
            found = _rule_value(rule, flag_key, unit_id, attributes)
            if found is not None:
                return Evaluation(flag_key, found[0], "RULE", snapshot.version, index)
        return Evaluation(flag_key, flag.fallthrough, "FALLTHROUGH", snapshot.version)


class FlagClient:
    """The object that a service holds. Lookups read memory, and refreshes run apart from them."""

    def __init__(self, fetch: Callable[[], Mapping[str, Any]], *,
                 refresh_seconds: float = 30.0, max_backoff_seconds: float = 300.0,
                 bootstrap: Optional[Mapping[str, Any]] = None,
                 defaults: Optional[Mapping[str, bool]] = None,
                 on_evaluation: Optional[Callable[[Evaluation], None]] = None,
                 clock: Callable[[], float] = time.monotonic) -> None:
        _need(refresh_seconds > 0, "refresh_seconds must be positive")
        _need(max_backoff_seconds >= refresh_seconds, "max_backoff_seconds is below refresh_seconds")
        self._defaults = dict(defaults or {})
        _need(all(isinstance(v, bool) for v in self._defaults.values()), "a default must be a bool")
        self._fetch = fetch
        self._refresh_seconds = refresh_seconds
        self._max_backoff_seconds = max_backoff_seconds
        self._on_evaluation = on_evaluation
        self._clock = clock
        # Readers copy this one reference and take no lock. Writers replace it under _swap_lock.
        self._snapshot = None if bootstrap is None else _parse_snapshot(bootstrap)
        self._swap_lock = threading.Lock()
        self._fetch_lock = threading.Lock()     # allows one fetch at a time
        self._confirmed_at: Optional[float] = None
        self._next_due = clock()                # the first poll is due at once
        self._failures = 0
        self._stop: Optional[threading.Event] = None
        self._thread: Optional[threading.Thread] = None

    # ----- Lookups: no network call, no lock, no exception -----
    def view(self) -> Any:                  # a FlagView
        """Return lookups that stay on the current flag data, for use during one request."""
        return FlagView(self._snapshot, self._on_evaluation, self._defaults)

    def get(self, feature_key: str, json_context: Optional[str] = None) -> bool:
        """Return whether the feature is on for the context, or the declared default."""
        return self.view().get(feature_key, json_context)

    def evaluate(self, flag_key: str, unit_id: Optional[str], default: Any,
                 attributes: Optional[Mapping[str, Any]] = None) -> Evaluation:
        """Return the value of the flag for this unit, with the reason for it."""
        return self.view().evaluate(flag_key, unit_id, default, attributes)

    def get_value(self, flag_key: str, unit_id: Optional[str], default: Any,
                  attributes: Optional[Mapping[str, Any]] = None) -> Any:
        """Return the value of the flag for this unit, or the default."""
        return self.view().get_value(flag_key, unit_id, default, attributes)

    def is_enabled(self, flag_key: str, unit_id: Optional[str],
                   attributes: Optional[Mapping[str, Any]] = None, default: bool = False) -> bool:
        """Return the value of a boolean flag for this unit, or the default."""
        return self.view().is_enabled(flag_key, unit_id, attributes, default)

    # ----- Health -----
    @property
    def version(self) -> Optional[int]:
        """Return the version of the flag data in use, or None before any data arrives."""
        snapshot = self._snapshot
        return None if snapshot is None else snapshot.version

    @property
    def consecutive_failures(self) -> int:
        """Return how many refreshes in a row have failed."""
        return self._failures

    def age_seconds(self) -> Optional[float]:
        """Return the seconds since the service last confirmed the data in use, or None."""
        confirmed = self._confirmed_at
        return None if confirmed is None else self._clock() - confirmed

    # ----- Updates -----
    def apply_snapshot(self, raw: Mapping[str, Any]) -> bool:
        """Return True when this pushed data is valid and newer, and is now in use."""
        try:
            return self._install(_parse_snapshot(raw), self._clock())
        except Exception:
            return False

    def refresh(self) -> bool:
        """Return True when a fetch made now brought newer data into use."""
        return self._refresh(only_if_due=False)

    def poll(self) -> bool:
        """Return True when a refresh was due and it brought newer data into use."""
        return self._refresh(only_if_due=True)

    def _refresh(self, only_if_due: bool) -> bool:
        if not self._fetch_lock.acquire(blocking=False):
            return False                    # another thread is already fetching
        try:
            started = self._clock()
            if only_if_due and started < self._next_due:
                return False
            try:
                changed = self._install(_parse_snapshot(self._fetch()), started)
            except Exception:               # keep serving the last good data
                self._failures += 1
                # The exponent is capped so that a long outage cannot overflow a float.
                delay = self._refresh_seconds * 2 ** min(self._failures - 1, 30)
                self._next_due = self._clock() + min(delay, self._max_backoff_seconds)
                return False
            self._failures = 0
            self._next_due = self._clock() + self._refresh_seconds
            return changed
        finally:
            self._fetch_lock.release()

    def _install(self, new: _Snapshot, confirmed_at: float) -> bool:
        with self._swap_lock:
            current = self._snapshot
            if current is not None and new.version < current.version:
                return False                # a late answer must not undo a newer one
            if self._confirmed_at is None or confirmed_at > self._confirmed_at:
                self._confirmed_at = confirmed_at
            if current is not None and new.version == current.version:
                return False
            self._snapshot = new            # one reference swap, so no reader sees half of it
            return True

    # ----- Background refresh -----
    def start(self) -> None:
        """Begin refreshing in the background. A second call has no effect."""
        if self._thread is not None:
            return
        stop = threading.Event()

        def loop() -> None:
            while not stop.is_set():
                self.poll()
                stop.wait(min(max(self._next_due - self._clock(), 0.001), self._refresh_seconds))

        self._stop = stop
        self._thread = threading.Thread(target=loop, name="flag-refresh", daemon=True)
        self._thread.start()

    def close(self, timeout: float = 1.0) -> None:
        """Stop refreshing in the background. Lookups keep working on the last data."""
        if self._thread is None or self._stop is None:
            return
        self._stop.set()
        self._thread.join(timeout)          # a fetch that hangs must not block shutdown
        self._thread = self._stop = None


class FlagStore:
    """An in-memory stand-in for the flag service, used to manage the flags."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._version = 0
        self._flags: dict[str, Any] = {}
        self._subscribers: dict[object, Callable[[Mapping[str, Any]], Any]] = {}

    def put_flag(self, flag_key: str, definition: Mapping[str, Any]) -> int:
        """Return the new version after creating or replacing a flag."""
        _need(isinstance(flag_key, str) and flag_key != "", "a flag key must be a non-empty string")
        _parse_flag(definition)             # refuse bad data before any client can see it
        with self._lock:
            self._flags[flag_key] = copy.deepcopy(definition)
            self._version += 1
            version = self._version
        self._publish()
        return version

    def delete_flag(self, flag_key: str) -> int:
        """Return the new version after removing a flag, or raise KeyError if it is unknown."""
        with self._lock:
            del self._flags[flag_key]
            self._version += 1
            version = self._version
        self._publish()
        return version

    def snapshot(self) -> dict[str, Any]:
        """Return a separate copy of every flag, with the version number."""
        with self._lock:
            return {"version": self._version, "flags": copy.deepcopy(self._flags)}

    def subscribe(self, callback: Callable[[Mapping[str, Any]], Any]) -> Callable[[], None]:
        """Return a function that ends the subscription started by this call."""
        token = object()
        with self._lock:
            self._subscribers[token] = callback

        def unsubscribe() -> None:
            with self._lock:
                self._subscribers.pop(token, None)

        return unsubscribe

    def _publish(self) -> None:
        # Callbacks run outside the lock, so a slow one cannot block the store. Two publishers
        # can then deliver out of order, and the version check in the client handles that.
        with self._lock:
            callbacks = list(self._subscribers.values())
        for callback in callbacks:
            try:
                callback(self.snapshot())
            except Exception:
                pass                        # one broken subscriber must not stop the others
