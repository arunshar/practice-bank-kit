"""In-memory file systems that keep one physical copy of each distinct content.

FileSystem            write-once files, looked up by size and then by hash
HashSavingFileSystem  the same behavior with fewer hash calls
DeletableFileSystem   reference-counted copies, with delete and overwrite
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional

HashFunction = Callable[[str], int]


def _validate_write(path: str, data: str) -> None:
    if not isinstance(path, str) or path == "":
        raise ValueError("path must be a non-empty string")
    if not isinstance(data, str):
        raise ValueError("data must be a string")


class FileSystem:
    """Write-once files, where equal contents share one stored copy."""

    def __init__(self, hash_fn: HashFunction = hash) -> None:
        self._hash_fn = hash_fn
        self._storage: dict[str, str] = {}  # original path -> data
        self._links: dict[str, str] = {}  # sharing path -> original path
        self._by_size: dict[int, list[tuple[Optional[int], str]]] = {}

    def writefile(self, path: str, data: str) -> None:
        """Create path with data, sharing an existing copy when there is one.

        Raises ValueError for a bad path or bad data, and FileExistsError if
        the path was already written.
        """
        self._check_new(path, data)
        self._save(path, data, self._hash_fn(data))

    def readfile(self, path: str) -> str:
        """Return the data at path, or raise FileNotFoundError."""
        return self._storage[self.original_path(path)]

    def original_path(self, path: str) -> str:
        """Return the path that owns the copy, or raise FileNotFoundError."""
        if path in self._storage:
            return path
        if path in self._links:
            return self._links[path]
        raise FileNotFoundError(path)

    def stored_copies(self) -> int:
        """Return the number of physical copies."""
        return len(self._storage)

    def _check_new(self, path: str, data: str) -> None:
        _validate_write(path, data)
        if path in self._storage or path in self._links:
            raise FileExistsError(path)

    def _find_original(self, data: str, digest: int) -> Optional[str]:
        """Return the path that owns a copy of data, or None."""
        for known_digest, original in self._by_size.get(len(data), []):
            if known_digest == digest:
                return original if self._storage[original] == data else None
        return None

    def _save(self, path: str, data: str, digest: Optional[int]) -> None:
        """Link path to an equal copy, or store data as a new copy."""
        original = None if digest is None else self._find_original(data, digest)
        if original is not None:
            self._links[path] = original
            return
        self._storage[path] = data
        self._by_size.setdefault(len(data), []).append((digest, path))


class HashSavingFileSystem(FileSystem):
    """A FileSystem that hashes only when two contents have the same size.

    The first copy of each size is stored without a hash. Its hash is computed
    when a second write of that size arrives, and it is then kept in the index.
    """

    def writefile(self, path: str, data: str) -> None:
        """Create path with data. The errors are those of FileSystem.writefile."""
        self._check_new(path, data)
        same_size = self._by_size.get(len(data))
        if same_size is None:
            self._save(path, data, None)
            return
        first_digest, first_path = same_size[0]
        if not first_digest:
            same_size[0] = (self._hash_fn(self._storage[first_path]), first_path)
        self._save(path, data, self._hash_fn(data))


@dataclass(eq=False)
class _Copy:
    """One physical copy and the number of paths that use it."""

    data: str
    digest: Optional[int] = None
    references: int = 0


class DeletableFileSystem:
    """Files that can be deleted and overwritten, with equal contents stored once.

    No path owns a copy. Each path points to a shared, reference-counted copy,
    which is freed when the last path that uses it goes away.
    """

    def __init__(self, hash_fn: HashFunction = hash) -> None:
        self._hash_fn = hash_fn
        self._files: dict[str, _Copy] = {}
        # size -> hash -> copies. The key None holds a copy with no hash yet.
        self._pool: dict[int, dict[Optional[int], list[_Copy]]] = {}
        self._copy_count = 0

    def writefile(self, path: str, data: str) -> None:
        """Create path with data, or replace its contents if it exists.

        Other paths keep reading their own data. Writing the data that the path
        already holds changes nothing.
        """
        _validate_write(path, data)
        current = self._files.get(path)
        if current is not None:
            if current.data == data:
                return
            self._release(current)
        copy = self._acquire(data)
        self._files[path] = copy

    def readfile(self, path: str) -> str:
        """Return the data at path, or raise FileNotFoundError."""
        return self._lookup(path).data

    def deletefile(self, path: str) -> None:
        """Remove path, and free its copy if no other path uses it."""
        copy = self._lookup(path)
        del self._files[path]
        self._release(copy)

    def paths_sharing(self, path: str) -> int:
        """Return how many live paths use the same copy as path."""
        return self._lookup(path).references

    def stored_copies(self) -> int:
        """Return the number of physical copies."""
        return self._copy_count

    def _lookup(self, path: str) -> _Copy:
        try:
            return self._files[path]
        except KeyError:
            raise FileNotFoundError(path) from None

    def _acquire(self, data: str) -> _Copy:
        """Return a copy of data with one more reference, storing it if needed."""
        copy = self._find_or_store(data)
        copy.references += 1
        return copy

    def _find_or_store(self, data: str) -> _Copy:
        by_hash = self._pool.get(len(data))
        if by_hash is None:
            copy = _Copy(data)
            self._pool[len(data)] = {None: [copy]}
            self._copy_count += 1
            return copy
        if None in by_hash:
            unhashed = by_hash[None][0]
            unhashed.digest = self._hash_fn(unhashed.data)
            by_hash[unhashed.digest] = by_hash.pop(None)
        digest = self._hash_fn(data)
        for copy in by_hash.get(digest, []):
            if copy.data == data:
                return copy
        copy = _Copy(data, digest)
        by_hash.setdefault(digest, []).append(copy)
        self._copy_count += 1
        return copy

    def _release(self, copy: _Copy) -> None:
        """Drop one reference, and free the copy when none are left."""
        copy.references -= 1
        if copy.references > 0:
            return
        by_hash = self._pool[len(copy.data)]
        by_hash[copy.digest].remove(copy)
        if not by_hash[copy.digest]:
            del by_hash[copy.digest]
        if not by_hash:
            del self._pool[len(copy.data)]
        self._copy_count -= 1
