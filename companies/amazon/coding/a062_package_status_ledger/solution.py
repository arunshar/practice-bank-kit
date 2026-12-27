"""a062: package tracking and delivery status ledger."""

import json
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Tuple, Union

Line = Union[str, bytes]  # raw bytes must be UTF-8

ON_TIME = "ON_TIME"
LATE = "LATE"
PENDING = "PENDING"

ACCEPTED = "ACCEPTED"
MALFORMED = "MALFORMED"
UNKNOWN_PACKAGE = "UNKNOWN_PACKAGE"
BLANK = "BLANK"

DELIVERED = "DELIVERED"
SCAN_TYPES = ("PICKED_UP", "ARRIVED", "DEPARTED", "OUT_FOR_DELIVERY", DELIVERED)


@dataclass(frozen=True)
class Shipment:
    """One package from the master file. Times are whole seconds."""

    tracking_id: str
    deadline: int
    grace_seconds: int = 0


@dataclass(frozen=True)
class ScanEvent:
    """One carrier scan. The timestamp is when the scan happened."""

    event_id: str
    tracking_id: str
    timestamp: int
    location: str
    type: str


@dataclass(frozen=True)
class LedgerRow:
    """One line of the ledger. The location is None for a package with no scans."""

    tracking_id: str
    location: Optional[str]
    status: str


# ---------- validation ----------


def _check_text(name: str, value: object) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} must be a nonempty string")


def _check_whole(name: str, value: object) -> None:
    # bool is a subclass of int, so JSON true would otherwise pass as 1.
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be a whole number of at least 0")


def _check_event(event: ScanEvent) -> None:
    _check_text("event_id", event.event_id)
    _check_text("tracking_id", event.tracking_id)
    _check_text("location", event.location)
    _check_whole("timestamp", event.timestamp)
    if event.type not in SCAN_TYPES:
        raise ValueError("unknown scan type")


# ---------- unit 1: parsing ----------


def parse_shipments(text: str) -> Dict[str, Shipment]:
    """Return a dict from tracking ID to Shipment for the JSON master file.

    Raise ValueError if the text or any shipment in it is not valid, or if a
    tracking ID repeats.
    """
    try:
        data = json.loads(text)
    except RecursionError:
        raise ValueError("master file is nested too deeply") from None
    if not isinstance(data, dict) or not isinstance(data.get("shipments"), list):
        raise ValueError("master file must be an object with a shipments list")
    shipments: Dict[str, Shipment] = {}
    for item in data["shipments"]:
        if not isinstance(item, dict):
            raise ValueError("each shipment must be an object")
        rules = item.get("rules", {})
        if not isinstance(rules, dict):
            raise ValueError("rules must be an object")
        shipment = Shipment(
            item.get("tracking_id"), item.get("deadline"), rules.get("grace_seconds", 0)
        )
        _check_text("tracking_id", shipment.tracking_id)
        _check_whole("deadline", shipment.deadline)
        _check_whole("grace_seconds", shipment.grace_seconds)
        if shipment.tracking_id in shipments:
            raise ValueError(f"repeated tracking_id {shipment.tracking_id!r}")
        shipments[shipment.tracking_id] = shipment
    return shipments


def parse_event(line: Line) -> Optional[ScanEvent]:
    """Return the ScanEvent on this JSONL line, or None if the line is not valid."""
    try:
        # A bad byte must cost one line only, so decode here and not in the file reader.
        data = json.loads(line.decode("utf-8") if isinstance(line, bytes) else line)
        if not isinstance(data, dict):
            return None
        event = ScanEvent(
            data.get("event_id"),
            data.get("tracking_id"),
            data.get("timestamp"),
            data.get("location"),
            data.get("type"),
        )
        _check_event(event)
    except (ValueError, RecursionError):  # covers JSON and UTF-8 decoding errors
        return None
    return event


# ---------- unit 2: status rule ----------


def classify(
    shipment: Shipment, delivered_at: Optional[int], as_of: Optional[int] = None
) -> str:
    """Return ON_TIME, LATE or PENDING for one shipment.

    `delivered_at` is the delivery time, or None if there is no delivery.
    `as_of` is the report time of variant 1, or None for the base problem.
    """
    limit = shipment.deadline + shipment.grace_seconds
    if delivered_at is not None:
        return ON_TIME if delivered_at <= limit else LATE
    if as_of is not None and as_of > limit:
        return LATE
    return PENDING


# ---------- unit 3: state updates ----------


def _order(event: ScanEvent) -> Tuple[int, str, str]:
    # Two events with equal keys have the same location, so either may be kept.
    return (event.timestamp, event.event_id, event.location)


class PackageTracker:
    """Take in scanner events and report the ledger at any moment."""

    def __init__(self, shipments: Dict[str, Shipment]) -> None:
        """Start with no scans for the given shipments."""
        self._shipments = dict(shipments)
        self._latest: Dict[str, ScanEvent] = {}  # largest key seen, per package
        self._delivery: Dict[str, ScanEvent] = {}  # smallest delivery key seen
        self._counts = {ACCEPTED: 0, MALFORMED: 0, UNKNOWN_PACKAGE: 0}

    def ingest_line(self, line: Line) -> str:
        """Take in one JSONL line.

        Return ACCEPTED, MALFORMED, UNKNOWN_PACKAGE or BLANK.
        """
        if not line.strip():
            return BLANK
        event = parse_event(line)
        if event is None:
            self._counts[MALFORMED] += 1
            return MALFORMED
        return self.apply_event(event)

    def apply_event(self, event: ScanEvent) -> str:
        """Take in one event. Return ACCEPTED or UNKNOWN_PACKAGE.

        Raise ValueError for an event with an invalid field, and change nothing.
        """
        _check_event(event)
        if event.tracking_id not in self._shipments:
            self._counts[UNKNOWN_PACKAGE] += 1
            return UNKNOWN_PACKAGE
        self._keep(event)
        self._counts[ACCEPTED] += 1
        return ACCEPTED

    def _keep(self, event: ScanEvent) -> None:
        # Max and min do not care about arrival order or exact repeats.
        key = event.tracking_id
        latest = self._latest.get(key)
        if latest is None or _order(event) > _order(latest):
            self._latest[key] = event
        if event.type == DELIVERED:
            first = self._delivery.get(key)
            if first is None or _order(event) < _order(first):
                self._delivery[key] = event

    def counts(self) -> Dict[str, int]:
        """Return how many events were ACCEPTED, MALFORMED and UNKNOWN_PACKAGE."""
        return dict(self._counts)

    def ledger(self, as_of: Optional[int] = None) -> List[LedgerRow]:
        """Return one LedgerRow per shipment, sorted by tracking ID.

        `as_of` is the report time of variant 1. Raise ValueError unless it is
        None or a whole number of at least 0.
        """
        if as_of is not None:
            _check_whole("as_of", as_of)
        rows = []
        for tracking_id in sorted(self._shipments):
            delivery = self._delivery.get(tracking_id)
            current = delivery or self._latest.get(tracking_id)
            rows.append(
                LedgerRow(
                    tracking_id,
                    current.location if current else None,
                    classify(
                        self._shipments[tracking_id],
                        delivery.timestamp if delivery else None,
                        as_of,
                    ),
                )
            )
        return rows

    def merge(self, other: "PackageTracker") -> None:
        """Variant 2: add everything that `other` has taken in to this tracker.

        `other` does not change. Raise ValueError if the shipments differ.
        """
        if self._shipments != other._shipments:
            raise ValueError("both trackers need the same shipments")
        # Copy first, so that merging a tracker with itself is safe.
        for event in [*other._latest.values(), *other._delivery.values()]:
            self._keep(event)
        for name, count in other.counts().items():
            self._counts[name] += count


# ---------- unit 4: output ----------


def ledger_to_jsonl(rows: Iterable[LedgerRow]) -> str:
    """Return the rows as JSONL text, one object per line, in the given order."""
    return "".join(
        json.dumps(
            {"tracking_id": r.tracking_id, "location": r.location, "status": r.status}
        )
        + "\n"
        for r in rows
    )


def build_ledger(master_text: str, event_lines: Iterable[Line]) -> List[LedgerRow]:
    """Return the ledger for a JSON master file and an iterable of JSONL lines."""
    tracker = PackageTracker(parse_shipments(master_text))
    for line in event_lines:
        tracker.ingest_line(line)
    return tracker.ledger()
