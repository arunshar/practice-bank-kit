"""m130: find broken parts from daily device snapshots.

Standard library only. The rules are written out in question.md.
"""

import json
from collections.abc import Iterable, Mapping

_ASCII_DIGITS = frozenset("0123456789")
_PART_COLLECTIONS = (list, tuple, set, frozenset)


def _whole_number(value: object, what: str) -> int:
    """Return value as a non-negative int, or raise ValueError."""
    # bool is a subclass of int, so it needs its own check.
    if isinstance(value, bool):
        raise ValueError(f"{what} must be a whole number, got {value!r}")
    if isinstance(value, int) and value >= 0:
        return value
    # str.isdigit also accepts non-ASCII digits, so compare one by one.
    if isinstance(value, str) and value and set(value) <= _ASCII_DIGITS:
        return int(value)
    raise ValueError(f"{what} must be a whole number, got {value!r}")


def _by_day(snapshots: Mapping) -> dict[int, object]:
    """Return the snapshots keyed by integer day."""
    if not isinstance(snapshots, Mapping):
        raise ValueError("snapshots must map a day to the devices of that day")
    days: dict[int, object] = {}
    for key, devices in snapshots.items():
        day = _whole_number(key, "day")
        if day in days:  # for example "1" and "01"
            raise ValueError(f"day {day} is given twice")
        days[day] = devices
    return days


def _checked_serials(serials: object) -> Iterable[str]:
    """Return the serials of one device on one day after checking them."""
    # A bare string would be read as one serial per character.
    if not isinstance(serials, _PART_COLLECTIONS):
        raise ValueError("the serials of a device must be a list or a set")
    for serial in serials:
        # split() drops whitespace, so only a clean non-empty string survives.
        if not isinstance(serial, str) or serial.split() != [serial]:
            raise ValueError(f"bad serial number: {serial!r}")
    return serials


def find_broken_parts(snapshots: Mapping, k: int = 0) -> list[str]:
    """Return the serials of the broken parts in lexicographic order.

    snapshots maps a day number to {device: serials}. The day is a whole
    number or a string of ASCII digits. k is the smallest allowed difference
    between the final snapshot day and the day a part was last seen.

    Raises ValueError for a bad day, k or serial, for a day given twice, and
    for a serial that sits on two devices on the same day.
    """
    k = _whole_number(k, "k")
    days = _by_day(snapshots)

    last_seen: dict[str, tuple[int, str]] = {}  # serial -> (day, device)
    last_report: dict[str, int] = {}  # device -> latest day with data
    final_day = 0

    # The days may arrive in any order, so every update keeps the maximum.
    for day, devices in days.items():
        if not isinstance(devices, Mapping):
            raise ValueError(f"day {day} must map each device to its serials")
        final_day = max(final_day, day)
        holder: dict[str, str] = {}  # serial -> device, for this day only
        for device, serials in devices.items():
            # An empty collection still proves that the device reported.
            last_report[device] = max(day, last_report.get(device, day))
            for serial in _checked_serials(serials):
                if holder.setdefault(serial, device) != device:
                    raise ValueError(f"{serial} is on two devices on day {day}")
                if serial not in last_seen or day > last_seen[serial][0]:
                    last_seen[serial] = (day, device)

    # A later report from the last device cannot contain the part, because
    # the day in last_seen is the latest day on which the part shows up.
    return sorted(
        serial
        for serial, (day, device) in last_seen.items()
        if last_report[device] > day and final_day - day >= k
    )


def find_broken_parts_as_of(snapshots: Mapping, day: int, k: int = 0) -> list[str]:
    """Return the broken parts using only the snapshots up to and including day.

    The final snapshot day is then the latest collected day that is not after
    day. Later snapshots are ignored.
    """
    day = _whole_number(day, "day")
    known = {d: devices for d, devices in _by_day(snapshots).items() if d <= day}
    return find_broken_parts(known, k)


def _reject_repeated_keys(pairs: list[tuple[str, object]]) -> dict:
    """Build a JSON object and refuse a key that appears twice."""
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("the JSON text repeats a key")
    return result


def solve(text: str) -> str:
    """Return the output line for the two-line text input.

    Line 1 holds k and the rest holds the JSON snapshots. The result is the
    broken serials joined by single spaces, or an empty string.
    """
    first, _, rest = text.partition("\n")
    k = _whole_number(first.strip(), "k")
    try:
        snapshots = json.loads(rest, object_pairs_hook=_reject_repeated_keys)
    except RecursionError:  # thousands of nested brackets
        raise ValueError("the JSON text is nested too deeply") from None
    return " ".join(find_broken_parts(snapshots, k))
