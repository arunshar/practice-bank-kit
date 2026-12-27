"""u100: group restaurant listings from several delivery apps into real stores."""

from __future__ import annotations

import math
import re
import unicodedata
from collections.abc import Iterable, Mapping

EARTH_RADIUS_M = 6_371_000.0

_APOSTROPHES = "'\u2018\u2019"
# Extra cube side in metres. It absorbs rounding error when a distance equals the limit.
_SLACK_M = 1.0
_NUMBER = re.compile(r"-?[0-9]+(\.[0-9]+)?")
_COUNT = re.compile(r"[0-9]+")


def _words(name: str) -> frozenset[str]:
    """Lowercase words of a name. A word is a run of letters, digits and combining marks."""
    text = unicodedata.normalize("NFC", name).lower()
    for mark in _APOSTROPHES:
        text = text.replace(mark, "")
    spaced = "".join(c if unicodedata.category(c)[0] in "LNM" else " " for c in text)
    return frozenset(spaced.split())


def name_score(a: str, b: str) -> float:
    """Return the share of common words between two names, from 0 to 100."""
    words_a, words_b = _words(a), _words(b)
    union = words_a | words_b
    if not union:
        return 0.0
    # Multiply before dividing, so that a score such as 4 of 5 is exactly 80.0.
    return 100 * len(words_a & words_b) / len(union)


def haversine_meters(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Return the great-circle distance in metres between two points given in degrees."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    half_dphi = (phi2 - phi1) / 2
    half_dlambda = math.radians(lng2 - lng1) / 2
    h = math.sin(half_dphi) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(half_dlambda) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(min(1.0, h)))


def is_same_store(s1: Mapping, s2: Mapping, name_threshold: float, max_distance_m: float) -> bool:
    """Return True when the name score is above the threshold and the distance is within the limit."""
    return (name_score(s1["name"], s2["name"]) > name_threshold
            and haversine_meters(s1["lat"], s1["lng"], s2["lat"], s2["lng"]) <= max_distance_m)


def _is_number(value: object) -> bool:
    """True for a finite int or float. bool is a subclass of int, so it is excluded."""
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and abs(value) < math.inf)  # no float conversion, so a huge int is fine


def _check_limits(name_threshold: float, max_distance_m: float) -> None:
    if not (_is_number(name_threshold) and 0 <= name_threshold <= 100):
        raise ValueError("name_threshold must be a number from 0 to 100")
    if not (_is_number(max_distance_m) and max_distance_m >= 0):
        raise ValueError("max_distance_m must be a finite number that is 0 or more")


def _check_listing(store: Mapping) -> None:
    for key in ("id", "name", "lat", "lng"):
        if key not in store:
            raise ValueError(f"a listing has no {key!r}")
    if not isinstance(store["id"], str) or not store["id"]:
        raise ValueError("an id must be a non-empty string")
    if not isinstance(store["name"], str):
        raise ValueError("a name must be a string")
    if not (_is_number(store["lat"]) and -90 <= store["lat"] <= 90):
        raise ValueError("lat must be a number from -90 to 90")
    if not (_is_number(store["lng"]) and -180 <= store["lng"] <= 180):
        raise ValueError("lng must be a number from -180 to 180")


class StoreIndex:
    """Follow-up 1 and Variant 2: keep the groups current while listings arrive one at a time.

    Each point is turned into (x, y, z) metres on the globe and filed under a cube of that space.
    The straight line between two points is never longer than the path over the surface. A match
    is therefore in the same cube or in one of the 26 cubes around it, also at the poles and
    across longitude 180.
    """

    def __init__(self, name_threshold: float, max_distance_m: float) -> None:
        """Start with no listings."""
        _check_limits(name_threshold, max_distance_m)
        self._threshold = name_threshold
        self._limit = max_distance_m
        arc = min(max_distance_m, math.pi * EARTH_RADIUS_M)
        self._side = 2 * EARTH_RADIUS_M * math.sin(arc / (2 * EARTH_RADIUS_M)) + _SLACK_M
        self._stores: list[tuple[str, frozenset[str], float, float]] = []
        self._ids: set[str] = set()
        self._parent: list[int] = []
        self._size: list[int] = []
        # (cube x, cube y, cube z, word) -> positions of the listings filed there
        self._blocks: dict[tuple[int, int, int, str], list[int]] = {}

    def _cube(self, lat: float, lng: float) -> tuple[int, int, int]:
        phi, lam = math.radians(lat), math.radians(lng)
        point = (math.cos(phi) * math.cos(lam), math.cos(phi) * math.sin(lam), math.sin(phi))
        x, y, z = (math.floor(EARTH_RADIUS_M * c / self._side) for c in point)
        return x, y, z

    def _find(self, i: int) -> int:
        parent = self._parent
        while parent[i] != i:
            parent[i] = parent[parent[i]]  # path halving, with no recursion
            i = parent[i]
        return i

    def _union(self, a: int, b: int) -> None:
        a, b = self._find(a), self._find(b)
        if a == b:
            return
        if self._size[a] < self._size[b]:
            a, b = b, a
        self._parent[b] = a
        self._size[a] += self._size[b]

    def add(self, store: Mapping) -> None:
        """Add one listing. Raise ValueError for a bad listing or a repeated id."""
        _check_listing(store)
        if store["id"] in self._ids:
            raise ValueError(f"repeated id {store['id']!r}")
        words = _words(store["name"])
        lat, lng = store["lat"], store["lng"]
        cx, cy, cz = self._cube(lat, lng)

        new = len(self._stores)
        self._stores.append((store["id"], words, lat, lng))
        self._ids.add(store["id"])
        self._parent.append(new)
        self._size.append(1)

        # A score above a threshold of 0 or more needs a shared word, so only those are read.
        candidates: set[int] = set()
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for word in words:
                        candidates.update(self._blocks.get((cx + dx, cy + dy, cz + dz, word), ()))
        for old in candidates:
            if self._find(old) == self._find(new):
                continue  # already grouped, so the comparison cannot change anything
            _, old_words, old_lat, old_lng = self._stores[old]
            shared = len(words & old_words)
            score = 100 * shared / (len(words) + len(old_words) - shared)
            if score > self._threshold and haversine_meters(lat, lng, old_lat, old_lng) <= self._limit:
                self._union(old, new)

        for word in words:
            self._blocks.setdefault((cx, cy, cz, word), []).append(new)

    def groups(self) -> list[list[str]]:
        """Return the current groups as sorted lists of ids, in sorted order."""
        members: dict[int, list[str]] = {}
        for i, (store_id, *_) in enumerate(self._stores):
            members.setdefault(self._find(i), []).append(store_id)
        return sorted(sorted(ids) for ids in members.values())


def group_stores(stores: Iterable[Mapping], name_threshold: float,
                 max_distance_m: float) -> list[list[str]]:
    """Return one sorted list of ids for each real restaurant, in sorted order."""
    index = StoreIndex(name_threshold, max_distance_m)
    for store in stores:
        index.add(store)
    return index.groups()


def _number(text: str) -> float:
    text = text.strip()
    if not _NUMBER.fullmatch(text):
        raise ValueError(f"not a number: {text!r}")
    return float(text)


def solve_text(text: str) -> str:
    """Variant 1: Return the output text for the local test input format."""
    lines = [line for line in text.splitlines() if line.strip()]
    if len(lines) < 2:
        raise ValueError("the input needs a limits line and a count line")
    limits = lines[0].split()
    if len(limits) != 2:
        raise ValueError("line 1 needs two numbers")
    count = lines[1].strip()
    if not _COUNT.fullmatch(count) or int(count) != len(lines) - 2:
        raise ValueError("line 2 must equal the number of listing lines")
    stores = []
    for line in lines[2:]:
        fields = line.split("|")
        if len(fields) != 5:
            raise ValueError("a listing line needs 5 fields")
        store_id, source, name, lat, lng = fields
        if store_id.split() != [store_id]:
            raise ValueError("an id must not be empty or hold spaces")
        stores.append({"id": store_id, "source": source, "name": name,
                       "lat": _number(lat), "lng": _number(lng)})
    groups = group_stores(stores, _number(limits[0]), _number(limits[1]))
    return "\n".join(" ".join(ids) for ids in groups)
