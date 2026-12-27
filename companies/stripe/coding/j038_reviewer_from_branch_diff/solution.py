"""Pick a pull request reviewer from the files that differ between two branches."""

from __future__ import annotations

import csv
import io
import os
import subprocess
from collections import Counter, defaultdict
from typing import Iterable, Mapping, Optional

Snapshot = Mapping[str, str]  # file path -> file content on one branch
Change = tuple[Optional[str], Optional[str]]  # (old path, new path)


# ---------------------------------------------------------------- base problem


def _changed_paths(base: Snapshot, head: Snapshot) -> list[str]:
    """Changed paths in no particular order, so that counting needs no sort."""
    # A membership test keeps an empty file apart from a missing one.
    changed = [path for path in base if path not in head or base[path] != head[path]]
    changed.extend(path for path in head if path not in base)
    return changed


def changed_files(base: Snapshot, head: Snapshot) -> list[str]:
    """Return the sorted paths that were added, deleted or modified between base and head."""
    return sorted(_changed_paths(base, head))


def parse_owners(csv_text: str) -> dict[str, str]:
    """Return the owner of each path in a CSV text with the header path,owner.

    Raise ValueError for a malformed file or for a path with two different owners.
    """
    # newline="" lets the csv module handle line ends inside quoted fields.
    reader = csv.reader(io.StringIO(csv_text.removeprefix("\ufeff"), newline=""), strict=True)
    owners: dict[str, str] = {}
    header_seen = False
    try:
        for row in reader:
            if not row or (len(row) == 1 and not row[0].strip()):
                continue  # a blank line
            if not header_seen:
                if [name.strip().lower() for name in row] != ["path", "owner"]:
                    raise ValueError("the header must be path,owner")
                header_seen = True
                continue
            if len(row) != 2:
                raise ValueError(f"line {reader.line_num}: expected 2 fields, got {len(row)}")
            path, owner = row[0], row[1].strip()
            if not path.strip() or not owner:
                raise ValueError(f"line {reader.line_num}: empty path or owner")
            if path.startswith("/") and path != "/":
                raise ValueError(f"line {reader.line_num}: the path must be relative")
            if owners.setdefault(path, owner) != owner:
                raise ValueError(f"line {reader.line_num}: {path!r} has two owners")
    except csv.Error as error:
        raise ValueError(f"line {reader.line_num}: {error}") from error
    if not header_seen:
        raise ValueError("the header path,owner is missing")
    return owners


def _top_owner(credited: Iterable[Optional[str]]) -> Optional[str]:
    """Most frequent owner. The smallest name wins a tie, and None entries are ignored."""
    counts = Counter(owner for owner in credited if owner is not None)
    # min on (-count, name) means highest count first, then smallest name.
    return min(counts, key=lambda owner: (-counts[owner], owner), default=None)


def pick_reviewer(base: Snapshot, head: Snapshot, owners_csv: str) -> Optional[str]:
    """Return the owner of the most changed files, or None when no changed file has an owner.

    The name that sorts first wins a tie.
    """
    owners = parse_owners(owners_csv)
    return _top_owner(owners.get(path) for path in _changed_paths(base, head))


# ---------------------------------------------------- variant 1: folder rules


def owner_of(path: str, rules: Mapping[str, str]) -> Optional[str]:
    """Return the owner that the most specific rule gives to path, or None without a match.

    A rule that ends in "/" covers a folder, and "/" alone covers the repository.
    Raise ValueError for an empty path.
    """
    if not path:
        raise ValueError("the path is empty")
    if path in rules:
        return rules[path]
    # Try "a/b/" and then "a/" for the path "a/b/c.py". The cut keeps the slash,
    # so the rule "src/" cannot match "src2/x.py".
    slash = path.rfind("/")
    while slash != -1:
        folder = path[: slash + 1]
        if folder in rules:
            return rules[folder]
        slash = path.rfind("/", 0, slash)
    return rules.get("/")


def pick_reviewer_with_folders(base: Snapshot, head: Snapshot, rules_csv: str) -> Optional[str]:
    """Return the same choice as pick_reviewer, with folder rules allowed in the CSV."""
    rules = parse_owners(rules_csv)
    return _top_owner(owner_of(path, rules) for path in _changed_paths(base, head))


# ------------------------------------------------ variant 2: ranked reviewers


def rank_reviewers(
    changed: Iterable[str],
    owners: Mapping[str, str],
    author: Optional[str] = None,
    limit: Optional[int] = None,
) -> list[tuple[str, int]]:
    """Return (owner, changed file count) pairs, highest count first and then by name.

    The author is left out, and limit caps the length. Raise ValueError for a negative limit.
    """
    if limit is not None and limit < 0:
        raise ValueError("the limit must not be negative")
    counts = Counter(owners[path] for path in set(changed) if path in owners)
    if author is not None:
        counts.pop(author, None)
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return ranked if limit is None else ranked[:limit]


# ----------------------------------------------------- variant 3: moved files


def changed_files_with_renames(base: Snapshot, head: Snapshot) -> list[Change]:
    """Return (old path, new path) pairs, where a file that moved without an edit is one pair.

    The old path is None for an added file, and the new path is None for a deleted file.
    Pairs are sorted by new path, or by old path for a deleted file.
    """
    changes: list[Change] = []
    removed_by_content: dict[str, list[str]] = defaultdict(list)
    # Reverse order, so that pop() below returns the smallest path first.
    for path in sorted(base, reverse=True):
        if path not in head:
            removed_by_content[base[path]].append(path)
        elif base[path] != head[path]:
            changes.append((path, path))
    for path in sorted(head):
        if path not in base:
            sources = removed_by_content.get(head[path])
            changes.append((sources.pop() if sources else None, path))
    for leftovers in removed_by_content.values():
        changes.extend((path, None) for path in leftovers)

    def sort_key(change: Change) -> str:
        old, new = change
        return new if new is not None else (old or "")

    return sorted(changes, key=sort_key)


def pick_reviewer_with_renames(base: Snapshot, head: Snapshot, owners_csv: str) -> Optional[str]:
    """Return the owner with the most changes, where a moved file counts once.

    A change goes to the owner of the old path, or of the new path when the old one has none.
    """
    owners = parse_owners(owners_csv)
    credited = []
    for old, new in changed_files_with_renames(base, head):
        owner = owners.get(old) if old is not None else None
        if owner is None and new is not None:
            owner = owners.get(new)
        credited.append(owner)
    return _top_owner(credited)


# ----------------------------------------------- variant 4: a real repository


def changed_files_git(
    repo_dir: str, base_ref: str, head_ref: str, from_merge_base: bool = False
) -> list[str]:
    """Return the sorted paths that differ between two branches of the repository in repo_dir.

    With from_merge_base, compare head_ref with the commit where the branches split.
    Raise ValueError for a malformed reference or when git refuses the comparison.
    """
    for ref in (base_ref, head_ref):
        # Git reads a leading "-" as an option, a leading "^" as an exclusion and ".." as a range.
        if not ref or ref.startswith(("-", "^")) or ".." in ref:
            raise ValueError(f"bad reference: {ref!r}")
    # The suffix makes git refuse a name that is not exactly one commit, such as "main^!".
    base, head = base_ref + "^{commit}", head_ref + "^{commit}"
    revisions = [f"{base}...{head}"] if from_merge_base else [base, head]
    command = ["git", "-C", repo_dir, "diff", "--name-only", "--no-renames", "--no-relative",
               "--no-ext-diff", "-z", *revisions, "--"]
    result = subprocess.run(command, capture_output=True, check=False)
    if result.returncode != 0:
        raise ValueError(result.stderr.decode(errors="replace").strip() or "git diff failed")
    # -z ends each path with a zero byte, so spaces and non-ASCII names need no unquoting.
    return sorted(os.fsdecode(name) for name in result.stdout.split(b"\0") if name)
