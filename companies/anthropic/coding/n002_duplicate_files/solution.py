"""Reference solution for n002: groups of duplicate files in a directory tree."""

from __future__ import annotations

import hashlib
import os
import stat
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from typing import Callable, Iterable, Iterator, Optional

ErrorHandler = Callable[[OSError], None]

_PREFIX_BYTES = 1024
_CHUNK_BYTES = 1 << 20  # 1 MiB keeps memory flat and system calls few.


def _ignore(error: OSError) -> None:
    """Default error handler: skip the file and carry on."""


def _regular_files(root_path: str, on_error: ErrorHandler) -> Iterator[tuple[int, str]]:
    """Yield (size, path) for each regular file. Links are not followed."""
    if not os.path.isdir(root_path):
        raise NotADirectoryError(root_path)
    # Without onerror, os.walk hides the folders that it could not list.
    for folder, _, names in os.walk(root_path, onerror=on_error, followlinks=False):
        for name in names:
            path = os.path.join(folder, name)
            try:
                info = os.lstat(path)  # lstat describes a link, not its target.
            except OSError as error:
                on_error(error)
                continue
            # This also rejects pipes. Opening a pipe could block forever.
            if stat.S_ISREG(info.st_mode):
                yield info.st_size, path


def _prefix_digest(path: str) -> bytes:
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read(_PREFIX_BYTES)).digest()


def _full_digest(path: str) -> bytes:
    hasher = hashlib.sha256()
    with open(path, "rb") as handle:
        while chunk := handle.read(_CHUNK_BYTES):
            hasher.update(chunk)
    return hasher.digest()


def _split_by_digest(
    groups: Iterable[list[str]],
    digest: Callable[[str], bytes],
    on_error: ErrorHandler,
    run: Callable = map,
) -> list[list[str]]:
    """Split each group by digest and keep the parts with two or more paths.

    run has the interface of the built-in map, so a thread pool can replace it.
    """

    def attempt(item: tuple[int, str]) -> tuple[Optional[bytes], Optional[OSError]]:
        try:
            return digest(item[1]), None
        except OSError as error:
            return None, error

    # The group number stays in the key, so files of different groups never mix.
    items = [(number, path) for number, group in enumerate(groups) for path in group]
    parts: dict[tuple[int, bytes], list[str]] = defaultdict(list)
    for (number, path), (value, error) in zip(items, run(attempt, items)):
        if value is None:
            on_error(error)  # Called here, so always in the caller's thread.
        else:
            parts[number, value].append(path)
    return [part for part in parts.values() if len(part) > 1]


def _find(root_path: str, on_error: Optional[ErrorHandler], run: Callable) -> list[list[str]]:
    report = on_error or _ignore

    # Tier 1: a file with a size of its own cannot have a duplicate.
    by_size: dict[int, list[str]] = defaultdict(list)
    for size, path in _regular_files(root_path, report):
        by_size[size].append(path)

    # For a small file the prefix is the whole file, so tier 2 settles it.
    small = [g for size, g in by_size.items() if len(g) > 1 and size <= _PREFIX_BYTES]
    large = [g for size, g in by_size.items() if len(g) > 1 and size > _PREFIX_BYTES]

    # Tier 2: the first bytes separate most files that merely share a size.
    result = _split_by_digest(small, _prefix_digest, report, run)
    candidates = _split_by_digest(large, _prefix_digest, report, run)

    # Tier 3: the digest of the full content decides.
    result += _split_by_digest(candidates, _full_digest, report, run)
    return sorted(sorted(group) for group in result)


def find_duplicate_files(
    root_path: str, on_error: Optional[ErrorHandler] = None
) -> list[list[str]]:
    """Return the groups of files below root_path that have equal contents.

    Each group has at least two paths and is sorted. Groups are sorted by their
    first path. Symbolic links and special files are skipped. A file or folder
    that cannot be read is skipped, and on_error receives its OSError. Raise
    NotADirectoryError if root_path is not an existing directory.
    """
    return _find(root_path, on_error, map)


def find_duplicate_files_parallel(
    root_path: str,
    max_workers: int = 8,
    on_error: Optional[ErrorHandler] = None,
) -> list[list[str]]:
    """Return the same result as find_duplicate_files, using several workers.

    Raise ValueError if max_workers is below 1.
    """
    if max_workers < 1:
        raise ValueError("max_workers must be at least 1")
    # hashlib releases the GIL for large buffers, so threads hash in parallel.
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        return _find(root_path, on_error, pool.map)


def split_into_identical_groups(
    paths: Iterable[str], chunk_size: int = 1 << 20
) -> list[list[str]]:
    """Return the groups of two or more paths whose files have the same bytes.

    The comparison is exact. A repeated path counts once. Groups and paths are
    sorted. Raise ValueError if chunk_size is below 1. With two or more distinct
    paths, an OSError from a file that cannot be read passes through.
    """
    if chunk_size < 1:
        raise ValueError("chunk_size must be at least 1")
    result: list[list[str]] = []
    # Every group on the stack is equal in all bytes before its offset.
    stack: list[tuple[int, list[str]]] = [(0, sorted(set(paths)))]
    while stack:
        offset, group = stack.pop()
        if len(group) < 2:
            continue  # Nothing is left to compare with, so stop reading.
        parts: dict[bytes, list[str]] = defaultdict(list)
        for path in group:
            # Reopening costs a little, but it never runs out of file handles.
            with open(path, "rb") as handle:
                handle.seek(offset)
                parts[handle.read(chunk_size)].append(path)
        for chunk, part in parts.items():
            if chunk:
                stack.append((offset + len(chunk), part))
            elif len(part) > 1:
                result.append(part)  # All of them ended at the same offset.
    return sorted(result)


class DuplicateIndex:
    """Keeps track of duplicates while files are written and deleted."""

    def __init__(self) -> None:
        self._digest_of: dict[str, bytes] = {}
        self._paths_with: dict[bytes, set[str]] = {}

    def record_write(self, path: str) -> list[str]:
        """Read the finished file at path and return its known duplicates.

        The answer is the sorted list of the other recorded paths with the same
        contents. An earlier record of path is replaced. If path is a symbolic
        link, a special file or unreadable, its record is dropped and the answer
        is an empty list.
        """
        self.record_delete(path)
        try:
            if not stat.S_ISREG(os.lstat(path).st_mode):
                return []
            digest = _full_digest(path)
        except OSError:
            return []
        same = self._paths_with.setdefault(digest, set())
        others = sorted(same)
        same.add(path)
        self._digest_of[path] = digest
        return others

    def record_delete(self, path: str) -> None:
        """Forget path. Do nothing if path is not recorded."""
        digest = self._digest_of.pop(path, None)
        if digest is None:
            return
        same = self._paths_with[digest]
        same.remove(path)
        if not same:
            del self._paths_with[digest]

    def groups(self) -> list[list[str]]:
        """Return the sorted groups of two or more recorded paths with equal contents."""
        return sorted(sorted(same) for same in self._paths_with.values() if len(same) > 1)


def find_duplicates_in_listing(lines: Iterable[str]) -> list[list[str]]:
    """Return the groups of equal files described by lines like "dir a.txt(text)".

    Each group has at least two full paths and is sorted. Groups are sorted by
    their first path. Raise ValueError if a line has no directory, or if a file
    entry does not have the form name(contents).
    """
    by_content: dict[str, list[str]] = defaultdict(list)
    for line in lines:
        fields = line.split()
        if not fields:
            raise ValueError("a line needs a directory")
        directory, *entries = fields
        for entry in entries:
            name, bracket, rest = entry.partition("(")
            if not name or not bracket or not rest.endswith(")"):
                raise ValueError(f"not of the form name(contents): {entry!r}")
            by_content[rest[:-1]].append(f"{directory}/{name}")
    return sorted(sorted(paths) for paths in by_content.values() if len(paths) > 1)
