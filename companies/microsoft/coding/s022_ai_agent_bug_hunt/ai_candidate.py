"""Ticket tracker with atomic snapshots and an append-only change log.

TicketStore keeps the data in memory and can save it to one file. load_store reads that
file back. DurableTicketStore writes every change to disk before the call returns.
"""
from __future__ import annotations

import json
import os
import tempfile
import zlib
from pathlib import Path
from typing import Any, BinaryIO, Iterable

SNAPSHOT_NAME = "snapshot.dat"
LOG_NAME = "changes.log"
FORMAT_VERSION = 1

Ticket = dict[str, Any]
Change = dict[str, Any]

_TICKET_KEYS = frozenset({"id", "title", "priority", "tags", "due", "resolved"})


class CorruptDataError(ValueError):
    """A file on disk is damaged or incomplete."""


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _clean_tags(tags: Iterable[str]) -> list[str]:
    """Return a new list of tags without repeats, in first-seen order."""
    if isinstance(tags, (str, bytes)) or not isinstance(tags, Iterable):
        raise ValueError("tags must be a collection of strings")
    result: dict[str, None] = {}
    for tag in tags:
        if not isinstance(tag, str) or not tag:
            raise ValueError("each tag must be a non-empty string")
        result[tag] = None
    return list(result)


def _make_ticket(ticket_id: int, title: str, priority: int, tags: Iterable[str],
                 due: int | None, resolved: bool) -> Ticket:
    """Validate the fields and build the dict that the store keeps."""
    if not isinstance(title, str) or not title:
        raise ValueError("title must be a non-empty string")
    if not _is_int(priority) or not 1 <= priority <= 5:
        raise ValueError("priority must be an integer from 1 to 5")
    if due is not None and not _is_int(due):
        raise ValueError("due must be an integer or None")
    return {"id": ticket_id, "title": title, "priority": priority,
            "tags": _clean_tags(tags), "due": due, "resolved": resolved}


def _parse_ticket(raw: object) -> Ticket:
    """Validate one ticket that was read from a file."""
    if not isinstance(raw, dict) or set(raw) != _TICKET_KEYS:
        raise CorruptDataError("a ticket has the wrong fields")
    if not _is_int(raw["id"]) or raw["id"] < 1:
        raise CorruptDataError("a ticket has a bad id")
    if not isinstance(raw["tags"], list) or not isinstance(raw["resolved"], bool):
        raise CorruptDataError("a ticket has a field of the wrong type")
    try:
        return _make_ticket(raw["id"], raw["title"], raw["priority"], raw["tags"],
                            raw["due"], raw["resolved"])
    except ValueError as error:
        raise CorruptDataError(str(error)) from error


def _encode(record: dict[str, Any]) -> bytes:
    """Encode a record as one line: CRC-32 in hex, a space, compact JSON, a newline."""
    body = json.dumps(record, separators=(",", ":"), sort_keys=True).encode("ascii")
    return b"%08x %s\n" % (zlib.crc32(body), body)


def _decode(line: bytes) -> dict[str, Any]:
    """Decode one line without its newline, and verify the checksum."""
    checksum, space, body = line[:8], line[8:9], line[9:]
    if space != b" " or checksum != b"%08x" % zlib.crc32(body):
        raise CorruptDataError("checksum mismatch")
    try:
        record = json.loads(body)
    except (ValueError, RecursionError) as error:
        raise CorruptDataError("the record is not valid JSON") from error
    if not isinstance(record, dict):
        raise CorruptDataError("the record is not an object")
    return record


def _sync_folder(folder: Path) -> None:
    """Flush a folder so that new and renamed entries are durable."""
    if os.name != "posix":
        return
    descriptor = os.open(folder, os.O_RDONLY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _write_atomically(path: Path, data: bytes) -> None:
    """Replace the contents of `path` through a temporary file in the same folder."""
    descriptor, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(descriptor, "wb") as file:
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary, path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise
    _sync_folder(path.parent)


class TicketStore:
    """An in-memory ticket tracker that can be saved to a file."""

    def __init__(self) -> None:
        self._tickets: dict[int, Ticket] = {}
        self._by_tag: dict[str, set[int]] = {}
        self._resolved = 0
        self._next_id = 1

    def add(self, title: str, priority: int = 3, tags: Iterable[str] = (),
            due: int | None = None) -> int:
        """Create an open ticket and return its id."""
        ticket = _make_ticket(self._next_id, title, priority, tags, due, False)
        self._commit({"put": ticket})
        return ticket["id"]

    def get(self, ticket_id: int) -> Ticket:
        """Return an independent copy of a ticket."""
        ticket = self._lookup(ticket_id)
        return {**ticket, "tags": list(ticket["tags"])}

    def add_tag(self, ticket_id: int, tag: str) -> None:
        """Add one tag at the end unless the ticket already has it."""
        self.set_tags(ticket_id, [*self._lookup(ticket_id)["tags"], tag])

    def set_tags(self, ticket_id: int, tags: Iterable[str]) -> None:
        """Replace all tags of a ticket. Nothing is written when nothing changes."""
        ticket = self._lookup(ticket_id)
        new_tags = _clean_tags(tags)
        if set(new_tags) == set(ticket["tags"]):
            return
        self._commit({"put": {**ticket, "tags": new_tags}})

    def resolve(self, ticket_id: int) -> bool:
        """Resolve a ticket. Return False when it was already resolved."""
        ticket = self._lookup(ticket_id)
        if ticket["resolved"]:
            return False
        self._commit({"put": {**ticket, "resolved": True}})
        return True

    def remove(self, ticket_id: int) -> None:
        """Delete one ticket."""
        self._commit({"drop": [self._lookup(ticket_id)["id"]]})

    def purge_resolved(self) -> int:
        """Delete all resolved tickets as one change and return how many there were."""
        ids = [i for i, ticket in self._tickets.items() if ticket["resolved"]]
        if ids:
            self._commit({"drop": ids})
        return len(ids)

    def find_by_tag(self, tag: str) -> list[int]:
        """Return the ids that carry the tag, in increasing order."""
        if not isinstance(tag, str) or not tag:
            raise ValueError("a tag must be a non-empty string")
        return sorted(self._by_tag.get(tag, ()))

    def ranked(self) -> list[int]:
        """Return all ids by falling priority, then by increasing id."""
        return sorted(self._tickets, key=lambda i: (-self._tickets[i]["priority"], i))

    def page(self, number: int, size: int) -> list[int]:
        """Return one page of ranked(). The first page has number 1."""
        if not _is_int(number) or not _is_int(size) or number < 1 or size < 1:
            raise ValueError("number and size must be integers of at least 1")
        start = (number - 1) * size
        return self.ranked()[start:start + size]

    def due_before(self, time: int) -> list[int]:
        """Return the ids of open tickets that are due strictly before `time`."""
        if not _is_int(time):
            raise ValueError("time must be an integer")
        return sorted(i for i, ticket in self._tickets.items()
                      if not ticket["resolved"]
                      and ticket["due"] is not None and ticket["due"] < time)

    def counts(self) -> dict[str, int]:
        """Return the number of open and resolved tickets."""
        return {"open": len(self._tickets) - self._resolved, "resolved": self._resolved}

    def save(self, path: str | os.PathLike[str]) -> None:
        """Write the whole store to one file, atomically."""
        _write_atomically(Path(path), self._snapshot())

    def _lookup(self, ticket_id: int) -> Ticket:
        try:
            return self._tickets[ticket_id]
        except TypeError:
            raise KeyError(ticket_id) from None

    def _commit(self, change: Change) -> None:
        """Carry out one validated change. Subclasses may persist it first."""
        self._apply(change)

    def _apply(self, change: Change) -> None:
        """Apply a change to the tickets, the tag index and the counters."""
        if "drop" in change:
            for ticket_id in change["drop"]:
                self._discard(ticket_id)
            return
        ticket = change["put"]
        ticket_id = ticket["id"]
        self._discard(ticket_id)
        self._tickets[ticket_id] = ticket
        for tag in ticket["tags"]:
            self._by_tag.setdefault(tag, set()).add(ticket_id)
        self._resolved += ticket["resolved"]
        self._next_id = max(self._next_id, ticket_id + 1)

    def _discard(self, ticket_id: int) -> None:
        ticket = self._tickets.pop(ticket_id, None)
        if ticket is None:
            return
        for tag in ticket["tags"]:
            ids = self._by_tag[tag]
            ids.discard(ticket_id)
            if not ids:
                del self._by_tag[tag]
        self._resolved -= ticket["resolved"]

    def _snapshot(self, last_change: int = 0) -> bytes:
        """Encode the store. The index and the counters are rebuilt on load."""
        return _encode({
            "version": FORMAT_VERSION,
            "last_change": last_change,
            "tickets": [self._tickets[i] for i in sorted(self._tickets)],
        })

    def _restore(self, data: bytes) -> int:
        """Fill an empty store from snapshot bytes and return its last change number."""
        if not data.endswith(b"\n"):
            raise CorruptDataError("the snapshot is cut short")
        record = _decode(data[:-1])
        if record.get("version") != FORMAT_VERSION:
            raise CorruptDataError("unknown snapshot version")
        last_change, tickets = record.get("last_change"), record.get("tickets")
        if not _is_int(last_change) or last_change < 0 or not isinstance(tickets, list):
            raise CorruptDataError("the snapshot has a bad header")
        for raw in tickets:
            ticket = _parse_ticket(raw)
            if ticket["id"] in self._tickets:
                raise CorruptDataError("a ticket id is repeated")
            self._apply({"put": ticket})
        return last_change


def load_store(path: str | os.PathLike[str]) -> TicketStore:
    """Return a new store with the contents of a file written by save()."""
    store = TicketStore()
    store._restore(Path(path).read_bytes())
    return store


def _parse_change(record: dict[str, Any]) -> Change:
    """Validate one log record and return the change that it holds."""
    if set(record) == {"n", "put"}:
        return {"put": _parse_ticket(record["put"])}
    if set(record) == {"n", "drop"} and isinstance(record["drop"], list) \
            and all(_is_int(i) for i in record["drop"]):
        return {"drop": record["drop"]}
    raise CorruptDataError("unknown kind of change")


class DurableTicketStore(TicketStore):
    """A ticket store in a folder, built from a snapshot and a write-ahead log."""

    def __init__(self, folder: str | os.PathLike[str]) -> None:
        super().__init__()
        self._folder = Path(folder)
        self._folder.mkdir(parents=True, exist_ok=True)
        self._log: BinaryIO | None = None
        self._last_change = 0
        snapshot, log = self._folder / SNAPSHOT_NAME, self._folder / LOG_NAME
        if snapshot.exists():
            self._last_change = self._restore(snapshot.read_bytes())
            if self._last_change and not log.exists():
                raise CorruptDataError("the change log is missing")
        elif log.exists():
            raise CorruptDataError("the snapshot is missing")
        else:
            _write_atomically(snapshot, self._snapshot())
        file = open(log, "a+b", buffering=0)
        try:
            self._size = self._replay(file)
            _sync_folder(self._folder)
        except BaseException:
            file.close()
            raise
        self._log = file

    def checkpoint(self) -> None:
        """Write a new snapshot and empty the log."""
        log = self._require_log()
        _write_atomically(self._folder / SNAPSHOT_NAME, self._snapshot(self._last_change))
        try:
            log.truncate(0)
            os.fsync(log.fileno())
        except BaseException:
            self._log = None
            log.close()
            raise
        self._size = 0

    def close(self) -> None:
        """Stop using the folder. Reads still work afterwards."""
        if self._log is not None:
            self._log.close()
            self._log = None

    def __enter__(self) -> DurableTicketStore:
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()

    def _require_log(self) -> BinaryIO:
        if self._log is None:
            raise RuntimeError("the store is closed or a disk write failed; open it again")
        return self._log

    def _commit(self, change: Change) -> None:
        """Append the change to the log, flush it, and then update memory."""
        log = self._require_log()
        line = _encode({"n": self._last_change + 1, **change})
        try:
            log.write(line)
            os.fsync(log.fileno())
        except BaseException:
            self._roll_back(log)
            raise
        self._size += len(line)
        self._last_change += 1
        self._apply(change)

    def _roll_back(self, log: BinaryIO) -> None:
        """Cut the log back to its last confirmed length and refuse further changes."""
        self._log = None
        try:
            log.truncate(self._size)
            os.fsync(log.fileno())
        except OSError:
            pass
        finally:
            log.close()

    def _replay(self, file: BinaryIO) -> int:
        """Apply the logged changes and return the length of the log that is kept."""
        file.seek(0)
        data = file.read()
        kept = data.rfind(b"\n") + 1
        previous: int | None = None
        for line in data[:kept].split(b"\n")[:-1]:
            record = _decode(line)
            number = record.get("n")
            if not _is_int(number) or number < 1:
                raise CorruptDataError("a change has a bad number")
            if previous is not None and number != previous + 1:
                raise CorruptDataError("a change number is out of sequence")
            previous = number
            if number <= self._last_change:
                continue
            if number != self._last_change + 1:
                raise CorruptDataError("a change is missing")
            self._apply(_parse_change(record))
            self._last_change = number
        if previous is not None and previous < self._last_change:
            kept = 0
        if kept < len(data):
            file.truncate(kept)
            os.fsync(file.fileno())
        return kept
