"""An in-memory file system that keeps every version of every file."""

from __future__ import annotations

from typing import NamedTuple, Optional


class FileSystemError(Exception):
    """Base class for every error that the file system raises."""


class InvalidPathError(FileSystemError, ValueError):
    """The given text is not a valid path."""


class FileMissingError(FileSystemError):
    """The file or folder does not exist in the requested state."""


class FileAlreadyExistsError(FileSystemError):
    """The file that should be created exists already."""


class UnknownVersionError(FileSystemError, ValueError):
    """The version number was never given out for this path."""


class UnknownSnapshotError(FileSystemError, ValueError):
    """The snapshot id was never given out."""


class VersionConflictError(FileSystemError):
    """The latest version is not the one that the caller expected."""


class PathConflictError(FileSystemError):
    """The path would be a file and a folder at the same time."""


class VersionInfo(NamedTuple):
    """One line of a file's history: the version number and what happened."""

    version: int
    action: str


class _Version(NamedTuple):
    """One stored version. The content None marks a deletion."""

    content: Optional[str]
    action: str
    change: int  # position of this change in the order of all changes


def _split_path(path: str) -> list[str]:
    """Return the names in a valid path. The root gives an empty list."""
    if not isinstance(path, str) or not path.startswith("/"):
        raise InvalidPathError(f"a path must be a string starting with '/': {path!r}")
    if path == "/":
        return []
    names = path[1:].split("/")
    # An empty name means a double slash or a trailing slash.
    if "" in names:
        raise InvalidPathError(f"a path must not hold an empty name: {path!r}")
    return names


def _check_file_path(path: str) -> None:
    if not _split_path(path):
        raise InvalidPathError("the root is a folder and cannot be a file")


def _check_content(content: str) -> None:
    if not isinstance(content, str):
        raise TypeError(f"content must be a string, not {type(content).__name__}")


def _is_number_up_to(value: object, highest: int) -> bool:
    """True for an int from 1 to highest. A bool does not count as an int."""
    return type(value) is int and 1 <= value <= highest


class VersionedFileSystem:
    """Text files that can be created, read, updated and deleted, with versions."""

    def __init__(self) -> None:
        # Version v of a path sits at index v - 1. Lists only ever grow.
        self._files: dict[str, list[_Version]] = {}
        self._change_count = 0

    def create(self, path: str, content: str) -> int:
        """Add a file and return its new version number.

        Raise FileAlreadyExistsError if the file exists now.
        """
        _check_file_path(path)
        _check_content(content)
        versions = self._files.get(path)
        if versions and versions[-1].content is not None:
            raise FileAlreadyExistsError(f"file exists already: {path!r}")
        return self._add_version(path, content, "create")

    def read(self, path: str, version: Optional[int] = None) -> str:
        """Return the latest content, or the content of one numbered version.

        Raise FileMissingError if the file does not exist in that state, and
        UnknownVersionError if the number was never given out for this path.
        """
        versions = self._versions_of(path)
        if version is None:
            version = len(versions)
        elif not _is_number_up_to(version, len(versions)):
            raise UnknownVersionError(f"no version {version!r} of {path!r}")
        content = versions[version - 1].content
        if content is None:
            raise FileMissingError(f"version {version} of {path!r} is a deletion")
        return content

    def update(self, path: str, content: str) -> int:
        """Replace the content of an existing file and return the new version.

        Raise FileMissingError if the file does not exist now.
        """
        _check_file_path(path)
        _check_content(content)
        self.read(path)  # raises FileMissingError unless the file exists now
        return self._add_version(path, content, "update")

    def delete(self, path: str) -> int:
        """Remove an existing file and return the version that marks this.

        Older versions stay readable by number. Raise FileMissingError if the
        file does not exist now.
        """
        self.read(path)
        return self._add_version(path, None, "delete")

    def history(self, path: str) -> list[VersionInfo]:
        """Return every version of a path, oldest first, also after a deletion.

        Raise FileMissingError if the path was never used.
        """
        versions = self._versions_of(path)
        return [VersionInfo(i, v.action) for i, v in enumerate(versions, start=1)]

    def _versions_of(self, path: str) -> list[_Version]:
        _check_file_path(path)
        versions = self._files.get(path)
        if versions is None:
            raise FileMissingError(f"no such file: {path!r}")
        return versions

    def _add_version(self, path: str, content: Optional[str], action: str) -> int:
        """Every change goes through here, after all checks have passed."""
        self._change_count += 1
        versions = self._files.setdefault(path, [])
        versions.append(_Version(content, action, self._change_count))
        return len(versions)


class ExtendedFileSystem(VersionedFileSystem):
    """Adds snapshots of the whole system, append, restore and guarded update."""

    def __init__(self) -> None:
        super().__init__()
        # Snapshot s sits at index s - 1 and holds the change count at that time.
        self._snapshots: list[int] = []

    def snapshot(self) -> int:
        """Mark the present state of all files and return its id, from 1 up."""
        self._snapshots.append(self._change_count)
        return len(self._snapshots)

    def read_at(self, path: str, snapshot_id: int) -> str:
        """Return the content that a file had when the snapshot was taken.

        Raise UnknownSnapshotError for an id that was never given out, and
        FileMissingError if the file did not exist at that moment.
        """
        versions = self._versions_of(path)
        content = self._content_at(versions, self._change_at(snapshot_id))
        if content is None:
            raise FileMissingError(f"{path!r} did not exist in snapshot {snapshot_id}")
        return content

    def list_at(self, snapshot_id: int) -> list[str]:
        """Return the sorted paths of all files that existed in the snapshot."""
        change = self._change_at(snapshot_id)
        return sorted(
            path
            for path, versions in self._files.items()
            if self._content_at(versions, change) is not None
        )

    def append(self, path: str, text: str) -> int:
        """Add text to the end of an existing file and return the new version.

        Raise FileMissingError if the file does not exist now.
        """
        _check_file_path(path)
        _check_content(text)
        return self._add_version(path, self.read(path) + text, "append")

    def restore(self, path: str, version: int) -> int:
        """Make an old version current again and return the new version number.

        This also works for a file that is deleted now. Raise FileMissingError
        if the chosen version marks a deletion.
        """
        self._versions_of(path)  # raises first if the path was never used
        # In read, None means the latest version. Here a number is required.
        if version is None:
            raise UnknownVersionError(f"restore needs a version number for {path!r}")
        content = self.read(path, version)
        return self._add_version(path, content, "restore")

    def update_if(self, path: str, content: str, expected_version: int) -> int:
        """Update a file only if its latest version is expected_version.

        Raise VersionConflictError if a newer version exists.
        """
        _check_file_path(path)
        _check_content(content)
        self.read(path)
        latest = len(self._files[path])
        if not _is_number_up_to(expected_version, latest):
            raise UnknownVersionError(f"no version {expected_version!r} of {path!r}")
        if expected_version != latest:
            raise VersionConflictError(
                f"{path!r} is at version {latest}, not {expected_version}"
            )
        return self._add_version(path, content, "update")

    def _change_at(self, snapshot_id: int) -> int:
        if not _is_number_up_to(snapshot_id, len(self._snapshots)):
            raise UnknownSnapshotError(f"no snapshot {snapshot_id!r}")
        return self._snapshots[snapshot_id - 1]

    @staticmethod
    def _content_at(versions: list[_Version], change: int) -> Optional[str]:
        """Return the content after the last version made at or before change."""
        low, high = 0, len(versions)
        # Everything before low is old enough. Everything from high on is too new.
        while low < high:
            middle = (low + high) // 2
            if versions[middle].change <= change:
                low = middle + 1
            else:
                high = middle
        return versions[low - 1].content if low > 0 else None


class _Folder:
    """One live folder. A child is another folder, or None for a file."""

    __slots__ = ("children",)

    def __init__(self) -> None:
        self.children: dict[str, Optional[_Folder]] = {}


class FolderFileSystem(VersionedFileSystem):
    """A versioned file system that also knows folders."""

    def __init__(self) -> None:
        super().__init__()
        self._root = _Folder()  # holds existing files only

    def create(self, path: str, content: str) -> int:
        """Add a file and return its new version number.

        Raise PathConflictError if the path is a folder now, or if a folder
        above it is a file now.
        """
        names = _split_path(path)
        _check_file_path(path)
        _check_content(content)
        self._check_no_conflict(names, path)
        version = super().create(path, content)
        folder = self._root
        for name in names[:-1]:
            child = folder.children.get(name)
            if child is None:
                child = folder.children[name] = _Folder()
            folder = child
        folder.children[names[-1]] = None
        return version

    def delete(self, path: str) -> int:
        """Remove an existing file and return the version that marks this.

        Folders that hold no existing file afterwards disappear.
        """
        version = super().delete(path)
        names = _split_path(path)
        folder = self._root
        walked = [folder]
        for name in names[:-1]:
            folder = folder.children[name]
            walked.append(folder)
        # Go back up, and stop at the first folder that still holds something.
        for folder, name in zip(reversed(walked), reversed(names)):
            del folder.children[name]
            if folder.children:
                break
        return version

    def list_folder(self, path: str) -> list[str]:
        """Return the sorted names of files and folders directly in a folder.

        Raise FileMissingError if no such folder exists now.
        """
        folder: Optional[_Folder] = self._root
        for name in _split_path(path):
            folder = folder.children.get(name)
            if folder is None:  # the name is missing, or it is a file
                raise FileMissingError(f"no such folder: {path!r}")
        return sorted(folder.children)

    def _check_no_conflict(self, names: list[str], path: str) -> None:
        folder = self._root
        for name in names[:-1]:
            if name not in folder.children:
                return
            folder = folder.children[name]
            if folder is None:
                raise PathConflictError(f"a file sits above {path!r}: {name!r}")
        if folder.children.get(names[-1]) is not None:
            raise PathConflictError(f"path is a folder: {path!r}")
