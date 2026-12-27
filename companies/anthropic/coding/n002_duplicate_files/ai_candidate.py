"""Find groups of files with identical contents.

The search narrows the candidates in three passes: file size, a hash of the
first kilobyte, and a hash of the full content. The module also offers a
threaded search, an exact byte comparison, an index for live updates, and a
parser for directory listings with inline contents.
"""

from __future__ import annotations

import hashlib
import os
import stat
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from typing import Callable, Iterable, Iterator, Optional

ErrorHandler = Callable[[OSError], None]

HEAD_SIZE = 1024
BLOCK_SIZE = 1024 * 1024


def _walk_files(root_path: str, on_error: ErrorHandler) -> Iterator[tuple[str, int]]:
    """Yield (path, size) for every regular file below root_path."""
    if not os.path.isdir(root_path):
        raise NotADirectoryError(root_path)
    for folder, _, names in os.walk(root_path, onerror=on_error, followlinks=False):
        for name in names:
            path = os.path.join(folder, name)
            try:
                info = os.stat(path)
            except OSError as error:
                on_error(error)
                continue
            if stat.S_ISREG(info.st_mode):
                yield path, info.st_size


def _hash_head(path: str) -> bytes:
    """Hash the first HEAD_SIZE bytes of a file."""
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read(HEAD_SIZE)).digest()


def _hash_file(path: str) -> bytes:
    """Hash a whole file in blocks, so memory use stays constant."""
    hasher = hashlib.sha256()
    with open(path, "rb") as handle:
        while block := handle.read(BLOCK_SIZE):
            hasher.update(block)
    return hasher.digest()


def _refine(
    groups: list[list[str]],
    hash_function: Callable[[str], bytes],
    on_error: ErrorHandler,
    mapper: Callable,
) -> list[list[str]]:
    """Split every group by hash and drop the parts with a single path."""

    def safe_hash(path: str) -> bytes | OSError:
        try:
            return hash_function(path)
        except OSError as error:
            return error

    jobs = [(index, path) for index, group in enumerate(groups) for path in group]
    outcomes = mapper(safe_hash, [path for _, path in jobs])
    refined: dict[tuple[int, bytes], list[str]] = defaultdict(list)
    for (index, path), outcome in zip(jobs, outcomes):
        if isinstance(outcome, OSError):
            on_error(outcome)
        else:
            refined[index, outcome].append(path)
    return [group for group in refined.values() if len(group) > 1]


def _search(
    root_path: str, on_error: Optional[ErrorHandler], mapper: Callable
) -> list[list[str]]:
    """Run the three passes. mapper is the built-in map or a pool's map."""
    report = on_error if on_error is not None else (lambda error: None)

    by_size: dict[int, list[str]] = defaultdict(list)
    for path, size in _walk_files(root_path, report):
        by_size[size].append(path)

    short: list[list[str]] = []
    long: list[list[str]] = []
    for size, group in by_size.items():
        if len(group) > 1:
            (short if size <= HEAD_SIZE else long).append(group)

    # The head covers the full content of a short file, so one pass is enough.
    duplicates = _refine(short, _hash_head, report, mapper)
    same_head = _refine(long, _hash_head, report, mapper)
    duplicates.extend(_refine(same_head, _hash_file, report, mapper))
    return sorted(sorted(group) for group in duplicates)


def find_duplicate_files(
    root_path: str, on_error: Optional[ErrorHandler] = None
) -> list[list[str]]:
    """Return sorted groups of two or more files below root_path with equal bytes.

    Unreadable files and folders are skipped, and on_error receives each
    OSError. Raise NotADirectoryError if root_path is not a directory.
    """
    return _search(root_path, on_error, map)


def find_duplicate_files_parallel(
    root_path: str,
    max_workers: int = 8,
    on_error: Optional[ErrorHandler] = None,
) -> list[list[str]]:
    """Return the result of find_duplicate_files, hashing in a thread pool.

    Raise ValueError if max_workers is below 1.
    """
    if max_workers < 1:
        raise ValueError("max_workers must be at least 1")
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        return _search(root_path, on_error, pool.map)


def split_into_identical_groups(
    paths: Iterable[str], chunk_size: int = BLOCK_SIZE
) -> list[list[str]]:
    """Group paths by exact content, reading the files in step.

    A file is no longer read once it differs from all the others. Raise
    ValueError if chunk_size is below 1. An OSError is passed to the caller.
    """
    if chunk_size < 1:
        raise ValueError("chunk_size must be at least 1")
    finished: list[list[str]] = []
    pending: list[tuple[int, list[str]]] = [(0, sorted(set(paths)))]
    while pending:
        offset, group = pending.pop()
        if len(group) < 2:
            continue
        by_chunk: dict[bytes, list[str]] = defaultdict(list)
        for path in group:
            with open(path, "rb") as handle:
                handle.seek(offset)
                by_chunk[handle.read(chunk_size)].append(path)
        for chunk, members in by_chunk.items():
            if chunk:
                pending.append((offset + len(chunk), members))
            elif len(members) > 1:
                finished.append(members)
    return sorted(finished)


class DuplicateIndex:
    """Tracks duplicate files while files are written and deleted."""

    def __init__(self) -> None:
        self._hash_by_path: dict[str, bytes] = {}
        self._paths_by_hash: dict[bytes, set[str]] = defaultdict(set)

    def record_write(self, path: str) -> list[str]:
        """Index the finished file at path and return its known duplicates, sorted.

        Only readable regular files are indexed. For any other path the answer
        is an empty list.
        """
        try:
            if not stat.S_ISREG(os.lstat(path).st_mode):
                return []
            digest = _hash_file(path)
        except OSError:
            return []
        self.record_delete(path)
        duplicates = sorted(self._paths_by_hash[digest])
        self._paths_by_hash[digest].add(path)
        self._hash_by_path[path] = digest
        return duplicates

    def record_delete(self, path: str) -> None:
        """Remove path from the index. An unknown path is ignored."""
        digest = self._hash_by_path.pop(path, None)
        if digest is None:
            return
        members = self._paths_by_hash[digest]
        members.discard(path)
        if not members:
            del self._paths_by_hash[digest]

    def groups(self) -> list[list[str]]:
        """Return the sorted groups of two or more indexed paths with equal contents."""
        return sorted(
            sorted(members) for members in self._paths_by_hash.values() if len(members) > 1
        )


def find_duplicates_in_listing(lines: Iterable[str]) -> list[list[str]]:
    """Group the files of a listing such as "root/a 1.txt(abcd) 2.txt(efgh)".

    Each line holds a directory, then its files with the contents in
    parentheses. Raise ValueError if a line is malformed.
    """
    by_content: dict[str, list[str]] = defaultdict(list)
    for line in lines:
        fields = line.split()
        if not fields:
            raise ValueError("a line must start with a directory")
        directory, entries = fields[0], fields[1:]
        for entry in entries:
            name, opening, tail = entry.partition("(")
            if not name or not opening or not tail.endswith(")"):
                raise ValueError(f"expected name(contents), got {entry!r}")
            content = tail.rstrip(")")
            by_content[content].append(f"{directory}/{name}")
    return sorted(sorted(paths) for paths in by_content.values() if len(paths) > 1)
