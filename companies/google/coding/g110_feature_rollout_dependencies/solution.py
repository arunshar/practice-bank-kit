"""g110: feature rollout with country and version gates and dependency cycles."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass

REASON_ENABLED = "enabled"
REASON_COUNTRY = "country not allowed"
REASON_VERSION = "os version too old"
REASON_BOTH = "country not allowed and os version too old"
REASON_CYCLE_PREFIX = "dependency cycle: "
REASON_UNKNOWN_PREFIX = "unknown dependency: "

PLATFORMS = ("android", "ios")
_DIGITS = frozenset("0123456789")


def parse_version(text: str) -> tuple[int, ...]:
    """Return the numbers of a dotted version, without trailing zeros.

    Raise ValueError unless every part is a non-empty run of the digits 0 to 9.
    """
    parts = text.split(".")
    if not all(part and set(part) <= _DIGITS for part in parts):
        raise ValueError(f"bad version: {text!r}")
    numbers = [int(part) for part in parts]
    while numbers and numbers[-1] == 0:
        numbers.pop()
    return tuple(numbers)


def _check_name(name: str) -> str:
    """Return the name, or raise ValueError if the manifest could not hold it."""
    if not name or any(ch.isspace() or ch in ",:" for ch in name):
        raise ValueError(f"bad feature name: {name!r}")
    return name


def parse_manifest(text: str) -> dict[str, list[str]]:
    """Return each listed feature with its dependencies, one entry per name.

    A line is "feature: first, second". Blank lines are skipped. A line with
    nothing after the colon, or with no colon, gives an empty list. Empty items
    and repeated names are dropped, and the written order is kept. Raise
    ValueError for a bad name or for a feature that has two lines.
    """
    table: dict[str, list[str]] = {}
    for line in text.splitlines():
        if not line.strip():
            continue
        head, _, tail = line.partition(":")
        feature = _check_name(head.strip())
        if feature in table:
            raise ValueError(f"feature listed twice: {feature}")
        names = (item.strip() for item in tail.split(","))
        # A dict keeps the first occurrence of each name in written order.
        table[feature] = list(dict.fromkeys(_check_name(n) for n in names if n))
    return table


@dataclass(frozen=True)
class FeatureRule:
    """Who may receive one feature of the current rollout batch."""

    countries: frozenset[str]
    min_android: str
    min_ios: str

    def __post_init__(self) -> None:
        parse_version(self.min_android)
        parse_version(self.min_ios)

    def allows_country(self, country: str) -> bool:
        """Return True when the country is in the allowed set."""
        return country in self.countries


@dataclass(frozen=True)
class User:
    """The country, platform ("android" or "ios") and OS version of a user."""

    country: str
    platform: str
    version: str

    def __post_init__(self) -> None:
        if self.platform not in PLATFORMS:
            raise ValueError(f"bad platform: {self.platform!r}")
        parse_version(self.version)


@dataclass(frozen=True)
class ResultDecision:
    """The answer for one (user, feature) pair.

    `cycle` is empty unless the reason is a dependency cycle. It then lists the
    members of the loop in dependency order, each one once.
    """

    enable: bool
    reason: str
    cycle: tuple[str, ...] = ()


class RolloutSystem:
    """Decide which users receive which features."""

    def __init__(
        self,
        rules: Mapping[str, FeatureRule],
        manifest_text: str = "",
        released: Iterable[str] = (),
    ) -> None:
        """Store the batch rules, the manifest and the already released names.

        Raise ValueError for a bad name, a bad manifest, or a name that is both
        in the batch and released.
        """
        self._rules = {_check_name(name): rule for name, rule in rules.items()}
        self._released = frozenset(_check_name(name) for name in released)
        both = self._released & self._rules.keys()
        if both:
            raise ValueError(f"both released and in the batch: {sorted(both)}")
        self._dependencies = parse_manifest(manifest_text)

    def _gate(self, feature: str, user: User) -> str | None:
        """Return the rejection reason of the two gates, or None if both pass."""
        rule = self._rules[feature]
        # Both checks run before any return, so the combined case is visible.
        country_ok = rule.allows_country(user.country)
        minimum = rule.min_android if user.platform == "android" else rule.min_ios
        version_ok = parse_version(user.version) >= parse_version(minimum)
        if country_ok and version_ok:
            return None
        if version_ok:
            return REASON_COUNTRY
        if country_ok:
            return REASON_VERSION
        return REASON_BOTH

    def evaluate(self, feature: str, user: User) -> ResultDecision:
        """Return the decision for one user and one feature.

        Raise ValueError when the feature is neither in the batch nor released.
        """
        if feature in self._released:
            return ResultDecision(True, REASON_ENABLED)
        if feature not in self._rules:
            raise ValueError(f"unknown feature: {feature!r}")
        reason = self._gate(feature, user)
        if reason is not None:
            return ResultDecision(False, reason)

        # An explicit stack avoids the recursion limit on long chains.
        path = [feature]  # features being checked, from the entry downward
        position = {feature: 0}  # feature -> its index in path
        waiting: list[Iterator[str]] = [iter(self._dependencies.get(feature, ()))]
        passed: set[str] = set()  # features whose whole subtree is fine

        while path:
            name = next(waiting[-1], None)
            if name is None:  # every dependency of the top feature passed
                waiting.pop()
                done = path.pop()
                del position[done]
                passed.add(done)
            elif name in self._released or name in passed:
                continue
            elif name in position:  # back on the current path: a loop
                cycle = tuple(path[position[name]:])
                text = " -> ".join(cycle + (name,))
                return ResultDecision(False, REASON_CYCLE_PREFIX + text, cycle)
            elif name not in self._rules:
                return ResultDecision(False, REASON_UNKNOWN_PREFIX + name)
            else:
                reason = self._gate(name, user)
                if reason is not None:
                    return ResultDecision(False, reason)
                position[name] = len(path)
                path.append(name)
                waiting.append(iter(self._dependencies.get(name, ())))
        return ResultDecision(True, REASON_ENABLED)
