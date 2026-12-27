"""Reference solution for c013: a file system that stores equal contents once."""

from __future__ import annotations

from typing import Callable, Optional

HashFunction = Callable[[str], int]


def _check_path(path: str) -> None:
    if not isinstance(path, str) or not path:
        raise ValueError("path must be a non-empty string")


def _check_write(path: str, data: str) -> None:
    _check_path(path)
    if not isinstance(data, str):
        raise ValueError("data must be a string")


class FileSystem:
    """Write-once files, where equal contents share one stored copy."""

    def __init__(self, hash_fn: HashFunction = hash) -> None:
        self._hash_fn = hash_fn
        # Paths that own a stored copy: path -> data.
        self._storage: dict[str, str] = {}
        # Paths that share another path's copy: path -> original path.
        self._shared: dict[str, str] = {}
        # Length -> list of (hash value, original path).
        self._index: dict[int, list[tuple[int, str]]] = {}

    def writefile(self, path: str, data: str) -> None:
        """Create the file at path with the given data.

        Raise ValueError if path is empty or not a string, or if data is not a
        string. Raise FileExistsError if path was already written. A rejected
        write changes nothing and does not call hash_fn.
        """
        _check_write(path, data)
        if path in self._storage or path in self._shared:
            raise FileExistsError(path)
        digest = self._hash_fn(data)  # The baseline hashes on every write.
        bucket = self._index.setdefault(len(data), [])
        for other_digest, original in bucket:
            # The content check makes a hash collision harmless.
            if other_digest == digest and self._storage[original] == data:
                self._shared[path] = original
                return
        self._storage[path] = data
        bucket.append((digest, path))

    def readfile(self, path: str) -> str:
        """Return the data at path. Raise FileNotFoundError if there is no such file."""
        return self._storage[self.original_path(path)]

    def original_path(self, path: str) -> str:
        """Return the path that was first written with the contents of path.

        A path that was first with its contents returns itself. Raise
        FileNotFoundError if there is no such file.
        """
        if path in self._storage:
            return path
        if path in self._shared:
            return self._shared[path]
        raise FileNotFoundError(path)

    def stored_copies(self) -> int:
        """Return the number of contents that are physically stored."""
        return len(self._storage)


class HashSavingFileSystem:
    """Same behavior as FileSystem, but with fewer calls to hash_fn."""

    def __init__(self, hash_fn: HashFunction = hash) -> None:
        self._hash_fn = hash_fn
        self._storage: dict[str, str] = {}
        self._shared: dict[str, str] = {}
        # The hash is None while a stored copy is the only one of its length.
        self._index: dict[int, list[tuple[Optional[int], str]]] = {}

    def writefile(self, path: str, data: str) -> None:
        """Create the file at path with the given data.

        The errors are those of FileSystem.writefile. hash_fn is not called when
        no stored copy has the same length, and no stored copy is hashed twice.
        """
        _check_write(path, data)
        if path in self._storage or path in self._shared:
            raise FileExistsError(path)
        bucket = self._index.get(len(data))
        if bucket is None:
            # Nothing has this length, so the data must be new.
            self._storage[path] = data
            self._index[len(data)] = [(None, path)]
            return
        first_digest, first_path = bucket[0]
        if first_digest is None:
            # Only the first entry can lack a hash. Pay for it now, once.
            bucket[0] = (self._hash_fn(self._storage[first_path]), first_path)
        digest = self._hash_fn(data)
        for other_digest, original in bucket:
            if other_digest == digest and self._storage[original] == data:
                self._shared[path] = original
                return
        self._storage[path] = data
        bucket.append((digest, path))

    def readfile(self, path: str) -> str:
        """Return the data at path. Raise FileNotFoundError if there is no such file."""
        return self._storage[self.original_path(path)]

    def original_path(self, path: str) -> str:
        """Return the path that was first written with the contents of path.

        A path that was first with its contents returns itself. Raise
        FileNotFoundError if there is no such file.
        """
        if path in self._storage:
            return path
        if path in self._shared:
            return self._shared[path]
        raise FileNotFoundError(path)

    def stored_copies(self) -> int:
        """Return the number of contents that are physically stored."""
        return len(self._storage)


class _Blob:
    """One stored copy. No path owns it, so any path can be deleted safely."""

    __slots__ = ("data", "digest", "references")

    def __init__(self, data: str, digest: Optional[int]) -> None:
        self.data = data
        self.digest = digest  # None means "not hashed yet".
        self.references = 0


class DeletableFileSystem:
    """Files that can be deleted and overwritten, with equal contents stored once."""

    def __init__(self, hash_fn: HashFunction = hash) -> None:
        self._hash_fn = hash_fn
        self._files: dict[str, _Blob] = {}
        # Length -> hash value -> blobs. The key None holds the one blob that
        # was not hashed, and it only exists while the blob is alone.
        self._pool: dict[int, dict[Optional[int], list[_Blob]]] = {}
        self._copies = 0

    def writefile(self, path: str, data: str) -> None:
        """Create the file at path, or replace its contents if it exists.

        Raise ValueError if path is empty or not a string, or if data is not a
        string. Replacing a file never changes what other paths read. hash_fn is
        not called when no stored copy has the same length, or when the file
        already holds this data. If hash_fn raises, every file is unchanged.
        """
        _check_write(path, data)
        old = self._files.get(path)
        if old is not None and old.data == data:
            return
        # Take the new blob first, so a failing hash_fn cannot lose the old data.
        new = self._find_or_store(data)
        new.references += 1
        self._files[path] = new
        if old is not None:
            self._release(old)

    def readfile(self, path: str) -> str:
        """Return the data at path. Raise FileNotFoundError if there is no such file."""
        return self._blob_at(path).data

    def deletefile(self, path: str) -> None:
        """Remove path. Raise FileNotFoundError if there is no such file.

        Other paths with the same contents stay readable. The stored copy goes
        away together with the last path that uses it.
        """
        blob = self._blob_at(path)
        del self._files[path]
        self._release(blob)

    def paths_sharing(self, path: str) -> int:
        """Return how many live paths, including path, use the stored copy of path.

        Raise FileNotFoundError if there is no such file.
        """
        return self._blob_at(path).references

    def stored_copies(self) -> int:
        """Return the number of contents that are physically stored."""
        return self._copies

    def _blob_at(self, path: str) -> _Blob:
        if path not in self._files:
            raise FileNotFoundError(path)
        return self._files[path]

    def _find_or_store(self, data: str) -> _Blob:
        bucket = self._pool.get(len(data))
        if bucket is None:
            blob = _Blob(data, None)
            self._pool[len(data)] = {None: [blob]}
            self._copies += 1
            return blob
        if None in bucket:
            lone = bucket[None][0]
            lone.digest = self._hash_fn(lone.data)  # May raise, so do it first.
            del bucket[None]
            bucket[lone.digest] = [lone]
        digest = self._hash_fn(data)
        candidates = bucket.setdefault(digest, [])
        for blob in candidates:
            if blob.data == data:
                return blob
        blob = _Blob(data, digest)
        candidates.append(blob)
        self._copies += 1
        return blob

    def _release(self, blob: _Blob) -> None:
        blob.references -= 1
        if blob.references:
            return
        # Drop empty containers too, or an old length would cost hash calls forever.
        bucket = self._pool[len(blob.data)]
        candidates = bucket[blob.digest]
        candidates.remove(blob)
        if not candidates:
            del bucket[blob.digest]
        if not bucket:
            del self._pool[len(blob.data)]
        self._copies -= 1
