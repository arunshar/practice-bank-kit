"""Data center request router driven by text commands."""
from __future__ import annotations

import math
import re
import sys
from collections.abc import Callable, Iterable
from dataclasses import dataclass

EARTH_RADIUS_KM = 6371
OK = "OK"
ERROR = "ERROR"

# Only the ten ASCII digits count. float() and int() alone would also accept "nan",
# "1_000" and digits from other scripts.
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


def exact_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Return the unrounded great-circle distance in km between two points in degrees.

    Raise ValueError when a coordinate is out of range or is not a number.
    """
    if not (_valid_point(lat1, lon1) and _valid_point(lat2, lon2)):
        raise ValueError("coordinate out of range")
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    half_dphi = math.radians(lat2 - lat1) / 2
    half_dlam = math.radians(lon2 - lon1) / 2
    a = math.sin(half_dphi) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(half_dlam) ** 2
    a = min(1.0, a)  # Opposite points can give a hair above 1, and sqrt(1 - a) would fail.
    return EARTH_RADIUS_KM * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> int:
    """Return the great-circle distance in km, rounded to the nearest whole number.

    Raise ValueError when a coordinate is out of range or is not a number.
    """
    return round(exact_distance_km(lat1, lon1, lat2, lon2))


class Router:
    """Holds the data centers and answers one command at a time.

    With exact_ranking=False, ROUTE compares the rounded distances that it prints.
    With exact_ranking=True, ROUTE compares unrounded distances and still prints
    the rounded one.
    """

    def __init__(self, exact_ranking: bool = False) -> None:
        self._centers: dict[str, Datacenter] = {}
        self._measure = exact_distance_km if exact_ranking else haversine_km
        # Each command has its number of arguments and its handler.
        self._commands: dict[str, tuple[int, Callable[..., str]]] = {
            "REGISTER": (4, self._run_register),
            "SET_HEALTHY": (2, self._run_set_healthy),
            "DISTANCE": (4, self._run_distance),
            "ROUTE": (2, self._run_route),
        }

    # Part 1

    def register(self, name: str, lat: float, lon: float, capacity: int) -> str:
        """Add a healthy data center with load 0 and return "OK".

        Return "ERROR" and change nothing for a bad coordinate, a capacity
        below 1 or a name that is already registered.
        """
        if not _valid_point(lat, lon) or capacity <= 0 or name in self._centers:
            return ERROR
        self._centers[name] = Datacenter(name, lat, lon, capacity)
        return OK

    def set_healthy(self, name: str, healthy: bool) -> str:
        """Set the health of a data center, keep its load, and return "OK".

        Return "ERROR" when the name is unknown.
        """
        center = self._centers.get(name)
        if center is None:
            return ERROR
        center.healthy = healthy
        return OK

    # Part 2

    def distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> str:
        """Return the rounded distance in km as text, or "ERROR" for a bad coordinate."""
        try:
            return str(haversine_km(lat1, lon1, lat2, lon2))
        except ValueError:
            return ERROR

    # Part 3

    def route(self, lat: float, lon: float) -> str:
        """Send one request from this point and return the output line.

        The line is "<name> <km> <candidates>" when a data center takes the
        request, and its load grows by 1. The line is "None <candidates>" when no
        healthy data center has room. Return "ERROR" for a bad coordinate.
        """
        if not _valid_point(lat, lon):
            return ERROR
        ranked = sorted(
            (self._measure(lat, lon, center.lat, center.lon), center.name)
            for center in self._centers.values()
            if center.healthy
        )
        candidates = ",".join(name for _, name in ranked)
        for km, name in ranked:
            center = self._centers[name]
            if center.load < center.capacity:
                center.load += 1
                return f"{name} {round(km)} {candidates}"
        return f"None {candidates}"

    # Text commands

    def execute(self, line: str) -> str:
        """Run one command line and return its output line without a line break.

        Return "ERROR" for an unknown command, a wrong number of arguments or an
        argument that cannot be read. An "ERROR" changes nothing.
        """
        parts = line.split()
        if not parts or parts[0] not in self._commands:
            return ERROR
        arity, handler = self._commands[parts[0]]
        if len(parts) - 1 != arity:
            return ERROR
        try:
            return handler(*parts[1:])
        except ValueError:
            return ERROR

    def _run_register(self, name: str, lat: str, lon: str, capacity: str) -> str:
        return self.register(name, _parse_decimal(lat), _parse_decimal(lon), _parse_int(capacity))

    def _run_set_healthy(self, name: str, flag: str) -> str:
        return self.set_healthy(name, _parse_bool(flag))

    def _run_distance(self, *numbers: str) -> str:
        return self.distance(*map(_parse_decimal, numbers))

    def _run_route(self, lat: str, lon: str) -> str:
        return self.route(_parse_decimal(lat), _parse_decimal(lon))


class ReleasingRouter(Router):
    """A Router that also understands the command RELEASE <name>."""

    def __init__(self, exact_ranking: bool = False) -> None:
        super().__init__(exact_ranking)
        self._commands["RELEASE"] = (1, self.release)

    def release(self, name: str) -> str:
        """Finish one request at a data center, lower its load by 1, and return "OK".

        Return "ERROR" when the name is unknown or its load is already 0.
        """
        center = self._centers.get(name)
        if center is None or center.load == 0:
            return ERROR
        center.load -= 1
        return OK


def run_commands(lines: Iterable[str], router: Router | None = None) -> list[str]:
    """Return one output line per command, in order. Blank lines are skipped.

    A new Router is used when none is given.
    """
    if router is None:
        router = Router()
    return [router.execute(line) for line in lines if line.strip()]


def main() -> None:
    """Read commands from standard input and print one line for each command."""
    for output in run_commands(sys.stdin):
        print(output)


def _valid_point(lat: float, lon: float) -> bool:
    # A NaN fails both comparisons, so it is rejected here too.
    return -90 <= lat <= 90 and -180 <= lon <= 180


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
