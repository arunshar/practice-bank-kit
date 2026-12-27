"""s022: repaired ticket tracker, a snapshot file, and a store that survives a crash.

Base problem: TicketStore holds the bug fixes, and save() and load_store() add persistence.
Variant 1: DurableTicketStore puts every change on disk before the call returns.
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

_FIELDS = {"id", "title", "priority", "tags", "due", "resolved"}


class CorruptDataError(ValueError):
    """Raise this when a file on disk cannot be trusted."""


# ---------------------------------------------------------------- validation

def _is_int(value: object) -> bool:
    """True for a real integer. bool is a subclass of int, so it is excluded."""
    return isinstance(value, int) and not isinstance(value, bool)


def _check_title(title: object) -> str:
    if not isinstance(title, str) or not title:
        raise ValueError("title must be a non-empty string")
    return title


def _check_priority(priority: object) -> int:
    if not _is_int(priority) or not 1 <= priority <= 5:
        raise ValueError("priority must be an integer from 1 to 5")
    return priority


def _check_due(due: object) -> int | None:
    if due is not None and not _is_int(due):
        raise ValueError("due must be an integer or None")
    return due


def _check_tag(tag: object) -> str:
    if not isinstance(tag, str) or not tag:
        raise ValueError("each tag must be a non-empty string")
    return tag


def _check_tags(tags: Iterable[str]) -> list[str]:
    """Copy the tags into a new list, drop repeats and keep the first position."""
    if isinstance(tags, (str, bytes)):
        raise ValueError("tags must be a collection of strings, not one string")
    if not isinstance(tags, Iterable):
        raise ValueError("tags must be a collection of strings")
    unique: dict[str, None] = {}
    for tag in tags:
        unique[_check_tag(tag)] = None
    return list(unique)


def _check_ticket(raw: object) -> dict[str, Any]:
    """Validate one ticket that came from disk and return a clean copy."""
    if not isinstance(raw, dict) or set(raw) != _FIELDS:
        raise ValueError("a ticket has the wrong fields")
    if not _is_int(raw["id"]) or raw["id"] < 1:
        raise ValueError("a ticket id must be a positive integer")
    if not isinstance(raw["tags"], list) or not isinstance(raw["resolved"], bool):
        raise ValueError("a ticket has a field of the wrong type")
    return {
        "id": raw["id"],
        "title": _check_title(raw["title"]),
        "priority": _check_priority(raw["priority"]),
        "tags": _check_tags(raw["tags"]),
        "due": _check_due(raw["due"]),
        "resolved": raw["resolved"],
    }


# ---------------------------------------------------------------- file format

def _encode(record: dict[str, Any]) -> bytes:
    """One record is one line: 8 hex digits of CRC-32, a space, JSON, a newline.

    json.dumps escapes newlines and non-ASCII text, so the only newline byte in
    the line is the last one.
    """
    body = json.dumps(record, separators=(",", ":"), sort_keys=True).encode("ascii")
    return b"%08x %s\n" % (zlib.crc32(body), body)


def _decode(line: bytes) -> dict[str, Any]:
    """Undo _encode for one line that has already lost its newline."""
    checksum, body = line[:8], line[9:]
    if line[8:9] != b" " or checksum != b"%08x" % zlib.crc32(body):
        raise CorruptDataError("checksum mismatch")
    try:
        record = json.loads(body)
    except (ValueError, RecursionError) as error:
        raise CorruptDataError("the record is not valid JSON") from error
    if not isinstance(record, dict):
        raise CorruptDataError("the record is not an object")
    return record


def _sync_folder(folder: Path) -> None:
    """Flush a folder entry, so that a new or renamed file survives a power cut."""
    if os.name != "posix":
        return  # Windows cannot open a folder this way.
    handle = os.open(folder, os.O_RDONLY)
    try:
        os.fsync(handle)
    finally:
        os.close(handle)


def _replace_file(path: Path, data: bytes) -> None:
    """Give `path` new contents so that a reader sees the old file or the new one."""
    # The temporary file must share a folder with the target, because a rename
    # is only atomic inside one file system.
    handle, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(handle, "wb") as file:
            file.write(data)
            file.flush()
            os.fsync(file.fileno())  # The bytes must land before the name moves.
        os.replace(temporary, path)
    except BaseException:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
        raise
    _sync_folder(path.parent)


# ---------------------------------------------------------------- base problem

class TicketStore:
    """Base problem."""

    def __init__(self) -> None:
        self._tickets: dict[int, dict[str, Any]] = {}
        self._by_tag: dict[str, set[int]] = {}  # Derived, so it is never saved.
        self._resolved = 0                      # Derived as well.
        self._next_id = 1                       # Not derived. It must be saved.

    # Every change goes through _commit, so that a subclass can write it to disk
    # first. A change holds final values ("ticket 4 is now this"), so applying it
    # does not depend on earlier state.

    def _commit(self, change: dict[str, Any]) -> None:
        self._apply(change)

    def _apply(self, change: dict[str, Any]) -> None:
        if "put" in change:
            ticket = change["put"]
            self._forget(ticket["id"])
            self._tickets[ticket["id"]] = ticket
            for tag in ticket["tags"]:
                self._by_tag.setdefault(tag, set()).add(ticket["id"])
            self._resolved += ticket["resolved"]
            self._next_id = max(self._next_id, ticket["id"] + 1)
        else:
            for ticket_id in change["drop"]:
                self._forget(ticket_id)

    def _lookup(self, ticket_id: int) -> dict[str, Any]:
        """Return the stored ticket. KeyError for every id that is not in use."""
        try:
            return self._tickets[ticket_id]
        except TypeError:  # A list or a dict cannot be a key, so it is unknown too.
            raise KeyError(ticket_id) from None

    def _forget(self, ticket_id: int) -> None:
        """Take a ticket out of the map, the tag index and the counter."""
        ticket = self._tickets.pop(ticket_id, None)
        if ticket is None:
            return
        for tag in ticket["tags"]:
            ids = self._by_tag[tag]
            ids.discard(ticket_id)
            if not ids:
                del self._by_tag[tag]
        self._resolved -= ticket["resolved"]

    def add(self, title: str, priority: int = 3, tags: Iterable[str] = (),
            due: int | None = None) -> int:
        """Return the id of a new open ticket."""
        ticket = {
            "id": self._next_id,
            "title": _check_title(title),
            "priority": _check_priority(priority),
            "tags": _check_tags(tags),
            "due": _check_due(due),
            "resolved": False,
        }
        self._commit({"put": ticket})
        return ticket["id"]

    def get(self, ticket_id: int) -> dict[str, Any]:
        """Return the ticket as a dict that the caller may change freely."""
        ticket = self._lookup(ticket_id)
        return {**ticket, "tags": list(ticket["tags"])}

    def add_tag(self, ticket_id: int, tag: str) -> None:
        self.set_tags(ticket_id, [*self._lookup(ticket_id)["tags"], tag])

    def set_tags(self, ticket_id: int, tags: Iterable[str]) -> None:
        ticket = self._lookup(ticket_id)
        new_tags = _check_tags(tags)
        if new_tags != ticket["tags"]:
            self._commit({"put": {**ticket, "tags": new_tags}})

    def resolve(self, ticket_id: int) -> bool:
        """Return True when the ticket was open and False when it was resolved already."""
        ticket = self._lookup(ticket_id)
        if ticket["resolved"]:
            return False
        self._commit({"put": {**ticket, "resolved": True}})
        return True

    def remove(self, ticket_id: int) -> None:
        # Use the stored id. True == 1 in Python, and True must not reach the file.
        self._commit({"drop": [self._lookup(ticket_id)["id"]]})

    def purge_resolved(self) -> int:
        """Return how many resolved tickets were removed."""
        ids = [i for i, ticket in self._tickets.items() if ticket["resolved"]]
        if ids:
            self._commit({"drop": ids})  # One change, so a crash keeps all or none.
        return len(ids)

    def find_by_tag(self, tag: str) -> list[int]:
        """Return the ids that carry the tag now, smallest first."""
        return sorted(self._by_tag.get(_check_tag(tag), ()))

    def ranked(self) -> list[int]:
        """Return all ids, highest priority first and then smallest id first."""
        return sorted(self._tickets, key=lambda i: (-self._tickets[i]["priority"], i))

    def page(self, number: int, size: int) -> list[int]:
        """Return one page of ranked(), where the first page has number 1."""
        if not _is_int(number) or not _is_int(size) or number < 1 or size < 1:
            raise ValueError("number and size must be integers of at least 1")
        start = (number - 1) * size
        return self.ranked()[start:start + size]

    def due_before(self, time: int) -> list[int]:
        """Return the ids of open tickets with due < time, smallest id first."""
        if not _is_int(time):
            raise ValueError("time must be an integer")
        return sorted(
            i for i, ticket in self._tickets.items()
            if ticket["due"] is not None and ticket["due"] < time and not ticket["resolved"]
        )

    def counts(self) -> dict[str, int]:
        """Return the number of open and of resolved tickets."""
        return {"open": len(self._tickets) - self._resolved, "resolved": self._resolved}

    def _snapshot(self, last_change: int = 0) -> bytes:
        return _encode({
            "version": FORMAT_VERSION,
            "last_change": last_change,
            "next_id": self._next_id,
            "tickets": [self._tickets[i] for i in sorted(self._tickets)],
        })

    def save(self, path: str | os.PathLike[str]) -> None:
        _replace_file(Path(path), self._snapshot())

    def _restore(self, data: bytes) -> int:
        """Fill this empty store from snapshot bytes and return last_change."""
        if not data.endswith(b"\n"):
            raise CorruptDataError("the snapshot is cut short")
        record = _decode(data[:-1])
        if record.get("version") != FORMAT_VERSION:
            raise CorruptDataError("unknown snapshot version")
        next_id, last = record.get("next_id"), record.get("last_change")
        raw_tickets = record.get("tickets")
        if not _is_int(next_id) or next_id < 1 or not _is_int(last) or last < 0 \
                or not isinstance(raw_tickets, list):
            raise CorruptDataError("the snapshot has a bad header")
        for raw in raw_tickets:
            try:
                ticket = _check_ticket(raw)
            except ValueError as error:
                raise CorruptDataError(str(error)) from error
            if ticket["id"] in self._tickets or ticket["id"] >= next_id:
                raise CorruptDataError("a ticket id is repeated or too large")
            self._apply({"put": ticket})
        self._next_id = next_id
        return last


def load_store(path: str | os.PathLike[str]) -> TicketStore:
    """Return a new store with the contents of a file that save() wrote."""
    store = TicketStore()
    store._restore(Path(path).read_bytes())
    return store


# ---------------------------------------------------------------- variant 1

class DurableTicketStore(TicketStore):
    """Variant 1."""

    def __init__(self, folder: str | os.PathLike[str]) -> None:
        super().__init__()
        self._folder = Path(folder)
        self._folder.mkdir(parents=True, exist_ok=True)
        self._log: BinaryIO | None = None
        snapshot, log = self._folder / SNAPSHOT_NAME, self._folder / LOG_NAME
        if snapshot.exists():
            self._last_change = self._restore(snapshot.read_bytes())
            if self._last_change and not log.exists():
                raise CorruptDataError("the change log is missing")
        elif log.exists():
            raise CorruptDataError("the snapshot is missing")
        else:
            self._last_change = 0
            _replace_file(snapshot, self._snapshot())
        file = open(log, "a+b", buffering=0)
        try:
            self._size = self._replay(file)
            _sync_folder(self._folder)
        except BaseException:
            file.close()
            raise
        self._log = file

    def _replay(self, file: BinaryIO) -> int:
        """Apply the log to the snapshot state and return the length of its good part."""
        file.seek(0)
        data = file.read()
        good = data.rfind(b"\n") + 1  # Bytes after the last newline were never confirmed.
        previous = None
        for line in data[:good].split(b"\n")[:-1]:
            record = _decode(line)
            number = record.get("n")
            if not _is_int(number) or number < 1 or \
                    (previous is not None and number != previous + 1):
                raise CorruptDataError("a change number is out of sequence")
            previous = number
            if number <= self._last_change:
                continue  # The snapshot already holds this change.
            if number != self._last_change + 1:
                raise CorruptDataError("a change is missing")
            self._apply(self._check_change(record))
            self._last_change = number
        if previous is not None and previous < self._last_change:
            # The log lost its end, but the snapshot holds every change in it. Empty the
            # log, or the next change would leave a gap that no later open accepts.
            good = 0
        if good < len(data):
            # Cut the torn tail now, or the next record would be glued onto it.
            file.truncate(good)
            os.fsync(file.fileno())
        return good

    @staticmethod
    def _check_change(record: dict[str, Any]) -> dict[str, Any]:
        try:
            if set(record) == {"n", "put"}:
                return {"put": _check_ticket(record["put"])}
            if set(record) == {"n", "drop"} and isinstance(record["drop"], list) \
                    and all(_is_int(i) for i in record["drop"]):
                return {"drop": record["drop"]}
        except ValueError as error:
            raise CorruptDataError(str(error)) from error
        raise CorruptDataError("unknown kind of change")

    def _writable_log(self) -> BinaryIO:
        if self._log is None:
            raise RuntimeError("the store is closed, or a disk write failed. Open it again.")
        return self._log

    def _commit(self, change: dict[str, Any]) -> None:
        """Write the change, flush it, and only then change memory."""
        log = self._writable_log()
        line = _encode({"n": self._last_change + 1, **change})
        try:
            view = memoryview(line)
            while view:  # A raw write may accept only part of the bytes.
                view = view[log.write(view):]
            os.fsync(log.fileno())
        except BaseException:
            self._abandon_tail(log)
            raise
        self._size += len(line)
        self._last_change += 1
        self._apply(change)

    def _abandon_tail(self, log: BinaryIO) -> None:
        """After a failed write, drop the unconfirmed bytes and stop accepting changes."""
        self._log = None
        try:
            log.truncate(self._size)
            os.fsync(log.fileno())
        except OSError:
            pass  # The disk is failing. The caller gets the first error.
        finally:
            log.close()

    def checkpoint(self) -> None:
        log = self._writable_log()
        # A crash between these two steps is safe, because the snapshot names the
        # last change it holds and _replay skips every change up to that number.
        _replace_file(self._folder / SNAPSHOT_NAME, self._snapshot(self._last_change))
        try:
            log.truncate(0)
            os.fsync(log.fileno())
        except BaseException:
            self._log = None
            log.close()
            raise
        self._size = 0

    def close(self) -> None:
        if self._log is not None:
            self._log.close()
            self._log = None

    def __enter__(self) -> DurableTicketStore:
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()
