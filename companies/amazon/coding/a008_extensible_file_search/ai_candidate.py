"""Extensible recursive file search.

A single iterative walker serves both the in-memory library and the real file system.
Filters are small composable objects, so a new condition never requires a change to the walker.
"""
from __future__ import annotations

import os
import stat
from abc import ABC, abstractmethod
from collections.abc import Callable, Hashable
from dataclasses import dataclass, field
from typing import Any, NamedTuple

NOT_A_FOLDER = "当前搜索的位置不是文件夹"
NOT_FOUND_PREFIX = "没找到文件："


# ---------------------------------------------------------------- data

@dataclass(frozen=True)
class FileInfo:
    """The facts about one file that a filter may read."""

    path: str
    name: str
    size: int
    doc_type: str = ""


@dataclass(frozen=True)
class Document:
    """A document in the in-memory library."""

    name: str
    size: int
    doc_type: str = ""

    def __post_init__(self) -> None:
        if isinstance(self.size, bool) or not isinstance(self.size, int) or self.size < 0:
            raise ValueError("size must be an integer of at least 0")


@dataclass(eq=False)
class Folder:
    """A folder in the in-memory library."""

    name: str
    documents: list[Document] = field(default_factory=list)
    subfolders: list[Folder] = field(default_factory=list)


# ---------------------------------------------------------------- filters

class FileFilter(ABC):
    """One yes-or-no condition on a file."""

    @abstractmethod
    def matches(self, file: FileInfo) -> bool:
        """Return True when the file satisfies this condition."""


def _check_size(value: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError("a size limit must be an integer of at least 0")


def _check_text(value: str, what: str) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{what} must be a non-empty string")


@dataclass(frozen=True)
class SizeAbove(FileFilter):
    limit: int

    def __post_init__(self) -> None:
        _check_size(self.limit)

    def matches(self, file: FileInfo) -> bool:
        """Return True when the file is strictly larger than the limit."""
        return file.size > self.limit


@dataclass(frozen=True)
class MinSize(FileFilter):
    minimum: int

    def __post_init__(self) -> None:
        _check_size(self.minimum)

    def matches(self, file: FileInfo) -> bool:
        """Return True when the file is at least as large as the minimum."""
        return file.size >= self.minimum


@dataclass(frozen=True)
class NameContains(FileFilter):
    text: str

    def __post_init__(self) -> None:
        _check_text(self.text, "text")

    def matches(self, file: FileInfo) -> bool:
        """Return True when the text occurs anywhere in the file name."""
        return self.text in file.name


@dataclass(frozen=True)
class NameEquals(FileFilter):
    name: str

    def __post_init__(self) -> None:
        if not isinstance(self.name, str):
            raise ValueError("name must be a string")

    def matches(self, file: FileInfo) -> bool:
        """Return True when the whole file name equals the requested name."""
        return file.name == self.name


@dataclass(frozen=True)
class HasSuffix(FileFilter):
    suffix: str

    def __post_init__(self) -> None:
        _check_text(self.suffix, "suffix")

    def matches(self, file: FileInfo) -> bool:
        """Return True when the file name ends with the requested text."""
        return file.name.endswith(self.suffix)


@dataclass(frozen=True)
class DocumentTypeIs(FileFilter):
    doc_type: str

    def __post_init__(self) -> None:
        _check_text(self.doc_type, "doc_type")
        if self.doc_type.startswith("."):
            raise ValueError("a document type has no leading dot")

    def matches(self, file: FileInfo) -> bool:
        """Return True when the document type is equal, ignoring letter case."""
        return file.doc_type.lower() == self.doc_type.lower()


class AllOf(FileFilter):
    def __init__(self, *filters: FileFilter) -> None:
        for child in filters:
            _check_filter(child)
        self.filters = filters

    def matches(self, file: FileInfo) -> bool:
        """Return True when every child filter accepts the file."""
        return all(child.matches(file) for child in self.filters)


def _check_filter(value: FileFilter) -> None:
    if not isinstance(value, FileFilter):
        raise TypeError("expected a FileFilter")


# ---------------------------------------------------------------- traversal

class Listing(NamedTuple):
    """The direct children of one folder, each paired with a key for its physical identity."""

    files: list[tuple[Hashable, FileInfo]]
    folders: list[tuple[Hashable, Any]]


def _walk(root_key: Hashable, root: Any, list_folder: Callable[[Any], Listing],
          file_filter: FileFilter, unique_files: bool = False) -> list[FileInfo]:
    """Collect the accepted files in depth-first order, using an explicit stack."""
    results: list[FileInfo] = []
    seen_folders: set[Hashable] = {root_key}
    seen_files: set[Hashable] = set()
    stack: list[Any] = [root]
    while stack:
        listing = list_folder(stack.pop())
        for key, file in listing.files:
            if unique_files:
                if key in seen_files:
                    continue
                seen_files.add(key)
            if file_filter.matches(file):
                results.append(file)
        # Push in reverse so that the first subfolder is popped first.
        for key, folder in reversed(listing.folders):
            if key not in seen_folders:
                seen_folders.add(key)
                stack.append(folder)
    return results


def search_library(root: Folder, file_filter: FileFilter) -> list[FileInfo]:
    """Return the documents at or below the root folder that the filter accepts."""
    if not isinstance(root, Folder):
        raise ValueError("root must be a Folder")
    _check_filter(file_filter)

    def list_folder(node: tuple[str, Folder]) -> Listing:
        prefix, folder = node
        return Listing(
            files=[(id(doc), FileInfo(prefix + doc.name, doc.name, doc.size, doc.doc_type))
                   for doc in folder.documents],
            folders=[(id(sub), (f"{prefix}{sub.name}/", sub)) for sub in folder.subfolders],
        )

    return _walk(id(root), ("", root), list_folder, file_filter)


# ---------------------------------------------------------------- real file system

def search_files(start: str | os.PathLike[str] | None, file_filter: FileFilter, *,
                 follow_links: bool = False, unique_files: bool = False,
                 on_error: Callable[[str, OSError], None] | None = None) -> list[FileInfo]:
    """Return the files at or below the start directory that the filter accepts.

    Entries that cannot be read are skipped and passed to on_error when it is given.
    """
    _check_filter(file_filter)
    if start is None or not os.path.isdir(os.fspath(start)):
        raise NotADirectoryError(f"not a directory: {start!r}")
    start_path = os.fspath(start)

    def report(path: str, error: OSError) -> None:
        if on_error is not None:
            on_error(path, error)

    def list_folder(folder: str) -> Listing:
        listing = Listing([], [])
        try:
            with os.scandir(folder) as entries:
                children = sorted((entry.name, entry.path) for entry in entries)
        except OSError as error:
            if folder == start_path:
                raise
            report(folder, error)
            return listing
        for name, path in children:
            try:
                info = os.stat(path, follow_symlinks=follow_links)
            except OSError as error:
                report(path, error)
                continue
            key = (info.st_dev, info.st_ino)
            if stat.S_ISDIR(info.st_mode):
                listing.folders.append((key, path))
            elif not stat.S_ISLNK(info.st_mode):
                extension = os.path.splitext(name)[1]
                listing.files.append((key, FileInfo(path, name, info.st_size, extension[1:].lower())))
        return listing

    root_info = os.stat(start_path)
    return _walk((root_info.st_dev, root_info.st_ino), start_path, list_folder, file_filter, unique_files)


def find_by_name_part(start: str | os.PathLike[str] | None, text: str,
                      min_size: int | None = None) -> list[FileInfo]:
    """Return the files whose names contain the text and that meet the minimum size, if given."""
    conditions: list[FileFilter] = [NameContains(text)]
    if min_size is not None:
        conditions.append(MinSize(min_size))
    return search_files(start, AllOf(*conditions))


def find_exact(start: str | os.PathLike[str] | None, name: str) -> list[str] | str:
    """Return the paths of the files with exactly this name, or the agreed response string."""
    wanted = NameEquals(name)
    try:
        matches = search_files(start, wanted)
    except NotADirectoryError:
        return NOT_A_FOLDER
    return [file.path for file in matches] or NOT_FOUND_PREFIX + name
