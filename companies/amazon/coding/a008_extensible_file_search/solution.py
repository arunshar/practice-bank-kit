"""a008: Extensible recursive file search.

One traversal serves two kinds of hierarchy: folders held in memory and a real file system.
The traversal never knows what a filter checks, and a filter never knows where a file came from.
"""
from __future__ import annotations

import os
import stat
from abc import ABC, abstractmethod
from collections.abc import Callable, Hashable
from dataclasses import dataclass, field
from typing import Any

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
    # bool is a subclass of int, so True would otherwise pass as the size 1.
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

# expand(folder) returns the files and the subfolders directly inside `folder`.
# Each item comes with a key that is equal for two items only when they are the same object.
_Expand = Callable[[Any], tuple[list[tuple[Hashable, FileInfo]], list[tuple[Hashable, Any]]]]


def _search(root_key: Hashable, root: Any, expand: _Expand, file_filter: FileFilter,
            unique_files: bool = False) -> list[FileInfo]:
    """Depth-first search with an explicit stack, so depth is not limited by recursion."""
    found: list[FileInfo] = []
    visited_folders: set[Hashable] = set()
    reported_files: set[Hashable] = set()
    stack: list[tuple[Hashable, Any]] = [(root_key, root)]
    while stack:
        folder_key, folder = stack.pop()
        # Mark on pop. Marking on push would let a later sibling claim a folder too early
        # and would change which path is reported.
        if folder_key in visited_folders:
            continue
        visited_folders.add(folder_key)
        files, subfolders = expand(folder)
        for file_key, info in files:
            if not file_filter.matches(info):
                continue
            # Remove aliases only among matches. Two aliases can have different names,
            # so an alias that fails the filter must not hide one that passes.
            if unique_files:
                if file_key in reported_files:
                    continue
                reported_files.add(file_key)
            found.append(info)
        # The filter plays no part here: a file condition must never prune a folder.
        stack.extend(reversed(subfolders))
    return found


def search_library(root: Folder, file_filter: FileFilter) -> list[FileInfo]:
    """Base problem: Return the documents at or below the root folder that the filter accepts."""
    if not isinstance(root, Folder):
        raise ValueError("root must be a Folder")
    _check_filter(file_filter)

    def expand(node: tuple[str, Folder]):
        prefix, folder = node
        files = [(id(doc), FileInfo(prefix + doc.name, doc.name, doc.size, doc.doc_type))
                 for doc in folder.documents]
        subfolders = [(id(sub), (f"{prefix}{sub.name}/", sub)) for sub in folder.subfolders]
        return files, subfolders

    # id() is a safe key here because the caller keeps every folder alive during the call.
    return _search(id(root), ("", root), expand, file_filter)


# ---------------------------------------------------------------- entry points for the variants

def find_by_name_part(start: str | os.PathLike[str] | None, text: str,
                      min_size: int | None = None) -> list[FileInfo]:
    """Variant 1: Return the files whose names contain the text and that meet the minimum size, if given."""
    file_filter: FileFilter = NameContains(text)
    if min_size is not None:
        file_filter = AllOf(file_filter, MinSize(min_size))
    return search_files(start, file_filter)


def find_exact(start: str | os.PathLike[str] | None, name: str) -> list[str] | str:
    """Variant 2: Return the paths of the files with exactly this name, or the agreed response string."""
    file_filter = NameEquals(name)
    try:
        found = search_files(start, file_filter)
    except NotADirectoryError:
        return NOT_A_FOLDER
    if not found:
        return NOT_FOUND_PREFIX + name
    return [file.path for file in found]


def search_files(start: str | os.PathLike[str] | None, file_filter: FileFilter, *,
                 follow_links: bool = False, unique_files: bool = False,
                 on_error: Callable[[str, OSError], None] | None = None) -> list[FileInfo]:
    """Variant 3: Return the regular files at or below the start directory that the filter accepts."""
    _check_filter(file_filter)
    if start is None or not os.path.isdir(os.fspath(start)):
        raise NotADirectoryError(f"not a directory: {start!r}")
    start_path = os.fspath(start)

    def report(path: str, error: OSError) -> None:
        if on_error is not None:
            on_error(path, error)

    def expand(folder: str):
        files, subfolders = [], []
        try:
            with os.scandir(folder) as entries:
                children = sorted((entry.name, entry.path) for entry in entries)
        except OSError as error:
            if folder is start_path:
                raise  # Nothing was searched, so an empty answer would be misleading.
            report(folder, error)
            return files, subfolders
        for name, path in children:
            try:
                info = os.stat(path, follow_symlinks=follow_links)
            except OSError as error:  # vanished, broken link, or a link that points to itself
                report(path, error)
                continue
            key = (info.st_dev, info.st_ino)
            if stat.S_ISDIR(info.st_mode):
                subfolders.append((key, path))
            elif stat.S_ISREG(info.st_mode):
                doc_type = os.path.splitext(name)[1][1:].lower()
                files.append((key, FileInfo(path, name, info.st_size, doc_type)))
            # An unfollowed link, a pipe, a socket or a device is neither, so it is skipped.
        return files, subfolders

    root_info = os.stat(start_path)
    return _search((root_info.st_dev, root_info.st_ino), start_path, expand, file_filter, unique_files)
