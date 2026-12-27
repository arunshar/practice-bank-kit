"""Request router for a set of data centers, driven by one-line text commands."""
from __future__ import annotations

import math
import re
import sys
from collections.abc import Callable, Iterable
from dataclasses import dataclass

EARTH_RADIUS_KM = 6371
OK = "OK"
ERROR = "ERROR"

_DECIMAL = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)")
_INTEGER = re.compile(r"[+-]?[0-9]+")


@dataclass
class Datacenter:
    """One registered data center: its place, its limit, its health and its load."""

    name: str
    lat: float
    lon: float
    capacity: int
    healthy: bool = True
    load: int = 0

    @property
    def has_room(self) -> bool:
        """True while the data center can take one more request."""
        return self.load < self.capacity


def _check_point(lat: float, lon: float) -> None:
    """Raise ValueError unless the point lies in the allowed coordinate ranges."""
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError(f"coordinate out of range: {lat}, {lon}")


def exact_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Return the unrounded great-circle distance in km (Haversine formula).

    Raise ValueError when a coordinate is out of range.
    """
    _check_point(lat1, lon1)
    _check_point(lat2, lon2)
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    a = (
        math.sin(dphi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2) ** 2
    )
    return 2 * EARTH_RADIUS_KM * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> int:
    """Return the great-circle distance in km, rounded to the nearest whole number."""
    return round(exact_distance_km(lat1, lon1, lat2, lon2))


class Router:
    """Keeps the registry of data centers and answers one command at a time.

    By default ROUTE ranks data centers by the rounded distance. Pass
    exact_ranking=True to rank them by the unrounded distance.
    """

    def __init__(self, exact_ranking: bool = False) -> None:
        self._centers: dict[str, Datacenter] = {}
        self._rank_distance = exact_distance_km if exact_ranking else haversine_km
        self._handlers: dict[str, tuple[int, Callable[..., str]]] = {
            "REGISTER": (4, self._handle_register),
            "SET_HEALTHY": (2, self._handle_set_healthy),
            "DISTANCE": (4, self._handle_distance),
            "ROUTE": (2, self._handle_route),
        }

    def register(self, name: str, lat: float, lon: float, capacity: int) -> str:
        """Add a healthy, empty data center and return "OK", or return "ERROR"."""
        try:
            _check_point(lat, lon)
        except ValueError:
            return ERROR
        if capacity <= 0 or name in self._centers:
            return ERROR
        self._centers[name] = Datacenter(name, lat, lon, capacity)
        return OK

    def set_healthy(self, name: str, healthy: bool) -> str:
        """Set the health of a data center and return "OK", or "ERROR" if unknown."""
        center = self._centers.get(name)
        if center is None:
            return ERROR
        center.healthy = healthy
        return OK

    def distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> str:
        """Return the rounded distance in km as text, or "ERROR"."""
        try:
            return str(haversine_km(lat1, lon1, lat2, lon2))
        except ValueError:
            return ERROR

    def route(self, lat: float, lon: float) -> str:
        """Send one request from a client at this point and return the output line."""
        try:
            _check_point(lat, lon)
        except ValueError:
            return ERROR
        ranked = [
            (self._rank_distance(lat, lon, center.lat, center.lon), center)
            for center in self._centers.values()
            if center.healthy
        ]
        ranked.sort(key=lambda pair: pair[0])
        candidates = ",".join(center.name for _, center in ranked)
        for km, center in ranked:
            if center.has_room:
                center.load += 1
                return f"{center.name} {round(km)} {candidates}"
        return f"None {candidates}"

    def execute(self, line: str) -> str:
        """Run one text command and return its output line."""
        command, *args = line.split() or [""]
        if command not in self._handlers:
            return ERROR
        arg_count, handler = self._handlers[command]
        if len(args) != arg_count:
            return ERROR
        try:
            return handler(*args)
        except ValueError:
            return ERROR

    def _handle_register(self, name: str, lat: str, lon: str, capacity: str) -> str:
        return self.register(name, _parse_decimal(lat), _parse_decimal(lon), _parse_int(capacity))

    def _handle_set_healthy(self, name: str, flag: str) -> str:
        return self.set_healthy(name, _parse_bool(flag))

    def _handle_distance(self, *numbers: str) -> str:
        return self.distance(*(_parse_decimal(number) for number in numbers))

    def _handle_route(self, lat: str, lon: str) -> str:
        return self.route(_parse_decimal(lat), _parse_decimal(lon))


class ReleasingRouter(Router):
    """A Router that also supports RELEASE <name>, which finishes one request."""

    def __init__(self, exact_ranking: bool = False) -> None:
        super().__init__()
        self._handlers["RELEASE"] = (1, self.release)

    def release(self, name: str) -> str:
        """Lower the load of a data center by 1 and return "OK", or return "ERROR"."""
        center = self._centers.get(name)
        if center is None or center.load == 0:
            return ERROR
        center.load -= 1
        return OK


def run_commands(lines: Iterable[str], router: Router | None = None) -> list[str]:
    """Run the commands in order and return one output line for each non-blank line."""
    if router is None:
        router = Router()
    return [router.execute(line) for line in lines if line.strip()]


def main() -> None:
    """Read commands from standard input and print one line for each command."""
    for output in run_commands(sys.stdin):
        print(output)


def _parse_decimal(text: str) -> float:
    if not _DECIMAL.fullmatch(text):
        raise ValueError(f"not a decimal number: {text!r}")
    return float(text)


def _parse_int(text: str) -> int:
    if not _INTEGER.fullmatch(text):
        raise ValueError(f"not a whole number: {text!r}")
    return int(text)


def _parse_bool(text: str) -> bool:
    lowered = text.lower()
    if lowered not in ("true", "false"):
        raise ValueError(f"not true or false: {text!r}")
    return lowered == "true"


if __name__ == "__main__":
    main()
