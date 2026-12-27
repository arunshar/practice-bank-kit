"""h017: a key store with number keys and sum keys.

KeyStore is the base problem. FastWriteKeyStore is the first follow-up.
Both classes offer the same methods and return the same results.
"""
from __future__ import annotations

from collections import Counter, deque
from typing import Dict, List, Sequence, Tuple


class CycleError(ValueError):
    """A sum key would depend on itself, directly or through other sum keys."""


def _check_key(key: str) -> None:
    if not isinstance(key, str) or not key:
        raise ValueError(f"a key must be a non-empty string, got {key!r}")


def _check_value(value: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"a value must be an integer, got {value!r}")


def _count_refs(refs: Sequence[str]) -> Dict[str, int]:
    """Turn ["C", "C", "A"] into {"C": 2, "A": 1}."""
    if not isinstance(refs, (list, tuple)):  # a bare "AB" would split into letters
        raise ValueError("refs must be a list or a tuple of keys")
    for ref in refs:
        _check_key(ref)
    return dict(Counter(refs))


# ---------------------------------------------------------------- base problem
class KeyStore:
    """A store of number keys and sum keys. Every read returns the current value."""

    # Design: values are always up to date, so a write pushes its change forward.
    #   _values[k]      the current value of every key
    #   _terms[k]       {ref: times} for sum keys only
    #   _dependents[k]  {sum key: times} for the sum keys that list k directly

    def __init__(self) -> None:
        self._values: Dict[str, int] = {}
        self._terms: Dict[str, Dict[str, int]] = {}
        self._dependents: Dict[str, Dict[str, int]] = {}

    def set_value(self, key: str, value: int) -> None:
        """Make key a number key that holds value. Return nothing."""
        _check_key(key)
        _check_value(value)
        self._replace_terms(key, {})
        self._move_to(key, value)

    def set_sum(self, key: str, refs: Sequence[str]) -> None:
        """Make key the live sum of refs, where repeats count. Return nothing.

        Raise KeyError for an unknown ref and CycleError if key would depend on itself.
        A call that raises leaves the store as it was.
        """
        _check_key(key)
        terms = _count_refs(refs)
        for ref in terms:
            if ref != key and ref not in self._values:
                raise KeyError(ref)
        # The new sum closes a cycle exactly when it reads key or something
        # that already depends on key.
        if key in terms or not self._affected_by(key).keys().isdisjoint(terms):
            raise CycleError(f"{key!r} would depend on itself")

        self._replace_terms(key, terms)
        self._move_to(key, sum(times * self._values[ref] for ref, times in terms.items()))

    def get_value(self, key: str) -> int:
        """Return the current value of key. Raise KeyError if key does not exist."""
        _check_key(key)
        return self._values[key]

    def delete_key(self, key: str) -> None:
        """Remove key. Return nothing.

        Raise KeyError if key does not exist, and ValueError if a sum still lists it.
        """
        _check_key(key)
        if key not in self._values:
            raise KeyError(key)
        if self._dependents.get(key):
            raise ValueError(f"{key!r} is still used by a sum")
        self._replace_terms(key, {})
        self._dependents.pop(key, None)
        del self._values[key]

    def _replace_terms(self, key: str, terms: Dict[str, int]) -> None:
        """Swap the formula of key and fix the reverse index. No terms means a number."""
        for ref in self._terms.pop(key, {}):
            del self._dependents[ref][key]
        for ref, times in terms.items():
            self._dependents.setdefault(ref, {})[key] = times
        # An empty sum has nothing to follow, so it is stored like the number 0.
        if terms:
            self._terms[key] = terms

    def _affected_by(self, root: str) -> Dict[str, int]:
        """Map root and everything downstream to its count of affected inputs."""
        waiting = {root: 0}
        stack = [root]
        while stack:
            for dependent in self._dependents.get(stack.pop(), {}):
                if dependent not in waiting:
                    waiting[dependent] = 0
                    stack.append(dependent)
                waiting[dependent] += 1
        return waiting

    def _move_to(self, root: str, new_value: int) -> None:
        """Set root to new_value and push the difference to everything downstream."""
        delta = new_value - self._values.setdefault(root, 0)
        if delta == 0:
            return
        # Kahn's algorithm: a key is ready once all of its affected inputs are final.
        waiting = self._affected_by(root)
        change = dict.fromkeys(waiting, 0)
        change[root] = delta
        ready = deque([root])
        while ready:
            key = ready.popleft()
            self._values[key] += change[key]
            for dependent, times in self._dependents.get(key, {}).items():
                change[dependent] += times * change[key]
                waiting[dependent] -= 1
                if waiting[dependent] == 0:
                    ready.append(dependent)


# ---------------------------------------------------------------- follow-up 1
class FastWriteKeyStore:
    """The same store and the same results, for many set_value calls and few reads."""

    # Design: a write only records the number or the formula. A read adds up what it needs.
    #   _numbers[k]    the value of number keys only
    #   _terms[k]      {ref: times} for sum keys only
    #   _use_count[k]  how many sum keys list k directly
    #   _memo[k]       (version, value). It is valid only for the current version.

    def __init__(self) -> None:
        self._numbers: Dict[str, int] = {}
        self._terms: Dict[str, Dict[str, int]] = {}
        self._use_count: Dict[str, int] = {}
        self._memo: Dict[str, Tuple[int, int]] = {}
        self._version = 0

    def set_value(self, key: str, value: int) -> None:
        """Make key a number key that holds value. Return nothing."""
        _check_key(key)
        _check_value(value)
        self._drop(key)
        self._numbers[key] = value
        self._version += 1  # one step makes every remembered sum out of date

    def set_sum(self, key: str, refs: Sequence[str]) -> None:
        """Make key the live sum of refs, where repeats count. Return nothing.

        Raise KeyError for an unknown ref and CycleError if key would depend on itself.
        A call that raises leaves the store as it was.
        """
        _check_key(key)
        terms = _count_refs(refs)
        for ref in terms:
            if ref != key and not self._exists(ref):
                raise KeyError(ref)
        if key in terms or (self._use_count.get(key) and self._reaches(terms, key)):
            raise CycleError(f"{key!r} would depend on itself")
        self._drop(key)
        self._terms[key] = terms
        for ref in terms:
            self._use_count[ref] = self._use_count.get(ref, 0) + 1
        self._version += 1

    def get_value(self, key: str) -> int:
        """Return the current value of key. Raise KeyError if key does not exist."""
        _check_key(key)
        if not self._exists(key):
            raise KeyError(key)
        # Depth-first search with an explicit stack. A sum is added up only
        # after all of its refs have a value.
        stack: List[str] = [key]
        while stack:
            current = stack[-1]
            if self._is_ready(current):
                stack.pop()
                continue
            terms = self._terms[current]
            missing = [ref for ref in terms if not self._is_ready(ref)]
            if missing:
                stack.extend(missing)
            else:
                total = sum(times * self._ready_value(ref) for ref, times in terms.items())
                self._memo[current] = (self._version, total)
                stack.pop()
        return self._ready_value(key)

    def delete_key(self, key: str) -> None:
        """Remove key. Return nothing.

        Raise KeyError if key does not exist, and ValueError if a sum still lists it.
        """
        _check_key(key)
        if not self._exists(key):
            raise KeyError(key)
        if self._use_count.get(key):
            raise ValueError(f"{key!r} is still used by a sum")
        self._drop(key)
        self._use_count.pop(key, None)

    def _exists(self, key: str) -> bool:
        return key in self._numbers or key in self._terms

    def _drop(self, key: str) -> None:
        """Forget the number or the formula of key."""
        self._numbers.pop(key, None)
        self._memo.pop(key, None)
        for ref in self._terms.pop(key, {}):
            self._use_count[ref] -= 1

    def _reaches(self, starts: Dict[str, int], target: str) -> bool:
        """Say whether any start depends on target through stored sums."""
        seen = set(starts)
        stack = list(starts)
        while stack:
            for ref in self._terms.get(stack.pop(), {}):
                if ref == target:
                    return True
                if ref not in seen:
                    seen.add(ref)
                    stack.append(ref)
        return False

    def _is_ready(self, key: str) -> bool:
        if key in self._numbers:
            return True
        return key in self._memo and self._memo[key][0] == self._version

    def _ready_value(self, key: str) -> int:
        return self._numbers[key] if key in self._numbers else self._memo[key][1]


if __name__ == "__main__":
    store = KeyStore()
    store.set_value("A", 5)
    store.set_value("B", 10)
    store.set_sum("C", ["A", "B"])
    store.set_sum("D", ["C", "C", "A"])
    print(store.get_value("C"), store.get_value("D"))
    store.set_value("A", 100)
    print(store.get_value("D"))
